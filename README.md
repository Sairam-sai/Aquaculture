# AquaSustain Systems

A website for monitoring a shrimp pond, with four sections:

1. **Shrimp Counting**: detect and count the shrimps
2. **Disease Detection**: detect shrimp diseases
3. **Aerator Monitoring**: check whether the aerators are working
4. **Predator Detection**: detect predators in or around the pond

## Run the website

Double-click `website\run.bat`, then open http://localhost:8000
(or `python website/app.py`; add `--lan` to open it from a phone on the same Wi-Fi).

| Section | How it works | Folder |
|---|---|---|
| 1. Shrimp Counting | YOLO detector (shrimp, feed, feces) from the earlier project. On our tray photos it finds about 70% of the shrimps. | `shrimp_counting/` |
| 2. Disease Detection | YOLO detector trained on our 120 labelled tray photos (mAP50 0.965) | `disease_detection/` |
| 3. Aerator Monitoring | No model: measures water motion and white foam in a short video, with adjustable thresholds | `aerator_monitoring/` |
| 4. Predator Detection | YOLO detector (herons/egrets, cormorants, other birds, dogs, cats, snakes, lizards, frogs, crabs, people) from the earlier project | `predator_detection/` |
