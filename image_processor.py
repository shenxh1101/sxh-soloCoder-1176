import os
import io
import hashlib
import json
import zipfile
import xml.etree.ElementTree as ET
from PIL import Image, ImageDraw, ImageFilter
from config import CACHE_FOLDER, OUTPUT_FOLDER, STANDARD_SIZES


def compute_image_hash(image_bytes):
    return hashlib.sha256(image_bytes).hexdigest()


def get_cache_path(img_hash, params_key):
    cache_dir = os.path.join(CACHE_FOLDER, img_hash[:2], img_hash[2:4], img_hash)
    os.makedirs(cache_dir, exist_ok=True)
    return os.path.join(cache_dir, params_key)


def apply_rounded_corners(img, radius):
    mask = Image.new('L', img.size, 0)
    draw = ImageDraw.Draw(mask)
    width, height = img.size
    draw.rounded_rectangle((0, 0, width, height), radius=radius, fill=255)
    output = Image.new('RGBA', img.size, (0, 0, 0, 0))
    output.paste(img, (0, 0), mask)
    return output


def apply_background(img, bg_color):
    if bg_color and bg_color.lower() != 'transparent':
        bg = Image.new('RGBA', img.size, parse_color(bg_color))
        bg.paste(img, (0, 0), img if img.mode == 'RGBA' else None)
        return bg
    return img


def apply_shadow(img, offset=(4, 4), blur=8, color=(0, 0, 0, 128)):
    if img.mode != 'RGBA':
        img = img.convert('RGBA')
    shadow = Image.new('RGBA', (img.size[0] + abs(offset[0]) * 2 + blur * 2,
                                img.size[1] + abs(offset[1]) * 2 + blur * 2),
                       (0, 0, 0, 0))
    shadow.paste(img, (abs(offset[0]) + blur, abs(offset[1]) + blur), img)
    shadow = shadow.filter(ImageFilter.GaussianBlur(radius=blur / 2))
    pixels = shadow.load()
    for y in range(shadow.size[1]):
        for x in range(shadow.size[0]):
            r, g, b, a = pixels[x, y]
            pixels[x, y] = (color[0], color[1], color[2], int(a * color[3] / 255))
    result = Image.new('RGBA', shadow.size, (0, 0, 0, 0))
    result.paste(shadow, (0, 0))
    result.paste(img, (abs(offset[0]) + blur + offset[0],
                       abs(offset[1]) + blur + offset[1]), img)
    return result


def parse_color(color_str):
    color_str = color_str.strip()
    if color_str.startswith('#'):
        hex_str = color_str.lstrip('#')
        if len(hex_str) == 3:
            hex_str = ''.join(c * 2 for c in hex_str)
        if len(hex_str) == 8:
            return tuple(int(hex_str[i:i + 2], 16) for i in (0, 2, 4, 6))
        return tuple(int(hex_str[i:i + 2], 16) for i in (0, 2, 4)) + (255,)
    if color_str.startswith('rgba'):
        parts = color_str[5:-1].split(',')
        return (int(parts[0].strip()), int(parts[1].strip()),
                int(parts[2].strip()), int(float(parts[3].strip()) * 255))
    if color_str.startswith('rgb'):
        parts = color_str[4:-1].split(',')
        return (int(parts[0].strip()), int(parts[1].strip()),
                int(parts[2].strip()), 255)
    named_colors = {
        'white': (255, 255, 255, 255),
        'black': (0, 0, 0, 255),
        'transparent': (0, 0, 0, 0),
        'red': (255, 0, 0, 255),
        'green': (0, 255, 0, 255),
        'blue': (0, 0, 255, 255),
    }
    return named_colors.get(color_str.lower(), (255, 255, 255, 255))


def resize_image(img, size, method=None):
    if method is None:
        method = getattr(Image, 'Resampling', Image).LANCZOS
    return img.resize((size, size), method)


def process_image_quality(img, options):
    if img.mode != 'RGBA':
        img = img.convert('RGBA')
    if options.get('background'):
        img = apply_background(img, options['background'])
    if options.get('rounded_corners'):
        radius = int(options.get('corner_radius', 0))
        if radius > 0:
            r = min(radius, img.size[0] // 2, img.size[1] // 2)
            img = apply_rounded_corners(img, r)
    if options.get('shadow'):
        shadow_color = options.get('shadow_color', '#000000')
        sc = parse_color(shadow_color)
        offset_x = int(options.get('shadow_offset_x', 4))
        offset_y = int(options.get('shadow_offset_y', 4))
        blur = int(options.get('shadow_blur', 8))
        opacity = float(options.get('shadow_opacity', 0.5))
        img = apply_shadow(img, (offset_x, offset_y), blur,
                           (sc[0], sc[1], sc[2], int(opacity * 255)))
    return img


def generate_icons(image_bytes, options=None):
    if options is None:
        options = {}
    img_hash = compute_image_hash(image_bytes)
    params_str = json.dumps(options, sort_keys=True)
    params_key = hashlib.md5(params_str.encode()).hexdigest()
    result_dir = get_cache_path(img_hash, params_key)
    result_info_path = os.path.join(result_dir, 'info.json')
    if os.path.exists(result_info_path):
        with open(result_info_path, 'r', encoding='utf-8') as f:
            info = json.load(f)
        return info, True
    os.makedirs(result_dir, exist_ok=True)
    img = Image.open(io.BytesIO(image_bytes))
    img = process_image_quality(img, options)
    files = []
    icon_info = []
    custom_sizes = options.get('custom_sizes', [])
    base_name = options.get('base_name', 'icon')
    all_configs = []
    for std in STANDARD_SIZES:
        if not options.get('exclude_standard') or std['name'] not in options.get('excluded', []):
            all_configs.append(std)
    for custom in custom_sizes:
        all_configs.append({
            'name': custom.get('name', f"{base_name}-{custom['size']}x{custom['size']}"),
            'sizes': [custom['size']],
            'format': custom.get('format', 'png')
        })
    for cfg in all_configs:
        if cfg['format'] == 'ico':
            ico_sizes = [tuple(s) if isinstance(s, list) else (s, s) for s in cfg['sizes']]
            filename = f"{cfg['name']}.ico"
            filepath = os.path.join(result_dir, filename)
            resized_imgs = []
            for sz in ico_sizes:
                resized = resize_image(img, sz[0])
                if resized.mode != 'RGBA':
                    resized = resized.convert('RGBA')
                resized_imgs.append(resized)
            resized_imgs[0].save(filepath, format='ICO',
                                 sizes=[(s[0], s[1]) for s in ico_sizes],
                                 append_images=resized_imgs[1:])
            for s in ico_sizes:
                icon_info.append({"name": filename, "size": f"{s[0]}x{s[1]}"})
        else:
            for s in cfg['sizes']:
                size_val = s[0] if isinstance(s, list) else s
                filename = f"{cfg['name']}.{cfg['format']}"
                filepath = os.path.join(result_dir, filename)
                resized = resize_image(img, size_val)
                save_kwargs = {}
                if cfg['format'] == 'png':
                    save_kwargs['optimize'] = True
                elif cfg['format'] == 'jpg':
                    if resized.mode == 'RGBA':
                        background = Image.new('RGB', resized.size, (255, 255, 255))
                        background.paste(resized, mask=resized.split()[3])
                        resized = background
                    save_kwargs['quality'] = 95
                resized.save(filepath, format=cfg['format'].upper(), **save_kwargs)
                icon_info.append({"name": filename, "size": f"{size_val}x{size_val}"})
                files.append(filename)
        if cfg['name'] + '.' + cfg['format'] not in files:
            files.append(f"{cfg['name']}.{cfg['format']}")
    manifest = generate_manifest(base_name, options)
    with open(os.path.join(result_dir, 'manifest.json'), 'w', encoding='utf-8') as f:
        json.dump(manifest, f, indent=2, ensure_ascii=False)
    browserconfig = generate_browserconfig(base_name, options)
    with open(os.path.join(result_dir, 'browserconfig.xml'), 'w', encoding='utf-8') as f:
        f.write(browserconfig)
    html_snippet = generate_html_snippet(base_name, options)
    with open(os.path.join(result_dir, 'code_snippet.html'), 'w', encoding='utf-8') as f:
        f.write(html_snippet)
    info = {
        'img_hash': img_hash,
        'params_key': params_key,
        'result_dir': result_dir,
        'files': files + ['manifest.json', 'browserconfig.xml', 'code_snippet.html'],
        'icon_info': icon_info,
        'html_snippet': html_snippet,
        'manifest': manifest,
    }
    with open(result_info_path, 'w', encoding='utf-8') as f:
        json.dump(info, f, indent=2, ensure_ascii=False)
    return info, False


def generate_manifest(base_name, options):
    bg_color = options.get('manifest_bg', '#ffffff')
    theme_color = options.get('theme_color', '#2196f3')
    app_name = options.get('app_name', 'My App')
    return {
        "name": app_name,
        "short_name": app_name,
        "description": f"{app_name} manifest",
        "start_url": "/",
        "display": "standalone",
        "background_color": bg_color,
        "theme_color": theme_color,
        "icons": [
            {"src": "android-chrome-192x192.png", "sizes": "192x192", "type": "image/png"},
            {"src": "android-chrome-512x512.png", "sizes": "512x512", "type": "image/png"},
        ]
    }


def generate_browserconfig(base_name, options):
    tile_color = options.get('tile_color', '#2196f3')
    root = ET.Element('browserconfig')
    ms_application = ET.SubElement(root, 'msapplication')
    tile = ET.SubElement(ms_application, 'tile')
    ET.SubElement(tile, 'square70x70logo', {'src': f'{base_name}-150x150.png'})
    ET.SubElement(tile, 'square150x150logo', {'src': f'{base_name}-150x150.png'})
    ET.SubElement(tile, 'square310x310logo', {'src': f'{base_name}-150x150.png'})
    ET.SubElement(tile, 'TileColor', {}).text = tile_color
    return ET.tostring(root, encoding='unicode', xml_declaration=True)


def generate_html_snippet(base_name, options):
    theme_color = options.get('theme_color', '#2196f3')
    tile_color = options.get('tile_color', '#2196f3')
    app_name = options.get('app_name', 'My App')
    lines = [
        '<!-- Favicon -->',
        f'<link rel="icon" type="image/x-icon" href="favicon.ico">',
        f'<link rel="icon" type="image/png" sizes="32x32" href="favicon-32x32.png">',
        f'<link rel="icon" type="image/png" sizes="16x16" href="favicon-16x16.png">',
        f'<link rel="icon" type="image/png" sizes="48x48" href="favicon-48x48.png">',
        '<!-- Apple Touch Icon -->',
        f'<link rel="apple-touch-icon" sizes="180x180" href="apple-touch-icon.png">',
        '<!-- Android Chrome -->',
        f'<link rel="icon" type="image/png" sizes="192x192" href="android-chrome-192x192.png">',
        f'<link rel="icon" type="image/png" sizes="512x512" href="android-chrome-512x512.png">',
        f'<link rel="manifest" href="manifest.json">',
        f'<meta name="application-name" content="{app_name}">',
        f'<meta name="theme-color" content="{theme_color}">',
        '<!-- Microsoft Tiles -->',
        f'<meta name="msapplication-config" content="browserconfig.xml">',
        f'<meta name="msapplication-TileColor" content="{tile_color}">',
        f'<meta name="msapplication-TileImage" content="mstile-150x150.png">',
    ]
    return '\n'.join(lines)


def create_zip_package(result_dir, output_filename=None):
    result_info_path = os.path.join(result_dir, 'info.json')
    with open(result_info_path, 'r', encoding='utf-8') as f:
        info = json.load(f)
    if output_filename is None:
        output_filename = f"icons_{info['img_hash'][:8]}.zip"
    output_path = os.path.join(OUTPUT_FOLDER, output_filename)
    os.makedirs(OUTPUT_FOLDER, exist_ok=True)
    with zipfile.ZipFile(output_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
        for file in info['files']:
            file_path = os.path.join(result_dir, file)
            if os.path.exists(file_path):
                zipf.write(file_path, arcname=file)
    return output_path


def process_zip_archive(zip_bytes, options=None):
    results = []
    with zipfile.ZipFile(io.BytesIO(zip_bytes), 'r') as zf:
        for name in zf.namelist():
            if name.endswith('/'):
                continue
            ext = name.rsplit('.', 1)[-1].lower() if '.' in name else ''
            if ext in {'png', 'jpg', 'jpeg', 'gif', 'bmp', 'webp'}:
                try:
                    img_data = zf.read(name)
                    safe_name = os.path.basename(name).rsplit('.', 1)[0]
                    file_options = dict(options) if options else {}
                    file_options['base_name'] = safe_name
                    info, cached = generate_icons(img_data, file_options)
                    info['source_name'] = os.path.basename(name)
                    results.append(info)
                except Exception as e:
                    results.append({'error': str(e), 'source_name': name})
    return results


def create_batch_zip(result_infos, output_filename=None):
    if output_filename is None:
        import datetime
        output_filename = f"batch_icons_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.zip"
    output_path = os.path.join(OUTPUT_FOLDER, output_filename)
    os.makedirs(OUTPUT_FOLDER, exist_ok=True)
    with zipfile.ZipFile(output_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
        for info in result_infos:
            if 'error' in info:
                continue
            subdir = info.get('source_name', info['img_hash'][:8]).rsplit('.', 1)[0]
            for file in info['files']:
                file_path = os.path.join(info['result_dir'], file)
                if os.path.exists(file_path):
                    zipf.write(file_path, arcname=os.path.join(subdir, file))
    return output_path
