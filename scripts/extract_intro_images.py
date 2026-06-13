import base64
import os
import re

HTML_PATH = r"d:\DATA\Downloads\index.html"
OUT_DIR = r"d:\NCKH_DATA\vku-auto-email\FE\public\images\intro"

os.makedirs(OUT_DIR, exist_ok=True)

with open(HTML_PATH, encoding="utf-8") as f:
    html = f.read()

pattern = re.compile(r'src="(data:image/([^;]+);base64,([^"]+))"')
matches = list(pattern.finditer(html))
print(f"images: {len(matches)}")

names = ["hero-scene", "problem-visual", "showcase-scene"]
for i, match in enumerate(matches):
    mime = match.group(2)
    ext = "jpg" if mime.endswith("jpeg") else mime.split("/")[-1]
    name = names[i] if i < len(names) else f"intro-{i + 1}"
    path = os.path.join(OUT_DIR, f"{name}.{ext}")
    with open(path, "wb") as out:
        out.write(base64.b64decode(match.group(3)))
    print(path)
