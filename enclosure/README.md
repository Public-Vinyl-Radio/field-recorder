# Enclosure

> The full case has been printed and assembled with the parts listed here. OLED modules, buttons and printers vary, so print the test pieces before a full case.

A two-part printed case for the Pi Zero W, OLED and one 12 mm tactile button, about 72 x 53 x 35 mm. The USB audio interface stays outside and plugs in through the USB adapter.

- **Rear wall:** one opening for the USB adapter and the power plug.
- **Left wall (looking down, rear wall nearest you):** microSD slot with a finger scoop.
- **Lid:** OLED window and a hole for the button's plunger. Two hooks catch the rear wall and two M3 screws hold the front.
- **Floor:** two screw holes underneath for a clip that holds the UCA222.

## Build

```sh
cd enclosure
uv run python enclosure.py
```

This writes STL and STEP files to `build/`. It exports nothing if a placeholder part collides with the case or with another part. Open `build/assembly.step` to see everything in position.

All dimensions are in [`params.py`](params.py). Values marked `MEASURE` are estimates, so check them with calipers first. The most important are the plug length on the OLED and the header height.

## Print the test pieces first

| File | What to check |
| --- | --- |
| `fit-pi.stl` | Pi mounting holes, screw grip, card removal, and both plugs seated together |
| `fit-lid.stl` and two of `oled-clip.stl` | OLED glass recess, window and clips; button holder with `button-bar.stl` |
| `fit-screw.stl` | M3 screw grip in a corner post |

The pieces are cut from the real models, so a fix in `params.py` carries into the full case. Lid pieces are already turned outside face down. Print a full draft in PLA to check the lid hooks and wiring, then the final case in PETG.

## Assembly

You need eight M3x6 (Pi, OLED clips and button bar) and two M3x10 (lid) pan-head machine screws, plus thin foam tape. The UCA222 clip needs two M3x6 flat-head screws. No threaded inserts are used: the screws cut their own thread in the plastic. Drive them slowly, stop when snug, and turn backwards until the thread catches when refitting.

1. Drive each screw into its empty hole once to form the thread.
2. Lower the OLED face down with its pins toward the rear wall, so the glass drops into its recess and the board corners rest on the lid. Fit a clip on each side with its small lip on the board edge and its heel on the lid, then tighten each screw just until the board stops moving. Do not use longer screws here, because they would push through the lid face.
3. Solder wires to two diagonal legs of the button. Push the button into its holder, plunger through the lid and legs toward the front and rear walls. Put foam tape on the bar and screw it across the back, between the legs.
4. Wire everything to the Pi, then screw the Pi down. M3 is a snug fit in the Pi's holes, so do not force it. Do not use screws longer than 6 mm here.
5. Screw the UCA222 clip to the underside, if used.
6. Hook the rear of the lid into the rear wall, lower the front and fit two M3 screws.

If the picture is upside down when the button is nearest you, set `OLED_ROTATE=2` in `systemd/field-recorder.service` and deploy again.

The case is 30 mm deep inside to leave room for Dupont plugs. If you solder the wires, reduce `HEADER_Z`, `OLED_PLUG_Z` and `INNER_Z`.
