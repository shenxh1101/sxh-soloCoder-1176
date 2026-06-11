import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
UPLOAD_FOLDER = os.path.join(BASE_DIR, 'uploads')
CACHE_FOLDER = os.path.join(BASE_DIR, 'cache')
OUTPUT_FOLDER = os.path.join(BASE_DIR, 'outputs')
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'bmp', 'webp', 'svg', 'ico'}
ALLOWED_ARCHIVE_EXTENSIONS = {'zip'}
MAX_CONTENT_LENGTH = 100 * 1024 * 1024  # 100MB

STANDARD_SIZES = [
    {"name": "favicon", "sizes": [[16, 16], [32, 32], [48, 48]], "format": "ico"},
    {"name": "favicon-16x16", "sizes": [16], "format": "png"},
    {"name": "favicon-32x32", "sizes": [32], "format": "png"},
    {"name": "favicon-48x48", "sizes": [48], "format": "png"},
    {"name": "apple-touch-icon", "sizes": [180], "format": "png"},
    {"name": "android-chrome-192x192", "sizes": [192], "format": "png"},
    {"name": "android-chrome-512x512", "sizes": [512], "format": "png"},
    {"name": "mstile-150x150", "sizes": [150], "format": "png"},
]

for folder in [UPLOAD_FOLDER, CACHE_FOLDER, OUTPUT_FOLDER]:
    os.makedirs(folder, exist_ok=True)
