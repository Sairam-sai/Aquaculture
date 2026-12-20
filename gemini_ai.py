"""Optional Google Gemini "second opinion" for the Real shrimp tab.

The photo (with our numbered boxes) is sent to Google's Gemini API, which:
  - counts the shrimp itself,
  - says for each numbered box whether it is really a shrimp and how healthy it looks,
  - points out shrimp our model missed.
Both answers are then combined: the count is taken from where both agree, a shrimp is
"sick" only when both say so, and disagreements are marked "check by eye".

Needs internet and a free Gemini API key from https://aistudio.google.com/apikey , put either
  - in the environment variable GEMINI_API_KEY, or
  - alone in the file  C:\\Aquaculture\\gemini_key.txt  (this file is never uploaded to GitHub).
Optional: GEMINI_MODEL to choose another model.
"""
import base64
import json
import os
from pathlib import Path

import cv2
import requests

ROOT = Path(__file__).resolve().parent
KEY_FILE = ROOT / "gemini_key.txt"
MODELS = [m for m in (os.environ.get("GEMINI_MODEL"), "gemini-3.8-flash", "gemini-3.6-flash",
                      "gemini-flash-latest") if m]
URL = "https://generativelanguage.googleapis.com/v1beta/models/{}:generateContent"
LABELS = ["healthy", "white spot", "black gill", "yellow head", "other disease", "unsure", "not a shrimp"]


def _key():
    k = (os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY") or "").strip()
    if not k and KEY_FILE.exists():
        k = KEY_FILE.read_text(encoding="utf-8").strip()
    return k


def available():
    return bool(_key())


SETUP_MD = ("#### 🤖 Gemini AI is not set up yet\n"
            "1. Open **https://aistudio.google.com/apikey** and sign in with your Google account.\n"
            "2. Click **Create API key** and copy it.\n"
            "3. In the folder **C:\\Aquaculture**, make a new text file named **gemini_key.txt**, paste the key "
            "in it and save.\n"
            "4. Close the website window and start it again (double-click *Start Shrimp Health Check.bat*).\n\n"
            "_The key stays on your PC. The photo is sent to Google only when you press the Gemini button._")


PROMPT = """You are an expert in shrimp aquaculture and shrimp disease.
The photo shows real shrimp (usually in a round check tray at a pond). A computer model has drawn
numbered boxes on what it thinks are shrimp. Look carefully at the whole photo.

1. Count every real shrimp in the photo yourself (ignore ropes, leaves, the tray rim, shadows).
2. For every numbered box, say if it is really one shrimp, and judge its health from what you can see:
   one of: healthy, white spot, black gill, yellow head, other disease, unsure, not a shrimp.
   Use "unsure" when the photo is too small/blurry to judge. Normal pink/orange/red colour of some
   shrimp species is NOT a disease by itself; only call a disease when you can see its signs
   (white spots on the shell, black gills, yellow/pale swollen head).
3. Say how many real shrimp have no box (missed).
Answer only with JSON:
{"count": int, "boxes": [{"n": int, "is_shrimp": bool, "health": str, "reason": str}],
 "missed": int, "overall": "healthy" | "not healthy" | "unsure", "note": str}
Keep each reason under 15 words."""


_CACHE = {}


def ask(vis_rgb, n_boxes, timeout=90):
    """Cached by photo, so the same photo is sent only once."""
    import hashlib
    h = hashlib.sha1(vis_rgb.tobytes()).hexdigest()
    if h not in _CACHE:
        _CACHE[h] = _ask(vis_rgb, n_boxes, timeout)
    return _CACHE[h]


def _ask(vis_rgb, n_boxes, timeout):
    """Sends the annotated photo to Gemini. Returns (answer dict, model name) or raises RuntimeError."""
    key = _key()
    if not key:
        raise RuntimeError("no key")
    h, w = vis_rgb.shape[:2]
    s = min(1.0, 1280 / max(h, w))
    img = cv2.resize(vis_rgb, (round(w * s), round(h * s))) if s < 1 else vis_rgb
    ok, jpg = cv2.imencode(".jpg", cv2.cvtColor(img, cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, 90])
    body = {"contents": [{"parts": [
        {"text": PROMPT + f"\nThere are {n_boxes} numbered boxes."},
        {"inline_data": {"mime_type": "image/jpeg", "data": base64.b64encode(jpg.tobytes()).decode()}}]}],
        "generationConfig": {"temperature": 0, "responseMimeType": "application/json"}}
    last = ""
    tries = [m for m in MODELS for _ in (0, 1)]  # each model twice (Google is sometimes busy)
    for i, model in enumerate(tries):
        try:
            r = requests.post(URL.format(model), json=body, timeout=timeout,
                              headers={"x-goog-api-key": key, "Content-Type": "application/json"})
        except requests.RequestException as e:
            if i < 1:
                continue
            raise RuntimeError(f"Could not reach Google (no internet or too slow): {type(e).__name__}")
        if r.status_code in (500, 503) and i < len(tries) - 1:  # busy: try again / next model
            last = f"Gemini busy ({r.status_code})"
            continue
        if r.status_code == 404:  # model name not offered any more: try the next one
            last = f"model {model} not found"
            continue
        if r.status_code in (400, 401, 403):
            raise RuntimeError("Google refused the key. Check gemini_key.txt (it must contain only the key).")
        if r.status_code == 429:
            raise RuntimeError("Gemini free limit reached for now. Wait a minute and try again.")
        if r.status_code != 200:
            raise RuntimeError(f"Gemini error {r.status_code}")
        try:
            txt = r.json()["candidates"][0]["content"]["parts"][0]["text"]
            ans = json.loads(txt[txt.find("{"): txt.rfind("}") + 1])
        except (KeyError, IndexError, ValueError):
            raise RuntimeError("Gemini gave an answer that could not be read. Try again.")
        return ans, model
    raise RuntimeError(f"No Gemini model available ({last}).")


_OURS = {"Healthy": "healthy", "WSSV": "white spot", "BG": "black gill", "BG_WSSV": "white spot + black gill",
         "YellowHead": "yellow head"}


def combine(info, ans):
    """Combines our result (info from real_shrimp.analyse_real) with Gemini's. Returns (html, markdown)."""
    ours = {p["n"]: p for p in info.get("per_shrimp", [])}
    gem = {int(b.get("n", 0)): b for b in ans.get("boxes", []) if str(b.get("n", "")).isdigit()}
    rows, real, sick, check = [], 0, 0, 0
    for n in sorted(ours):
        p, g = ours[n], gem.get(n, {})
        o_lab = _OURS.get(p["result"], p["result"])
        if p.get("unsure"):
            o_lab = "unsure"
        g_lab = str(g.get("health", "unsure")).lower()
        if g.get("is_shrimp") is False or g_lab == "not a shrimp":
            final = "❌ not a shrimp (not counted)"
        else:
            real += 1
            o_sick = o_lab not in ("healthy", "unsure")
            g_sick = g_lab not in ("healthy", "unsure")
            if o_lab == "healthy" and g_lab in ("healthy", "unsure") or g_lab == "healthy" and o_lab == "unsure":
                final = "✅ healthy"
            elif o_sick and g_sick:
                final = f"⚠️ sick ({g_lab})"
                sick += 1
            elif g_sick and o_lab == "unsure":
                final = f"⚠️ probably sick ({g_lab})"
                sick += 1
            else:
                final = "🟠 check by eye"
                check += 1
        rows.append(f"| {n} | {o_lab} | {g_lab} — {g.get('reason', '')} | {final} |")
    missed = max(0, int(ans.get("missed", 0) or 0))
    g_count = int(ans.get("count", real + missed) or 0)
    count = real + missed
    agree = abs(g_count - count) <= 0
    col = "#16a34a" if sick == 0 and check == 0 else ("#dc2626" if sick else "#d97706")
    word = "HEALTHY" if sick == 0 and check == 0 else ("NOT HEALTHY" if sick else "CHECK BY EYE")
    icon = "✅" if word == "HEALTHY" else ("⚠️" if sick else "🔎")
    html = (f"<div style='border-radius:14px;padding:22px;background:{col};color:white;text-align:center'>"
            f"<div style='font-size:44px'>{icon}</div>"
            f"<div style='font-size:30px;font-weight:700;letter-spacing:1px'>{word}</div>"
            f"<div style='font-size:16px;margin-top:6px'>{count} shrimp counted, {sick} look sick"
            f"{f', {check} need a closer look' if check else ''}.</div>"
            f"<div style='font-size:12px;opacity:.85;margin-top:6px'>🤖 Our model + Gemini AI together</div></div>")
    md = (f"### 🤖 Gemini second opinion\n"
          f"- Our model found **{len(ours)}** boxes; Gemini says **{real}** of them are shrimp"
          f"{f' and **{missed}** shrimp were missed' if missed else ''}.\n"
          f"- Gemini's own count: **{g_count}**" + ("" if agree else " (differs, count by eye to be sure)") + "\n"
          f"- Gemini overall: **{ans.get('overall', '?')}**. {ans.get('note', '')}\n\n"
          "| Shrimp | Our model | Gemini | Together |\n|---|---|---|---|\n" + "\n".join(rows))
    return html, md
