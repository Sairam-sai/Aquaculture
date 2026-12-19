"""Section 3: is the aerator running? No training needed.

A running paddle-wheel aerator makes the water move and throws up white foam.
From a short, steady video this measures
  motion = average brightness change between consecutive frames (0-255 scale)
  foam   = share of pixels that are bright and colourless (white water), 0-1
and calls the aerator WORKING if either is above its threshold.

Calibrate once per camera: record one clip with the aerator ON and one with it OFF,
and set each threshold halfway between the two values this prints.

  python aerator_monitoring/aerator.py clip.mp4 [--roi X Y W H]
"""
import argparse

import cv2
import numpy as np

MOTION_THR = 12.0
FOAM_THR = 0.08
N_FRAMES = 60          # about 2 seconds at 30 fps
WORK_WIDTH = 640       # frames are shrunk to this width first; the measures don't depend on size


def analyze_video(path, roi=None, motion_thr=MOTION_THR, foam_thr=FOAM_THR, n_frames=N_FRAMES):
    """roi = (x, y, w, h) as fractions 0-1 of the frame, or None for the whole frame."""
    cap = cv2.VideoCapture(str(path))
    fps = cap.get(cv2.CAP_PROP_FPS) or 0
    prev, diffs, foams, first = None, [], [], None
    while len(foams) < n_frames:
        ok, f = cap.read()
        if not ok:
            break
        h, w = f.shape[:2]
        if w > WORK_WIDTH:
            f = cv2.resize(f, (WORK_WIDTH, round(h * WORK_WIDTH / w)), interpolation=cv2.INTER_AREA)
        if first is None:
            first = f.copy()
        if roi:
            H, W = f.shape[:2]
            x, y, rw, rh = roi
            f = f[int(y * H):int((y + rh) * H), int(x * W):int((x + rw) * W)]
            if f.size == 0:
                raise ValueError("The selected area is empty.")
        g = cv2.GaussianBlur(cv2.cvtColor(f, cv2.COLOR_BGR2GRAY), (5, 5), 0)
        hsv = cv2.cvtColor(f, cv2.COLOR_BGR2HSV)
        foams.append(float(((hsv[..., 1] < 40) & (hsv[..., 2] > 200)).mean()))
        if prev is not None:
            diffs.append(float(cv2.absdiff(g, prev).mean()))
        prev = g
    cap.release()
    if first is None:
        raise ValueError("Could not read the video. Try an .mp4 file.")
    if len(foams) < 2:
        raise ValueError("The video is too short. Record at least 2 seconds.")
    motion = float(np.mean(diffs))
    foam = float(np.mean(foams))
    return {
        "running": motion > motion_thr or foam > foam_thr,
        "motion": round(motion, 2), "motion_thr": motion_thr, "motion_on": motion > motion_thr,
        "foam": round(foam, 3), "foam_thr": foam_thr, "foam_on": foam > foam_thr,
        "frames": len(foams), "seconds": round(len(foams) / fps, 1) if fps else None,
        "first_frame": first,
    }


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    ap.add_argument("--roi", nargs=4, type=float, metavar=("X", "Y", "W", "H"), help="fractions 0-1")
    ap.add_argument("--motion-thr", type=float, default=MOTION_THR)
    ap.add_argument("--foam-thr", type=float, default=FOAM_THR)
    a = ap.parse_args()
    r = analyze_video(a.video, a.roi, a.motion_thr, a.foam_thr)
    r.pop("first_frame")
    print(r)
