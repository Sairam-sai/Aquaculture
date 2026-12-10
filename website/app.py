"""AquaSustain Systems website: all four sections.

Run:  python website/app.py         then open http://localhost:8000
      python website/app.py --lan   also reachable from a phone on the same Wi-Fi
"""
import argparse
import base64
import io
import socket
import sys
import tempfile
from collections import Counter
from pathlib import Path

import numpy as np
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from PIL import Image, ImageOps, UnidentifiedImageError
from ultralytics import YOLO

ROOT = Path(__file__).resolve().parents[1]
SITE = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "disease_detection" / "scripts"))
sys.path.insert(0, str(ROOT / "aerator_monitoring"))
import aerator  # noqa: E402  (aerator_monitoring/aerator.py)
import predict  # noqa: E402  (disease_detection/scripts/predict.py)

MAX_PHOTO = 25 * 1024 * 1024
MAX_VIDEO = 200 * 1024 * 1024
CONDITIONS = ["healthy", "white_spot", "red_head", "black_head"]

print("Loading models...")
disease_model = YOLO(str(predict.MODEL))
count_model = YOLO(str(ROOT / "shrimp_counting" / "models" / "count_best.pt"))
predator_model = YOLO(str(ROOT / "predator_detection" / "models" / "predator_best.pt"))

app = FastAPI(title="AquaSustain Systems")
app.mount("/static", StaticFiles(directory=SITE / "static"), name="static")


# ---------------------------------------------------------------- pages
def page(name):
    return FileResponse(SITE / "static" / name)


@app.get("/")
def home():
    return page("index.html")


@app.get("/count")
def count_page():
    return page("count.html")


@app.get("/disease")
def disease_page():
    return page("disease.html")


@app.get("/aerator")
def aerator_page():
    return page("aerator.html")


@app.get("/predator")
def predator_page():
    return page("predator.html")


# ---------------------------------------------------------------- helpers
async def read_photo(upload):
    """Upload -> (RGB image shrunk to 1600 px, JPEG bytes of it)."""
    data = await upload.read()
    if len(data) > MAX_PHOTO:
        raise HTTPException(413, "Photo is larger than 25 MB.")
    try:
        im = ImageOps.exif_transpose(Image.open(io.BytesIO(data))).convert("RGB")
    except (UnidentifiedImageError, OSError):
        raise HTTPException(400, "That file is not a photo the server can read (use JPG or PNG).")
    im.thumbnail((1600, 1600))
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=88)
    return im, buf.getvalue()


def data_url(jpeg_bytes):
    return "data:image/jpeg;base64," + base64.b64encode(jpeg_bytes).decode()


def detections(result):
    """YOLO result -> list of {name, confidence, box}, read left-to-right, top-to-bottom."""
    out = []
    for xyxy, c, cf in zip(result.boxes.xyxy.tolist(), result.boxes.cls.tolist(), result.boxes.conf.tolist()):
        out.append({"name": result.names[int(c)], "confidence": round(cf, 3), "box": [round(v) for v in xyxy]})
    out.sort(key=lambda d: (round(d["box"][1] / 200), d["box"][0]))
    return out


# ---------------------------------------------------------------- 1. shrimp counting
@app.post("/api/count")
async def count_shrimp(image: UploadFile = File(...)):
    im, jpg = await read_photo(image)
    r = await run_in_threadpool(lambda: count_model.predict(im, conf=0.15, imgsz=1024, device="cpu", verbose=False)[0])
    found = detections(r)
    counts = Counter(d["name"] for d in found)
    # Size spread: compare shrimp box diagonals. Uneven sizes can point to slow growth (e.g. EHP).
    sizes = np.array([np.hypot(d["box"][2] - d["box"][0], d["box"][3] - d["box"][1])
                      for d in found if d["name"] == "shrimp"])
    cv = round(float(sizes.std() / sizes.mean()), 2) if len(sizes) > 1 else None
    return {"width": im.width, "height": im.height, "image": data_url(jpg), "detections": found,
            "shrimp": counts.get("shrimp", 0), "feed": counts.get("feed", 0), "feces": counts.get("feces", 0),
            "size_cv": cv}


# ---------------------------------------------------------------- 2. disease
@app.post("/api/disease")
async def detect_disease(image: UploadFile = File(...)):
    im, jpg = await read_photo(image)
    shrimps, _ = await run_in_threadpool(predict.analyze, disease_model, io.BytesIO(jpg))
    counts = Counter(s["condition"] for s in shrimps)
    return {"width": im.width, "height": im.height, "image": data_url(jpg), "total": len(shrimps),
            "counts": {c: counts.get(c, 0) for c in CONDITIONS}, "summary": predict.summary(shrimps),
            "shrimps": shrimps}


# ---------------------------------------------------------------- 3. aerator
@app.post("/api/aerator")
async def check_aerator(video: UploadFile = File(...),
                        motion_thr: float = Form(aerator.MOTION_THR), foam_thr: float = Form(aerator.FOAM_THR)):
    data = await video.read()
    if len(data) > MAX_VIDEO:
        raise HTTPException(413, "Video is larger than 200 MB. Record a shorter clip (5-10 seconds is enough).")
    suffix = Path(video.filename or "clip.mp4").suffix or ".mp4"
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / ("clip" + suffix)
        path.write_bytes(data)
        try:
            r = await run_in_threadpool(aerator.analyze_video, path, None, motion_thr, foam_thr)
        except ValueError as e:
            raise HTTPException(400, str(e))
    first = Image.fromarray(r.pop("first_frame")[:, :, ::-1])
    buf = io.BytesIO()
    first.save(buf, "JPEG", quality=85)
    r["image"] = data_url(buf.getvalue())
    return r


# ---------------------------------------------------------------- 4. predators
@app.post("/api/predator")
async def detect_predators(image: UploadFile = File(...)):
    im, jpg = await read_photo(image)
    r = await run_in_threadpool(lambda: predator_model.predict(im, conf=0.4, imgsz=640, device="cpu", verbose=False)[0])
    found = detections(r)
    return {"width": im.width, "height": im.height, "image": data_url(jpg), "detections": found,
            "counts": dict(Counter(d["name"] for d in found).most_common())}


if __name__ == "__main__":
    import uvicorn

    ap = argparse.ArgumentParser()
    ap.add_argument("--lan", action="store_true", help="allow phones on the same Wi-Fi to connect")
    ap.add_argument("--port", type=int, default=8000)
    args = ap.parse_args()
    host = "0.0.0.0" if args.lan else "127.0.0.1"
    print(f"\n  AquaSustain Systems:  http://localhost:{args.port}")
    if args.lan:
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.connect(("10.255.255.255", 1))
            print(f"  On your phone (same Wi-Fi):  http://{s.getsockname()[0]}:{args.port}")
        except OSError:
            pass
    print("  Press Ctrl+C to stop.\n")
    uvicorn.run(app, host=host, port=args.port, log_level="warning")
