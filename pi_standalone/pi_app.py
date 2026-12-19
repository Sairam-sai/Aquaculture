"""Shrimp Health Check running ON the Raspberry Pi (no PC needed).

It is the same website and the same analysis as on the PC (shrimp_health_app.py, unchanged),
plus a big "📸 Click" button that photographs the tray with the Pi camera and checks it.

  python pi_app.py                    # website on http://<pi>:7861
  python pi_app.py --auto-minutes 10  # also take a photo every 10 minutes
  AQUA_FAKE_IMAGE=tray.jpg python pi_app.py   # test without a camera
"""
import argparse
import os
import threading
import time

import cv2
import gradio as gr
import numpy as np

import shrimp_health_app as A  # the PC website code, used unchanged
import ui_extras as UIX

DEVICE = "aquapi"
CAM_SIZE = (2304, 1296)


# ------------------------------------------------------------------ camera (one owner in this process)
class Camera:
    def __init__(self):
        self.lock = threading.Lock()
        self.kind, self.dev, self.error = None, None, ""

    def _open(self):
        fake = os.environ.get("AQUA_FAKE_IMAGE")
        if fake:
            self.kind = "fake"
            return
        try:
            from picamera2 import Picamera2
            cam = Picamera2()
            cam.configure(cam.create_still_configuration(main={"size": CAM_SIZE, "format": "RGB888"}))
            cam.start()
            time.sleep(1.5)  # let exposure settle
            self.kind, self.dev = "picamera2", cam
            return
        except Exception as e:  # no Pi camera -> try a USB webcam
            self.error = f"Pi camera: {e}"
        cap = cv2.VideoCapture(0)
        if cap.isOpened():
            self.kind, self.dev = "usb", cap
            return
        self.kind = "none"

    def frame(self):
        """Returns an RGB numpy image, or raises gr.Error with a simple message."""
        with self.lock:
            if self.kind is None:
                self._open()
            if self.kind == "fake":
                img = cv2.imread(os.environ["AQUA_FAKE_IMAGE"])
                return cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
            if self.kind == "picamera2":
                # Picamera2 "RGB888" gives pixels in B,G,R order
                return cv2.cvtColor(self.dev.capture_array("main"), cv2.COLOR_BGR2RGB)
            if self.kind == "usb":
                ok, img = self.dev.read()
                if ok:
                    return cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
            self.kind = None  # try again next time
        raise gr.Error("Camera not found. Check the camera cable and restart the Pi. " + self.error)


CAM = Camera()


def capture_and_check():
    """Take a photo now and run the normal health check on it (saved like Pi photos)."""
    rgb = CAM.frame()
    info = A.run_pi_check(rgb, DEVICE)
    return (info["verdict_html"], info["result_image"], info["details_md"],
            f"📸 Photo taken {info['time']}")


def preview(on):
    if not on:
        return gr.skip()
    try:
        img = CAM.frame()
    except gr.Error:
        return gr.skip()
    h, w = img.shape[:2]
    return cv2.resize(img, (640, round(h * 640 / w)), interpolation=cv2.INTER_AREA)


# ------------------------------------------------------------------ "Take photo now" on the camera tab
def local_camera_worker(auto_minutes):
    """Plays the part of the Pi client inside this program: answers the website's
    "Take photo now" requests and, if asked, takes a photo every few minutes."""
    last_auto = time.time()
    while True:
        A.PI_REQ["last_seen"][DEVICE] = time.time()
        req = A.PI_REQ
        if req["id"] > req["done_id"] and not req["sent"] and time.time() - req["at"] <= A.PI_TIMEOUT:
            req["sent"] = True
            rid = req["id"]
            try:
                A.run_pi_check(CAM.frame(), DEVICE)
                req.update(done_id=rid, took=time.time() - req["at"])
            except Exception as e:  # noqa: BLE001
                print("capture failed:", e)
        if auto_minutes and time.time() - last_auto >= auto_minutes * 60:
            last_auto = time.time()
            try:
                A.run_pi_check(CAM.frame(), DEVICE)
            except Exception as e:  # noqa: BLE001
                print("auto capture failed:", e)
        time.sleep(1)


# ------------------------------------------------------------------ add the Click section to the Home tab
_orig_home = A.build_home_tab


def build_home_tab_pi(tabs):
    with gr.Column(elem_classes="aq-card"):
        gr.HTML("<div style='text-align:center'><div class='aq-ico'>📷</div>"
                "<h3>Check the tray now</h3><p>Put the tray under the camera and press Click.</p></div>")
        click = gr.Button("📸 Click", variant="primary", size="lg")
        when = gr.Markdown()
        with gr.Row():
            with gr.Column(scale=1):
                verdict = gr.HTML(UIX.empty("🦐", "Press Click to take a photo of the tray."))
                details = gr.Markdown()
            with gr.Column(scale=1):
                photo = gr.Image(label="Checked shrimp (green = healthy, red = sick)", height=340,
                                 interactive=False)
        with gr.Accordion("Live camera view", open=False):
            live_on = gr.Checkbox(value=False, label="Show live camera view (to place the tray)")
            live = gr.Image(label="Live view", height=300, interactive=False)
            gr.Timer(2).tick(preview, live_on, live, show_progress="hidden")
        click.click(capture_and_check, None, [verdict, photo, details, when])
    _orig_home(tabs)


A.build_home_tab = build_home_tab_pi
A.SECOND["file"] = A.ROOT / "no_second_model_on_pi"  # the YOLOE second count is not used on the Pi
UIX.T["te"].update({"Check the tray now": "ఇప్పుడే ట్రేను తనిఖీ చేయండి", "📸 Click": "📸 క్లిక్",
                    "Put the tray under the camera and press Click.": "ట్రేను కెమెరా కింద ఉంచి క్లిక్ నొక్కండి.",
                    "Press Click to take a photo of the tray.": "ట్రే ఫోటో తీయడానికి క్లిక్ నొక్కండి.",
                    "Live camera view": "ప్రత్యక్ష కెమెరా దృశ్యం", "Live view": "ప్రత్యక్ష దృశ్యం",
                    "Show live camera view (to place the tray)": "ప్రత్యక్ష కెమెరా దృశ్యం చూపించు (ట్రే ఉంచడానికి)"})
UIX.T["hi"].update({"Check the tray now": "अभी ट्रे जाँचें", "📸 Click": "📸 क्लिक",
                    "Put the tray under the camera and press Click.": "ट्रे को कैमरे के नीचे रखें और क्लिक दबाएँ।",
                    "Press Click to take a photo of the tray.": "ट्रे की फ़ोटो लेने के लिए क्लिक दबाएँ।",
                    "Live camera view": "लाइव कैमरा दृश्य", "Live view": "लाइव दृश्य",
                    "Show live camera view (to place the tray)": "लाइव कैमरा दृश्य दिखाएँ (ट्रे रखने के लिए)"})
import json as _json  # noqa: E402
UIX.HEAD = UIX.HEAD.split("const T = ")[0] + "const T = " + _json.dumps(UIX.T, ensure_ascii=False) + \
    ", P = " + UIX.HEAD.split(", P = ", 1)[1]


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", default=str(A.ROOT / "models"))
    ap.add_argument("--port", type=int, default=7861)
    ap.add_argument("--auto-minutes", type=float, default=0, help="take a photo every N minutes (0 = off)")
    a = ap.parse_args()
    A.load_models(a.models)
    A.CAPTURE_DIR.mkdir(exist_ok=True)
    A.load_pi_history()
    threading.Thread(target=local_camera_worker, args=(a.auto_minutes,), daemon=True).start()
    import uvicorn
    print(f"Website: http://{os.uname().nodename if hasattr(os, 'uname') else 'localhost'}.local:{a.port}")
    uvicorn.run(A.build_app(A.build_ui()), host="0.0.0.0", port=a.port, log_level="warning")
