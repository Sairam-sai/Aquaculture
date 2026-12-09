"""Step 4: train the shrimp disease detector on the photos you marked done.

  python scripts/train.py              full training (this laptop CPU: about 4-6 hours, run it overnight)
  python scripts/train.py --quick      5-epoch check that everything works
  python scripts/train.py --resume     continue a training run that stopped

Writes the YOLO dataset to data/yolo/ and the best model to models/shrimp_disease.pt
"""
import argparse
import json
import random
import shutil
from pathlib import Path

from ultralytics import YOLO

ROOT = Path(__file__).resolve().parents[1]
IMAGES = ROOT / "data" / "images"
LABELS = ROOT / "data" / "labels"
YOLO_DIR = ROOT / "data" / "yolo"
RUNS = ROOT / "runs"
MODELS = ROOT / "models"
NAMES = ["healthy", "white_spot", "red_head", "black_head"]
# A detector that already knows what a shrimp looks like: only the disease head is new.
BASE = Path(r"C:\Users\Lenovo\Documents\aqua_ai\models\count_best.pt")


def build_dataset(val_frac=0.2, seed=0):
    done = []
    for lp in sorted(LABELS.glob("*.json")):
        d = json.loads(lp.read_text())
        if d["done"] and all(b["cls"] is not None for b in d["boxes"]):
            done.append(d)
    if len(done) < 10:
        raise SystemExit(f"Only {len(done)} photos are marked done. Label more with label_tool.py first.")

    # Split so each disease shows up in both train and val: sort photos by their rarest class.
    counts = [0] * len(NAMES)
    for d in done:
        for b in d["boxes"]:
            counts[b["cls"]] += 1
    rng = random.Random(seed)
    rng.shuffle(done)
    done.sort(key=lambda d: min((counts[b["cls"]] for b in d["boxes"]), default=10**9))
    n_val = max(2, round(len(done) * val_frac))
    step = len(done) / n_val
    val_idx = {int(i * step) for i in range(n_val)}

    if YOLO_DIR.exists():
        shutil.rmtree(YOLO_DIR)
    split_counts = {"train": [0] * len(NAMES), "val": [0] * len(NAMES)}
    for i, d in enumerate(done):
        split = "val" if i in val_idx else "train"
        (YOLO_DIR / split / "images").mkdir(parents=True, exist_ok=True)
        (YOLO_DIR / split / "labels").mkdir(parents=True, exist_ok=True)
        shutil.copy2(IMAGES / d["image"], YOLO_DIR / split / "images" / d["image"])
        w, h = d["width"], d["height"]
        lines = []
        for b in d["boxes"]:
            cx, cy = (b["x1"] + b["x2"]) / 2 / w, (b["y1"] + b["y2"]) / 2 / h
            bw, bh = (b["x2"] - b["x1"]) / w, (b["y2"] - b["y1"]) / h
            lines.append(f"{b['cls']} {cx:.6f} {cy:.6f} {bw:.6f} {bh:.6f}")
            split_counts[split][b["cls"]] += 1
        (YOLO_DIR / split / "labels" / (Path(d["image"]).stem + ".txt")).write_text("\n".join(lines))

    yaml = YOLO_DIR / "data.yaml"
    yaml.write_text(f"path: {YOLO_DIR.as_posix()}\ntrain: train/images\nval: val/images\n"
                    + "names:\n" + "".join(f"  {i}: {n}\n" for i, n in enumerate(NAMES)))
    print(f"{len(done)} labeled photos -> train {len(done) - n_val}, val {n_val}")
    for split, c in split_counts.items():
        print(f"  {split:5s} shrimp per class: " + ", ".join(f"{n}={k}" for n, k in zip(NAMES, c)))
    missing = [n for n, k in zip(NAMES, split_counts["train"]) if k == 0]
    if missing:
        print(f"  WARNING: no training examples of {missing}; the model can't learn those.")
    return yaml


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--quick", action="store_true")
    ap.add_argument("--resume", action="store_true")
    ap.add_argument("--epochs", type=int, default=80)
    ap.add_argument("--imgsz", type=int, default=832)
    args = ap.parse_args()

    if args.resume:
        last = RUNS / "disease" / "weights" / "last.pt"
        YOLO(str(last)).train(resume=True)
    else:
        yaml = build_dataset()
        model = YOLO(str(BASE) if BASE.exists() else "yolo11s.pt")
        model.train(
            data=str(yaml), project=str(RUNS), name="disease_quick" if args.quick else "disease",
            exist_ok=True, epochs=5 if args.quick else args.epochs, imgsz=args.imgsz,
            batch=4, workers=2, device="cpu", patience=25, seed=0,
            # Colour is what separates the diseases: don't shift hue, only mild saturation/brightness.
            hsv_h=0.0, hsv_s=0.25, hsv_v=0.3,
            # The tray is photographed from above, so any rotation/flip is a valid new example.
            degrees=180, fliplr=0.5, flipud=0.5, scale=0.4, mosaic=1.0, close_mosaic=10,
        )

    run = RUNS / ("disease_quick" if args.quick else "disease")
    best = run / "weights" / "best.pt"
    if best.exists() and not args.quick:
        MODELS.mkdir(exist_ok=True)
        shutil.copy2(best, MODELS / "shrimp_disease.pt")
        print(f"saved {MODELS / 'shrimp_disease.pt'}")
        m = YOLO(str(best)).val(data=str(YOLO_DIR / "data.yaml"), imgsz=args.imgsz, device="cpu", split="val")
        print("per-class mAP50:", {NAMES[i]: round(float(v), 3) for i, v in zip(m.box.ap_class_index, m.box.ap50)})


if __name__ == "__main__":
    main()
