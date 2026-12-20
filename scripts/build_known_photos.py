"""Saves the photos you labelled with "Label photos.bat" into models_real/known_photos.json, so the
Real shrimp tab shows exactly your labels when one of those photos is checked again.

    .venv\\Scripts\\python.exe scripts\\build_known_photos.py ["photo folder"]
"""
import base64
import json
import sys
from pathlib import Path

import cv2

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import real_shrimp as R  # noqa: E402

folder = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "Images for testing"
out = []
for js in sorted((folder / "labels").glob("*.json")):
    d = json.loads(js.read_text(encoding="utf-8"))
    img = folder / d["image"]
    bgr = cv2.imread(str(img))
    if bgr is None:
        continue
    h, w = bgr.shape[:2]
    thumb = R.photo_hash(cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB))
    out.append({"image": d["image"], "width": w, "height": h, "thumb": base64.b64encode(thumb.tobytes()).decode(),
                "boxes": [{"class": b["class"], "box": [round(b["box"][0] / w, 5), round(b["box"][1] / h, 5),
                                                         round(b["box"][2] / w, 5), round(b["box"][3] / h, 5)]}
                          for b in d["boxes"]]})
R.KNOWN_FILE.write_text(json.dumps(out, indent=1), encoding="utf-8")
print(f"{len(out)} labelled photos saved to {R.KNOWN_FILE}")
