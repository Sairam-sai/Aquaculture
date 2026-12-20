r"""Shrimp Health Check - upload a photo, get Healthy / Not healthy.

Run (from the folder that holds your trained .pt files, or pass --models):
    python shrimp_health_app.py
    python shrimp_health_app.py --models models
    python shrimp_health_app.py --share          # also gives a public https link for your phone

It finds the models by itself:
  * the disease CLASSIFIER (e.g. disease_best.pt)   -> required
  * a shrimp DETECTOR (e.g. count_best.pt)          -> optional: then every shrimp in a tray photo
                                                      is checked on its own and marked green / red
"""
import argparse
import datetime
import json
import os
import re
import secrets
import socket
import threading
import time
import webbrowser
from pathlib import Path

import cv2
import gradio as gr
import numpy as np
from ultralytics import YOLO

HEALTHY_NAMES = {"healthy", "normal", "sehat"}
ADVICE = {
    "WSSV": "Signs of **White Spot Syndrome Virus** (white spots on the shell). Confirm with a PCR test, "
            "stop water exchange with other ponds and inform your technician at once.",
    "BG": "Signs of **Black Gill**. Check water quality (ammonia, nitrite, organic load, dissolved oxygen) "
          "and the pond bottom.",
    "BG_WSSV": "Signs of **Black Gill and White Spot** together. Treat as WSSV: confirm with PCR and isolate "
               "the pond; also check water quality.",
    "YellowHead": "Signs of **Yellow Head disease** (yellow head/gills). Confirm with PCR and inform your "
                  "technician; isolate the pond.",
    "white_spot": "Signs of **White Spot** (white dots on the shell). Confirm with a PCR test, "
                  "stop water exchange with other ponds and inform your technician at once.",
    "red_head": "Signs of **Red Head** (red discoloured head). Check water quality and feed, and ask your "
                "technician to confirm the cause.",
    "black_head": "Signs of **Black Head / Black Gill** (dark head or gills). Check water quality (ammonia, "
                  "nitrite, organic load, dissolved oxygen) and the pond bottom.",
}
CLS, DET, DIS = None, None, None  # DIS = disease DETECTOR (one box per shrimp, class = condition)
LOW_CONF = 0.60


# ------------------------------------------------------------------ models
def load_models(folder):
    global CLS, DET, DIS
    folder = Path(folder)
    pts = sorted(folder.rglob("*.pt"), key=lambda p: (("last" in p.stem), -p.stat().st_mtime))
    if not pts:
        raise SystemExit(f"No .pt model files found in {folder}")
    for p in pts:
        try:
            m = YOLO(str(p))
        except Exception as e:
            print("  skip", p.name, "-", e)
            continue
        if m.task == "classify" and CLS is None:
            CLS = m
            print("Disease classifier:", p, "classes:", list(m.names.values()))
        elif m.task == "detect" and DIS is None and any(is_healthy(n) for n in m.names.values()):
            DIS = m
            print("Disease detector  :", p, "classes:", list(m.names.values()))
        elif m.task == "detect" and DET is None and any("shrimp" in str(n).lower() for n in m.names.values()):
            DET = m
            print("Shrimp detector   :", p)
    if CLS is None and DIS is None:
        raise SystemExit("No classification model (disease_best.pt) found in " + str(folder))


def is_healthy(name):
    return str(name).lower().replace("-", "_") in HEALTHY_NAMES


def classify(rgb):
    r = CLS(cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR), verbose=False)[0]
    probs = r.probs.data.cpu().numpy()
    return {r.names[i]: float(p) for i, p in enumerate(probs)}


# ------------------------------------------------------------------ analysis
def verdict_html(healthy, top, conf, n_shrimp=None, n_sick=0):
    if healthy:
        color, icon, title = "#0f8a5f", "✅", "HEALTHY"
        sub = f"No signs of the trained diseases ({conf:.0%} sure)."
    else:
        color, icon, title = "#c0392b", "⚠️", "NOT HEALTHY"
        sub = f"Most likely: <b>{top}</b> ({conf:.0%} sure)."
    if n_shrimp is not None:
        sub += f"<br>{n_shrimp} shrimp checked, {n_sick} look sick."
    warn = ""
    if conf < LOW_CONF:
        warn = ("<div style='margin-top:10px;padding:8px;border-radius:8px;background:#fff4d6;color:#7a5800'>"
                "The model is not sure. Take a sharper, closer photo in daylight and try again.</div>")
    return (f"<div style='border-radius:14px;padding:22px;background:{color};color:white;text-align:center'>"
            f"<div style='font-size:44px'>{icon}</div>"
            f"<div style='font-size:30px;font-weight:700;letter-spacing:1px'>{title}</div>"
            f"<div style='font-size:16px;margin-top:6px'>{sub}</div></div>{warn}")


# ------------------------------------------------------------------ optional second count (online model)
# A zero-shot detector from Ultralytics' official releases, prompted with the words "shrimp"/"prawn".
# It only adds an extra count + blue boxes; it never changes the health verdict.
SECOND = {"file": Path(__file__).resolve().parent / "models_online" / "yoloe-26s-seg.pt",
          "pe": Path(__file__).resolve().parent / "models_online" / "shrimp_text_pe.pt",
          "label": "YOLOE-26s online model", "conf": 0.05, "imgsz": 960, "model": None, "on_pi": False}
_SECOND_LOCK = threading.Lock()


def second_available():
    return SECOND["file"].exists() and SECOND["pe"].exists()


def second_model():
    with _SECOND_LOCK:
        if SECOND["model"] is None and second_available():
            import torch
            m = YOLO(str(SECOND["file"]))
            m.set_classes(["shrimp", "prawn"], torch.load(str(SECOND["pe"]), map_location="cpu"))
            SECOND["model"] = m
    return SECOND["model"]


def add_second_count(rgb, verdict, vis, md, info):
    m = second_model()
    if m is None:
        return verdict, vis, md, info
    with _SECOND_LOCK:
        r = m.predict(cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR), conf=SECOND["conf"], imgsz=SECOND["imgsz"],
                      device="cpu", agnostic_nms=True, verbose=False)[0]
    boxes = r.boxes.xyxy.cpu().numpy().astype(int)
    vis = vis.copy()
    t = max(1, vis.shape[1] // 800)
    for a, b, c, d in boxes:
        cv2.rectangle(vis, (a, b), (c, d), (40, 110, 230), t)
    n = len(boxes)
    verdict += ("<div style='margin-top:10px;padding:10px;border-radius:10px;background:#1f5fa8;color:white;"
                f"text-align:center;font-size:18px'>🔵 Second count ({SECOND['label']}): <b>{n}</b> shrimp</div>")
    md += (f"\n\n🔵 **Second count** ({SECOND['label']}): **{n}** shrimp, thin blue boxes. "
           "This is only an extra count; the health result above does not use it.")
    info = dict(info, second_count={"model": SECOND["label"], "count": int(n)})
    return verdict, vis, md, info


def analyse_upload(image, per_shrimp, det_conf, second=False):
    """Upload tab: the normal check, plus the optional second count."""
    verdict, probs, vis, md, _info = analyse_full(image, per_shrimp, det_conf)
    if second:
        rgb = image[..., :3] if image.ndim == 3 else cv2.cvtColor(image, cv2.COLOR_GRAY2RGB)
        verdict, vis, md, _info = add_second_count(rgb, verdict, vis, md, _info)
    return verdict, probs, vis, md


def analyse(image, per_shrimp, det_conf):
    """Upload tab: returns (verdict html, class scores, annotated image, details markdown)."""
    return analyse_full(image, per_shrimp, det_conf)[:4]


def _info(healthy, top, conf, per):
    return {"verdict": "HEALTHY" if healthy else "NOT HEALTHY", "top_class": str(top),
            "confidence": round(float(conf), 4), "n_shrimp": len(per),
            "n_sick": sum(not p["healthy"] for p in per), "per_shrimp": per}


def analyse_full(image, per_shrimp, det_conf):
    """Same as analyse() plus a 5th item: a JSON-ready result dict (used by the Pi camera API)."""
    if image is None:
        raise gr.Error("Please upload a shrimp photo first.")
    rgb = image[..., :3] if image.ndim == 3 else cv2.cvtColor(image, cv2.COLOR_GRAY2RGB)
    if CLS is None:
        return analyse_detector(rgb, det_conf)

    if per_shrimp and DET is not None:
        r = DET(cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR), conf=det_conf, verbose=False)[0]
        boxes = [b for b, c in zip(r.boxes.xyxy.cpu().numpy(), r.boxes.cls.cpu().numpy().astype(int))
                 if "shrimp" in str(r.names[c]).lower()]
        if boxes:
            vis = rgb.copy()
            H, W = rgb.shape[:2]
            totals, sick, rows, per = {}, 0, [], []
            t = max(2, W // 400)
            for i, (x1, y1, x2, y2) in enumerate(boxes, 1):
                pad = 0.08 * max(x2 - x1, y2 - y1)
                a, b = int(max(0, x1 - pad)), int(max(0, y1 - pad))
                c, d = int(min(W, x2 + pad)), int(min(H, y2 + pad))
                probs = classify(rgb[b:d, a:c])
                top = max(probs, key=probs.get)
                for k, v in probs.items():
                    totals[k] = totals.get(k, 0) + v
                ok = is_healthy(top)
                sick += not ok
                col = (15, 170, 95) if ok else (220, 40, 40)
                cv2.rectangle(vis, (a, b), (c, d), col, t)
                cv2.putText(vis, f"{i}", (a + 4, b + 28), cv2.FONT_HERSHEY_SIMPLEX, 0.9, col, 2)
                rows.append(f"| {i} | {'✅ Healthy' if ok else '⚠️ ' + top} | {probs[top]:.0%} |")
                per.append({"n": i, "result": top, "healthy": bool(ok), "confidence": round(probs[top], 4),
                            "box": [a, b, c, d]})
            avg = {k: v / len(boxes) for k, v in totals.items()}
            sick_names = [k for k in avg if not is_healthy(k)]
            if sick:
                top = max(sick_names, key=avg.get)
                conf = max(avg[top], 1 - sum(v for k, v in avg.items() if is_healthy(k)))
            else:
                top = max(avg, key=avg.get)
                conf = avg[top]
            md = "| Shrimp | Result | Sure |\n|---|---|---|\n" + "\n".join(rows)
            md += "\n\n" + (ADVICE.get(top, "") if sick else "")
            return (verdict_html(sick == 0, top, conf, len(boxes), sick), avg, vis, md,
                    _info(sick == 0, top, conf, per))
        # no shrimp found -> fall back to whole photo

    probs = classify(rgb)
    top = max(probs, key=probs.get)
    healthy = is_healthy(top)
    md = "" if healthy else ADVICE.get(top, f"Signs of **{top}**. Ask your technician to confirm.")
    md += "\n\n_Tip: one shrimp, close-up, filling most of the photo gives the best result._"
    info = _info(healthy, top, probs[top], [])
    info["n_shrimp"], info["n_sick"] = None, None  # whole-photo verdict, shrimp not counted
    return verdict_html(healthy, top, probs[top]), probs, rgb, md, info


def analyse_detector(rgb, det_conf):
    """Disease detector: every box is one shrimp, its class is the condition."""
    H, W = rgb.shape[:2]
    s = min(1.0, 1600 / max(H, W))
    small = cv2.resize(rgb, (int(W * s), int(H * s))) if s < 1 else rgb
    r = DIS.predict(cv2.cvtColor(small, cv2.COLOR_RGB2BGR), conf=det_conf, imgsz=960, device="cpu",
                    agnostic_nms=True, verbose=False)[0]
    xyxy = r.boxes.xyxy.cpu().numpy() / s
    cls = r.boxes.cls.cpu().numpy().astype(int)
    cf = r.boxes.conf.cpu().numpy()
    if len(xyxy) == 0:
        html = ("<div style='border-radius:14px;padding:22px;background:#7a7a7a;color:white;text-align:center'>"
                "<div style='font-size:44px'>🔍</div>"
                "<div style='font-size:26px;font-weight:700'>NO SHRIMP FOUND</div>"
                "<div style='font-size:16px;margin-top:6px'>Try a closer, sharper photo, or lower the "
                "sensitivity slider.</div></div>")
        info = {"verdict": "NO SHRIMP FOUND", "top_class": None, "confidence": 0.0, "n_shrimp": 0,
                "n_sick": 0, "per_shrimp": []}
        return html, {}, rgb, "", info
    order = sorted(range(len(xyxy)), key=lambda i: (round(xyxy[i][1] / (200 / s)), xyxy[i][0]))
    vis, t = rgb.copy(), max(2, W // 400)
    counts, best, rows, sick, per = {}, {}, [], 0, []
    for n, i in enumerate(order, 1):
        name, conf = r.names[cls[i]], float(cf[i])
        counts[name] = counts.get(name, 0) + 1
        best[name] = max(best.get(name, 0), conf)
        ok = is_healthy(name)
        sick += not ok
        col = (15, 170, 95) if ok else (220, 40, 40)
        a, b, c, d = map(int, xyxy[i])
        cv2.rectangle(vis, (a, b), (c, d), col, t)
        cv2.putText(vis, f"{n}", (a + 4, b + 28), cv2.FONT_HERSHEY_SIMPLEX, 0.9, col, 2)
        rows.append(f"| {n} | {'✅ Healthy' if ok else '⚠️ ' + name.replace('_', ' ')} | {conf:.0%} |")
        per.append({"n": n, "result": name, "healthy": bool(ok), "confidence": round(conf, 4),
                    "box": [a, b, c, d]})
    share = {k: v / len(order) for k, v in counts.items()}
    if sick:
        top = max((k for k in counts if not is_healthy(k)), key=lambda k: (counts[k], best[k]))
    else:
        top = max(counts, key=counts.get)
    md = "| Shrimp | Result | Sure |\n|---|---|---|\n" + "\n".join(rows)
    if sick:
        md += "\n\n" + "\n\n".join(ADVICE.get(k, f"Signs of **{k}**.") for k in counts if not is_healthy(k))
    return (verdict_html(sick == 0, top.replace("_", " "), best[top], len(order), sick), share, vis, md,
            _info(sick == 0, top, best[top], per))


# ------------------------------------------------------------------ Raspberry Pi camera
ROOT = Path(os.path.dirname(os.path.abspath(__file__)))
CAPTURE_DIR = ROOT / "captures"
TOKEN_FILE = ROOT / "pi_token.txt"
PI_LOCK = threading.Lock()
PI_RESULTS = []  # newest last
PI_TIMEOUT = 30  # seconds the "Take photo now" button waits for the camera
# "Take photo now": the website sets a request, the Pi picks it up by polling GET /pi/command
PI_REQ = {"id": 0, "at": 0.0, "sent": False, "done_id": 0, "took": None, "last_seen": {}}


def pi_request_photo():
    pending = PI_REQ["id"] > PI_REQ["done_id"] and time.time() - PI_REQ["at"] <= PI_TIMEOUT
    if not pending:
        PI_REQ.update(id=PI_REQ["id"] + 1, at=time.time(), sent=False, took=None)
    return pi_status()


def pi_status():
    now = time.time()
    seen = PI_REQ["last_seen"]
    if seen:
        dev, t = max(seen.items(), key=lambda kv: kv[1])
        age = now - t
        online = (f"<span class='aq-live'>🟢</span> Camera **{dev}** is online (checked in {age:.0f} s ago)" if age < 15 else
                  f"🔴 Camera **{dev}** is offline (last seen {time.strftime('%H:%M:%S', time.localtime(t))})")
    else:
        online = "⚪ No camera has connected since the website started."
    msg = ""
    if PI_REQ["id"] > PI_REQ["done_id"]:
        age = now - PI_REQ["at"]
        if age > PI_TIMEOUT:
            msg = ("⚠️ **Camera did not answer.** Check that the Pi is switched on and connected to the "
                   "**sai** Wi-Fi, then press the button again.")
        elif PI_REQ["sent"]:
            msg = f"📸 The Pi is taking the photo… ({age:.0f} s)"
        else:
            msg = f"⏳ Waiting for the camera… ({age:.0f} s)"
    elif PI_REQ["took"] is not None:
        msg = f"✅ New photo arrived {PI_REQ['took']:.0f} s after you pressed the button."
    return online + ("<br>" + msg if msg else "")


def pi_token():
    if not TOKEN_FILE.exists():
        TOKEN_FILE.write_text(secrets.token_urlsafe(18) + "\n", encoding="utf-8")  # 24 characters
        print("Created a new Raspberry Pi token in", TOKEN_FILE)
    return TOKEN_FILE.read_text(encoding="utf-8").strip()


def load_pi_history(n=50):
    for j in sorted(CAPTURE_DIR.glob("*/*.json"))[-n:]:
        try:
            PI_RESULTS.append(json.loads(j.read_text(encoding="utf-8")))
        except Exception:
            pass


def run_pi_check(rgb, device):
    """Analyse one Pi photo exactly like the Upload tab (default settings) and save everything."""
    device = re.sub(r"[^A-Za-z0-9_-]", "", device or "pi")[:32] or "pi"
    det_ok = DET is not None or DIS is not None
    conf = 0.4 if CLS is not None else 0.35
    with PI_LOCK:
        verdict, probs, vis, md, info = analyse_full(rgb, det_ok, conf)
        if SECOND["on_pi"]:
            verdict, vis, md, info = add_second_count(rgb, verdict, vis, md, info)
    now = datetime.datetime.now()
    day = CAPTURE_DIR / now.strftime("%Y-%m-%d")
    day.mkdir(parents=True, exist_ok=True)
    stem = f"{now.strftime('%H%M%S')}_{device}"
    cv2.imwrite(str(day / f"{stem}.jpg"), cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR))
    cv2.imwrite(str(day / f"{stem}_result.jpg"), cv2.cvtColor(vis, cv2.COLOR_RGB2BGR))
    info.update(time=now.strftime("%Y-%m-%d %H:%M:%S"), device=device,
                photo=str(day / f"{stem}.jpg"), result_image=str(day / f"{stem}_result.jpg"),
                verdict_html=verdict, details_md=md)
    (day / f"{stem}.json").write_text(json.dumps(info, indent=2), encoding="utf-8")
    PI_RESULTS.append(info)
    del PI_RESULTS[:-200]
    return info


def public(info):
    return {k: v for k, v in info.items() if k not in ("verdict_html", "details_md")}


def pi_refresh(seen):
    status = pi_status()
    if not PI_RESULTS:
        return (gr.skip(),) * 5 + (status, seen)
    last = PI_RESULTS[-1]
    key = last["time"] + last["device"] + str(len(PI_RESULTS))
    if key == seen:
        return (gr.skip(),) * 5 + (status, seen)
    icon = {"HEALTHY": "✅", "NOT HEALTHY": "⚠️"}
    gal = [(r["result_image"], f"{icon.get(r['verdict'], '🔍')} {r['verdict']} · {r['time'][11:]} · {r['device']}")
           for r in PI_RESULTS[-12:][::-1] if Path(r["result_image"]).exists()]
    when = f"**Last photo:** {last['time']} from **{last['device']}**"
    return last["verdict_html"], last["result_image"], last["details_md"], when, gal, status, key


def build_app(ui, auth=None, show_api=True):
    from fastapi import FastAPI, File, Form, Header, HTTPException, UploadFile
    from fastapi.concurrency import run_in_threadpool

    app = FastAPI()
    token = pi_token()

    @app.post("/pi/upload")
    async def pi_upload(image: UploadFile = File(...), device: str = Form("pi"), request_id: int = Form(0),
                        x_aqua_key: str = Header("")):
        if not secrets.compare_digest(x_aqua_key.strip(), token):
            raise HTTPException(401, "wrong or missing X-Aqua-Key")
        PI_REQ["last_seen"][device[:32]] = time.time()
        bgr = cv2.imdecode(np.frombuffer(await image.read(), np.uint8), cv2.IMREAD_COLOR)
        if bgr is None:
            raise HTTPException(400, "not an image")
        info = await run_in_threadpool(run_pi_check, cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB), device)
        if request_id and request_id == PI_REQ["id"]:  # answer to "Take photo now"
            PI_REQ.update(done_id=request_id, took=time.time() - PI_REQ["at"])
        return public(info)

    @app.get("/pi/command")
    def pi_command(device: str = "pi", x_aqua_key: str = Header("")):
        """The Pi asks every few seconds: should I take a photo now?"""
        if not secrets.compare_digest(x_aqua_key.strip(), token):
            raise HTTPException(401, "wrong or missing X-Aqua-Key")
        PI_REQ["last_seen"][device[:32]] = time.time()
        if (PI_REQ["id"] > PI_REQ["done_id"] and not PI_REQ["sent"]
                and time.time() - PI_REQ["at"] <= PI_TIMEOUT):
            PI_REQ["sent"] = True
            return {"capture": True, "id": PI_REQ["id"]}
        return {"capture": False}

    @app.get("/pi/latest")
    def pi_latest():
        return public(PI_RESULTS[-1]) if PI_RESULTS else {}

    return gr.mount_gradio_app(app, ui, path="/", theme=gr.themes.Soft(primary_hue="teal"), css=CSS, head=UIX.HEAD,
                               allowed_paths=[str(CAPTURE_DIR)], auth=auth)


LOGIN_FILE = Path(__file__).resolve().parent / "site_login.txt"


def site_login():
    """(user, password) for the public link. Made once with a random password, kept in site_login.txt."""
    if not LOGIN_FILE.exists():
        LOGIN_FILE.write_text(f"user: sairam\npassword: {secrets.token_urlsafe(9)}\n", encoding="utf-8")
    d = dict(line.split(":", 1) for line in LOGIN_FILE.read_text(encoding="utf-8").splitlines() if ":" in line)
    return d["user"].strip(), d["password"].strip()


def start_public_link(port):
    """Starts a Cloudflare quick tunnel (free, no account) and writes the https link to public_link.txt."""
    import re
    import subprocess
    exe = Path(__file__).resolve().parent / "tools" / "cloudflared.exe"
    out = Path(__file__).resolve().parent / "public_link.txt"
    if not exe.exists():
        print("Public link: tools/cloudflared.exe is missing, so only the Wi-Fi link works.")
        return

    def run():
        p = subprocess.Popen([str(exe), "tunnel", "--no-autoupdate", "--url", f"http://127.0.0.1:{port}"],
                             stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="ignore")
        for line in p.stdout:
            m = re.search(r"https://[a-z0-9-]+\.trycloudflare\.com", line)
            if m:
                out.write_text(m.group(0) + "\n", encoding="utf-8")
                print("\n==============================================")
                print(" PUBLIC LINK (open on any phone / computer):")
                print(" ", m.group(0))
                print(" Login: see site_login.txt")
                print("==============================================\n", flush=True)

    threading.Thread(target=run, daemon=True).start()


def lan_ips():
    ips = set()
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("10.255.255.255", 1))
        ips.add(s.getsockname()[0])
        s.close()
    except Exception:
        pass
    return sorted(ips)


# ------------------------------------------------------------------ predator alert
PRED_FILE = ROOT / "models" / "predator_best.pt"
PRED = {"model": None}
PRED_LOCK = threading.Lock()
PRED_INFO = {  # class -> (nice name, level, advice)
    "heron_egret": ("Heron / egret", "alert", "Wading birds eat shrimp from the edges. Use bird netting or lines over the pond, and scare devices."),
    "cormorant": ("Cormorant", "alert", "Diving birds take many shrimp. Use netting or lines over the pond, and scare devices."),
    "other_bird": ("Bird", "alert", "Birds can take shrimp and spread disease. Use netting or lines and scare devices."),
    "dog": ("Dog", "alert", "Check and repair the fence around the pond."),
    "cat": ("Cat", "alert", "Check and repair the fence around the pond."),
    "snake": ("Snake", "alert", "Clear grass and bushes on the bunds and check for holes."),
    "crab": ("Crab", "alert", "Crabs dig holes in the bunds and can carry white spot. Check the bunds and inlet screens."),
    "frog": ("Frog", "watch", "Frogs eat small shrimp. Keep inlet screens fine and the bunds clean."),
    "lizard": ("Lizard", "watch", "Usually harmless. Keep the bunds clean."),
    "person": ("Person", "info", "A person is near the pond. Check that it is someone allowed there."),
}


def predator_model():
    with PRED_LOCK:
        if PRED["model"] is None and PRED_FILE.exists():
            PRED["model"] = YOLO(str(PRED_FILE))
    return PRED["model"]


def check_predators(image, conf):
    if image is None:
        raise gr.Error("Please upload a photo of the pond first.")
    m = predator_model()
    if m is None:
        raise gr.Error("predator_best.pt is missing from the models folder.")
    rgb = image[..., :3] if image.ndim == 3 else cv2.cvtColor(image, cv2.COLOR_GRAY2RGB)
    with PRED_LOCK:
        r = m.predict(cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR), conf=conf, device="cpu", verbose=False)[0]
    vis, t = rgb.copy(), max(2, rgb.shape[1] // 400)
    col = {"alert": (220, 40, 40), "watch": (230, 150, 0), "info": (40, 110, 230)}
    found, rows = {}, []
    for i, (box, c, p) in enumerate(zip(r.boxes.xyxy.cpu().numpy().astype(int),
                                         r.boxes.cls.cpu().numpy().astype(int), r.boxes.conf.cpu().numpy()), 1):
        key = r.names[c]
        name, level, _ = PRED_INFO.get(key, (key, "alert", ""))
        found.setdefault(key, []).append(float(p))
        a, b, cc, d = box
        cv2.rectangle(vis, (a, b), (cc, d), col[level], t)
        cv2.putText(vis, f"{i} {name}", (a + 4, max(24, b - 8)), cv2.FONT_HERSHEY_SIMPLEX, 0.9, col[level], 2)
        rows.append(f"| {i} | {name} | {p:.0%} |")
    levels = {PRED_INFO.get(k, (k, "alert", ""))[1] for k in found}
    summary = ", ".join(f"{PRED_INFO.get(k, (k,))[0]} ×{len(v)}" for k, v in found.items())
    if "alert" in levels:
        color, icon, title = "#c0392b", "🚨", "PREDATOR ALERT"
    elif "watch" in levels:
        color, icon, title = "#d68910", "⚠️", "SMALL PREDATORS SEEN"
    elif "info" in levels:
        color, icon, title = "#1f5fa8", "👤", "PERSON NEAR THE POND"
    else:
        color, icon, title = "#0f8a5f", "✅", "NO PREDATORS SEEN"
    sub = summary or "Nothing from the predator list was found in this photo."
    html = (f"<div style='border-radius:14px;padding:22px;background:{color};color:white;text-align:center'>"
            f"<div style='font-size:44px'>{icon}</div>"
            f"<div style='font-size:30px;font-weight:700;letter-spacing:1px'>{title}</div>"
            f"<div style='font-size:16px;margin-top:6px'>{sub}</div></div>")
    md = ""
    if rows:
        md = "| # | Found | Sure |\n|---|---|---|\n" + "\n".join(rows) + "\n\n"
        md += "\n\n".join(f"**{PRED_INFO.get(k, (k, '', ''))[0]}:** {PRED_INFO.get(k, (k, '', ''))[2]}"
                          for k in found)
    return html, vis, md


# ------------------------------------------------------------------ aerator check
import sys as _sys  # noqa: E402
_sys.path.insert(0, str(ROOT / "scripts"))
try:
    import aerator as AER  # the existing scripts/aerator.py, used unchanged
except Exception as _e:  # pragma: no cover
    AER = None
    print("aerator.py not available:", _e)


def check_aerator(video, image, motion_thr, foam_thr):
    if AER is None:
        raise gr.Error("scripts/aerator.py is missing.")
    if video:
        try:
            res = AER.analyze_video(video, None, motion_thr, foam_thr)
        except ValueError as e:
            raise gr.Error(str(e))
        frame = cv2.cvtColor(res["first_frame"], cv2.COLOR_BGR2RGB)
        running, src = res["running"], f"video, {res['frames']} frames" + (
            f" ({res['seconds']} s)" if res["seconds"] else "")
        motion_txt = f"{res['motion']:.1f} (needs > {motion_thr:g}) {'✅' if res['motion_on'] else '—'}"
        foam, foam_on = res["foam"], res["foam_on"]
    elif image is not None:
        bgr = cv2.cvtColor(image[..., :3], cv2.COLOR_RGB2BGR)
        hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)
        foam = float(((hsv[..., 1] < 40) & (hsv[..., 2] > 200)).mean())
        foam_on = foam > foam_thr
        running, src, frame = foam_on, "single photo (foam only)", image[..., :3]
        motion_txt = "not measured from a photo (upload a video for this)"
    else:
        raise gr.Error("Please upload a short video (best) or a photo of the aerator.")
    vis = frame.copy()
    hsv = cv2.cvtColor(cv2.cvtColor(vis, cv2.COLOR_RGB2BGR), cv2.COLOR_BGR2HSV)
    mask = (hsv[..., 1] < 40) & (hsv[..., 2] > 200)
    vis[mask] = (0.5 * vis[mask] + 0.5 * np.array([0, 170, 255])).astype(np.uint8)  # foam shown in light blue
    if running:
        color, icon, title, sub = "#0f8a5f", "🌀", "AERATOR RUNNING", "Water movement or foam was found."
    else:
        color, icon, title, sub = "#c0392b", "⛔", "AERATOR NOT RUNNING / WEAK", "Little water movement and foam."
    html = (f"<div style='border-radius:14px;padding:22px;background:{color};color:white;text-align:center'>"
            f"<div style='font-size:44px'>{icon}</div>"
            f"<div style='font-size:30px;font-weight:700;letter-spacing:1px'>{title}</div>"
            f"<div style='font-size:16px;margin-top:6px'>{sub}</div></div>")
    md = (f"| Measure | Value |\n|---|---|\n| Checked from | {src} |\n| Water movement | {motion_txt} |\n"
          f"| White foam | {foam:.1%} of the picture (needs > {foam_thr:.0%}) {'✅' if foam_on else '—'} |\n\n")
    md += ("Light blue on the picture = white foam/splash that was counted.\n\n"
           "**If it says NOT RUNNING but it is on:** film 3–5 s from a fixed spot, with the paddle wheel "
           "filling most of the picture. **Calibrate once:** check one video with the aerator ON and one OFF, "
           "then set each slider halfway between the two values." if not running else
           "Film from the same spot each time so the numbers can be compared.")
    return html, vis, md


# ------------------------------------------------------------------ UI
import ui_extras as UIX  # noqa: E402  (look & feel, languages, theme)
import real_shrimp as RS  # noqa: E402  (real-shrimp models, separate from the 3D-printed ones)
import gemini_ai as GEM  # noqa: E402  (optional Gemini second opinion)
CSS = UIX.CSS


def build_ui():
    det_ok = DET is not None or DIS is not None
    main = CLS if CLS is not None else DIS
    with gr.Blocks(title="Shrimp Health Check") as ui:
        gr.HTML(UIX.HERO)
        tabs = gr.Tabs()
        tabs.__enter__()
        with gr.Tab("🏠 Home", id="home"):
            build_home_tab(tabs)
        with gr.Tab("⬆️ Upload photo", id="upload"):
            build_upload_tab(det_ok, main)
        if RS.available():
            with gr.Tab("🦐 Real shrimp", id="real"):
                build_real_tab()
        with gr.Tab("📷 Raspberry Pi camera", id="pi"):
            with gr.Row():
                take_btn = gr.Button("📸 Take photo now", variant="primary", size="lg", scale=1)
                pi_stat = gr.Markdown(pi_status())
            pi_when = gr.Markdown("Waiting for the first photo from the Raspberry Pi camera…")
            with gr.Row():
                with gr.Column(scale=1):
                    pi_verdict = gr.HTML()
                    pi_details = gr.Markdown()
                with gr.Column(scale=1):
                    pi_img = gr.Image(label="Latest tray photo (green = healthy, red = sick)", height=380,
                                      interactive=False)
            pi_gal = gr.Gallery(label="Last 12 photos", columns=6, height=260, allow_preview=True)
            seen = gr.State("")
            outs = [pi_verdict, pi_img, pi_details, pi_when, pi_gal, pi_stat, seen]
            gr.Timer(2).tick(pi_refresh, seen, outs, show_progress="hidden")
            ui.load(pi_refresh, seen, outs)
            take_btn.click(pi_request_photo, None, pi_stat)
            pi_sec = gr.Checkbox(value=SECOND["on_pi"], visible=second_available(),
                                 label=f"Also show a second shrimp count on Pi photos ({SECOND['label']})")
            pi_sec.change(lambda v: SECOND.update(on_pi=bool(v)), pi_sec, None)
        with gr.Tab("🌀 Aerator check", id="aerator"):
            gr.Markdown("Upload a short video (3–5 s) of the aerator, filmed from one spot. A photo also "
                        "works, but then only the white foam is checked.")
            with gr.Row():
                with gr.Column(scale=1):
                    a_vid = gr.Video(label="Aerator video (best)", sources=["upload", "webcam"], height=300)
                    a_img = gr.Image(label="…or a photo", type="numpy", height=220, sources=["upload", "webcam"])
                    with gr.Accordion("Settings (calibration)", open=False):
                        a_mot = gr.Slider(1, 40, getattr(AER, "MOTION_THR", 12.0), step=0.5,
                                          label="Water-movement threshold")
                        a_foam = gr.Slider(0.01, 0.4, getattr(AER, "FOAM_THR", 0.08), step=0.01,
                                           label="Foam threshold (share of picture)")
                    a_btn = gr.Button("Check aerator", variant="primary", size="lg")
                with gr.Column(scale=1):
                    a_card = gr.HTML(UIX.empty('🌀', 'Upload a video or photo to start.'))
                    a_out = gr.Image(label="Checked picture (light blue = foam)", height=300)
                    a_md = gr.Markdown()
            a_btn.click(check_aerator, [a_vid, a_img, a_mot, a_foam], [a_card, a_out, a_md])
        with gr.Tab("🦅 Predator alert", id="predator"):
            gr.Markdown("Upload a photo of the pond or bunds to check for birds, dogs, cats, snakes, crabs, "
                        "frogs, lizards and people.")
            with gr.Row():
                with gr.Column(scale=1):
                    p_img = gr.Image(label="Pond photo", type="numpy", height=380,
                                     sources=["upload", "webcam", "clipboard"])
                    p_conf = gr.Slider(0.1, 0.9, 0.4, step=0.05, label="Sensitivity (lower = finds more)",
                                       info="Lower finds more, but may give false alarms.")
                    p_btn = gr.Button("Check for predators", variant="primary", size="lg")
                with gr.Column(scale=1):
                    p_card = gr.HTML(UIX.empty('🦅', 'Upload a pond photo to start.'))
                    p_out = gr.Image(label="Found (red = predator, orange = small predator, blue = person)",
                                     height=320)
                    p_md = gr.Markdown()
            p_btn.click(check_predators, [p_img, p_conf], [p_card, p_out, p_md])
            p_img.upload(check_predators, [p_img, p_conf], [p_card, p_out, p_md])
        tabs.__exit__(None, None, None)
        gr.Markdown("<small>Screening aid only, trained on public images. Confirm any disease with a "
                    "PCR test or your aquaculture technician before treating the pond.</small>")
    return ui


HOME_CARDS = [("upload", "🦐", "Shrimp health", "Upload a tray photo and find sick shrimp."),
              ("pi", "📷", "Raspberry Pi camera", "Automatic photos from the pond camera."),
              ("aerator", "🌀", "Aerator check", "Is the aerator running? Check with a short video."),
              ("predator", "🦅", "Predator alert", "Birds, snakes, crabs or animals near the pond?")]
if RS.available():
    HOME_CARDS.insert(1, ("real", "🦞", "Real shrimp", "Count and health check for photos of real shrimp."))


def real_check(image, closeup, conf, use_gemini=False, finder=None, feed=None):
    """Generator: first shows our own result at once, then (if Gemini is on) the AI double-check."""
    if image is None:
        raise gr.Error("Please add a photo of real shrimp first.")
    html, share, vis, md, info = RS.analyse_real(image, finder or None, conf, closeup, feed or RS.FEED_OFF)
    if not use_gemini or info.get("known_photo"):  # a photo you labelled: your labels are the answer
        yield html, share, vis, md
        return
    if not GEM.available():
        yield html, share, vis, GEM.SETUP_MD + "\n\n---\n\n" + md
        return
    wait = ("<p style='margin-top:8px'><span class='aq-live'></span> 🤖 Checking… (AI double-check with "
            "Google Gemini, can take up to a minute)</p>")
    yield html + wait, share, vis, md
    try:
        ans, model = GEM.ask(vis, len(info["per_shrimp"]))
        g_html, g_md = GEM.combine(info, ans)
        html = g_html + (f"<p style='margin-top:8px'>🟡 Leftover feed: <b>{info['feed_level']}</b> "
                         f"({info['n_feed']} found).</p>" if info.get("feed_level") else "")
        md = g_md + f"\n\n_Gemini model: {model}_\n\n---\n\n#### Our model on its own\n\n" + md
    except RuntimeError as e:
        md = f"🤖 Gemini check skipped: {e} Showing our own model's result.\n\n---\n\n" + md
    yield html, share, vis, md


def real_from_pi(closeup, conf, use_gemini=False, finder=None, feed=None):
    if not PI_RESULTS or not os.path.exists(PI_RESULTS[-1].get("photo", "")):
        raise gr.Error("No photo from the Raspberry Pi camera yet. Press Take photo now on the camera tab first.")
    rgb = cv2.cvtColor(cv2.imread(PI_RESULTS[-1]["photo"]), cv2.COLOR_BGR2RGB)
    for out in real_check(rgb, closeup, conf, use_gemini, finder, feed):
        yield (rgb,) + tuple(out)


def build_real_tab():
    gr.Markdown("**1.** Add a photo of the shrimp in the check tray  →  **2.** Press **🔍 Check shrimp**. "
                "It counts every shrimp and checks each one for white spot, black gill and yellow head.")
    with gr.Row():
        with gr.Column(scale=1):
            r_img = gr.Image(label="Real shrimp photo", type="numpy", height=380,
                             sources=["upload", "webcam", "clipboard"])
            r_btn = gr.Button("🔍 Check shrimp", variant="primary", size="lg")
            r_pi = gr.Button("📷 Use the last Raspberry Pi photo", variant="secondary", size="sm")
            r_gem = gr.Checkbox(value=GEM.available(), label="🤖 Double-check with Gemini AI",
                                info=("Needs internet; the photo is sent to Google." if GEM.available() else
                                      "Not set up yet: tick it and press Check to see how (free key)."))
            with gr.Accordion("⚙️ Advanced settings", open=False):
                r_close = gr.Checkbox(value=False, label="One shrimp, close-up (check the whole photo)")
                r_conf = gr.Slider(0.01, 0.2, RS.YOLOE_CONF, step=0.01, label="Shrimp-finding sensitivity",
                                   info="Lower finds more shrimp, higher finds only clear ones.")
                gr.Markdown("<small>Counting blends all shrimp finders automatically (our 2 models + Roboflow when "
                            "online). Leftover feed is checked the same way.</small>")
                r_finder = gr.State(RS.finders()[0])
                r_feed = gr.State(RS.feed_sources()[0])
        with gr.Column(scale=1):
            r_verdict = gr.HTML(UIX.empty("🦞", "Add a photo and press Check shrimp."))
            r_out = gr.Image(label="Checked shrimp (green = healthy, red = sick, orange = unsure)", height=320)
            r_md = gr.Markdown()
            with gr.Accordion("📊 Share of shrimp in each class", open=False):
                r_probs = gr.Label(show_label=False, num_top_classes=6)
    outs = [r_verdict, r_probs, r_out, r_md]
    ins = [r_close, r_conf, r_gem, r_finder, r_feed]
    r_btn.click(real_check, [r_img] + ins, outs)
    r_pi.click(real_from_pi, ins, [r_img] + outs)


def home_status():
    s = pi_status().split("<br>")[0]
    if PI_RESULTS:
        r = PI_RESULTS[-1]
        icon = {"HEALTHY": "✅", "NOT HEALTHY": "⚠️"}.get(r.get("verdict"), "🔍")
        s += f"<br>Last Pi result: {icon} **{r.get('verdict')}** · {r.get('time', '')}"
    else:
        s += "<br>No Pi photo yet."
    return s


def build_home_tab(tabs):
    with gr.Row(equal_height=True, elem_classes="aq-cards"):
        for tab_id, icon, title, text in HOME_CARDS:
            with gr.Column(min_width=220, elem_classes="aq-card"):
                gr.HTML(f"<div class='aq-ico'>{icon}</div><h3>{title}</h3><p>{text}</p>")
                gr.Button("Open →", variant="primary").click(lambda t=tab_id: gr.Tabs(selected=t), None, tabs)
    gr.HTML("<h3 style='text-align:center;margin:14px 0 4px'>How to use</h3><div class='aq-steps'>"
            "<div>1. Choose a section</div><div>2. Upload a photo or video</div>"
            "<div>3. Read the coloured result card</div></div>"
            "<p class='aq-legend'>🟢 <b class='g'>Green = good</b> · 🟠 <b class='a'>Amber = watch</b> · "
            "🔴 <b class='r'>Red = act now</b></p>")
    gr.HTML("<h3 style='margin:10px 0 0'>📡 <span>Live status</span></h3>")
    st = gr.Markdown(home_status())
    gr.Timer(5).tick(home_status, None, st, show_progress="hidden")


def build_upload_tab(det_ok, main):
    if True:  # keeps the original Upload-tab code unchanged
        with gr.Row():
            with gr.Column(scale=1):
                img = gr.Image(label="Shrimp photo", type="numpy", height=380,
                               sources=["upload", "webcam", "clipboard"])
                per = gr.Checkbox(value=det_ok, interactive=det_ok, visible=CLS is not None,
                                  label="Check every shrimp in the photo separately"
                                        + ("" if det_ok else " (needs count_best.pt in the models folder)"))
                dc = gr.Slider(0.1, 0.9, 0.4 if CLS is not None else 0.35, step=0.05, label="Shrimp-finding sensitivity", visible=det_ok,
                               info="Lower finds more shrimp, higher finds only clear ones.")
                sec = gr.Checkbox(value=False, visible=second_available(),
                                  label=f"Also show a second shrimp count ({SECOND['label']}, blue boxes)")
                btn = gr.Button("Check health", variant="primary", size="lg")
                gr.Markdown(f"<small>Model classes: {', '.join(main.names.values())}</small>")
            with gr.Column(scale=1):
                verdict = gr.HTML(UIX.empty('🦐', 'Upload a photo to start.'))
                probs = gr.Label(label="Probability of each class" if CLS is not None else "Share of shrimp in each class", num_top_classes=6)
                out_img = gr.Image(label="Checked shrimp (green = healthy, red = sick)", height=320)
                details = gr.Markdown()
        btn.click(analyse_upload, [img, per, dc, sec], [verdict, probs, out_img, details])
        img.upload(analyse_upload, [img, per, dc, sec], [verdict, probs, out_img, details])


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", default=os.path.dirname(os.path.abspath(__file__)),
                    help="folder with the trained .pt files (searched with subfolders)")
    ap.add_argument("--port", type=int, default=7861)
    ap.add_argument("--share", action="store_true",
                    help="public https link instead (the Raspberry Pi upload API is off in this mode)")
    ap.add_argument("--lan", action="store_true",
                    help="listen on all networks so the Raspberry Pi / phones on the same Wi-Fi can reach it")
    ap.add_argument("--no-browser", action="store_true")
    ap.add_argument("--public", action="store_true",
                    help="also open a public https link (Cloudflare tunnel, needs tools/cloudflared.exe) with a login")
    a = ap.parse_args()
    load_models(a.models)
    CAPTURE_DIR.mkdir(exist_ok=True)
    load_pi_history()
    if a.share:
        print("Login for the public link is in", LOGIN_FILE)
        build_ui().launch(server_name="127.0.0.1", server_port=a.port, share=True, inbrowser=True, auth=site_login(),
                          theme=gr.themes.Soft(primary_hue="teal"), css=CSS, head=UIX.HEAD, allowed_paths=[str(CAPTURE_DIR)])
    else:
        import uvicorn
        host = "0.0.0.0" if a.lan else "127.0.0.1"
        print(f"Website:  http://127.0.0.1:{a.port}")
        if a.lan:
            for ip in lan_ips():
                print(f"On your Wi-Fi (for the Raspberry Pi / phone):  http://{ip}:{a.port}")
        print("Raspberry Pi token file:", TOKEN_FILE)
        if not a.no_browser:
            threading.Timer(3, webbrowser.open, [f"http://127.0.0.1:{a.port}"]).start()
        auth = None
        if a.public:
            auth = site_login()
            start_public_link(a.port)
        uvicorn.run(build_app(build_ui(), auth), host=host, port=a.port, log_level="warning")
