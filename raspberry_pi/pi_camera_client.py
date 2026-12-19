#!/usr/bin/env python3
"""Raspberry Pi camera client for Shrimp Health Check.

Takes a photo of the shrimp tray and sends it to the Shrimp Health Check website
running on the PC. The PC runs the AI model and shows the result in its
"Raspberry Pi camera" tab; this script prints the verdict it gets back.

    python3 pi_camera_client.py --once              # one photo now
    python3 pi_camera_client.py                     # every `interval` seconds (+ push button)
    python3 pi_camera_client.py --interval 600      # every 10 minutes
    python3 pi_camera_client.py --file tray.jpg --once   # send an existing photo (testing)

Settings are read from config.ini next to this file. Every photo is kept in
~/aqua/captures. If the PC can't be reached, photos wait in ~/aqua/queue and are
sent automatically later.
"""
import argparse
import configparser
import datetime as dt
import logging
import re
import shutil
import sys
import threading
import time
from pathlib import Path

import requests

HERE = Path(__file__).resolve().parent
DATA = Path.home() / "aqua"
CAPTURES = DATA / "captures"
QUEUE = DATA / "queue"
log = logging.getLogger("aqua")
POLL_SECONDS = 2  # how often to ask the website whether "Take photo now" was pressed


# ------------------------------------------------------------------ settings
def load_config(path):
    cp = configparser.ConfigParser()
    if not cp.read(path, encoding="utf-8"):
        sys.exit(f"config file not found: {path}")
    s = cp["aqua"]
    w, h = (int(v) for v in s.get("resolution", "2304x1296").lower().split("x"))
    return {
        # one or more addresses, comma-separated; tried in order (the PC's IP can change)
        "servers": [u.strip().rstrip("/") for u in s.get("server_url").split(",") if u.strip()],
        "token": s.get("token", "").strip(),
        "device": s.get("device_name", "aquapi"),
        "interval": s.getint("interval", 300),
        "size": (w, h),
        "rotate": s.getint("rotate", 0),
        "button": s.getboolean("button_enabled", False),
        "button_pin": s.getint("button_pin", 17),
        "leds": s.getboolean("leds_enabled", False),
        "green_pin": s.getint("green_led_pin", 27),
        "red_pin": s.getint("red_led_pin", 22),
    }


# ------------------------------------------------------------------ camera
class Camera:
    """Pi camera module via picamera2; falls back to a USB webcam via OpenCV."""

    def __init__(self, size, rotate):
        self.size, self.rotate, self.picam = size, rotate, None
        try:
            from picamera2 import Picamera2  # lazy: lets --file work on any computer
            self.picam = Picamera2()
            self.picam.configure(self.picam.create_still_configuration(main={"size": size}))
            self.picam.start()
            time.sleep(2)  # let exposure / white balance settle
            log.info("Using the Raspberry Pi camera module (%dx%d)", *size)
        except Exception as e:
            self.picam = None
            log.warning("Pi camera not available (%s) - will try a USB webcam", e)

    def capture(self, path):
        if self.picam is not None:
            self.picam.capture_file(str(path))
            if not self.rotate:
                return  # OpenCV not needed for the normal Pi camera path
            import cv2
            img = cv2.imread(str(path))
        else:
            import cv2  # USB webcam fallback needs: sudo apt install python3-opencv
            cap = cv2.VideoCapture(0)
            cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.size[0])
            cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.size[1])
            img = None
            for _ in range(8):  # first frames are often dark
                ok, frame = cap.read()
                img = frame if ok else img
            cap.release()
            if img is None:
                raise RuntimeError("no camera found (Pi camera or USB webcam)")
        if img is not None:
            import cv2
            rot = {90: cv2.ROTATE_90_CLOCKWISE, 180: cv2.ROTATE_180, 270: cv2.ROTATE_90_COUNTERCLOCKWISE}
            if self.rotate in rot:
                img = cv2.rotate(img, rot[self.rotate])
            cv2.imwrite(str(path), img, [cv2.IMWRITE_JPEG_QUALITY, 92])


# ------------------------------------------------------------------ LEDs
class Leds:
    def __init__(self, cfg):
        self.g = self.r = None
        if cfg["leds"]:
            from gpiozero import LED
            self.g, self.r = LED(cfg["green_pin"]), LED(cfg["red_pin"])

    def show(self, verdict):
        if self.g is None:
            return
        self.g.value = verdict == "HEALTHY"
        self.r.value = verdict == "NOT HEALTHY"

    def blink_error(self):
        if self.r is not None:
            self.g.off()
            self.r.blink(0.2, 0.2, n=5)


# ------------------------------------------------------------------ upload
def poll_command(cfg):
    """Ask the website whether someone pressed "Take photo now". Returns the request id or 0."""
    for url in list(cfg["servers"]):
        try:
            r = requests.get(url + "/pi/command", params={"device": cfg["device"]},
                             headers={"X-Aqua-Key": cfg["token"]}, timeout=(2, 4))
        except requests.RequestException:
            continue
        if r.ok:
            if url != cfg["servers"][0]:
                cfg["servers"].remove(url)
                cfg["servers"].insert(0, url)
            j = r.json()
            return int(j.get("id", 0)) if j.get("capture") else 0
        return 0
    return 0


def upload(cfg, path, request_id=0):
    last_err = None
    for url in list(cfg["servers"]):
        try:
            with open(path, "rb") as f:
                r = requests.post(url + "/pi/upload",
                                  files={"image": (path.name, f, "image/jpeg")},
                                  data={"device": cfg["device"], "request_id": str(request_id)},
                                  headers={"X-Aqua-Key": cfg["token"]}, timeout=(5, 120))
        except requests.RequestException as e:
            last_err = e
            continue
        if r.status_code == 401:
            raise PermissionError("the PC refused the token - copy C:\\Aquaculture\\pi_token.txt into config.ini")
        r.raise_for_status()
        if url != cfg["servers"][0]:  # remember the address that worked
            cfg["servers"].remove(url)
            cfg["servers"].insert(0, url)
        return r.json()
    raise last_err or RuntimeError("no server_url in config.ini")


def flush_queue(cfg, leds):
    """Send every waiting photo, oldest first. Returns the last result or None."""
    last = None
    for p in sorted(QUEUE.glob("*.jpg")):
        m = re.search(r"_r(\d+)$", p.stem)  # photo asked for with the website button
        try:
            res = upload(cfg, p, int(m.group(1)) if m else 0)
        except PermissionError as e:
            log.error("%s", e)
            leds.blink_error()
            break
        except Exception as e:
            log.warning("PC not reachable (%s) - %d photo(s) waiting, will retry",
                        e.__class__.__name__, len(list(QUEUE.glob('*.jpg'))))
            leds.blink_error()
            break
        p.unlink()  # the copy in ~/aqua/captures is kept
        last = res
        n = res.get("n_shrimp")
        log.info("%s -> %s (%s, %.0f%% sure)%s", p.name, res.get("verdict"), res.get("top_class"),
                 100 * (res.get("confidence") or 0),
                 f", {n} shrimp, {res.get('n_sick')} sick" if n is not None else "")
        leds.show(res.get("verdict"))
    return last


def take_photo(cam, src_file=None, request_id=0):
    now = dt.datetime.now()
    day = CAPTURES / now.strftime("%Y-%m-%d")
    day.mkdir(parents=True, exist_ok=True)
    path = day / f"{now.strftime('%H%M%S')}.jpg"
    if src_file:
        shutil.copyfile(src_file, path)
    else:
        cam.capture(path)
    tag = f"_r{request_id}" if request_id else ""
    shutil.copyfile(path, QUEUE / f"{now.strftime('%Y%m%d_%H%M%S')}{tag}.jpg")
    log.info("photo saved: %s", path)
    return path


# ------------------------------------------------------------------ main
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", default=str(HERE / "config.ini"))
    ap.add_argument("--once", action="store_true", help="take one photo, send it, exit")
    ap.add_argument("--interval", type=int, help="seconds between photos (overrides config.ini)")
    ap.add_argument("--file", help="send this existing photo instead of using the camera")
    a = ap.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s", datefmt="%H:%M:%S")
    cfg = load_config(a.config)
    if a.interval:
        cfg["interval"] = a.interval
    CAPTURES.mkdir(parents=True, exist_ok=True)
    QUEUE.mkdir(parents=True, exist_ok=True)
    leds = Leds(cfg)
    log.info("Sending photos to %s as '%s'", " or ".join(cfg["servers"]), cfg["device"])

    if a.once:
        cam = None if a.file else Camera(cfg["size"], cfg["rotate"])
        take_photo(cam, a.file)
        res = flush_queue(cfg, leds)
        sys.exit(0 if res else 1)

    cam = Camera(cfg["size"], cfg["rotate"])
    trigger = threading.Event()
    if cfg["button"]:
        from gpiozero import Button
        btn = Button(cfg["button_pin"], pull_up=True, bounce_time=0.1)
        btn.when_pressed = trigger.set
        log.info("Push button on GPIO%d is active", cfg["button_pin"])
    log.info("Taking a photo every %d s; checking the website's 'Take photo now' button every %d s",
             cfg["interval"], POLL_SECONDS)
    next_shot = time.time()
    last_flush = 0.0
    while True:
        wait = max(0.0, next_shot - time.time())
        pressed = trigger.wait(timeout=min(wait, POLL_SECONDS))
        req = 0 if pressed else poll_command(cfg)
        due = time.time() >= next_shot
        if pressed or req or due:
            trigger.clear()
            if due and not (pressed or req):
                next_shot = time.time() + cfg["interval"]
            why = "website button" if req else "push button" if pressed else "schedule"
            log.info("taking photo (%s)", why)
            try:
                take_photo(cam, request_id=req)
            except Exception as e:
                log.error("camera error: %s", e)
                leds.blink_error()
            flush_queue(cfg, leds)
            last_flush = time.time()
        elif time.time() - last_flush >= 60:
            flush_queue(cfg, leds)  # retry photos that are waiting for the PC
            last_flush = time.time()


if __name__ == "__main__":
    main()
