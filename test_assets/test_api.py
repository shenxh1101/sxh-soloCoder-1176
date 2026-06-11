import requests
import os

BASE = 'http://127.0.0.1:5000'
test_png = r'd:\code\TraeProjects\1176\test_assets\test_icon.png'
test_zip = r'd:\code\TraeProjects\1176\test_assets\test_icons.zip'

print("=" * 60)
print("测试 Flask API: 单图上传")
print("=" * 60)
with open(test_png, 'rb') as f:
    files = {'file': ('test_icon.png', f, 'image/png')}
    data = {
        'base_name': 'webicon',
        'app_name': '我的网站',
        'rounded_corners': 'true',
        'corner_radius': '48',
        'enable_shadow': 'true',
        'shadow': 'true',
        'shadow_offset_x': '6',
        'shadow_offset_y': '8',
        'shadow_blur': '16',
        'shadow_opacity': '35',
        'theme_color': '#8b5cf6',
        'manifest_bg': '#ffffff',
        'tile_color': '#8b5cf6',
    }
    r = requests.post(f'{BASE}/api/upload', files=files, data=data, timeout=60)

print(f"状态码: {r.status_code}")
result = r.json()
if result.get('success'):
    data = result['data']
    print(f"✅ 成功！缓存命中: {data.get('cached')}")
    print(f"生成文件数: {len(data.get('files', []))}")
    print(f"图片哈希: {data['img_hash'][:12]}...")
    print(f"下载URL: {data['download_url']}")
    print(f"预览图数: {len(data.get('preview_urls', {}))}")
    print(f"图标信息: {len(data.get('icon_info', []))} 条记录")
    print("\n生成的文件:")
    for name in data['files'][:6]:
        print(f"  - {name}")
    if len(data['files']) > 6:
        print(f"  ... 还有 {len(data['files'])-6} 个文件")
else:
    print(f"❌ 错误: {result.get('error')}")

print("\n" + "=" * 60)
print("测试 Flask API: ZIP批量上传")
print("=" * 60)
with open(test_zip, 'rb') as f:
    files = {'file': ('test_icons.zip', f, 'application/zip')}
    data = {
        'base_name': 'batch_icon',
        'app_name': '批量应用'
    }
    r2 = requests.post(f'{BASE}/api/upload', files=files, data=data, timeout=120)

print(f"状态码: {r2.status_code}")
result2 = r2.json()
if result2.get('success'):
    print(f"✅ 批量处理成功！结果数: {len(result2['results'])}")
    for item in result2['results']:
        if 'error' in item:
            print(f"  ❌ {item['source_name']}: {item['error']}")
        else:
            print(f"  ✅ {item['source_name']}: {len(item['files'])} 个文件")
    print(f"批量下载: {result2.get('batch_download')}")
else:
    print(f"❌ 错误: {result2.get('error')}")

print("\n" + "=" * 60)
print("测试 Flask API: 哈希检查")
print("=" * 60)
with open(test_png, 'rb') as f:
    files = {'file': ('test_icon.png', f, 'image/png')}
    r3 = requests.post(f'{BASE}/api/hash', files=files, timeout=30)
print(f"状态码: {r3.status_code}")
h = r3.json()
print(f"哈希值: {h.get('hash', 'N/A')[:32]}...")

print("\n" + "=" * 60)
print("✅ Flask API 所有测试完成！")
print("=" * 60)
