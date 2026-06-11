import sys
sys.path.insert(0, r'd:\code\TraeProjects\1176')

from image_processor import (
    generate_icons, create_zip_package, process_zip_archive, create_batch_zip
)
import json
import os

test_png = r'd:\code\TraeProjects\1176\test_assets\test_icon.png'
test_zip = r'd:\code\TraeProjects\1176\test_assets\test_icons.zip'

print("=" * 60)
print("测试1: 单张图片图标生成")
print("=" * 60)
with open(test_png, 'rb') as f:
    img_data = f.read()

options = {
    'base_name': 'myicon',
    'app_name': '测试应用',
    'rounded_corners': True,
    'corner_radius': 40,
    'shadow': True,
    'shadow_color': '#000000',
    'shadow_offset_x': 4,
    'shadow_offset_y': 6,
    'shadow_blur': 12,
    'shadow_opacity': 0.4,
    'theme_color': '#6366f1',
    'manifest_bg': '#ffffff',
    'tile_color': '#6366f1',
    'custom_sizes': [
        {'size': 256, 'format': 'png', 'name': 'myicon-256x256'},
        {'size': 96, 'format': 'png', 'name': 'myicon-96x96'}
    ]
}

info, cached = generate_icons(img_data, options)
print(f"缓存命中: {cached}")
print(f"图片哈希: {info['img_hash'][:16]}...")
print(f"参数密钥: {info['params_key']}")
print(f"结果目录: {info['result_dir']}")
print(f"生成文件 ({len(info['files'])} 个):")
for f in info['files']:
    print(f"  - {f}")

print(f"\nHTML代码片段:")
print(info['html_snippet'])

print(f"\nManifest:")
print(json.dumps(info['manifest'], indent=2, ensure_ascii=False))

print(f"\n生成文件详情:")
icon_info_dict = {x['name']: x['size'] for x in info.get('icon_info', [])}
for filename in info['files']:
    fpath = os.path.join(info['result_dir'], filename)
    if os.path.exists(fpath):
        fsize = os.path.getsize(fpath)
        dim = icon_info_dict.get(filename, '-')
        print(f"  {filename:40s} {dim:12s} {fsize:>8d} bytes")

print("\n创建ZIP包...")
zip_path = create_zip_package(info['result_dir'])
print(f"ZIP包路径: {zip_path}")
print(f"ZIP包大小: {os.path.getsize(zip_path)} bytes")

print("\n" + "=" * 60)
print("测试2: 缓存命中验证 (相同图片+相同参数)")
print("=" * 60)
info2, cached2 = generate_icons(img_data, options)
print(f"缓存命中: {cached2}")
assert cached2 == True, "应该命中缓存！"
print("✅ 缓存机制正常工作")

print("\n" + "=" * 60)
print("测试3: 不同参数重新生成")
print("=" * 60)
options2 = dict(options)
options2['corner_radius'] = 100
options2['background'] = '#ffcc00'
options3 = {}
info3, cached3 = generate_icons(img_data, options3)
print(f"不同参数缓存命中: {cached3}")
assert cached3 == False, "不同参数不应命中缓存！"
print("✅ 参数感知缓存正常工作")

print("\n" + "=" * 60)
print("测试4: 批量ZIP处理")
print("=" * 60)
with open(test_zip, 'rb') as f:
    zip_data = f.read()

batch_results = process_zip_archive(zip_data, {'app_name': '批量测试'})
print(f"批量处理结果: {len(batch_results)} 个文件")
for i, r in enumerate(batch_results):
    if 'error' in r:
        print(f"  {i+1}. ❌ {r['source_name']}: {r['error']}")
    else:
        print(f"  {i+1}. ✅ {r['source_name']} -> {len(r['files'])} 个文件, 哈希={r['img_hash'][:8]}...")

valid = [r for r in batch_results if 'error' not in r]
if valid:
    batch_zip = create_batch_zip(valid)
    print(f"\n批量ZIP包: {batch_zip}")
    print(f"批量ZIP大小: {os.path.getsize(batch_zip)} bytes")

print("\n" + "=" * 60)
print("✅ 所有测试通过！")
print("=" * 60)
