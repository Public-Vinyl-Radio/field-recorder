# Field Recorder

[![CI](https://github.com/Public-Vinyl-Radio/field-recorder/actions/workflows/ci.yml/badge.svg)](https://github.com/Public-Vinyl-Radio/field-recorder/actions/workflows/ci.yml)

A battery-powered 16-bit / 44.1 kHz stereo WAV recorder built from an original Raspberry Pi Zero W, a Behringer UCA222 USB audio interface, a 0.96" SSD1306 OLED and one to three buttons. See the [build spec](field-recorder-spec.md) for the parts list, wiring and enclosure.

| Folder | Contents |
| --- | --- |
| `recorder/` | Python service: buttons, OLED, level meter and WAV files |
| `web/` | Go web server for playing, downloading and deleting recordings |
| `ansible/`, `systemd/`, `scripts/` | Card preparation, provisioning and deployment |
| [`enclosure/`](enclosure/README.md) | First-draft printable case |

**Status:** recording, the OLED, the REC button and web downloads work on a Pi Zero W with a UCA222. Long recordings, recovery after a power cut and the shutdown button have not been tested on the Pi. The enclosure has not been printed.

The UCA222 takes line-level sources only. The UFO202 named in the original spec should also work, because the recorder looks for the same `CODEC` device name, but it has not been tested.

## Use it

1. Wait for `READY`, then play the loudest part of your source. Turn the source's volume up until the loudest peaks read about -12 to -6 dB. If the screen says `CLIP! TURN DOWN`, lower the source and check again.
2. Tap **REC**. Recording starts when you let go. The screen shows elapsed time, time left, levels and the recent peak. The clipping warning also works while recording.
3. Tap **REC** again, or press **STOP** if fitted, to save. The screen shows the length and how much of the recording clipped.
4. On the same Wi-Fi network, open `http://field-recorder.local` or the address shown at the bottom of the screen.
5. While not recording, hold **REC** for three seconds to shut down. Holding it during a recording does nothing. The optional **PWR** button also shuts down when held, and saves any recording first. Wait for the Pi's green light to go out before unplugging it. Reconnect power to start again.

The meter shows the signal that reaches the recorder. It cannot detect distortion that happens earlier, such as in the source's own output. If a recording sounds distorted while peaks stay below 0 dB, turn the source down and use another way to raise the level.

- **File names.** Recordings are numbered, such as `REC_0007_20261223_211500.wav`. The Pi has no battery-backed clock, so the screen shows `NO CLOCK` and the date is left out until it has reached the internet since starting.
- **Long recordings.** A new file starts every three hours, with no gap.
- **Power loss.** Audio is flushed to the card every five seconds. An unfinished file is repaired at the next start.
- **Unplugged audio interface.** The file is saved, and recording resumes in a new file when the interface returns.
- **Access.** There is no login or encryption. Anyone on the same network can play, download or delete recordings, so use it only on a network you trust and never expose it to the internet.

## Prepare the microSD card

Flash the DietPi **Raspberry Pi 1/Zero (1) ARMv6** image. Remount the boot volume and run this from the project directory on your Mac. Use the volume name shown under `/Volumes` (some DietPi images have no label and appear as `NO NAME`, so keep the quotes) and the public key you use for SSH.

```sh
python3 scripts/prepare_dietpi.py "/Volumes/NO NAME" --ssh-key ~/.ssh/id_ed25519.pub
```

The script prompts for the 2.4 GHz Wi-Fi SSID, WPA passphrase, and a password for local console access. It writes the credentials to the card, so keep the boot files off Git. The defaults are `field-recorder` and Wi-Fi country `US`. Override them with `--hostname` and `--wifi-country`. See the [DietPi images](https://dietpi.com/docs/hardware/#raspberry-pi) and [first-boot automation docs](https://dietpi.com/docs/usage/#how-to-do-an-automatic-base-installation-at-first-boot-dietpi-automation).

Eject the card, boot the Pi on bench power, and let DietPi finish initial setup with internet access. It can reboot during setup. Once the device appears in DHCP, try `ssh root@field-recorder.local`, using the DHCP address if `.local` does not resolve. If the image starts setup on first login, leave that session open until it finishes.

For **Raspberry Pi OS Lite 32-bit**, set the hostname, user, home Wi-Fi and SSH public key in Raspberry Pi Imager instead. Set `ansible_user` in the inventory to that user, and pass `-K` if its `sudo` prompts for a password.

## Provision over SSH

```sh
cp ansible/inventory.ini.example ansible/inventory.ini
# Edit ansible_host if the Pi uses another hostname or if you need its DHCP address.
ansible-playbook -i ansible/inventory.ini ansible/provision.yml
```

The playbook installs ALSA, GPIO and OLED support, enables I2C, makes the `.local` hostname work, and disables onboard Bluetooth and unused services. Everything comes from apt, including `luma.oled`, so `pip` is not needed. Run it a second time to check that a fresh configuration makes no further changes. Then reboot to apply the firmware settings.

```sh
ansible -i ansible/inventory.ini field_recorder -b -m ansible.builtin.reboot
```

## Check the peripherals

Shut down and remove power before wiring. Pin 1 is at the **microSD end** of the header, on the inner row nearest the chips. The pinout is in [section 2 of the spec](field-recorder-spec.md#2-gpio-wiring--pinout).

- **OLED.** Connect VCC to physical pin 1 (3.3 V), not 5 V, because many modules pull the I2C lines up to VCC. Run the playbook with `--tags verify_oled`. It expects address `3c`; pass `-e oled_address=3d` for modules set to the alternate address.
- **UCA222.** Connect it through the OTG adapter to the Pi's inner `USB` port, not `PWR IN`. Run the playbook with `--tags verify_audio`. It captures five seconds in the native format and fails on errors or overruns.
- **Buttons.** On the Pi, run the command below and press each button. Only REC is required. Stop the recorder first with `systemctl stop field-recorder` if it is installed. Exit with `Ctrl+C`.

  ```sh
  python3 -c '
  from signal import pause
  from gpiozero import Button
  buttons = {name: Button(pin) for name, pin in (("REC", 17), ("STOP", 27), ("PWR", 22))}
  for name, button in buttons.items():
      button.when_pressed = lambda name=name: print(name, flush=True)
  pause()'
  ```

Use `--tags verify` to run the OLED and audio checks together. For example:

```sh
ansible-playbook -i ansible/inventory.ini ansible/provision.yml --tags verify
```

## Deploy the recorder

This needs [Go](https://go.dev/dl/) on your Mac. It builds the web server, installs both services and starts them. It stops without changing anything if a recording is in progress.

```sh
ansible-playbook -i ansible/inventory.ini ansible/deploy.yml
```

To see what the recorder is doing, run `journalctl -u field-recorder -f` on the Pi. A line containing `overrun` means some audio was lost.

The recorder keeps the audio interface open, so run `systemctl stop field-recorder` before using `--tags verify_audio` again, and start it afterwards.

## Troubleshoot sound quality

If recordings click or pop, provision again with `-e usb_full_speed=true` and reboot. If that fixes it, change the default in `ansible/provision.yml`, because a later run without the option removes the setting.

## Run the tests

```sh
uv run --no-project --with numpy --with pillow python -m unittest discover -s recorder/tests
(cd web && go test ./...)
```

## License

[MIT](LICENSE)
