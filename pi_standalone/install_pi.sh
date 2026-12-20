#!/bin/bash
# Installs the Shrimp Health Check website ON the Raspberry Pi (no PC needed).
# Run on the Pi, as your normal user (not with sudo):
#     bash /boot/firmware/aqua_web/install_pi.sh
# Needs internet the first time (10-20 minutes). Safe to run again to update.
set -e
SRC=/boot/firmware/aqua_web
[ -d "$SRC" ] || SRC=/boot/aqua_web
APP=~/aqua_web
echo "== 1/5 Copying the website from the SD card to $APP"
mkdir -p "$APP/models" "$APP/models_real" "$APP/scripts" "$APP/captures"
cp "$SRC"/pi_app.py "$SRC"/shrimp_health_app.py "$SRC"/ui_extras.py "$SRC"/real_shrimp.py "$SRC"/gemini_ai.py "$SRC"/roboflow_api.py "$SRC"/requirements_pi.txt "$APP"/
cp "$SRC"/scripts/aerator.py "$APP/scripts/"
cp "$SRC"/models/*.pt "$APP/models/"
cp "$SRC"/models_real/*.pt "$APP/models_real/" 2>/dev/null || true
mkdir -p "$APP/models_online"; cp "$SRC"/models_online/*.pt "$APP/models_online/" 2>/dev/null || true

echo "== 2/5 Checking system packages (camera)"
if ! /usr/bin/python3 -c "import picamera2" 2>/dev/null; then
  echo "   picamera2 is missing -> installing it (type your Pi password if asked)"
  sudo apt-get update && sudo apt-get install -y python3-picamera2
fi

echo "== 3/5 Making a Python environment that can also use the camera library"
[ -d "$APP/.venv" ] || /usr/bin/python3 -m venv --system-site-packages "$APP/.venv"
PY="$APP/.venv/bin/python"
"$PY" -m pip install --upgrade pip wheel
# keep the same numpy as the system, so the camera library keeps working
SYSNP=$(/usr/bin/python3 -c "import numpy; print(numpy.__version__)" 2>/dev/null || true)
CONS="$APP/constraints.txt"; : > "$CONS"
[ -n "$SYSNP" ] && echo "numpy==$SYSNP" > "$CONS"

echo "== 4/5 Installing torch (CPU), ultralytics and gradio - this is the slow part"
"$PY" -m pip install -c "$CONS" torch==2.15.0 torchvision==0.29.2 --index-url https://download.pytorch.org/whl/cpu \
  || "$PY" -m pip install -c "$CONS" torch torchvision --index-url https://download.pytorch.org/whl/cpu
"$PY" -m pip install -c "$CONS" -r "$APP/requirements_pi.txt"
"$PY" -c "import torch, ultralytics, gradio, cv2; print('   ok: torch', torch.__version__, '| ultralytics', ultralytics.__version__, '| gradio', gradio.__version__)"

echo "== 5/5 Starting the website automatically at every power-on"
mkdir -p ~/.config/systemd/user
cat > ~/.config/systemd/user/aqua-web.service <<'EOF'
[Unit]
Description=Shrimp Health Check website on the Raspberry Pi
After=network-online.target

[Service]
WorkingDirectory=%h/aqua_web
ExecStart=%h/aqua_web/.venv/bin/python %h/aqua_web/pi_app.py --port 7861
Restart=always
RestartSec=10

[Install]
WantedBy=default.target
EOF
# only one program can use the camera: switch off the old "send photos to the PC" program
if systemctl --user list-unit-files aqua-camera.service >/dev/null 2>&1; then
  systemctl --user disable --now aqua-camera 2>/dev/null || true
  echo "   (the old PC-camera program 'aqua-camera' was switched off)"
fi
systemctl --user daemon-reload
systemctl --user enable aqua-web
systemctl --user restart aqua-web
loginctl enable-linger "$USER" 2>/dev/null || true
echo "   waiting for the website to start (the first start takes about a minute)..."
for i in $(seq 1 90); do
  curl -s -o /dev/null http://127.0.0.1:7861 && break
  sleep 2
done
IP=$(hostname -I | awk '{print $1}')
echo
echo "DONE. Website is: $(systemctl --user is-active aqua-web)"
echo "Open on a phone or PC on the same Wi-Fi:   http://$(hostname).local:7861   or   http://$IP:7861"
