#!/usr/bin/env python3
"""Build the enclosure, check it against placeholder parts, and export it."""

from itertools import combinations
from pathlib import Path

from build123d import (
    Align, Axis, Box, Compound, Cylinder, Pos, Rot, export_step, export_stl, fillet,
)

from params import *

BUILD = Path(__file__).parent / "build"
CORNER = (Align.MIN, Align.MIN, Align.MIN)
ON_BASE = (Align.CENTER, Align.CENTER, Align.MIN)
FROM_TOP = (Align.CENTER, Align.CENTER, Align.MAX)

BOARD_Z = STANDOFF_Z + PI_T  # top face of the Pi
PI_HOLES = [
    (PI_LEFT_GAP + x, PI_REAR_GAP + y)
    for x in (PI_HOLE_INSET, PI_X - PI_HOLE_INSET)
    for y in (PI_HOLE_INSET, PI_Y - PI_HOLE_INSET)
]
CLIP_TOP = INNER_Z + OLED_POCKET_Z - OLED_BOARD_Z - CLIP_FOAM_Z
POSTS = [(POST / 2, INNER_Y - POST / 2), (INNER_X - POST / 2, INNER_Y - POST / 2)]


def span(x0, x1, y0, y1, z0, z1):
    """Box between two opposite corners."""
    return Pos(x0, y0, z0) * Box(x1 - x0, y1 - y0, z1 - z0, align=CORNER)


def outer(z0, z1):
    block = span(-WALL, INNER_X + WALL, -WALL, INNER_Y + WALL, z0, z1)
    return fillet(block.edges().filter_by(Axis.Z), CORNER_RADIUS)


def hole(x, y, top, diameter, depth):
    return Pos(x, y, top) * Cylinder(diameter / 2, depth, align=FROM_TOP)


def make_base():
    base = outer(-FLOOR, INNER_Z) - span(0, INNER_X, 0, INNER_Y, 0, INNER_Z)

    for x, y in PI_HOLES:
        base += Pos(x, y, 0) * Cylinder(STANDOFF_D / 2, STANDOFF_Z, align=ON_BASE)
        base -= hole(x, y, STANDOFF_Z, M25_HOLE_D, M25_HOLE_DEPTH)
    for x, y in POSTS:
        base += Pos(x, y, 0) * Box(POST, POST, INNER_Z, align=ON_BASE)
        base -= hole(x, y, INNER_Z, M3_HOLE_D, M3_HOLE_DEPTH)

    # The two ports are too close together for a printable rib between them.
    port_z = BOARD_Z + MICRO_USB_Z
    base -= span(
        PI_LEFT_GAP + PI_USB_X - PLUG_X / 2, PI_LEFT_GAP + PI_PWR_X + PLUG_X / 2,
        -WALL, 0, port_z - PLUG_Z / 2, port_z + PLUG_Z / 2,
    )

    sd_y, sd_z = PI_REAR_GAP + PI_SD_Y, BOARD_Z + SD_Z
    base -= Pos(-WALL / 2, sd_y, sd_z) * Box(WALL, SD_SLOT_Y, SD_SLOT_Z)
    scoop = Rot(0, 90, 0) * Cylinder(SD_SCOOP_D / 2, SD_SCOOP_DEPTH)
    scoop &= Box(SD_SCOOP_DEPTH, SD_SCOOP_D, 9)
    base -= Pos(-WALL + SD_SCOOP_DEPTH / 2, sd_y, sd_z) * scoop

    nub_top = INNER_Z - HOOK_DROP + HOOK_NUB_Z
    for x in HOOK_X:
        half = HOOK_WIDTH / 2 + FIT
        base -= span(
            x - half, x + half, -HOOK_NUB_Y - FIT, 0,
            INNER_Z - HOOK_DROP - FIT, nub_top + FIT,
        )
    return base


def make_lid():
    lid = outer(INNER_Z, INNER_Z + LID)
    top = INNER_Z + LID

    x_oled, y_oled = OLED_CENTER
    lid -= Pos(x_oled, y_oled, INNER_Z) * Box(OLED_POCKET_X, OLED_POCKET_Y, OLED_POCKET_Z, align=ON_BASE)
    lid -= Pos(x_oled, y_oled + OLED_WINDOW_OFFSET_Y, INNER_Z) * Box(
        OLED_WINDOW_X, OLED_WINDOW_Y, LID, align=ON_BASE
    )
    for x in BUTTON_X:
        lid -= hole(x, BUTTON_Y, top, BUTTON_HOLE_D, LID)
    for x, y in POSTS:
        lid -= hole(x, y, top, M3_CLEARANCE_D, LID)

    for side in (-1, 1):
        post_x = x_oled + side * CLIP_POST_OFFSET_X
        lid += Pos(post_x, y_oled, CLIP_TOP) * Cylinder(
            CLIP_POST_D / 2, INNER_Z - CLIP_TOP, align=ON_BASE
        )
        lid -= Pos(post_x, y_oled, CLIP_TOP) * Cylinder(
            M25_HOLE_D / 2, CLIP_HOLE_DEPTH, align=ON_BASE
        )

    for x in HOOK_X:
        x0, x1, bottom = x - HOOK_WIDTH / 2, x + HOOK_WIDTH / 2, INNER_Z - HOOK_DROP
        lid += span(x0, x1, FIT, FIT + HOOK_THICKNESS, bottom, INNER_Z)
        lid += span(x0, x1, -HOOK_NUB_Y, FIT, bottom, bottom + HOOK_NUB_Z)
    return lid


def make_clip():
    """Left OLED clip in place. The right one is the same part turned around."""
    x, y = OLED_CENTER
    post_x = x - CLIP_POST_OFFSET_X
    clip = span(post_x - CLIP_POST_D / 2, x - OLED_X / 2 + CLIP_GRIP,
                y - CLIP_Y / 2, y + CLIP_Y / 2, CLIP_TOP - CLIP_Z, CLIP_TOP)
    return clip - hole(post_x, y, CLIP_TOP, M25_CLEARANCE_D, CLIP_Z)


def make_parts():
    """Simple stand-ins for the space each component needs."""
    pi = span(0, PI_X, 0, PI_Y, 0, PI_T)
    pi = fillet(pi.edges().filter_by(Axis.Z), PI_CORNER_RADIUS)
    header_y = PI_Y - PI_HOLE_INSET
    header = Pos(PI_X / 2, header_y, PI_T) * Box(HEADER_X, HEADER_Y, HEADER_Z, align=ON_BASE)
    port_z = PI_T + MICRO_USB_Z
    plugs = [Pos(x, 0, port_z) * Box(PLUG_X, 24, PLUG_Z, align=(Align.CENTER, Align.MAX, Align.CENTER))
             for x in (PI_USB_X, PI_PWR_X)]
    card = Pos(-2.5, PI_SD_Y, PI_T + SD_Z) * Box(15, 11, 1, align=(Align.MIN, Align.CENTER, Align.CENTER))
    place = Pos(PI_LEFT_GAP, PI_REAR_GAP, STANDOFF_Z)

    x, y = OLED_CENTER
    glass_z = INNER_Z + OLED_POCKET_Z
    oled = Pos(x, y, glass_z) * Box(OLED_X, OLED_Y, OLED_BOARD_Z, align=FROM_TOP)
    oled += Pos(x, y, glass_z) * Box(OLED_PARTS_X, OLED_Y, OLED_STACK_Z, align=FROM_TOP)
    clip = make_clip()
    oled_plug = Pos(x, y - OLED_Y / 2 + 1.5, glass_z - OLED_STACK_Z) * Box(
        10.5, 2.6, OLED_PLUG_Z, align=FROM_TOP
    )
    parts = {
        "pi": place * pi,
        "gpio_plugs": place * header,
        # The plugs stop at the inside of the wall, where the ports begin.
        "usb_and_power_plugs": place * Pos(0, -PI_REAR_GAP, 0) * Compound(plugs),
        "sd_card": place * card,
        "oled": oled,
        "oled_plug": oled_plug,
        "clip_left": clip,
        "clip_right": Pos(x, y, 0) * Rot(0, 0, 180) * Pos(-x, -y, 0) * clip,
    }
    for name, x in zip(("rec", "stop", "pwr"), BUTTON_X):
        parts[f"button_{name}"] = hole(x, BUTTON_Y, INNER_Z, BUTTON_BODY_D, BUTTON_BODY_Z)
    return parts


def overlap(a, b):
    common = a & b
    if common is None:
        return 0.0
    if hasattr(common, "volume"):
        return common.volume
    return sum(shape.volume for shape in common)


def check(base, lid, parts):
    problems = []
    if PI_PWR_X - PI_USB_X < PLUG_X:
        problems.append("plug bodies are too wide to sit side by side")
    for name, shape in (("base", base), ("lid", lid)):
        if len(shape.solids()) != 1 or not shape.is_valid:
            problems.append(f"{name} is not one valid solid")
    # The Pi and card touch, so that pair is expected.
    everything = {"base": base, "lid": lid, **parts}
    for (a, first), (b, second) in combinations(everything.items(), 2):
        if {a, b} == {"pi", "sd_card"}:
            continue
        volume = overlap(first, second)
        if volume > 0.01:
            problems.append(f"{a} overlaps {b} by {volume:.1f} mm3")
    return problems


def main():
    base, lid, parts = make_base(), make_lid(), make_parts()
    problems = check(base, lid, parts)
    if problems:
        raise SystemExit("Not exported:\n- " + "\n- ".join(problems))

    # Test pieces are cut from the real models, so they prove the real dimensions.
    fit_pi = base & span(-WALL, INNER_X + WALL, -WALL, PI_REAR_GAP + PI_Y + 1, -FLOOR, 14)
    fit_lid = lid & span(OLED_CENTER[0] - 20.2, OLED_CENTER[0] + 20.2, -WALL,
                         INNER_Y + WALL, CLIP_TOP, INNER_Z + LID)
    fit_screw = base & span(INNER_X - POST - 1, INNER_X + WALL, INNER_Y - POST - 1,
                            INNER_Y + WALL, INNER_Z - M3_HOLE_DEPTH - 2, INNER_Z)
    flip = Rot(180, 0, 0)  # lid pieces print outside face down
    BUILD.mkdir(exist_ok=True)
    for name, shape in {
        "base": base, "lid": flip * lid, "oled-clip": make_clip(),
        "fit-pi": fit_pi, "fit-lid": flip * fit_lid, "fit-screw": fit_screw,
    }.items():
        export_stl(shape, str(BUILD / f"{name}.stl"))
        export_step(shape, str(BUILD / f"{name}.step"))
    export_step(Compound([base, lid, *parts.values()]), str(BUILD / "assembly.step"))

    size = Compound([base, lid]).bounding_box().size
    print(f"Case {size.X:.1f} x {size.Y:.1f} x {size.Z:.1f} mm. Exported to {BUILD}")


if __name__ == "__main__":
    main()
