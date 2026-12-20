"""Pre-label real check-tray photos for fine-tuning a real-shrimp counter later.

Runs the tuned real-shrimp finder (the same one the website uses) on every photo in a folder and
writes YOLO-format labels (class 0 = shrimp), plus a preview image with the boxes.
Open the folder in LabelImg / Roboflow, fix the boxes, then train (for example in Colab):
    yolo detect train model=models/count_best.pt data=<your data.yaml> epochs=50 imgsz=800

    .venv\\Scripts\\python.exe scripts\\prelabel_real_trays.py  <photo folder>  [output folder]
No model file is changed.
"""
import sys
from pathlib import Path

import cv2

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import real_shrimp as R  # noqa: E402

src = Path(sys.argv[1])
out = Path(sys.argv[2]) if len(sys.argv) > 2 else src.parent / (src.name + "_prelabels")
(out / "images").mkdir(parents=True, exist_ok=True)
(out / "labels").mkdir(exist_ok=True)
(out / "preview").mkdir(exist_ok=True)
n = 0
for f in sorted(p for p in src.iterdir() if p.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp")):
    bgr = cv2.imread(str(f))
    if bgr is None:
        continue
    h, w = bgr.shape[:2]
    boxes = R.find_shrimp(cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB))
    cv2.imwrite(str(out / "images" / (f.stem + ".jpg")), bgr)
    lines = [f"0 {(a + c) / 2 / w:.6f} {(b + d) / 2 / h:.6f} {(c - a) / w:.6f} {(d - b) / h:.6f}"
             for a, b, c, d in boxes]
    (out / "labels" / (f.stem + ".txt")).write_text("\n".join(lines) + ("\n" if lines else ""))
    for a, b, c, d in boxes:
        cv2.rectangle(bgr, (int(a), int(b)), (int(c), int(d)), (0, 200, 0), max(2, w // 500))
    cv2.imwrite(str(out / "preview" / (f.stem + ".jpg")), bgr)
    n += 1
    print(f"{f.name}: {len(boxes)} shrimp")
(out / "data.yaml").write_text(f"path: {out.as_posix()}\ntrain: images\nval: images\nnames:\n  0: shrimp\n")
print(f"Done: {n} photos -> {out}")
