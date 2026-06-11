from PIL import Image, ImageDraw
import os

test_dir = r'd:\code\TraeProjects\1176\test_assets'
os.makedirs(test_dir, exist_ok=True)

img = Image.new('RGBA', (512, 512), (0, 0, 0, 0))
draw = ImageDraw.Draw(img)
for i, color in enumerate([(99, 102, 241), (139, 92, 246), (236, 72, 153)]):
    offset = i * 20
    draw.rounded_rectangle(
        [offset, offset, 511 - offset, 511 - offset],
        radius=80 - i * 15,
        fill=color + (255 - i * 50,)
    )
draw.ellipse([128, 128, 384, 384], fill=(255, 255, 255, 200))
for i, pos in enumerate([(200, 200), (312, 200), (256, 280)]):
    draw.ellipse([pos[0] - 16, pos[1] - 16, pos[0] + 16, pos[1] + 16],
                 fill=(30, 41, 59, 255))
draw.rounded_rectangle([220, 340, 292, 352], radius=6, fill=(30, 41, 59, 255))

test_png = os.path.join(test_dir, 'test_icon.png')
img.save(test_png, 'PNG')
print(f'Test image created: {test_png}')
print(f'Size: {os.path.getsize(test_png)} bytes')

img2 = Image.new('RGBA', (256, 256), (0, 0, 0, 0))
draw2 = ImageDraw.Draw(img2)
draw2.rounded_rectangle([0, 0, 255, 255], radius=40, fill=(16, 185, 129, 255))
for i in range(5):
    draw2.ellipse([40 + i * 40, 60, 70 + i * 40, 90], fill=(255, 255, 255, 255))
draw2.polygon([(128, 130), (80, 200), (176, 200)], fill=(255, 255, 255, 255))
test_png2 = os.path.join(test_dir, 'test_icon2.png')
img2.save(test_png2, 'PNG')

import zipfile
zip_path = os.path.join(test_dir, 'test_icons.zip')
with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zf:
    zf.write(test_png, 'test_icon.png')
    zf.write(test_png2, 'test_icon2.png')
print(f'Test ZIP created: {zip_path}')
