# Real-shrimp models (used by the "🦐 Real shrimp" tab)

| File | What it is | Source |
|---|---|---|
| `disease_best.pt` (11 MB) | YOLO26s-cls image classifier, 5 classes: `BG` (black gill), `BG_WSSV`, `Healthy`, `WSSV` (white spot), `YellowHead`. Input 224 px, 40 epochs | Our own Colab run (2026-12-05) on a public real-shrimp disease dataset. Google Drive `aqua_ai_colab/models/disease_best.pt` |

SHA256: `113bc8b1430d94c2e722d66996a3c0cb27d7e24a5f092d8657a7652adcb8b35c`

Colab test set (213 photos): 92% correct. By class: black gill 23/23, white spot 76/81,
healthy 77/82, white spot + black gill 17/22, yellow head 3/5.

The shrimp finder is `../models/count_best.pt` (class `shrimp`), trained on a public real-shrimp
counting dataset. Settings: confidence 0.1, 640 px. Each found shrimp is cut out with 8% margin
and classified.

Checked but not used:
- Hugging Face `Saon110/fish-shrimp-disease-classifier`: needs a Hugging Face login (gated).
- Hugging Face Space `Mohammed-Abdullah/Shrimp-Disease-Classifier`: a pickle `.pt` file from an
  unknown uploader (can run code when loaded).
- YOLOE-26s with the prompt "shrimp": found almost none of the real shrimp in the test photos.
- Roboflow shrimp models: need an account key and send photos online.
