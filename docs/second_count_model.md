# Online models (optional "second shrimp count")

These files were downloaded on 2026-12-18 from Ultralytics' official model releases. They are used
only for the optional **second count** on the website (blue boxes). They never change the health
result. The website's own models stay in `..\models\`.

| File | What it is | Source | Licence |
|---|---|---|---|
| `yoloe-26s-seg.pt` (29.6 MB) | YOLOE-26s open-vocabulary detector, **used** for the second count | https://github.com/ultralytics/assets/releases (docs: https://docs.ultralytics.com/models/yoloe/) | AGPL-3.0 (Ultralytics) |
| `shrimp_text_pe.pt` | the words "shrimp", "prawn" turned into the model's prompt once, so the app needs no text encoder | made here from `yoloe-26s-seg.pt` + `mobileclip2_b.ts` | as above |
| `mobileclip2_b.ts` (242 MB) | text encoder, only needed to re-make `shrimp_text_pe.pt` | Ultralytics assets v8.4.0 | as above |
| `yoloe-26l-seg.pt`, `yolov8l-worldv2.pt` | larger models, downloaded for testing, **not used** (too slow on this PC's CPU) | Ultralytics assets | AGPL-3.0 |

Settings used by the website: prompt "shrimp"/"prawn", confidence 0.05, image size 960.

Test on 64 hand-counted tray photos (mean error in shrimp per photo):
- main count (disease model, what the website always uses): 0.04 on validation, 0.10 on training photos
- second count (YOLOE-26s): 0.83 on validation, 0.53 on training photos, about 0.4 s per photo
- old count model `count_best.pt`: about 1.4

Not used:
- **Hugging Face community models**: `.pt` files from unknown uploaders can run code when loaded.
- **Roboflow Universe shrimp models**: these need a Roboflow account/API key and send photos online.
