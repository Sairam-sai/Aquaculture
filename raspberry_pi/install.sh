#!/usr/bin/env bash
# One-time setup on the Raspberry Pi:   bash install.sh
# Copies the files to ~/aqua, installs the camera/Python packages (no pip needed)
# and starts the camera service, which also starts by itself at every boot.
set -e
SRC="$(cd "$(dirname "$0")" && pwd)"
U="${SUDO_USER:-$USER}"
H="$(getent passwd "$U" | cut -d: -f6)"
DEST="$H/aqua"

echo "== 1/4 Copying files to $DEST"
mkdir -p "$DEST"
for f in pi_camera_client.py config.ini aqua-camera.service install.sh SETUP_GUIDE.md; do
  if [ -f "$SRC/$f" ] && [ "$SRC" != "$DEST" ]; then cp "$SRC/$f" "$DEST/"; fi
done
sed -i 's/\r$//' "$DEST"/*.py "$DEST"/*.ini "$DEST"/*.service "$DEST"/*.sh   # in case of Windows line endings

echo "== 2/4 Installing packages"
sudo apt-get update
sudo apt-get install -y python3-picamera2 python3-opencv python3-requests python3-gpiozero rpicam-apps

echo "== 3/4 Camera check"
if rpicam-hello --list-cameras 2>&1 | grep -q "^[0-9] :"; then
  rpicam-hello --list-cameras
else
  echo "!! No Pi camera found. Power off, re-seat the ribbon cable (see SETUP_GUIDE.md), then run this again."
  echo "   (A USB webcam will be used if one is plugged in.)"
fi

echo "== 4/4 Installing the aqua-camera service"
sed -e "s#__USER__#$U#g" -e "s#__HOME__#$H#g" "$DEST/aqua-camera.service" | sudo tee /etc/systemd/system/aqua-camera.service >/dev/null
sudo systemctl daemon-reload
sudo systemctl enable aqua-camera.service

if grep -q "<PC_IP>" "$DEST/config.ini"; then echo "!! Edit $DEST/config.ini first (server_url)."; fi
echo
echo "Done. Test one photo now:   python3 $DEST/pi_camera_client.py --once"
echo "Then start automatic mode: sudo systemctl start aqua-camera"
echo "Watch it:                  journalctl -u aqua-camera -f"
