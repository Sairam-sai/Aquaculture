#!/bin/bash
# Copies the shrimp camera files from the SD card (boot partition) to ~/aqua
# and (re)starts the camera as a service that runs by itself after every power-on.
# Run on the Pi:   bash /boot/firmware/aqua_pi/update_from_sd.sh
set -e
SRC=/boot/firmware/aqua_pi
[ -d "$SRC" ] || SRC=/boot/aqua_pi
mkdir -p ~/aqua
cp "$SRC/pi_camera_client.py" ~/aqua/
if [ -f ~/aqua/config.ini ] && ! cmp -s "$SRC/config.ini" ~/aqua/config.ini; then
  cp ~/aqua/config.ini ~/aqua/config.ini.old      # keep your previous settings
fi
cp "$SRC/config.ini" ~/aqua/
mkdir -p ~/.config/systemd/user
cat > ~/.config/systemd/user/aqua-camera.service <<'EOF'
[Unit]
Description=Shrimp tray camera (sends photos to the Shrimp Health Check website)
After=network-online.target

[Service]
ExecStart=/usr/bin/python3 %h/aqua/pi_camera_client.py
Restart=always
RestartSec=10

[Install]
WantedBy=default.target
EOF
systemctl --user daemon-reload
systemctl --user enable aqua-camera
systemctl --user restart aqua-camera
loginctl enable-linger "$USER" 2>/dev/null || true
sleep 3
echo "Done. Camera service is: $(systemctl --user is-active aqua-camera)"
echo "Now open the website on the PC, go to the Raspberry Pi camera tab and press 'Take photo now'."
