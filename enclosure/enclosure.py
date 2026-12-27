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
CLIP_TOP = INNER_Z - OLED_PCB_Z - CLIP_LIP_Z
CLIP_POST_BOTTOM = INNER_Z - CLIP_POST_Z
GLASS_Y = OLED_CENTER[1] + OLED_GLASS_OFFSET_Y
CLIP_CENTER_Y = OLED_CENTER[1] + CLIP_OFFSET_Y
# Heights in the button stack, working down from the lid
BUTTON_TOP = INNER_Z
BUTTON_BOTTOM = BUTTON_TOP - BUTTON_BODY_Z
BAR_TOP = BUTTON_BOTTOM - BUTTON_FOAM_Z
MOUNTS = [(MOUNT_CENTER[0] + side * MOUNT_OFFSET, MOUNT_CENTER[1] + side * MOUNT_OFFSET)
          for side in (-1, 1)]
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
        base -= hole(x, y, STANDOFF_Z, M3_HOLE_D, PI_HOLE_DEPTH)
    for x, y in POSTS:
        base += Pos(x, y, 0) * Box(POST, POST, INNER_Z, align=ON_BASE)
        base -= hole(x, y, INNER_Z, M3_HOLE_D, M3_HOLE_DEPTH)

    for x, y in MOUNTS:
        base += Pos(x, y, 0) * Cylinder(MOUNT_BOSS_D / 2, MOUNT_BOSS_Z, align=ON_BASE)
        base -= Pos(x, y, -FLOOR) * Cylinder(M3_HOLE_D / 2, MOUNT_HOLE_DEPTH, align=ON_BASE)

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


def make_button_holder():
    """Open-bottomed box: the body rests against the inside of the lid."""
    x, y = BUTTON_CENTER
    pocket = BUTTON_BODY + BUTTON_FIT
    size = pocket + 2 * BUTTON_WALL
    holder = Pos(x, y, BUTTON_BOTTOM) * Box(size, size, INNER_Z - BUTTON_BOTTOM, align=ON_BASE)
    for side in (-1, 1):
        post_x = x + side * BUTTON_POST_X
        holder += Pos(post_x, y, BAR_TOP) * Cylinder(CLIP_POST_D / 2, INNER_Z - BAR_TOP, align=ON_BASE)
    holder -= Pos(x, y, 0) * Box(pocket, pocket, BUTTON_TOP, align=ON_BASE)
    holder -= Pos(x, y, 0) * Box(BUTTON_LEG_GAP, size, BUTTON_TOP, align=ON_BASE)
    for side in (-1, 1):
        holder -= Pos(x + side * BUTTON_POST_X, y, BAR_TOP) * Cylinder(
            M3_HOLE_D / 2, BUTTON_HOLE_DEPTH, align=ON_BASE
        )
    return holder


def make_button_bar():
    """Retainer across the back of the button, between its two rows of legs."""
    x, y = BUTTON_CENTER
    bar = Pos(x, y, BAR_TOP) * Box(
        2 * BUTTON_POST_X + CLIP_POST_D, BUTTON_BAR_Y, CLIP_Z, align=FROM_TOP
    )
    for side in (-1, 1):
        bar -= hole(x + side * BUTTON_POST_X, y, BAR_TOP, M3_CLEARANCE_D, CLIP_Z)
    return bar


def make_lid():
    lid = outer(INNER_Z, INNER_Z + LID)
    top = INNER_Z + LID

    x_oled, y_oled = OLED_CENTER
    recess_top = INNER_Z + OLED_RECESS_Z
    lid -= Pos(x_oled, GLASS_Y, INNER_Z) * Box(
        OLED_GLASS_X + OLED_GLASS_FIT, OLED_GLASS_Y + OLED_GLASS_FIT, OLED_RECESS_Z, align=ON_BASE
    )
    for width, y0, y1 in (
        (OLED_PIN_RELIEF_X, y_oled - OLED_Y / 2 + 0.4, GLASS_Y),
        (OLED_RIBBON_RELIEF_X, GLASS_Y, y_oled + OLED_Y / 2 + 0.6),
    ):
        lid -= span(x_oled - width / 2, x_oled + width / 2, y0, y1, INNER_Z, recess_top)
    lid -= Pos(x_oled, GLASS_Y + OLED_WINDOW_OFFSET_Y, INNER_Z) * Box(
        OLED_WINDOW_X, OLED_WINDOW_Y, LID, align=ON_BASE
    )
    lid -= hole(*BUTTON_CENTER, top, BUTTON_HOLE_D, LID)
    lid += make_button_holder()
    for x, y in POSTS:
        lid -= hole(x, y, top, M3_CLEARANCE_D, LID)

    for side in (-1, 1):
        post_x = x_oled + side * CLIP_POST_OFFSET_X
        lid += Pos(post_x, CLIP_CENTER_Y, CLIP_POST_BOTTOM) * Cylinder(
            CLIP_POST_D / 2, CLIP_POST_Z, align=ON_BASE
        )
        lid -= Pos(post_x, CLIP_CENTER_Y, CLIP_POST_BOTTOM) * Cylinder(
            M3_HOLE_D / 2, CLIP_HOLE_DEPTH, align=ON_BASE
        )

    for x in HOOK_X:
        x0, x1, bottom = x - HOOK_WIDTH / 2, x + HOOK_WIDTH / 2, INNER_Z - HOOK_DROP
        lid += span(x0, x1, FIT, FIT + HOOK_THICKNESS, bottom, INNER_Z)
        lid += span(x0, x1, -HOOK_NUB_Y, FIT, bottom, bottom + HOOK_NUB_Z)
    return lid


def make_clip():
    """Left OLED clip in place. The right one is the same part turned around."""
    x, y = OLED_CENTER[0], CLIP_CENTER_Y
    post_x = x - CLIP_POST_OFFSET_X
    y0, y1 = y - CLIP_Y / 2, y + CLIP_Y / 2
    heel_x = post_x - CLIP_POST_D / 2 - FIT
    tip_x = x - OLED_X / 2 + CLIP_GRIP
    clip = span(heel_x - CLIP_HEEL_X, tip_x, y0, y1, CLIP_TOP - CLIP_Z, CLIP_TOP)
    clip += span(heel_x - CLIP_HEEL_X, heel_x, y0, y1, CLIP_TOP, INNER_Z - CLIP_HEEL_GAP)
    clip += span(tip_x - CLIP_LIP_X, tip_x, y0, y1, CLIP_TOP, CLIP_TOP + CLIP_LIP_Z)
    return clip - hole(post_x, y, CLIP_TOP, M3_CLEARANCE_D, CLIP_Z)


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
    board_back = INNER_Z - OLED_PCB_Z
    oled = Pos(x, y, INNER_Z) * Box(OLED_X, OLED_Y, OLED_PCB_Z, align=FROM_TOP)
    oled += Pos(x, GLASS_Y, INNER_Z) * Box(OLED_GLASS_X, OLED_GLASS_Y, OLED_GLASS_Z, align=ON_BASE)
    pin_edge, parts_edge = y - OLED_Y / 2, y - OLED_Y / 2 + OLED_PARTS_EDGE_Y
    for width, y0, y1 in ((OLED_PARTS_NARROW_X, pin_edge, parts_edge),
                          (OLED_PARTS_WIDE_X, parts_edge, y + OLED_Y / 2)):
        oled += span(x - width / 2, x + width / 2, y0, y1, board_back - OLED_PARTS_Z, board_back)
    # Solder joints and the folded cable reach about as far forward as the glass.
    oled += Pos(x, y - 12.1, INNER_Z) * Box(9.6, 2.0, OLED_GLASS_Z, align=ON_BASE)
    oled += Pos(x, y + 11.9, INNER_Z) * Box(12.0, 4.0, OLED_GLASS_Z, align=ON_BASE)
    clip = make_clip()
    oled_plug = Pos(x, y - OLED_Y / 2 + 1.5, board_back - OLED_PARTS_Z) * Box(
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
        "clip_right": Pos(x, CLIP_CENTER_Y, 0) * Rot(0, 0, 180) * Pos(-x, -CLIP_CENTER_Y, 0) * clip,
    }
    x, y = BUTTON_CENTER
    button = Pos(x, y, BUTTON_TOP) * Box(BUTTON_BODY, BUTTON_BODY, BUTTON_BODY_Z, align=FROM_TOP)
    button += Pos(x, y, BUTTON_TOP) * Cylinder(
        BUTTON_PLUNGER_D / 2, BUTTON_PLUNGER_Z, align=ON_BASE
    )
    for side in (-1, 1):
        button += Pos(x, y + side * 6.2, BUTTON_BOTTOM + 1) * Box(6.5, 1.0, BUTTON_LEG_Z + 1, align=FROM_TOP)
    parts["button"] = button
    parts["button_bar"] = make_button_bar()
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
    x, y = OLED_CENTER
    fit_lid = lid & (
        span(x - 20.2, x + 20.2, -WALL, INNER_Y + WALL, 0, INNER_Z + LID)
        # Room for the clip heels
        + span(x - 23, x + 23, CLIP_CENTER_Y - 5, CLIP_CENTER_Y + 5, 0, INNER_Z + LID)
    )
    fit_screw = base & span(INNER_X - POST - 1, INNER_X + WALL, INNER_Y - POST - 1,
                            INNER_Y + WALL, INNER_Z - M3_HOLE_DEPTH - 2, INNER_Z)
    flip = Rot(180, 0, 0)  # lid pieces print outside face down
    BUILD.mkdir(exist_ok=True)
    for name, shape in {
        "base": base, "lid": flip * lid, "oled-clip": flip * make_clip(),
        "button-bar": make_button_bar(),
        "fit-pi": fit_pi, "fit-lid": flip * fit_lid, "fit-screw": fit_screw,
    }.items():
        export_stl(shape, str(BUILD / f"{name}.stl"))
        export_step(shape, str(BUILD / f"{name}.step"))
    export_step(Compound([base, lid, *parts.values()]), str(BUILD / "assembly.step"))

    size = Compound([base, lid]).bounding_box().size
    print(f"Case {size.X:.1f} x {size.Y:.1f} x {size.Z:.1f} mm. Exported to {BUILD}")


if __name__ == "__main__":
    main()
