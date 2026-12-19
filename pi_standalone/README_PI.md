# Shrimp Health Check on the Raspberry Pi (no PC needed)

The Raspberry Pi runs the whole website by itself. Put the shrimp tray under the camera,
open the website on your phone, press **📸 Click**, and the health result appears.

## First-time setup (once)

1. Put this SD card in the Raspberry Pi. Check the camera cable is connected.
2. Turn on your phone hotspot **"sai"** (with internet). Switch on the Pi and wait 2 minutes.
3. Connect the PC to the same hotspot "sai". Open **PowerShell** and type:

   ```
   ssh sairam@aquapi.local
   ```

   (type your Pi password if it asks)
4. Copy this line, paste it, and press Enter:

   ```
   bash /boot/firmware/aqua_web/install_pi.sh
   ```

   Wait 10–20 minutes. It must end with **DONE. Website is: active**.
5. On your phone or PC (same Wi-Fi), open: **http://aquapi.local:7861**
   (if that does not open, use the address the installer printed, like http://10.x.x.x:7861).

## Every day

1. Switch on the Pi (the website starts by itself in about 1 minute).
2. Open **http://aquapi.local:7861** on your phone.
3. Put the tray under the camera. To aim the camera, open **Live camera view** and tick the box.
4. Press **📸 Click** and read the coloured result card.

All photos and results are saved on the Pi in `~/aqua_web/captures`.

## Options

- **Automatic photo every 10 minutes:** edit `~/.config/systemd/user/aqua-web.service`, add
  `--auto-minutes 10` at the end of the `ExecStart` line, then run
  `systemctl --user daemon-reload && systemctl --user restart aqua-web`.
- **Go back to sending photos to the PC website instead:**
  `systemctl --user disable --now aqua-web && systemctl --user enable --now aqua-camera`
  (only one of the two can use the camera at a time).
- **See what the website is doing:** `journalctl --user -u aqua-web -n 50`

## What is in this folder

| File | What it is |
|---|---|
| `pi_app.py` | starts the website on the Pi and adds the 📸 Click button |
| `shrimp_health_app.py`, `ui_extras.py` | the same website code as on the PC |
| `models/` | the trained models (shrimp health, shrimp count, predators) |
| `scripts/aerator.py` | the aerator check |
| `install_pi.sh` | installs everything on the Pi |
| `requirements_pi.txt` | Python packages for the Pi |
