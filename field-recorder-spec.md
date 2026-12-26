# DIY Portable Field Recorder (Pi Zero W + Behringer UFO202)

> **Note (2026-12-26):** This is the original plan. The working build uses a Behringer UCA222, which has no `Phono / Line` switch and takes line-level sources only. One button is enough: tap **REC** to start or stop, and hold it while idle to shut down. **STOP** and **PWR** are optional. See the [README](README.md) for current instructions.

A compact, battery-powered 16-bit / 44.1 kHz stereo WAV field recorder housed in a custom 3D-printed enclosure with physical transport controls and an OLED status display.

---

## 1. Bill of Materials (BOM)

### Core Electronics
* **Microcontroller:** Raspberry Pi Zero W (with pre-soldered or loose 40-pin GPIO header)
* **Audio Interface:** Behringer U-Phono UFO202 (USB 1.1 Class-Compliant, 16-bit / 44.1 kHz)
* **Storage:** 32GB+ MicroSD Card (Class 10 / U1 / A1 rated)
* **Display:** 0.96" I2C OLED Module (128x64 resolution, SSD1306 driver, 3.3V–5V)
* **Controls:** 3x Panel-Mount Momentary Push Buttons (6mm or 7mm thread)
  * *Button 1:* Record / Start
  * *Button 2:* Stop / Save File
  * *Button 3:* Safe Shutdown (Long-press)

### Cables & Power
* **USB Adapter:** Low-profile Micro-USB (Male) to USB-A (Female) OTG adapter (or short right-angle OTG cable)
* **Power Supply:** External 5V USB Power Bank (5,000mAh+ recommended) + short Micro-USB power cable
* **Wiring:** 26–28 AWG silicone-coated stranded wire + Dupont female jumper connectors (or direct solder)

### Enclosure & Hardware
* **Filament:** PETG (preferred over PLA for heat/impact resistance)
* **Fasteners:** 4x M2.5 screws + brass heat-set inserts (for Pi Zero mounting) & 4x M3 screws (for case lid)
* **Optional Mounting:** 1x 1/4"-20 hex nut (for tripod/cold-shoe mounting)

---

## 2. GPIO Wiring & Pinout

All buttons connect between their assigned GPIO pin and any `GND` pin (using internal software pull-up resistors).

| Component | Module Pin | Pi Zero W Physical Pin | BCM GPIO | Notes |
| :--- | :--- | :--- | :--- | :--- |
| **OLED Display** | VCC | Pin 1 | `3.3V` | Power |
| **OLED Display** | GND | Pin 9 | `GND` | Ground |
| **OLED Display** | SDA | Pin 3 | `GPIO 2` | I2C Data |
| **OLED Display** | SCL | Pin 5 | `GPIO 3` | I2C Clock |
| **REC Button** | Leg 1 | Pin 11 | `GPIO 17` | Active Low |
| **STOP Button** | Leg 1 | Pin 13 | `GPIO 27` | Active Low |
| **PWR/OFF Button** | Leg 1 | Pin 15 | `GPIO 22` | Active Low (Hold 3s) |
| **All Buttons** | Leg 2 | Pin 6 / 14 / 20 | `GND` | Shared Ground |

---

## 3. Software Stack & OS Configuration

### Operating System
* **OS:** Raspberry Pi OS Lite (32-bit, Headless / No Desktop GUI)
* **Interfaces Enabled (`raspi-config`):**
  * `I2C` -> Enabled (for OLED)
  * `SSH` -> Enabled (for wireless setup and file transfer)

### Kernel & USB Audio Tweaks
* Edit `/boot/firmware/cmdline.txt` (or `/boot/cmdline.txt`) and append `dwc_otg.speed=1` if any USB 1.1 bus clicking/popping occurs.
* Disable unnecessary background services (`bluetooth`, `triggerhappy`) to minimize CPU interrupts.

### Required Packages
```bash
sudo apt update && sudo apt install -y alsa-utils python3-pip python3-gpiozero python3-pil i2c-tools
pip3 install luma.oled --break-system-packages
```

### Audio Capture Command (Executed via Python `subprocess`)

> **Decision (2026-12-23):** `arecord` now streams raw audio continuously to the recorder service, which shows levels before and during recording and writes the WAV files itself. Packages all come from apt. The command below is the original design.

```bash
arecord -D plughw:CARD=CODEC,DEV=0 -f S16_LE -c 2 -r 44100 /home/pi/recordings/REC_YYYYMMDD_HHMMSS.wav
```
* **Format (`S16_LE`):** Signed 16-bit Little Endian
* **Channels (`-c 2`):** Stereo
* **Sample Rate (`-r 44100`):** 44.1 kHz (~10.1 MB per minute of audio)
* **Termination:** Send `SIGINT` to finalize WAV file headers cleanly without corruption.

---

## 4. 3D Enclosure Design Specs

> **Decision (2026-12-23):** The UFO202 stays outside the case, which holds only the Pi, OLED and buttons. The UFO202 cutouts, internal USB bend clearance and side-by-side layout below no longer apply. The lid uses two M3x10 screws and two hooks. Four M2.5x6 screws hold the Pi and two more hold the OLED clips. All of them thread straight into the plastic, so the heat-set inserts in the parts list are not needed, and the tripod nut is not included yet. See the [enclosure README](enclosure/README.md) for the current design.

### Internal Layout
* **Board Orientation:** Mount Pi Zero W and Behringer UFO202 side-by-side (or stacked if de-cased) on 4mm standoffs.
* **USB Bend Radius:** Leave **35–40 mm** of internal clearance adjacent to the Pi Zero's Micro-USB data port to accommodate the OTG adapter and captive UFO202 cable without mechanical strain.
* **OLED Pocket:** Recess a `27.5 mm x 28.0 mm` (1.2 mm deep) mounting pocket on the underside of the top lid with a `22 mm x 12 mm` viewing window.

### External Cutouts & Access
* **Top Lid:**
  * OLED viewing window
  * 3x `6.2 mm` (or `7.2 mm`) round holes for panel-mount buttons
* **Left / Front Wall (UFO202 Side):**
  * Stereo RCA Left/Right input jacks
  * `3.5 mm` headphone monitoring jack
  * `Phono / Line` selector switch recess
  * `2 mm` light-pipe hole aligned with UFO202 green power LED
* **Right / Rear Wall (Pi Zero Side):**
  * Micro-USB `PWR IN` port cutout (recessed slightly to support cable strain)
  * MicroSD card access slot (flush with exterior wall for tool-free card removal)
* **Bottom Base:**
  * Optional recessed `1/4"-20` hex nut cavity (`11.2 mm` flat-to-flat) for standard camera tripod/rig mounting.

---

## 5. Pre-Recording Checklist
1. Verify UFO202 physical switch is set to **LINE** (unless recording directly from a turntable).
2. Plug headphones into the UFO202 `3.5 mm` jack to verify zero-latency analog input levels.
3. Confirm OLED displays `READY` and available storage time.
4. Press **REC** to begin capture; press **REC** again (or **STOP**, which is optional) before disconnecting power.
