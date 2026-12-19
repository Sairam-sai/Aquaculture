# 🦐 Shrimp Health Check: pond monitor

A local website for shrimp farmers. It checks **shrimp health** from a tray photo, takes photos with a
**Raspberry Pi camera**, checks whether the **aerator** is running, and warns about **predators**.
It works offline, in **English, తెలుగు and हिन्दी**, with a **dark/light** theme, on a PC or a phone.

![Home page](docs/screenshots/1_home_telugu_light.jpg)

## Sections of the website

| Tab | What it does |
|---|---|
| 🏠 **Home** | 4 big cards (open any section), a 3-step "how to use" guide, and live Pi camera status |
| ⬆️ **Upload photo** | Upload a tray photo. Every shrimp gets a box (**green = healthy, red = sick**), plus an overall **HEALTHY / NOT HEALTHY** card, a table and advice |
| 📷 **Raspberry Pi camera** | Photos sent by the Pi camera are checked automatically. **📸 Take photo now** asks the Pi for a new photo |
| 🌀 **Aerator check** | Upload a short video (or photo) of the aerator. It measures water movement and white foam, and says **RUNNING** or **NOT RUNNING / WEAK** |
| 🦅 **Predator alert** | Upload a pond photo. It finds herons/egrets, cormorants, other birds, dogs, cats, snakes, crabs, frogs, lizards and people, and gives advice |

The top-right buttons switch the language (English / Telugu / Hindi) and the theme (dark / light).
Both are remembered.

## Models (`models/`)

| File | What it detects |
|---|---|
| `shrimp_disease.pt` | shrimp, as `healthy`, `white_spot`, `red_head` or `black_head`. Used for the health result **and** the shrimp count. Trained on 120 labelled tray photos; mAP50 0.965 on 24 unseen test photos |
| `count_best.pt` | shrimp / feed / feces (loaded as a helper detector) |
| `predator_best.pt` | 10 predator classes for the Predator tab |

On 64 hand-counted tray photos, the health model's shrimp count was off by only 0.04 shrimp per photo
on the test photos.

**Optional "second count":** this uses YOLOE-26s, an open-vocabulary model from Ultralytics that finds
"shrimp" with no training. Its count is off by about 0.8 shrimp per photo. It only adds an extra count
in blue and never changes the health result. It is not in this repository (about 270 MB). To turn it on, run
`.venv\Scripts\python.exe scripts\setup_second_count.py` once; a tick box then appears on the Upload and Pi tabs.
See `docs/second_count_model.md`.

## Install on Windows (PC)

Needs Python 3.10 or newer.

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install torch==2.15.0 torchvision==0.29.2 --index-url https://download.pytorch.org/whl/cpu
.venv\Scripts\python.exe -m pip install -r requirements.txt
```

## Run

Double-click **`Start Shrimp Health Check.bat`**, then open **http://127.0.0.1:7861**.
It also listens on the local Wi-Fi (`--lan`), so a phone or the Raspberry Pi can reach it at `http://<PC-IP>:7861`.

```powershell
.venv\Scripts\python.exe shrimp_health_app.py --models models --lan
```

## Raspberry Pi: two ways to use it

### A) Pi camera sends photos to the PC website (`raspberry_pi/`)

The PC runs the website and models. The Pi only takes photos: every 5 minutes, when **Take photo now**
is pressed on the website, or with a push button on GPIO17.

1. Start the PC website once. It creates `pi_token.txt` (a secret key, never share or commit it).
2. Copy `raspberry_pi/config.example.ini` to `raspberry_pi/config.ini`. Set `server_url` to your PC's
   address and `token` to the contents of `pi_token.txt`.
3. Follow `raspberry_pi/SETUP_GUIDE.md` (wiring, SD card and install). In short: copy the folder to the SD
   card, then on the Pi run `bash /boot/firmware/aqua_pi/update_from_sd.sh`.

### B) Pi runs everything by itself, with no PC (`pi_standalone/`)

The Pi runs the whole website and the models. Open `http://aquapi.local:7861` on a phone, put the tray
under the camera and press **📸 Click**: the photo is taken and the health result is shown.

1. Build the SD-card folder: `pi_standalone\build_sd_folder.bat F:\aqua_web` (F: = the SD card's `bootfs` drive).
2. Put the card in the Pi, connect to the internet, and run `bash /boot/firmware/aqua_web/install_pi.sh`
   (10–20 minutes the first time).
3. See `pi_standalone/README_PI.md` for daily use and options (for example, an automatic photo every N minutes).

Only one program can use the camera, so mode B switches off mode A's camera service. The README explains
how to switch back.

## Folder layout

```
shrimp_health_app.py        website + analysis (PC)
ui_extras.py                look & feel: opening animation, languages, dark/light
Start Shrimp Health Check.bat
models/                     trained models (.pt)
scripts/aerator.py          aerator check (motion + foam), also usable from the command line
scripts/setup_second_count.py   optional YOLOE second count
raspberry_pi/               mode A: Pi camera client
pi_standalone/              mode B: the website running on the Pi
notebooks/                  Colab training notebook
docs/screenshots/           screenshots
```

Not in the repository (kept only on the PC): `pi_token.txt`, `raspberry_pi/config.ini`, `captures/`,
`logs/`, `datasets/`, `archive/`, `.venv/`, `models_online/`.

---

⚠️ **Screening aid only**, trained on public images. Confirm any disease with a PCR test or your
aquaculture technician before treating the pond. The aerator check is a simple motion/foam measure:
film from a fixed spot and calibrate once with the aerator on and off.
