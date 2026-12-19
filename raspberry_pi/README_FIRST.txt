SHRIMP TRAY CAMERA - RASPBERRY PI  (simple steps)
=================================================

What it does
  - The Pi camera photographs the shrimp tray and sends it to the website on the PC.
  - The website checks the shrimp and shows the health result (HEALTHY / NOT HEALTHY).
  - A photo is taken:  1) when you press "Take photo now" on the website,
                       2) automatically every 5 minutes,
                       3) when a push button on GPIO17 is pressed (optional).

Before you start
  - PC: start the website with "Start Shrimp Health Check.bat" (C:\Aquaculture).
  - PC and Pi must be on the SAME Wi-Fi (your phone hotspot "sai").

Steps
  1. Put this SD card back in the Raspberry Pi and switch the Pi on. Wait 2 minutes.
  2. On the PC open PowerShell and log in to the Pi:
         ssh sairam@aquapi.local
  3. Type this one line and press Enter:
         bash /boot/firmware/aqua_pi/update_from_sd.sh
     It must end with:  Done. Camera service is: active
  4. On the PC open  http://127.0.0.1:7861  ->  "Raspberry Pi camera" tab
     -> press "Take photo now". After a few seconds the tray photo and the
     health result appear.

From now on the camera starts by itself every time the Pi is switched on.
You only need step 3 again if these files change.

Files here
  pi_camera_client.py  the camera program
  config.ini           website address + key (do not share the key)
  update_from_sd.sh    installs/updates the camera program on the Pi
  SETUP_GUIDE.md       full guide with wiring
