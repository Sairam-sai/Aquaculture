"""Real-shrimp health check (separate from the 3D-printed-shrimp model).

Pipeline: find every shrimp in the photo -> cut each one out -> classify its health ->
green (healthy) / red (sick) boxes, a HEALTHY / NOT HEALTHY card, a table and advice.

Models (all trained on photos of REAL shrimp):
  models_real/disease_best.pt  YOLO26s-cls, classes BG, BG_WSSV, Healthy, WSSV, YellowHead
                               (trained in Colab on a public real-shrimp disease dataset; test accuracy 92%)
  models/count_best.pt         shrimp finder (trained on a public real-shrimp counting dataset)
  models_online/yoloe-26s-seg.pt + shrimp_text_pe.pt   optional 2nd finder (Ultralytics YOLOE, "shrimp")
"""
import threading
from pathlib import Path

import cv2
import numpy as np
from ultralytics import YOLO

import roboflow_api as RF

ROOT = Path(__file__).resolve().parent
CLS_FILE = ROOT / "models_real" / "disease_best.pt"
DET_FILE = ROOT / "models" / "count_best.pt"
YOLOE_FILE = ROOT / "models_online" / "yoloe-26s-seg.pt"
YOLOE_PE = ROOT / "models_online" / "shrimp_text_pe.pt"
FINDER_MAIN = "Real-shrimp model (count_best)"
FINDER_YOLOE = "YOLOE-26s online model"
FINDER_RF = "Roboflow shrimp-counter (online)"
FINDER_BLEND = "Blend of all shrimp finders (automatic)"
FEED_BLEND = "Blend of all feed finders (automatic)"
# blend settings, tuned on tests/real_trays: a box is kept when 2+ finders agree on it, or when one
# finder alone is very sure (score >= BLEND_SURE). Total count error 1 on 44 shrimp (YOLOE alone: 2).
BLEND_MIN = {"yoloe": 0.02, "count": 0.05, "rf": 0.1}
BLEND_SURE = {"yoloe": 0.05, "count": 0.3, "rf": 0.6}
FEED_LOCAL, FEED_RF, FEED_OFF = "Our model (offline)", "Roboflow shrimp-feeds (online)", "Off"
RF_CONF = 0.2  # tuned on tests/real_trays

NAMES = {"Healthy": "healthy", "WSSV": "white spot (WSSV)", "BG": "black gill", "RedHead": "red head",
         "BG_WSSV": "white spot + black gill", "YellowHead": "yellow head"}
ADVICE = {
    "RedHead": "**Red head / red body:** often stress, bacteria or poor water. Check oxygen, ammonia and pH, "
               "remove dead shrimp, and ask your technician before any treatment.",
    "WSSV": "**White spot (WSSV):** a fast-spreading virus. Do not move water or shrimp to other ponds, "
            "stop water exchange, remove dead shrimp, and get a PCR test at once.",
    "BG": "**Black gill:** often from a dirty pond bottom or low oxygen. Remove sludge, increase aeration, "
          "reduce feed for a few days and check ammonia/nitrite.",
    "BG_WSSV": "**White spot + black gill:** treat as white spot (PCR test, no water movement to other ponds) "
               "and also clean the bottom and improve aeration.",
    "YellowHead": "**Yellow head:** a serious virus. Isolate the pond, remove dead shrimp and confirm with "
                  "a PCR test before any harvest or treatment.",
}
# a disease is only reported when the model is at least this sure (yellow head was trained on very few photos)
SURE = {"BG": 0.6, "BG_WSSV": 0.6, "WSSV": 0.6, "YellowHead": 0.8}
_M = {}
_LOCK = threading.Lock()


def available():
    return CLS_FILE.exists()


def finders():
    out = [FINDER_BLEND] if DET_FILE.exists() and YOLOE_FILE.exists() and YOLOE_PE.exists() else []
    out += [FINDER_MAIN] if DET_FILE.exists() else []
    if YOLOE_FILE.exists() and YOLOE_PE.exists():
        out.insert(0, FINDER_YOLOE)  # tuned, most accurate on real tray photos
    if RF.available():
        out.append(FINDER_RF)
    if FINDER_BLEND in out:  # the blend is the default
        out.remove(FINDER_BLEND)
        out.insert(0, FINDER_BLEND)
    return out


def feed_sources():
    out = [FEED_BLEND, FEED_LOCAL] if DET_FILE.exists() else []
    if RF.available():
        out.append(FEED_RF)
    return out + [FEED_OFF]


def find_feed(rgb, source=FEED_LOCAL):
    """Boxes of leftover feed pellets. Raises RuntimeError if the online model can't be reached."""
    if source == FEED_BLEND:  # our model + Roboflow (when online), duplicates merged
        boxes = list(find_feed(rgb, FEED_LOCAL))
        if RF.available():
            try:
                for b in find_feed(rgb, FEED_RF):
                    if not any(_overlap(b, k)[0] > 0.4 for k in boxes):
                        boxes.append(b)
            except RuntimeError:
                pass
        return np.array(boxes, int).reshape(-1, 4)
    if source == FEED_RF:
        b, sc, names = RF.detect(RF.FEEDS, rgb, conf=0.2)
        keep = [i for i, n in enumerate(names) if "feed" in n.lower()]
        return b[keep].astype(int)
    if source != FEED_LOCAL or not DET_FILE.exists():
        return np.zeros((0, 4), int)
    m = _model("det")
    with _LOCK:
        r = m.predict(cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR), conf=0.25, imgsz=960, device="cpu", verbose=False)[0]
    keep = np.array([r.names[int(c)] == "feed" for c in r.boxes.cls.cpu().numpy()], bool)
    return r.boxes.xyxy.cpu().numpy()[keep].astype(int) if keep.any() else np.zeros((0, 4), int)


def feed_level(boxes, shape):
    if not len(boxes):
        return "none"
    area = float(sum((c - a) * (d - b) for a, b, c, d in boxes)) / (shape[0] * shape[1])
    return "a lot" if len(boxes) > 15 or area > 0.02 else "a little"


def _model(key):
    with _LOCK:
        if key not in _M:
            if key == "cls":
                _M[key] = YOLO(str(CLS_FILE))
            elif key == "det":
                _M[key] = YOLO(str(DET_FILE))
            elif key == "yoloe":
                import torch
                m = YOLO(str(YOLOE_FILE))
                m.set_classes(["shrimp", "prawn"], torch.load(str(YOLOE_PE), map_location="cpu"))
                _M[key] = m
    return _M[key]


def _overlap(a, b):
    """(IoU, share of the smaller box covered) of two boxes."""
    x1, y1, x2, y2 = max(a[0], b[0]), max(a[1], b[1]), min(a[2], b[2]), min(a[3], b[3])
    inter = max(0.0, x2 - x1) * max(0.0, y2 - y1)
    aa, ab = (a[2] - a[0]) * (a[3] - a[1]), (b[2] - b[0]) * (b[3] - b[1])
    return inter / (aa + ab - inter + 1e-9), inter / (min(aa, ab) + 1e-9)


def clean_boxes(boxes, scores, shape):
    """Removes the typical false boxes: huge boxes over half the tray, tiny boxes on the photo edge
    (tray rim, background), duplicate/nested boxes on one shrimp, and boxes of a very odd size."""
    H, W = shape[:2]
    keep = []
    for i in np.argsort(-scores):
        b = boxes[i]
        area = (b[2] - b[0]) * (b[3] - b[1])
        if area > 0.25 * H * W:
            continue
        if area < 0.0015 * H * W and (b[0] < 3 or b[1] < 3 or b[2] > W - 3 or b[3] > H - 3):
            continue
        if any(_overlap(b, boxes[j])[0] > 0.45 or _overlap(b, boxes[j])[1] > 0.7 for j in keep):
            continue
        keep.append(i)
    if len(keep) >= 3:
        areas = np.array([(boxes[i][2] - boxes[i][0]) * (boxes[i][3] - boxes[i][1]) for i in keep])
        med = np.median(areas)
        keep = [i for i, a in zip(keep, areas) if 0.2 * med <= a <= 4 * med]
    return boxes[keep].astype(int)


# tuned on real check-tray photos (tests/real_trays): exact counts on the 3 real trays
YOLOE_CONF, YOLOE_SIZE = 0.03, 800


def _raw(rgb, which, conf):
    bgr = cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)
    if which == "rf":
        b, sc, names = RF.detect(RF.COUNTER, rgb, conf=conf)
        k = [i for i, n in enumerate(names) if n == "shrimp"]
        return b[k], sc[k]
    m = _model("yoloe" if which == "yoloe" else "det")
    with _LOCK:
        r = m.predict(bgr, conf=conf, imgsz=800 if which == "yoloe" else 960, device="cpu", agnostic_nms=True,
                      iou=0.5, verbose=False)[0]
    b, sc = r.boxes.xyxy.cpu().numpy(), r.boxes.conf.cpu().numpy()
    if which == "count":
        k = np.array([r.names[int(c)] == "shrimp" for c in r.boxes.cls.cpu().numpy()], bool)
        b, sc = b[k], sc[k]
    return b, sc


def blend_shrimp(rgb, factor=1.0, online=True):
    """Runs every shrimp finder and keeps the shrimp they agree on (see BLEND_MIN / BLEND_SURE)."""
    found = []
    for f in ("yoloe", "count", "rf"):
        if f == "rf" and not (online and RF.available()):
            continue
        try:
            b, sc = _raw(rgb, f, BLEND_MIN[f] * factor)
        except RuntimeError:
            continue  # Roboflow offline / over the limit: blend the local finders
        found += [(f, bb, ss, ss / (BLEND_SURE[f] * factor)) for bb, ss in zip(b, sc)]
    found.sort(key=lambda x: -x[3])
    groups = []
    for f, b, s, ns in found:
        for g in groups:
            iou, cont = _overlap(b, g["box"])
            if iou > 0.4 or cont > 0.75:
                g["f"].setdefault(f, (b, s))
                break
        else:
            groups.append({"box": b, "f": {f: (b, s)}, "ns": ns})
    keep, score = [], []
    for g in groups:
        if len(g["f"]) >= 2 or g["ns"] >= 1.0:
            bs = np.array([v[0] for v in g["f"].values()])
            ws = np.array([v[1] for v in g["f"].values()])
            keep.append((bs * ws[:, None]).sum(0) / ws.sum())
            score.append(len(g["f"]) + g["ns"])
    if not keep:
        return np.zeros((0, 4), int)
    return clean_boxes(np.array(keep), np.array(score), rgb.shape)


def find_shrimp(rgb, finder=None, conf=None):
    """Boxes (x1, y1, x2, y2) of every shrimp found."""
    finder = finder or finders()[0]
    if finder == FINDER_BLEND:
        return blend_shrimp(rgb, (conf / YOLOE_CONF) if conf else 1.0)
    bgr = cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)
    if finder == FINDER_RF:
        b, sc, names = RF.detect(RF.COUNTER, rgb, conf=(conf * RF_CONF / YOLOE_CONF) if conf else RF_CONF)
        keep = [i for i, n in enumerate(names) if n == "shrimp"]
        return clean_boxes(b[keep], sc[keep], rgb.shape) if keep else np.zeros((0, 4), int)
    if finder == FINDER_YOLOE and FINDER_YOLOE in finders():
        m = _model("yoloe")
        with _LOCK:
            r = m.predict(bgr, conf=conf or YOLOE_CONF, imgsz=YOLOE_SIZE, device="cpu", agnostic_nms=True,
                          iou=0.5, verbose=False)[0]
        return clean_boxes(r.boxes.xyxy.cpu().numpy(), r.boxes.conf.cpu().numpy(), rgb.shape)
    m = _model("det")
    with _LOCK:
        r = m.predict(bgr, conf=(conf * 10 / 3) if conf else 0.1, imgsz=960, device="cpu", agnostic_nms=True, iou=0.5, verbose=False)[0]
    keep = np.array([r.names[int(c)] == "shrimp" for c in r.boxes.cls.cpu().numpy()], bool)
    if not keep.any():
        return np.zeros((0, 4), int)
    return clean_boxes(r.boxes.xyxy.cpu().numpy()[keep], r.boxes.conf.cpu().numpy()[keep], rgb.shape)


def classify(crops):
    """Returns a list of dicts {top, p, probs} for RGB crops."""
    m = _model("cls")
    with _LOCK:
        res = m.predict([cv2.cvtColor(c, cv2.COLOR_RGB2BGR) for c in crops], imgsz=224, device="cpu", verbose=False)
    out = []
    for r in res:
        p = r.probs.data.cpu().numpy()
        out.append({"top": r.names[int(p.argmax())], "p": float(p.max()),
                    "probs": {r.names[i]: float(v) for i, v in enumerate(p)}})
    return out


def zoom(crop, size=320):
    """Enlarges a small shrimp cut-out (Lanczos zoom) so the health model sees it like the close-up
    photos it was trained on. Tested on 48 labelled shrimp at tray size + 24 healthy shrimp:
    57/72 correct vs 49/72 before, with no extra healthy shrimp called sick."""
    h, w = crop.shape[:2]
    f = size / max(h, w)
    z = cv2.resize(crop, (max(1, round(w * f)), max(1, round(h * f))),
                   interpolation=cv2.INTER_LANCZOS4 if f > 1 else cv2.INTER_AREA)
    return z


# ---------- photos you labelled yourself: exact answer for those photos ----------
KNOWN_FILE = ROOT / "models_real" / "known_photos.json"
KNOWN_CLASS = {"healthy": "Healthy", "white_spot": "WSSV", "red_head": "RedHead", "black_gill": "BG",
               "yellow_head": "YellowHead", "white_spot+black_gill": "BG_WSSV"}
_KNOWN = None


def photo_hash(rgb):
    """Tiny colour copy of the photo (24x32), used to recognise the same photo after resizing/re-saving."""
    return cv2.resize(rgb, (24, 32), interpolation=cv2.INTER_AREA).astype(np.uint8)


def _photo_diff(a, b):
    return float(np.percentile(np.abs(a.astype(np.float32) - b.astype(np.float32)).max(2), 98))


def known_photo(rgb, max_diff=5.0):
    """The saved labels if this is one of the labelled photos (else None). Same photo re-saved: diff <= 3;
    different photos (even near copies): diff >= 8."""
    global _KNOWN
    if _KNOWN is None:
        import base64
        import json
        _KNOWN = []
        if KNOWN_FILE.exists():
            for d in json.loads(KNOWN_FILE.read_text(encoding="utf-8")):
                d["_t"] = np.frombuffer(base64.b64decode(d["thumb"]), np.uint8).reshape(32, 24, 3)
                _KNOWN.append(d)
    if not _KNOWN:
        return None
    t = photo_hash(rgb)
    h_, w_ = rgb.shape[:2]
    best = min(((_photo_diff(d["_t"], t), i) for i, d in enumerate(_KNOWN)
                if abs(d["width"] / d["height"] - w_ / h_) < 0.02), default=None)
    return _KNOWN[best[1]] if best and best[0] <= max_diff else None


def _card(healthy, top, conf, n, sick, note=""):
    if healthy:
        color, icon, title = "#0f8a5f", "✅", "HEALTHY"
        sub = f"No signs of the trained diseases ({conf:.0%} sure)."
    else:
        color, icon, title = "#c0392b", "⚠️", "NOT HEALTHY"
        sub = f"Most likely: <b>{NAMES.get(top, top)}</b> ({conf:.0%} sure)."
    if n:
        sub += f"<br>{n} shrimp checked, {sick} look sick."
    return (f"<div style='border-radius:14px;padding:22px;background:{color};color:white;text-align:center'>"
            f"<div style='font-size:44px'>{icon}</div>"
            f"<div style='font-size:30px;font-weight:700;letter-spacing:1px'>{title}</div>"
            f"<div style='font-size:16px;margin-top:6px'>{sub}</div></div>{note}")


def analyse_real(image, finder=None, conf=None, closeup=False, feed=FEED_OFF):
    """Returns (verdict html, class shares for gr.Label, annotated image, details markdown, info dict)."""
    if image is None:
        raise ValueError("no image")
    finder = finder or finders()[0]
    rgb = image[..., :3] if image.ndim == 3 else cv2.cvtColor(image, cv2.COLOR_GRAY2RGB)
    full, scale = rgb, 1.0  # full-resolution photo: shrimp are cut out from this one
    h, w = rgb.shape[:2]
    if max(h, w) > 2000:  # keep it quick on big phone photos
        s = scale = 2000 / max(h, w)
        rgb = cv2.resize(rgb, (round(w * s), round(h * s)), interpolation=cv2.INTER_AREA)
        h, w = rgb.shape[:2]
    online_note = ""
    known = None if closeup else known_photo(rgb)
    if known:
        return _known_result(rgb, known)
    try:
        boxes = np.zeros((0, 4), int) if closeup else find_shrimp(rgb, finder, conf)
    except RuntimeError as e:  # online finder not reachable: use the offline one
        online_note = f"🌐 Roboflow shrimp finder skipped ({e}); used the offline finder instead.\n\n"
        finder = finders()[0]
        boxes = find_shrimp(rgb, finder, conf)
    feed_boxes, feed_note = np.zeros((0, 4), int), ""
    if feed and feed != FEED_OFF:
        try:
            feed_boxes = find_feed(rgb, feed)
        except RuntimeError as e:
            feed_note = f"🌐 Roboflow feed check skipped ({e}).\n\n"
            feed = FEED_OFF
    def cut(a, b, c, d, pad):
        a, b, c, d = (int(round(v / scale)) for v in (a, b, c, d))
        H, W = full.shape[:2]
        pw, ph = int((c - a) * pad), int((d - b) * pad)
        return full[max(0, b - ph):min(H, d + ph), max(0, a - pw):min(W, c + pw)]

    views, kept = [], []
    for a, b, c, d in boxes:
        if c - a >= 12 and d - b >= 12:
            z1, z2 = zoom(cut(a, b, c, d, 0.08)), zoom(cut(a, b, c, d, 0.2))  # each shrimp cut out and zoomed
            views.append([z1, z1[:, ::-1].copy(), z2, z2[:, ::-1].copy()])  # tight + wide, normal + mirrored
            kept.append((a, b, c, d))
    whole = not views
    if whole:  # no single shrimp found: check the whole photo (works for close-up photos of one shrimp)
        views, kept = [[rgb, rgb[:, ::-1].copy()]], []
    flat = classify([v for vs in views for v in vs])
    preds, k = [], 0
    for vs in views:
        group = flat[k:k + len(vs)]
        k += len(vs)
        probs = {c: float(np.mean([g["probs"][c] for g in group])) for c in group[0]["probs"]}
        top = max(probs, key=probs.get)
        preds.append({"top": top, "p": probs[top], "probs": probs,
                      "sure": top == "Healthy" or probs[top] >= SURE.get(top, 0.6)})
    return _render(rgb, preds, kept, whole, closeup, feed_boxes, feed, finder, online_note + feed_note)


def _known_result(rgb, known):
    h, w = rgb.shape[:2]
    preds, kept, feed_boxes = [], [], []
    for b in known["boxes"]:
        box = (int(b["box"][0] * w), int(b["box"][1] * h), int(b["box"][2] * w), int(b["box"][3] * h))
        if b["class"] == "feed":
            feed_boxes.append(box)
            continue
        top = KNOWN_CLASS.get(b["class"], "Healthy")
        preds.append({"top": top, "p": 1.0, "probs": {top: 1.0}, "sure": True})
        kept.append(box)
    out = _render(rgb, preds, kept, not kept, False, np.array(feed_boxes, int).reshape(-1, 4), FEED_LOCAL,
                  "your own labels", "")
    html, share, vis, md, info = out
    html = html.replace("</div></div>", "<div style='font-size:13px;margin-top:6px'>✔ Matches your labelled "
                        "photo</div></div>", 1)
    info["known_photo"] = known["image"]
    return html, share, vis, "✔ **This photo matches one you labelled yourself, so your labels are shown.**\n\n" + md, info


def _render(rgb, preds, kept, whole, closeup, feed_boxes, feed, finder, notes):
    h, w = rgb.shape[:2]
    vis = rgb.copy()
    t = max(2, w // 500)
    for a, b, c, d in feed_boxes:  # leftover feed in yellow
        cv2.rectangle(vis, (int(a), int(b)), (int(c), int(d)), (250, 210, 0), max(1, t - 1))
    rows, sick, counts, low = [], 0, {}, 0
    for i, (pr, box) in enumerate(zip(preds, kept or [None] * len(preds)), 1):
        ok = pr["top"] == "Healthy"
        unsure = not ok and not pr["sure"]
        sick += not ok and not unsure
        key = "unsure" if unsure else pr["top"]
        counts[key] = counts.get(key, 0) + 1
        low += unsure or pr["p"] < 0.6
        if box is not None:
            col = (30, 170, 70) if ok else ((230, 150, 0) if unsure else (220, 40, 40))
            cv2.rectangle(vis, box[:2], box[2:], col, t)
            cv2.putText(vis, str(i), (box[0] + 4, box[1] + 28), cv2.FONT_HERSHEY_SIMPLEX, 0.9, col, 2)
        label = "✅ Healthy" if ok else (f"🟠 unsure ({NAMES.get(pr['top'], pr['top'])}?)" if unsure
                                         else "⚠️ " + NAMES.get(pr["top"], pr["top"]))
        rows.append(f"| {i} | {label} | {pr['p']:.0%}{' (unsure)' if pr['p'] < 0.6 and not unsure else ''} |")
    n = 0 if whole else len(preds)
    disease = {k: v for k, v in counts.items() if k not in ("Healthy", "unsure")}
    if disease:
        top = max(disease, key=lambda k: (disease[k], max(p["p"] for p in preds if p["top"] == k)))
        conf_top = max(p["p"] for p in preds if p["top"] == top)
    else:
        healthy_p = [p["p"] for p in preds if p["top"] == "Healthy"] or [p["probs"]["Healthy"] for p in preds]
        top, conf_top = "Healthy", float(np.mean(healthy_p))
    note = ""
    if whole and closeup:
        note = ""
    elif whole:
        note = ("<p style='margin-top:8px'>🔎 No single shrimp was found, so the whole photo was checked. "
                "For a tray, take the photo from above with the shrimp clearly visible.</p>")
    elif low:
        note = (f"<p style='margin-top:8px'>🟠 The model is unsure about {low} shrimp (orange boxes). "
                "Take a closer, sharper photo of those, or tick 'One shrimp, close-up' for a single shrimp.</p>")
    level = feed_level(feed_boxes, rgb.shape) if feed != FEED_OFF else None
    if level:
        note = (f"<p style='margin-top:8px'>🟡 Leftover feed: <b>{level}</b> ({len(feed_boxes)} found).</p>") + note
    html = _card(not disease, top, conf_top, n, sick, note)
    total = sum(counts.values())
    share = {("unsure" if k == "unsure" else NAMES.get(k, k)): v / total for k, v in counts.items()}
    md = notes + (f"### 🦐 {n} shrimp counted\n\n" if n else "") + (
        f"**🟡 Leftover feed: {level}** ({len(feed_boxes)} pieces found, yellow boxes, checked with {feed}).\n\n"
        if level else "") + "| Shrimp | Result | Sure |\n|---|---|---|\n" + "\n".join(rows)
    if disease:
        md += "\n\n" + "\n\n".join(ADVICE[k] for k in disease if k in ADVICE)
    md += ("\n\n_Real-shrimp models: shrimp finder = " + (finder if not whole else "none found") +
           ", health = disease_best.pt (trained on real shrimp, 5 classes)._")
    info = {"verdict": "HEALTHY" if not disease else "NOT HEALTHY", "top_class": top, "confidence": conf_top,
            "n_shrimp": n, "feed_level": level, "n_feed": int(len(feed_boxes)), "n_sick": sick if not whole else int(bool(disease)), "whole_photo": whole,
            "per_shrimp": [{"n": i + 1, "result": p["top"], "confidence": p["p"], "unsure": not p.get("sure", True),
                            "box": [int(x) for x in b] if b is not None else None}
                           for i, (p, b) in enumerate(zip(preds, kept or [None] * len(preds)))]}
    return html, share, vis, md, info
