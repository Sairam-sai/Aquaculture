"""Roboflow hosted models (online) for the Real shrimp tab.

  shrimp-counter-joewx/1  (Roboflow Universe, ludus-vnvlg)   classes: shrimp, missing   mAP50 72.9%
  shrimp-feeds-hvrlh/7    (Roboflow Universe, shrimp-labels) class: Shrimp feeds         mAP50 15.0%

Needs internet and a Roboflow API key: in the environment variable ROBOFLOW_API_KEY or alone in
C:\\Aquaculture\\roboflow_key.txt (never uploaded to GitHub). Each photo checked is sent to Roboflow.
"""
import base64
import hashlib
import os
from pathlib import Path

import cv2
import numpy as np
import requests

ROOT = Path(__file__).resolve().parent
KEY_FILE = ROOT / "roboflow_key.txt"
COUNTER = "shrimp-counter-joewx/1"
FEEDS = "shrimp-feeds-hvrlh/7"
URL = "https://detect.roboflow.com/{}"
_CACHE = {}


def _key():
    k = os.environ.get("ROBOFLOW_API_KEY", "").strip()
    if not k and KEY_FILE.exists():
        k = KEY_FILE.read_text(encoding="utf-8").strip()
    return k


def available():
    return bool(_key())


def detect(model_id, rgb, conf=0.1, timeout=30):
    """Returns (boxes x1y1x2y2 float array, scores, class names). Raises RuntimeError when it can't."""
    key = _key()
    if not key:
        raise RuntimeError("no Roboflow key (roboflow_key.txt)")
    h, w = rgb.shape[:2]
    s = min(1.0, 1280 / max(h, w))
    img = cv2.resize(rgb, (round(w * s), round(h * s))) if s < 1 else rgb
    jpg = cv2.imencode(".jpg", cv2.cvtColor(img, cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, 90])[1].tobytes()
    ck = (model_id, hashlib.sha1(jpg).hexdigest())
    if ck not in _CACHE:
        try:
            r = requests.post(URL.format(model_id), params={"api_key": key, "confidence": 5, "overlap": 30},
                              data=base64.b64encode(jpg).decode(), timeout=timeout,
                              headers={"Content-Type": "application/x-www-form-urlencoded"})
        except requests.RequestException as e:
            raise RuntimeError(f"could not reach Roboflow (no internet or too slow: {type(e).__name__})")
        if r.status_code in (401, 403):
            raise RuntimeError("Roboflow refused the key, or the monthly free limit is used up")
        if r.status_code != 200:
            raise RuntimeError(f"Roboflow error {r.status_code}")
        _CACHE[ck] = r.json().get("predictions", [])
    preds = [p for p in _CACHE[ck] if p.get("confidence", 0) >= conf]
    boxes = np.array([[(p["x"] - p["width"] / 2) / s, (p["y"] - p["height"] / 2) / s,
                       (p["x"] + p["width"] / 2) / s, (p["y"] + p["height"] / 2) / s] for p in preds]).reshape(-1, 4)
    return boxes, np.array([p["confidence"] for p in preds]), [p["class"] for p in preds]
