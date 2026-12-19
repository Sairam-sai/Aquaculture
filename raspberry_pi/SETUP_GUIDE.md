# Raspberry Pi tray camera → Shrimp Health Check: setup guide

**How it works:** the Raspberry Pi takes a photo of the shrimp tray every few minutes (or when you
press a button) and sends it over Wi-Fi to the Shrimp Health Check website on your PC. The PC runs
the AI model. The result appears in the website's **📷 Raspberry Pi camera** tab, the same green/red
report you get when you upload a photo yourself.

```
 [Camera] --ribbon--> [Raspberry Pi] ~~~ Wi-Fi ~~~> [PC: Shrimp Health Check :7861] --> browser / phone
```

---

## 1. Parts you need

| Part | Notes |
|---|---|
| Raspberry Pi 4 (2 GB or more) or Raspberry Pi 5 | A Pi 3B+ also works, because the Pi only takes photos |
| Official power supply | Pi 4: 5V 3A USB-C. Pi 5: 5V 5A (27 W) USB-C |
| microSD card, 16 GB or more | You have a 32 GB one (drive F:) |
| Raspberry Pi Camera Module 3 (or v2 / HQ camera) | Camera Module 3 *Wide* fits a whole tray at a shorter height |
| Camera ribbon cable | **Pi 4:** the 15-pin cable that comes with the camera. **Pi 5:** a *Raspberry Pi 5 camera cable* (22-pin to 15-pin), 200 mm or 300 mm |
| Stand / clamp / arm | Holds the camera 30–40 cm above the tray, pointing straight down |
| White LED light (optional) | Even light without glare |
| Push button, 2 LEDs, two 330 Ω resistors, jumper wires (optional) | Section 5 |
| Same Wi-Fi network as the PC | The Pi and the PC must be on the same router |

## 2. Write Raspberry Pi OS to the SD card (on the PC)

1. On the PC, install **Raspberry Pi Imager** from <https://www.raspberrypi.com/software/>.
2. Put the SD card in the PC (it shows up as **F:**).
3. In Imager choose:
   - **Device:** your Raspberry Pi model
   - **Operating system:** *Raspberry Pi OS (64-bit)*. The Lite version is fine too, since no screen is needed.
   - **Storage:** the 32 GB card. ⚠️ Double-check the size; this erases the card.
4. When Imager offers **OS customisation** (or *Edit settings*), fill in:
   - **Hostname:** `aquapi`
   - **Username and password:** choose your own and write them down
   - **Wi-Fi:** the *same* network name (SSID) and password your PC uses, and your **Wi-Fi country**
   - **Locale:** your time zone (so photo times are right)
   - **Services tab:** ✅ **Enable SSH**, with *Use password authentication*
5. Click **Write** and wait for *Write successful*.
6. Take the card out and put it back in. Windows shows a small drive called **bootfs** (usually F:).
   **If Windows says "You need to format the disk…", click Cancel.** That is the Linux part of the card,
   and formatting it would erase the OS.

## 3. Copy the camera files onto the card (on the PC)

Double-click **`C:\Aquaculture\raspberry_pi\copy_to_sd.bat`**. It checks that F: is the Pi boot
drive and copies the files into **`F:\aqua_pi\`**. If the card got another letter, run
`copy_to_sd.bat G` (with that letter). Then eject the card safely.

The file `config.ini` should contain your PC's address (`http://YOUR-PC-IP:7861`) and the secret
key that lets the Pi send photos (a copy of `C:\Aquaculture\pi_token.txt`).

## 4. Connect the camera (Pi switched OFF and unplugged)

1. Find the camera connector:
   - **Pi 4:** the long thin connector marked **CAMERA**, between the HDMI ports and the audio jack.
   - **Pi 5:** one of the two small connectors marked **CAM/DISP 0** or **CAM/DISP 1** (use **CAM/DISP 0**).
     The Pi 5 connectors are narrower (22-pin), so you need the Pi 5 camera cable. Its **narrow end**
     goes into the Pi and its **wide end** into the camera.
2. **Open the latch:** with a fingernail, gently pull the dark plastic latch up (Pi 4) or flip it up (Pi 5) by about 1–2 mm. Don't pull it off.
3. **Insert the cable straight and fully**, with the shiny metal contacts facing the connector's metal pins:
   - **Pi 4:** contacts face the **HDMI ports**, and the blue strip faces the audio jack / USB side.
   - **Pi 5:** contacts face the connector's pins, and the coloured stiffener faces the latch.
4. **Close the latch** by pressing it back down. Pull the cable very gently; it should not move.
5. Do the same at the camera end. On the camera board the contacts face the board, and the blue strip faces away from it.
   Peel the protective film off the lens if there is one.
6. If the camera is not found later (step 7), power off, turn the cable over at the end you're unsure of, and try again.
   A reversed cable does no harm. Never plug or unplug it with the power on.

## 5. Optional: push button and status LEDs

Pin numbers are the **physical pin numbers** on the 40-pin header (pin 1 is the corner pin nearest the SD card end, marked with a square pad).

| What | Pi pin (physical) | GPIO name | Wire to |
|---|---|---|---|
| Push button, leg 1 | **11** | GPIO17 | button |
| Push button, leg 2 | **9** | GND | button |
| Green LED (healthy) | **13** | GPIO27 | 330 Ω resistor → LED long leg (+); LED short leg (−) → GND |
| Red LED (sick) | **15** | GPIO22 | 330 Ω resistor → LED long leg (+); LED short leg (−) → GND |
| LED ground | **14** (or 20) | GND | both LED short legs |

Then set `button_enabled = true` and/or `leds_enabled = true` in `~/aqua/config.ini` (step 7) and run
`sudo systemctl restart aqua-camera`. Pressing the button takes and sends a photo at once. After each
result, the green LED means healthy and the red LED means sick. Red blinking means the PC could not be reached.

## 6. Mount the camera over the tray

- Hold the camera **30–40 cm above the tray, lens pointing straight down**, so the whole tray fills the photo.
  The Camera Module 3 Wide needs less height.
- Use **even, soft light**, such as daylight in shade or a white LED panel to the side. Avoid direct sun and
  reflections on wet shrimp or water; a little water in the tray is fine, but shiny glare hides white spots.
- A plain, light-coloured tray works best. Keep the shrimp apart from each other where possible.
- Keep the Pi out of water splash and direct sun. A case is recommended.

## 7. First start and installation (on the Pi, from the PC)

1. Put the SD card in the Pi and connect power. Wait **2–3 minutes** the first time.
2. On the PC, open **PowerShell** and log in to the Pi (type `yes` the first time, then your Pi password):
   ```
   ssh <your-username>@aquapi.local
   ```
3. On the Pi, copy the files from the boot partition and run the installer:
   ```
   cp -r /boot/firmware/aqua_pi ~/aqua_pi
   bash ~/aqua_pi/install.sh
   ```
   This installs the camera and Python packages (about 3–10 min), copies everything to `~/aqua`,
   checks the camera and sets up the **aqua-camera** service.
4. Test the camera on its own:
   ```
   rpicam-hello --list-cameras
   rpicam-still -o ~/test.jpg
   ```
   The first command should list a camera (e.g. *imx708*). The second saves a photo.
5. Make sure the website is running on the PC (**Start Shrimp Health Check.bat**), then on the Pi:
   ```
   python3 ~/aqua/pi_camera_client.py --once
   ```
   You should see a line like `-> HEALTHY (healthy, 88% sure), 6 shrimp, 0 sick`.
6. Start automatic mode. It also starts by itself at every power-on:
   ```
   sudo systemctl start aqua-camera
   journalctl -u aqua-camera -f        # watch it (Ctrl+C to stop watching)
   ```
   To change the time between photos, edit `~/aqua/config.ini` (`interval = 300` seconds) with
   `nano ~/aqua/config.ini`, then run `sudo systemctl restart aqua-camera`.

## 8. See the results on the website

On the PC, open <http://127.0.0.1:7861> and click **📷 Raspberry Pi camera**. Press
**📸 Take photo now** to make the Pi take a photo at once. The result appears after about 2–5 seconds.
A green dot means the camera is online. If the Pi doesn't answer within 30 seconds, the tab tells you to check
that it is on and connected to the Wi-Fi. The tab refreshes by itself and shows:
- the big ✅ HEALTHY / ⚠️ NOT HEALTHY card for the latest photo
- the photo with a green box on each healthy shrimp and a red box on each sick one
- a table of every shrimp and advice for any disease found
- the last 12 photos

From a phone on the same Wi-Fi, open `http://YOUR-PC-IP:7861`.
All photos and results are saved on the PC in `C:\Aquaculture\captures\<date>\`, and on the Pi in `~/aqua/captures/`.

## 9. Troubleshooting

| Problem | Fix |
|---|---|
| `rpicam-hello --list-cameras` says *No cameras available* | Power off; re-seat the ribbon at both ends, with the latches fully closed and the contacts the right way (step 4); try flipping it. On a Pi 5, check that you used the 22-pin cable in CAM/DISP 0. Then `sudo reboot`. |
| `ssh aquapi.local` can't find the Pi | Wait 3 minutes after power-on. Check the Wi-Fi name and password set in Imager. Find the Pi's IP in your router's device list and use `ssh <user>@<that-ip>`. |
| Client says *PC not reachable* | 1) Is the website running on the PC (the black window from **Start Shrimp Health Check.bat** is open)? 2) Is the PC on the same Wi-Fi? 3) On the PC, has the address changed? Run `ipconfig` and compare the IPv4 address with `server_url` in `~/aqua/config.ini`. 4) Firewall: if Windows asks whether Python may accept connections, tick **Private networks** (and **Public** if your Wi-Fi is set as Public) and click **Allow**. Photos taken meanwhile wait in `~/aqua/queue` and are sent once the PC is back. |
| The PC's IP keeps changing | In your router's settings, give the PC a **DHCP reservation** (a fixed IP), or put the new IP in `config.ini`. |
| *the PC refused the token* | The `token` in `~/aqua/config.ini` must match `C:\Aquaculture\pi_token.txt` on the PC. |
| Slow uploads or timeouts on weak Wi-Fi | Move the router or Pi closer. Lower `resolution` to `1920x1080` in config.ini, or use a longer `interval`. |
| Photo is sideways or upside down | Set `rotate = 90`, `180` or `270` in config.ini. |
| Results say "model is not sure" / NO SHRIMP FOUND | Lower the camera, add even light, remove glare, and make sure the tray fills the photo. |
| Stop the camera | `sudo systemctl stop aqua-camera` (and `sudo systemctl disable aqua-camera` to stop starting at boot). |
