#!/usr/bin/env python3
"""Verify downloaded Periplus covers and build web variants.
Input : ../covers-original/<slug>.jpg (best available original)
Output: public/covers/<slug>.jpg (original, untouched bytes)
        public/covers/<slug>-800.webp, <slug>-400.webp (web variants)
        data/covers-report.json (dimensions, bytes, sha256 per file)
"""
import os, json, hashlib, shutil
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(os.path.dirname(ROOT), "covers-original")
DST = os.path.join(ROOT, "public", "covers")
os.makedirs(DST, exist_ok=True)
report = {}
for name in sorted(os.listdir(SRC)):
    if not name.lower().endswith((".jpg", ".jpeg", ".png", ".webp")): continue
    slug = os.path.splitext(name)[0]
    src = os.path.join(SRC, name)
    im = Image.open(src); im.load()
    dst = os.path.join(DST, slug + ".jpg")
    shutil.copyfile(src, dst)
    variants = {}
    for w in (800, 400):
        if im.width > w:
            v = im.convert("RGB").resize((w, round(im.height * w / im.width)), Image.LANCZOS)
            vp = os.path.join(DST, f"{slug}-{w}.webp")
            v.save(vp, "WEBP", quality=85)
            variants[str(w)] = {"path": f"covers/{slug}-{w}.webp", "bytes": os.path.getsize(vp), "size": list(v.size)}
    report[slug] = {"path": f"covers/{slug}.jpg", "width": im.width, "height": im.height,
                    "bytes": os.path.getsize(dst), "sha256": hashlib.sha256(open(dst,"rb").read()).hexdigest(),
                    "variants": variants}
    print(slug, im.size, os.path.getsize(dst), "variants:", list(variants))
json.dump(report, open(os.path.join(ROOT, "data", "covers-report.json"), "w"), indent=2)
print("covers:", len(report))
