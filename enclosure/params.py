"""Every enclosure dimension, in millimetres.

Coordinates: looking down into the open case, x runs left to right and y runs
from the connector wall (rear, y=0) to the button side. z=0 is the inside floor.

MEASURE marks an estimate. Replace it with a caliper reading before a full print.
"""

# Case
WALL = 2.4
FLOOR = 2.4
LID = 2.4
CORNER_RADIUS = 3.0
INNER_X = 67.0
INNER_Y = 48.0
INNER_Z = 30.0  # sized for Dupont plugs on the GPIO header; soldered wires need far less

# Raspberry Pi Zero W, from the published board drawing
PI_X, PI_Y, PI_T = 65.0, 30.0, 1.4
PI_CORNER_RADIUS = 3.0
PI_HOLE_INSET = 3.5
PI_USB_X = 41.4  # data port centre, from the microSD edge
PI_PWR_X = 54.0  # power port centre
PI_SD_Y = 16.9  # card centre, from the connector edge
PI_LEFT_GAP = 0.5  # microSD edge to the left wall
PI_REAR_GAP = 1.0  # connector edge to the rear wall
STANDOFF_Z = 4.0
STANDOFF_D = 6.5

# Screws cut their own thread in these holes: M3x10 for the lid, M3x6 everywhere else.
# For heat-set inserts later, enlarge the holes to the supplier's size.
M3_HOLE_D, M3_HOLE_DEPTH = 2.6, 10.0
PI_HOLE_DEPTH = 5.0  # leaves 1.4 mm of floor under the screw
M3_CLEARANCE_D = 3.4
POST = 8.0  # square lid-screw posts in the two front corners

# Rear opening, shared by the USB adapter and power plug
PLUG_X, PLUG_Z = 12.0, 8.5  # largest plug body, confirmed with a test print
MICRO_USB_Z = 1.5  # port centre above the board

# microSD opening
SD_SLOT_Y, SD_SLOT_Z = 13.0, 3.0
SD_Z = 0.8  # card centre above the board
SD_SCOOP_D = 18.0
SD_SCOOP_DEPTH = 1.4

# GPIO header with Dupont plugs, height above the board
HEADER_X, HEADER_Y, HEADER_Z = 51.0, 5.1, 16.5  # MEASURE height

# 0.96" SSD1306 OLED module, under the lid. The glass drops into a recess that locates it,
# and the four board corners rest on the inside of the lid.
OLED_X, OLED_Y = 27.3, 27.8
OLED_CENTER = (33.5, 16.5)  # board centre
OLED_PCB_Z = 1.2  # MEASURE bare board
OLED_GLASS_X, OLED_GLASS_Y, OLED_GLASS_Z = 26.7, 19.3, 1.45
OLED_GLASS_OFFSET_Y = 0.2  # glass centre from the board centre, away from the pins
OLED_GLASS_FIT = 0.5  # total clearance around the glass
OLED_RECESS_Z = 1.5  # leaves 0.9 mm of lid in front
OLED_PIN_RELIEF_X = 13.0  # solder joints beside the glass
OLED_RIBBON_RELIEF_X = 15.0  # flat cable that folds around the board edge
OLED_WINDOW_X, OLED_WINDOW_Y = 26.0, 13.0  # shows the black area, hides the glass edge
OLED_WINDOW_OFFSET_Y = -1.6  # window centre from the glass centre, toward the pins
OLED_PARTS_Z = 1.3  # MEASURE height of parts on the back
OLED_PARTS_EDGE_Y = 12.3  # from the pin edge: beyond this, parts nearly reach the board sides
OLED_PARTS_WIDE_X, OLED_PARTS_NARROW_X = 25.8, 19.0
OLED_PLUG_Z = 16.0  # MEASURE Dupont plug length below the board

# OLED clips, one screw each. A lip presses on the board edge and a heel rests on the lid,
# so the clip never bottoms on its short post and tolerates boards of different thickness.
CLIP_POST_D = 6.0
CLIP_POST_OFFSET_X = 17.0  # from the OLED centre
CLIP_OFFSET_Y = -6.2  # from the OLED centre: bare board between the pin-end holes and C3/C6
CLIP_GRIP = 2.2  # overlap onto the board edge
CLIP_Y, CLIP_Z = 7.0, 3.0
CLIP_LIP_X, CLIP_LIP_Z = 1.6, 0.4
CLIP_HEEL_X, CLIP_HEEL_GAP = 1.6, 0.1  # gap makes the lip touch first
CLIP_POST_Z = 0.6
CLIP_HOLE_DEPTH = 2.2  # leaves 0.8 mm of lid in front of the hole

# One 12 mm tactile button, held against the lid with its plunger through a hole.
# The four legs leave the front and rear sides of the body.
BUTTON_CENTER = (33.5, 39.0)
BUTTON_BODY = 12.0
BUTTON_BODY_Z = 3.5  # MEASURE body height without the plunger or legs
BUTTON_PLUNGER_D = 7.0
BUTTON_PLUNGER_Z = 3.8  # MEASURE above the body; the lid hides the first 2.4 mm
BUTTON_LEG_Z = 8.0  # MEASURE legs plus soldered wire, below the body
BUTTON_HOLE_D = 7.6
BUTTON_FIT = 0.5  # total clearance around the body
BUTTON_WALL = 1.75
BUTTON_LEG_GAP = 8.0  # opening for the legs in the front and rear holder walls
BUTTON_FOAM_Z = 0.5  # foam tape between bar and button, once squeezed
BUTTON_HOLE_DEPTH = 4.0
BUTTON_POST_X = 11.5  # retainer screws, from the button centre
BUTTON_BAR_Y = 8.0  # retainer width, narrower than the gap between the leg rows

# Two blind holes under the floor for the UCA222 clip: M3x6 flat-head screws.
# They match a clip with countersunk holes 18 mm apart in both directions.
MOUNT_CENTER = (33.5, 25.0)  # keeps the front boss clear of the header solder tails
MOUNT_OFFSET = 9.0
MOUNT_BOSS_D, MOUNT_BOSS_Z = 8.0, 2.5
MOUNT_HOLE_DEPTH = 4.3

# Lid hooks that catch the rear wall
HOOK_X = (8.0, 59.0)
HOOK_WIDTH = 10.0
HOOK_THICKNESS = 2.4
HOOK_DROP = 4.0
HOOK_NUB_Y, HOOK_NUB_Z = 1.2, 1.5
FIT = 0.3  # clearance around mating printed parts
