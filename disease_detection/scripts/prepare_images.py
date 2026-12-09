"""Step 1: shrink the phone photos for labeling and training.

Reads data/real_photos/*.jpg, fixes the phone rotation (EXIF), resizes the long
side to 1600 px and writes data/images/<name>.jpg. Originals are left untouched.
"""
from pathlib import Path
from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "data" / "real_photos"
DST = ROOT / "data" / "images"
LONG_SIDE = 1600

DST.mkdir(parents=True, exist_ok=True)
files = sorted(p for p in SRC.iterdir() if p.suffix.lower() in {".jpg", ".jpeg", ".png"})
for i, p in enumerate(files, 1):
    out = DST / (p.stem + ".jpg")
    if out.exists():
        continue
    im = ImageOps.exif_transpose(Image.open(p)).convert("RGB")
    im.thumbnail((LONG_SIDE, LONG_SIDE), Image.LANCZOS)
    im.save(out, quality=92)
    print(f"[{i}/{len(files)}] {p.name} -> {im.size}")
print(f"done: {len(files)} images in {DST}")
