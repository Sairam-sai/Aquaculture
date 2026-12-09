"""Step 2: pre-draw a box around each shrimp so labeling is mostly clicking.

Uses the existing shrimp detector (count_best.pt) and writes
data/labels/<image>.json with every box's class left unset (null).
Never overwrites a label file that already exists.
"""
import json
import sys
from pathlib import Path
from ultralytics import YOLO

ROOT = Path(__file__).resolve().parents[1]
IMAGES = ROOT / "data" / "images"
LABELS = ROOT / "data" / "labels"
DETECTOR = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(
    r"C:\Users\Lenovo\Documents\aqua_ai\models\count_best.pt")

LABELS.mkdir(parents=True, exist_ok=True)
model = YOLO(str(DETECTOR))
shrimp_id = [k for k, v in model.names.items() if v == "shrimp"][0]

images = sorted(IMAGES.glob("*.jpg"))
for i, img in enumerate(images, 1):
    out = LABELS / (img.stem + ".json")
    if out.exists():
        continue
    r = model.predict(str(img), conf=0.25, imgsz=1024, classes=[shrimp_id], verbose=False)[0]
    h, w = r.orig_shape
    boxes = [{"x1": round(x1), "y1": round(y1), "x2": round(x2), "y2": round(y2), "cls": None}
             for x1, y1, x2, y2 in r.boxes.xyxy.tolist()]
    out.write_text(json.dumps({"image": img.name, "width": w, "height": h,
                               "done": False, "boxes": boxes}, indent=1))
    print(f"[{i}/{len(images)}] {img.name}: {len(boxes)} shrimp")
print("pre-labeling finished")
