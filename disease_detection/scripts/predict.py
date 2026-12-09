"""Step 5: check a tray photo and report each shrimp's condition.

  python scripts/predict.py path/to/tray.jpg [more.jpg ...]

Prints e.g.
  4 shrimps in the tray
    #1 healthy (no marks)      0.91
    #2 red head                0.87
  Summary: 1 healthy, 1 red head, 1 black head, 1 white spot
and saves an annotated copy next to the input as <name>_result.jpg
"""
import sys
from collections import Counter
from pathlib import Path

from PIL import Image, ImageOps
from ultralytics import YOLO

ROOT = Path(__file__).resolve().parents[1]
MODEL = ROOT / "models" / "shrimp_disease.pt"
LABEL = {"healthy": "healthy (no marks)", "white_spot": "white spot", "red_head": "red head",
         "black_head": "black head"}


def analyze(model, path, conf=0.35):
    im = ImageOps.exif_transpose(Image.open(path)).convert("RGB")
    im.thumbnail((1600, 1600))
    r = model.predict(im, conf=conf, imgsz=960, device="cpu", agnostic_nms=True, verbose=False)[0]
    shrimps = []
    # Read left-to-right, top-to-bottom so the numbering matches the picture.
    order = sorted(range(len(r.boxes)), key=lambda i: (round(float(r.boxes.xyxy[i][1]) / 200), float(r.boxes.xyxy[i][0])))
    for i in order:
        name = r.names[int(r.boxes.cls[i])]
        shrimps.append({"condition": name, "label": LABEL.get(name, name),
                        "confidence": round(float(r.boxes.conf[i]), 3),
                        "box": [round(v) for v in r.boxes.xyxy[i].tolist()]})
    return shrimps, r


def summary(shrimps):
    c = Counter(s["label"].replace(" (no marks)", "") for s in shrimps)
    return ", ".join(f"{n} {k}" for k, n in c.most_common())


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    model = YOLO(str(MODEL))
    for p in map(Path, sys.argv[1:]):
        shrimps, r = analyze(model, p)
        print(f"\n{p.name}: {len(shrimps)} shrimp{'s' if len(shrimps) != 1 else ''} in the tray")
        for i, s in enumerate(shrimps, 1):
            print(f"  #{i} {s['label']:22s} {s['confidence']:.2f}")
        if shrimps:
            print(f"  Summary: {summary(shrimps)}")
        out = p.with_name(p.stem + "_result.jpg")
        Image.fromarray(r.plot()[:, :, ::-1]).save(out)
        print(f"  annotated image: {out}")
