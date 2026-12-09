# Module 2: Shrimp Disease Detection

Finds every shrimp on the feeding tray and tells its condition:

| Key | Class | What it looks like |
|---|---|---|
| 1 | `healthy` | no marks |
| 2 | `white_spot` | white dots on the shell |
| 3 | `red_head` | red head |
| 4 | `black_head` | black head |

Example output: `4 shrimps in the tray. Summary: 1 healthy, 1 red head, 1 black head, 1 white spot`

## Pipeline

Python: `C:\Users\Lenovo\Documents\aqua_ai\.venv\Scripts\python.exe` (has ultralytics + CPU PyTorch).
Run every command from this folder.

1. `python scripts/prepare_images.py`: fixes rotation, shrinks `data/real_photos/` into `data/images/` (1600 px). Done.
2. `python scripts/prelabel.py`: the shrimp detector pre-draws a grey box on each shrimp. Done.
3. **Label**: double-click `label.bat` (or `python scripts/label_tool.py`), browser opens at http://localhost:8765.
   Click a box, press 1-4. Draw missing shrimps, delete wrong boxes, press Enter when the photo is complete.
   Saved to `data/labels/*.json` (these are committed to git).
4. `python scripts/train.py --quick`, then `python scripts/train.py`: trains on photos marked done
   (80/20 train/val split), saves `models/shrimp_disease.pt`.
5. `python scripts/predict.py tray.jpg`: prints each shrimp's condition and saves `tray_result.jpg`.

Training starts from the shrimp counting model (`aqua_ai/models/count_best.pt`, YOLO26s), so it already
knows what a shrimp is and only has to learn the diseases. Hue augmentation is off because colour is
what separates the classes.
