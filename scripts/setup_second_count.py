"""Optional: set up the "second shrimp count" (YOLOE-26s open-vocabulary model from Ultralytics).

Downloads yoloe-26s-seg.pt (~30 MB) and the text encoder (~240 MB) into models_online/,
then saves the prompt "shrimp"/"prawn" as models_online/shrimp_text_pe.pt.
After this, the website shows the tick box "Also show a second shrimp count".

    .venv\\Scripts\\python.exe scripts\\setup_second_count.py
"""
import os
from pathlib import Path

import torch
from ultralytics import YOLO

out = Path(__file__).resolve().parent.parent / "models_online"
out.mkdir(exist_ok=True)
os.chdir(out)  # Ultralytics downloads the weights into the current folder
m = YOLO("yoloe-26s-seg.pt")
pe = m.get_text_pe(["shrimp", "prawn"])
torch.save(pe, "shrimp_text_pe.pt")
print("Ready:", out / "yoloe-26s-seg.pt", "and", out / "shrimp_text_pe.pt")
