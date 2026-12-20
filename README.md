# 🦐 Shrimp Pond Monitor

A simple website for shrimp farmers that checks a pond from photos and videos:

- **Shrimp health check:** upload a photo of the check tray. The website **counts every shrimp**, checks
  each one, and flags **white spot (WSSV), black gill, red head, yellow head**. You get a clear
  **HEALTHY / NOT HEALTHY** card, coloured boxes on each shrimp, a table and advice.
  - **🦐 Real shrimp** tab, for photos of real shrimp in a check tray.
  - **⬆️ Upload photo** tab, for the 3D-printed training shrimp.
  - **Leftover feed** in the tray is marked too (none / a little / a lot).
  - Optional **🤖 Gemini AI double-check**: Google Gemini looks at the same photo. A shrimp is called
    sick only when both agree, and unclear cases are marked "check by eye".
- **🌀 Aerator check:** a short video or photo tells you whether the aerator is running.
- **🦅 Predator alert:** finds birds, snakes, crabs and other animals near the pond.
- **📷 Raspberry Pi camera:** a Pi camera over the tray takes photos automatically or with a button.
  It works with the PC website (PC mode) or as a website running on the Pi itself (standalone).
- **English, తెలుగు and हिन्दी**, dark and light themes, and it works on phones.

> Results are a screening aid. Confirm any disease with a lab test (PCR) or your aquaculture technician
> before treating a pond.

![Home](docs/screenshots/1_home.jpg)

## How the shrimp check works

1. **Find and count:** several shrimp detectors run on the photo and their answers are **blended**.
   A shrimp is kept when the detectors agree, and false boxes (tray rim, ropes, shadows, duplicates) are
   filtered out.
2. **Check each shrimp:** every shrimp is cut out, **zoomed in**, and checked from several views by a
   health model trained on real-shrimp photos.
3. **Double-check (optional):** Google Gemini reviews the photo and each numbered shrimp.
4. Photos that you labelled yourself with the labelling tool show exactly your labels.

For the best results, take the photo **from straight above**, in daylight, with the whole tray visible and
the shrimp spread out so they don't touch.

## Install (Windows)

1. Install **Python 3.12** from python.org (tick "Add Python to PATH").
2. Open PowerShell in this folder and run:

```powershell
python -m venv .venv
.venv\Scripts\pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu
.venv\Scripts\pip install -r requirements.txt
.venv\Scripts\python scripts\setup_second_count.py
```

The last line downloads the extra online shrimp finder into `models_online\`.

## Run

- Double-click **`Start Shrimp Health Check.bat`**, then open **http://127.0.0.1:7861**.
- Phones and the Raspberry Pi on the **same Wi-Fi** use the address printed in the window
  (for example `http://192.168.1.20:7861`).

## Open it from anywhere (online link)

- **Quick link from your PC:** double-click **`Start public link.bat`**. It prints a public `https://…`
  link that opens on any phone or computer while the PC is on. Visitors must log in; the user name and
  password are created on first start in `site_login.txt`. The link changes each time you start it.
  This needs `tools\cloudflared.exe` (Cloudflare's free tunnel program).
- **Permanent link (free) on Hugging Face Spaces:**
  1. Make a free account at huggingface.co and click **New Space**. Pick SDK **Gradio** and hardware
     **CPU basic**.
  2. Double-click **`Make HF Space folder.bat`**. It copies the website and models into `hf_space\`.
  3. Upload everything inside `hf_space\` to the Space (**Files → Add file → Upload files**).
  4. In the Space **Settings → Variables and secrets**, add the secrets you want:
     `GEMINI_API_KEY`, `ROBOFLOW_API_KEY`, and `SITE_PASSWORD` (to require a login).
  5. Your link is `https://huggingface.co/spaces/<your-name>/<space-name>`.

## API keys (optional)

Both keys are optional. The website works without them, using only its offline models.

| Feature | Where to get the key | Put it in |
|---|---|---|
| Gemini AI double-check | aistudio.google.com/apikey | `gemini_key.txt` or env `GEMINI_API_KEY` |
| Roboflow shrimp counter / feed finder | roboflow.com → Settings → API Keys | `roboflow_key.txt` or env `ROBOFLOW_API_KEY` |

Key files, `site_login.txt`, `pi_token.txt` and `.env` are in `.gitignore` and are never uploaded.
Photos checked with Gemini or Roboflow are sent to Google or Roboflow.

## Label your own tray photos

Put photos in a folder named **`Images for testing`** and double-click **`Label photos.bat`**.
Each photo opens with boxes already drawn. Fix them:
- Click a box, then a colour button to set its class: healthy, white spot, red head, black gill,
  yellow head, white spot + black gill, or feed.
- Drag on the photo to draw a new box, and press **Delete** to remove one.

Labels are saved in YOLO format. Then run:

```powershell
.venv\Scripts\python scripts\build_known_photos.py
```

The website will then show your labels for those photos. The same labels can be used to train the
models further (`scripts\prelabel_real_trays.py` helps pre-label large folders).

## Raspberry Pi camera

- **PC mode:** the Pi sends photos to the PC website. See `raspberry_pi/SETUP_GUIDE.md`.
- **Standalone:** the whole website runs on the Pi, with a "📸 Click" button. Copy `pi_standalone\` to
  the SD card and follow `pi_standalone/README_PI.md`.

## Folder layout

| Path | What it is |
|---|---|
| `shrimp_health_app.py` | the website (all tabs) |
| `real_shrimp.py` | real-shrimp counting (blended finders) and health check |
| `gemini_ai.py`, `roboflow_api.py` | optional online AI helpers |
| `ui_extras.py` | languages, themes, opening animation |
| `models/` | shrimp health (3D-printed), shrimp/feed finder, predator models |
| `models_real/` | real-shrimp health model and your labelled photos |
| `scripts/` | aerator check, labelling tool, helper scripts |
| `raspberry_pi/`, `pi_standalone/` | Raspberry Pi camera (PC mode and standalone) |
| `hf_space/` | files for hosting on Hugging Face Spaces |
| `notebooks/`, `docs/` | training notebooks, screenshots and notes |
