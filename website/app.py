"""AquaSustain Systems website.

Run:  python website/app.py         then open http://localhost:8000
      python website/app.py --lan   also reachable from a phone on the same Wi-Fi
"""
import argparse
import base64
import io
import socket
import sys
from collections import Counter
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from PIL import Image, ImageOps, UnidentifiedImageError
from ultralytics import YOLO

ROOT = Path(__file__).resolve().parents[1]
SITE = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "disease_detection" / "scripts"))
import predict  # noqa: E402  (disease_detection/scripts/predict.py)

MAX_UPLOAD = 25 * 1024 * 1024
CONDITIONS = ["healthy", "white_spot", "red_head", "black_head"]

app = FastAPI(title="AquaSustain Systems")
app.mount("/static", StaticFiles(directory=SITE / "static"), name="static")
disease_model = YOLO(str(predict.MODEL))


@app.get("/")
def home():
    return FileResponse(SITE / "static" / "index.html")


@app.get("/disease")
def disease_page():
    return FileResponse(SITE / "static" / "disease.html")


@app.get("/count")
@app.get("/aerator")
@app.get("/predator")
def coming_soon():
    return FileResponse(SITE / "static" / "soon.html")


@app.post("/api/disease")
async def detect_disease(image: UploadFile = File(...)):
    data = await image.read()
    if len(data) > MAX_UPLOAD:
        raise HTTPException(413, "Photo is larger than 25 MB.")
    try:
        im = ImageOps.exif_transpose(Image.open(io.BytesIO(data))).convert("RGB")
    except (UnidentifiedImageError, OSError):
        raise HTTPException(400, "That file is not a photo the server can read (use JPG or PNG).")
    im.thumbnail((1600, 1600))
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=88)
    buf.seek(0)

    shrimps, _ = predict.analyze(disease_model, buf)
    counts = Counter(s["condition"] for s in shrimps)
    return {
        "width": im.width,
        "height": im.height,
        "image": "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode(),
        "total": len(shrimps),
        "counts": {c: counts.get(c, 0) for c in CONDITIONS},
        "summary": predict.summary(shrimps),
        "shrimps": shrimps,
    }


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
