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
import os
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


def analyse(image, per_shrimp, det_conf):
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
            totals, sick, rows = {}, 0, []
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
            return verdict_html(sick == 0, top, conf, len(boxes), sick), avg, vis, md
        # no shrimp found -> fall back to whole photo

    probs = classify(rgb)
    top = max(probs, key=probs.get)
    healthy = is_healthy(top)
    md = "" if healthy else ADVICE.get(top, f"Signs of **{top}**. Ask your technician to confirm.")
    md += "\n\n_Tip: one shrimp, close-up, filling most of the photo gives the best result._"
    return verdict_html(healthy, top, probs[top]), probs, rgb, md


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
        return html, {}, rgb, ""
    order = sorted(range(len(xyxy)), key=lambda i: (round(xyxy[i][1] / (200 / s)), xyxy[i][0]))
    vis, t = rgb.copy(), max(2, W // 400)
    counts, best, rows, sick = {}, {}, [], 0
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
    share = {k: v / len(order) for k, v in counts.items()}
    if sick:
        top = max((k for k in counts if not is_healthy(k)), key=lambda k: (counts[k], best[k]))
    else:
        top = max(counts, key=counts.get)
    md = "| Shrimp | Result | Sure |\n|---|---|---|\n" + "\n".join(rows)
    if sick:
        md += "\n\n" + "\n\n".join(ADVICE.get(k, f"Signs of **{k}**.") for k in counts if not is_healthy(k))
    return verdict_html(sick == 0, top.replace("_", " "), best[top], len(order), sick), share, vis, md


# ------------------------------------------------------------------ UI
CSS = """
.gradio-container {max-width: 1100px !important; margin: auto;}
#title h1 {text-align:center; margin-bottom:0}
#title p {text-align:center; color:#555}
footer {display:none !important}
"""


def build_ui():
    det_ok = DET is not None or DIS is not None
    main = CLS if CLS is not None else DIS
    with gr.Blocks(title="Shrimp Health Check") as ui:
        gr.Markdown("# 🦐 Shrimp Health Check\nUpload a photo of a shrimp (or a tray of shrimp) "
                    "and press **Check health**.", elem_id="title")
        with gr.Row():
            with gr.Column(scale=1):
                img = gr.Image(label="Shrimp photo", type="numpy", height=380,
                               sources=["upload", "webcam", "clipboard"])
                per = gr.Checkbox(value=det_ok, interactive=det_ok, visible=CLS is not None,
                                  label="Check every shrimp in the photo separately"
                                        + ("" if det_ok else " (needs count_best.pt in the models folder)"))
                dc = gr.Slider(0.1, 0.9, 0.4 if CLS is not None else 0.35, step=0.05, label="Shrimp-finding sensitivity", visible=det_ok)
                btn = gr.Button("Check health", variant="primary", size="lg")
                gr.Markdown(f"<small>Model classes: {', '.join(main.names.values())}</small>")
            with gr.Column(scale=1):
                verdict = gr.HTML()
                probs = gr.Label(label="Probability of each class" if CLS is not None else "Share of shrimp in each class", num_top_classes=6)
                out_img = gr.Image(label="Checked shrimp (green = healthy, red = sick)", height=320)
                details = gr.Markdown()
        btn.click(analyse, [img, per, dc], [verdict, probs, out_img, details])
        img.upload(analyse, [img, per, dc], [verdict, probs, out_img, details])
        gr.Markdown("<small>Screening aid only, trained on public images. Confirm any disease with a "
                    "PCR test or your aquaculture technician before treating the pond.</small>")
    return ui


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", default=os.path.dirname(os.path.abspath(__file__)),
                    help="folder with the trained .pt files (searched with subfolders)")
    ap.add_argument("--port", type=int, default=7861)
    ap.add_argument("--share", action="store_true", help="also create a public https link")
    a = ap.parse_args()
    load_models(a.models)
    build_ui().launch(server_name="127.0.0.1", server_port=a.port, share=a.share, inbrowser=True,
                      theme=gr.themes.Soft(primary_hue="teal"), css=CSS)
