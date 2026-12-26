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
PI_SD_Y = 16.9  # MEASURE card centre, from the connector edge
PI_LEFT_GAP = 0.5  # microSD edge to the left wall
PI_REAR_GAP = 1.0  # connector edge to the rear wall
STANDOFF_Z = 4.0
STANDOFF_D = 6.5

# Screws cut their own thread in these holes: M2.5x6 for the Pi and OLED, M3x10 for the lid.
# For heat-set inserts later, enlarge the holes to the supplier's size.
M25_HOLE_D, M25_HOLE_DEPTH = 2.1, 5.0
M25_CLEARANCE_D = 2.8
M3_HOLE_D, M3_HOLE_DEPTH = 2.6, 10.0
M3_CLEARANCE_D = 3.4
POST = 8.0  # square lid-screw posts in the two front corners

# Rear opening, shared by the USB adapter and power plug
PLUG_X, PLUG_Z = 12.0, 8.5  # MEASURE largest plug body
MICRO_USB_Z = 1.5  # port centre above the board

# microSD opening
SD_SLOT_Y, SD_SLOT_Z = 13.0, 3.0
SD_Z = 0.8  # MEASURE card centre above the board
SD_SCOOP_D = 18.0
SD_SCOOP_DEPTH = 1.4

# GPIO header with Dupont plugs, height above the board
HEADER_X, HEADER_Y, HEADER_Z = 51.0, 5.1, 16.5  # MEASURE height

# 0.96" SSD1306 OLED module, under the lid
OLED_X, OLED_Y = 27.3, 27.8  # MEASURE board
OLED_CENTER = (33.5, 16.5)
OLED_POCKET_X, OLED_POCKET_Y, OLED_POCKET_Z = 27.5, 28.0, 1.2
OLED_WINDOW_X, OLED_WINDOW_Y = 22.0, 12.0
OLED_WINDOW_OFFSET_Y = 0.0  # MEASURE lit area centre relative to the board centre
OLED_BOARD_Z = 2.7  # MEASURE glass front to the back of the bare board
OLED_STACK_Z = 4.0  # MEASURE glass front to the tallest part on the back
OLED_PARTS_X = 23.0  # MEASURE width of the area with parts on the back
OLED_PLUG_Z = 16.0  # MEASURE Dupont plug length below the board

# OLED clips, one screw each, pressing on the left and right board edges
CLIP_POST_D = 6.0
CLIP_POST_OFFSET_X = 17.0  # from the OLED centre
CLIP_GRIP = 1.8  # overlap onto the board edge
CLIP_Y, CLIP_Z = 12.0, 3.0
CLIP_FOAM_Z = 0.5  # foam tape between clip and board, once squeezed
CLIP_HOLE_DEPTH = 3.4  # leaves 1 mm of lid in front of the screw

# Buttons
BUTTON_HOLE_D = 6.2  # MEASURE thread; use 7.2 for 7 mm buttons
BUTTON_BODY_D = 12.0  # MEASURE widest part, including the nut
BUTTON_BODY_Z = 22.0  # MEASURE depth below the lid, including terminals
BUTTON_X = (17.5, 33.5, 49.5)
BUTTON_Y = 39.5

# Lid hooks that catch the rear wall
HOOK_X = (8.0, 59.0)
HOOK_WIDTH = 10.0
HOOK_THICKNESS = 2.4
HOOK_DROP = 4.0
HOOK_NUB_Y, HOOK_NUB_Z = 1.2, 1.5
FIT = 0.3  # clearance around mating printed parts
