# Enclosure

> **Untested draft.** Nothing has been printed yet, and several dimensions are estimates. Print the test pieces before a full case.

A two-part printed case for the Pi Zero W, OLED and three buttons, about 72 x 53 x 35 mm. The USB audio interface stays outside and plugs in through the USB adapter.

- **Rear wall:** one opening for the USB adapter and the power plug.
- **Left wall (looking down, rear wall nearest you):** microSD slot with a finger scoop.
- **Lid:** OLED window and three buttons. Two hooks catch the rear wall and two M3 screws hold the front.

## Build

```sh
cd enclosure
uv run python enclosure.py
```

This writes STL and STEP files to `build/`. It exports nothing if a placeholder part collides with the case or with another part. Open `build/assembly.step` to see everything in position.

All dimensions are in [`params.py`](params.py). Values marked `MEASURE` are estimates, so check them with calipers first. The most important are the two plug bodies, the button thread and depth, and the OLED board, thickness and lit area.

## Print the test pieces first

| File | What to check |
| --- | --- |
| `fit-pi.stl` | Pi mounting holes, screw grip, card removal, and both plugs seated together |
| `fit-lid.stl` and two of `oled-clip.stl` | OLED pocket, window and clips, button holes |
| `fit-screw.stl` | M3 screw grip in a corner post |

The pieces are cut from the real models, so a fix in `params.py` carries into the full case. Lid pieces are already turned outside face down. Print a full draft in PLA to check the lid hooks and wiring, then the final case in PETG.

## Assembly

You need six M2.5x6 and two M3x10 pan-head machine screws, plus thin foam tape. No threaded inserts are used: the screws cut their own thread in the plastic. Drive them slowly, stop when snug, and turn backwards until the thread catches when refitting.

1. Drive each screw into its empty hole once to form the thread.
2. Lay the OLED face down in its pocket with its pins toward the rear wall. Put foam tape under the two clips, then screw them down over the left and right board edges. Do not use longer screws here, because they would push through the lid face.
3. Fit the buttons, wire everything to the Pi, then screw the Pi down.
4. Hook the rear of the lid into the rear wall, lower the front and fit two M3 screws.

If the picture is upside down when the buttons are nearest you, set `OLED_ROTATE=2` in `systemd/field-recorder.service` and deploy again.

The case is 30 mm deep inside to leave room for Dupont plugs. If you solder the wires, reduce `HEADER_Z`, `OLED_PLUG_Z` and `INNER_Z`. Button depth then sets the limit.
