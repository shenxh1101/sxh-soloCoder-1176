import os
import json
import uuid
from flask import Flask, render_template, request, jsonify, send_file, send_from_directory, abort
from werkzeug.utils import secure_filename
from config import *
from image_processor import (
    generate_icons, create_zip_package, process_zip_archive,
    create_batch_zip, compute_image_hash
)

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = MAX_CONTENT_LENGTH
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['CACHE_FOLDER'] = CACHE_FOLDER
app.config['OUTPUT_FOLDER'] = OUTPUT_FOLDER


def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


def allowed_archive(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_ARCHIVE_EXTENSIONS


@app.route('/')
def index():
    return render_template('index.html')


@app.route('/api/upload', methods=['POST'])
def upload_image():
    if 'file' not in request.files:
        return jsonify({'error': 'No file part'}), 400
    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': 'No selected file'}), 400
    if not (allowed_file(file.filename) or allowed_archive(file.filename)):
        return jsonify({'error': 'Invalid file type'}), 400
    try:
        file_bytes = file.read()
        options = parse_options(request.form)
        if allowed_archive(file.filename):
            results = process_zip_archive(file_bytes, options)
            batch_output = None
            valid_results = [r for r in results if 'error' not in r]
            if valid_results:
                batch_output = create_batch_zip(valid_results)
                batch_output = os.path.basename(batch_output)
            return jsonify({
                'success': True,
                'batch': True,
                'results': results,
                'batch_download': f'/api/download/batch/{batch_output}' if batch_output else None
            })
        else:
            info, cached = generate_icons(file_bytes, options)
            preview_urls = {}
            for f in info['files']:
                if f.endswith(('.png', '.jpg', '.jpeg', '.gif', '.webp')):
                    rel_path = os.path.relpath(os.path.join(info['result_dir'], f), CACHE_FOLDER)
                    preview_urls[f] = f'/api/preview/cache/{rel_path.replace(os.sep, "/")}'
            zip_filename = create_zip_package(info['result_dir'])
            info['preview_urls'] = preview_urls
            info['download_url'] = f'/api/download/{os.path.basename(zip_filename)}'
            info['cached'] = cached
            info['icon_info'] = info.get('icon_info', [])
            return jsonify({'success': True, 'data': info})
    except Exception as e:
        import traceback
        return jsonify({'error': str(e), 'traceback': traceback.format_exc()}), 500


@app.route('/api/hash', methods=['POST'])
def check_hash():
    if 'file' not in request.files:
        return jsonify({'error': 'No file part'}), 400
    file = request.files['file']
    try:
        file_bytes = file.read()
        img_hash = compute_image_hash(file_bytes)
        return jsonify({'success': True, 'hash': img_hash})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/regenerate', methods=['POST'])
def regenerate():
    data = request.json if request.is_json else request.form
    img_hash = data.get('img_hash')
    params_key = data.get('params_key')
    if not img_hash:
        return jsonify({'error': 'Missing hash'}), 400
    options = parse_options(data)
    import glob
    hash_dir = os.path.join(CACHE_FOLDER, img_hash[:2], img_hash[2:4], img_hash)
    info_files = glob.glob(os.path.join(hash_dir, '*', 'info.json'))
    if not info_files:
        return jsonify({'error': 'Source image not found in cache. Please re-upload.'}), 404
    with open(info_files[0], 'r', encoding='utf-8') as f:
        original_info = json.load(f)
    source_file = None
    for f in original_info.get('files', []):
        fp = os.path.join(original_info['result_dir'], f)
        if f.endswith(('.png', '.jpg', '.jpeg', '.gif', '.webp', '.bmp')):
            source_file = fp
            break
    if not source_file:
        return jsonify({'error': 'Source image not found'}), 404
    with open(source_file, 'rb') as f:
        img_bytes = f.read()
    info, cached = generate_icons(img_bytes, options)
    preview_urls = {}
    for f in info['files']:
        if f.endswith(('.png', '.jpg', '.jpeg', '.gif', '.webp')):
            rel_path = os.path.relpath(os.path.join(info['result_dir'], f), CACHE_FOLDER)
            preview_urls[f] = f'/api/preview/cache/{rel_path.replace(os.sep, "/")}'
    zip_filename = create_zip_package(info['result_dir'])
    info['preview_urls'] = preview_urls
    info['download_url'] = f'/api/download/{os.path.basename(zip_filename)}'
    info['cached'] = cached
    return jsonify({'success': True, 'data': info})


def parse_options(form):
    options = {}
    if form.get('base_name'):
        options['base_name'] = secure_filename(str(form['base_name']))[:50] or 'icon'
    if form.get('background'):
        options['background'] = form['background']
    if form.get('rounded_corners') in (True, 'true', '1', 'on'):
        options['rounded_corners'] = True
        if form.get('corner_radius'):
            options['corner_radius'] = int(form['corner_radius'])
    if form.get('shadow') in (True, 'true', '1', 'on'):
        options['shadow'] = True
        if form.get('shadow_color'):
            options['shadow_color'] = form['shadow_color']
        if form.get('shadow_offset_x'):
            options['shadow_offset_x'] = int(form['shadow_offset_x'])
        if form.get('shadow_offset_y'):
            options['shadow_offset_y'] = int(form['shadow_offset_y'])
        if form.get('shadow_blur'):
            options['shadow_blur'] = int(form['shadow_blur'])
        if form.get('shadow_opacity'):
            options['shadow_opacity'] = float(form['shadow_opacity'])
    if form.get('manifest_bg'):
        options['manifest_bg'] = form['manifest_bg']
    if form.get('theme_color'):
        options['theme_color'] = form['theme_color']
    if form.get('tile_color'):
        options['tile_color'] = form['tile_color']
    if form.get('app_name'):
        options['app_name'] = form['app_name']
    custom_sizes_raw = form.get('custom_sizes')
    if custom_sizes_raw:
        try:
            if isinstance(custom_sizes_raw, str):
                custom_sizes_raw = json.loads(custom_sizes_raw)
            options['custom_sizes'] = custom_sizes_raw
        except (json.JSONDecodeError, TypeError):
            pass
    excluded = form.get('excluded')
    if excluded:
        try:
            if isinstance(excluded, str):
                excluded = json.loads(excluded)
            options['excluded'] = excluded
            options['exclude_standard'] = True
        except (json.JSONDecodeError, TypeError):
            pass
    return options


@app.route('/api/preview/cache/<path:filepath>')
def preview_cache(filepath):
    full_path = os.path.join(CACHE_FOLDER, filepath)
    if not os.path.exists(full_path) or not os.path.isfile(full_path):
        abort(404)
    return send_file(full_path)


@app.route('/api/download/<filename>')
def download(filename):
    filename = secure_filename(filename)
    filepath = os.path.join(OUTPUT_FOLDER, filename)
    if not os.path.exists(filepath):
        abort(404)
    return send_file(filepath, as_attachment=True, download_name=filename)


@app.route('/api/download/batch/<filename>')
def download_batch(filename):
    filename = secure_filename(filename)
    filepath = os.path.join(OUTPUT_FOLDER, filename)
    if not os.path.exists(filepath):
        abort(404)
    return send_file(filepath, as_attachment=True, download_name=filename)


@app.route('/api/download/file/<img_hash>/<params_key>/<filename>')
def download_single_file(img_hash, params_key, filename):
    filename = secure_filename(filename)
    file_dir = os.path.join(CACHE_FOLDER, img_hash[:2], img_hash[2:4], img_hash, params_key)
    filepath = os.path.join(file_dir, filename)
    if not os.path.exists(filepath):
        abort(404)
    return send_file(filepath, as_attachment=True, download_name=filename)


@app.route('/api/snippet/<img_hash>/<params_key>')
def get_snippet(img_hash, params_key):
    file_dir = os.path.join(CACHE_FOLDER, img_hash[:2], img_hash[2:4], img_hash, params_key)
    snippet_path = os.path.join(file_dir, 'code_snippet.html')
    if not os.path.exists(snippet_path):
        abort(404)
    with open(snippet_path, 'r', encoding='utf-8') as f:
        content = f.read()
    return jsonify({'success': True, 'snippet': content})


@app.errorhandler(413)
def too_large(e):
    return jsonify({'error': 'File too large. Maximum size is 100MB'}), 413


@app.errorhandler(404)
def not_found(e):
    if request.path.startswith('/api/'):
        return jsonify({'error': 'Not found'}), 404
    return render_template('index.html')


if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
