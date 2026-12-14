# 🦐 Shrimp Health Check

A small local website: upload a photo of a shrimp, or a feeding tray with several shrimp, and it tells you which
shrimp are **healthy** and which are **not**.

Every shrimp the model finds gets a box: **green = healthy**, **red = sick**. The page shows an overall
**HEALTHY / NOT HEALTHY** verdict, a table with each shrimp's condition and confidence, and advice for any disease found.

## Classes

The model (`models/shrimp_disease.pt`, a YOLO detector, about 20 MB) knows 4 conditions:

| Class | What it looks like |
|---|---|
| `healthy` | no marks |
| `white_spot` | white dots on the shell |
| `red_head` | red head |
| `black_head` | black head / gills |

It was trained on Google Colab (T4 GPU) on 120 labelled tray photos. On 24 test photos (124 shrimp the model never saw)
it scored mAP50 0.965 overall: healthy 0.92, white_spot 0.95, red_head 1.00, black_head 1.00.

## Install (Windows)

Needs Python 3.10 or newer.

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu
.venv\Scripts\python.exe -m pip install -r requirements.txt
```

## Run

Double-click **`Start Shrimp Health Check.bat`**, or run:

```powershell
.venv\Scripts\python.exe shrimp_health_app.py --models models
```

The website opens at http://127.0.0.1:7861. Keep the window open while you use it.

Options:

- `--port 7862`: use a different port
- `--share`: also create a temporary public https link, for example to open it on your phone

Tips: use a sharp photo in daylight, with the shrimp filling a good part of the picture. If shrimp are missed,
lower the **Shrimp-finding sensitivity** slider.

## Files

| File | Purpose |
|---|---|
| `shrimp_health_app.py` | the website (Gradio + Ultralytics YOLO) |
| `models/shrimp_disease.pt` | trained disease detection model |
| `Start Shrimp Health Check.bat` | double-click launcher |
| `requirements.txt` | Python packages |

The app also accepts a YOLO **classification** model (for example Healthy / WSSV / BG / YellowHead). If you also put a shrimp
detector (`count_best.pt`) in `models/`, it checks every shrimp in a tray photo on its own.

## Disclaimer

This is a screening aid only. Confirm any disease with a PCR test or your aquaculture technician before treating
the pond.
