"""The desk on the Meridian, first person: a big port window with the Earth's
limb and a docking arm, a desk with a lamp and a coffee mug, and a laptop.

The room changes as the station comes back online (#469). It starts on emergency lighting, dim
and red, and each Life Support unit brings the light up a step (LIGHT, one picture of the room and
the laptop per step). Each unit's own change is a scenery layer, a transparent picture the size of
the room stacked on it in CSS: a fixture switched on, or something outside the window. The view
outside is never dimmed: the sun lights it, not the station. app/scenery.py decides which apply.

320x180, drawn for a 16:9 scene, in layers that stack exactly (#55): the room,
the laptop's open deck, its lid, and the laptop shut. The lid folds down in CSS
to show the room. The laptop's screen is not drawn: the glass is HTML, laid
into the bezel at fixed percentages (app/static/css/style.css, "The desk"),
so GLASS below and the CSS must agree.
"""

import math

from art.canvas import Canvas

W, H = 320, 180
WINDOW = (6, 3, 313, 128)  # x0, y0, x1, y1, inside the frame
DESK_Y = 150
DOCK_PORT = (74, 11)  # where the shuttle's nose meets the arm (app/static/css: .window-event)
LID = (24, 18, 295, 153)  # the lid's outer edge; it hinges along its bottom
GLASS = (30, 24, 289, 144)  # the screen, inclusive: CSS left/right 9.375%, top 13.333%, bottom 19.444%
POWER_LIGHT = (284, 150)  # centre of the power light (CSS .power-light: left 88.75%, top 83.333%)
CLOSE_TAB = (34, 147, 61, 152)  # where the "Close lid" button sits on the bezel (CSS .lid-close)
HINGE_Y = 154
DECK_FRONT = 177  # the deck's front edge starts here and runs off the bottom
SLEEP_LIGHT = (262, 178)  # the closed laptop's breathing light (CSS .is-closed .power-light)
# The room drawn wider, behind the scene, so a window wider than 16:9 shows more wall and desk
# instead of bars (#105). 56 a side makes 432x180, 2.4:1: enough for a 21:9 monitor. The CSS
# scales it by WIDE_W / W (style.css, body::before).
WIDE_MARGIN = 56
WIDE_W = W + 2 * WIDE_MARGIN


# How bright the room is after each Life Support unit, from emergency lighting (0) to full (5).
# app/scenery.py's LIGHTS names one unit per step after the first.
LIGHT = (0.38, 0.50, 0.62, 0.74, 0.86, 1.0)
FULL = len(LIGHT) - 1
PANEL_LIGHTS = range(20, W, 40)  # the wall's panel lights, below the window, between its seams
STATUS_LEDS = range(WINDOW[0] + 6, WINDOW[2], 8)  # along the top of the window frame
COMMS_LEDS = (40, 46, 52)  # down the frame's right edge


def render(light: int = FULL) -> Canvas:
    """The room alone: what you see with the laptop shut."""
    return _room(Canvas(W, H, "wall", seed=38), light)


def wide(light: int = FULL) -> Canvas:
    """The same room with WIDE_MARGIN more wall and desk on each side. Its middle W pixels
    are render(), pixel for pixel, so the two line up behind the scene."""
    return _room(Canvas(WIDE_W, H, "wall", seed=38, origin=(WIDE_MARGIN, 0)), light)


def _room(c: Canvas, light: int) -> Canvas:
    """The room with every fixture switched off; the scenery layers switch them on."""
    wall(c)
    window(c)
    desk(c)
    lamp_off(c)
    mug(c)
    fixtures_off(c)
    if light < FULL:
        _dim(c, light, lambda x, y: not _in_window(x - c.ox, y - c.oy))
        emergency(c)
    return c


def _in_window(x: int, y: int) -> bool:
    x0, y0, x1, y1 = WINDOW
    return x0 <= x <= x1 and y0 <= y <= y1


def _dim(c: Canvas, light: int, where=lambda x, y: True, half: bool = False) -> None:
    """Darken the canvas for a light step, tinted red while the emergency lights are on: green and
    blue are held back more the darker it is. `half` dims half as much (the laptop, lit by its
    own screen). `where(x, y)` is in canvas pixels."""
    f, g = LIGHT[light], 0.55 + 0.45 * light / FULL
    if half:
        f, g = (1 + f) / 2, (1 + g) / 2
    for y in range(c.height):
        for x in range(c.width):
            r, gr, b, a = c.rows[y][x]
            if a and where(x, y):
                c.rows[y][x] = (int(r * f), int(gr * f * g), int(b * f * g), a)


_BAYER = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]


def emergency(c: Canvas) -> None:
    """Red lights in the window frame's lower corners, and a strip along the sill."""
    x0, _, x1, y1 = WINDOW
    for bx in (4, 315):
        c.disc(bx, 134, 12, lambda x, y, d: "emergglow" if d > 2 and y > 131 and not _in_window(x, y) and _BAYER[y % 4][x % 4] / 16 > 0.3 + d / 14 else None)
        c.rect(bx - 2, 132, bx + 2, 134, "emerg")
    for x in range(x0 - 2, x1 + 3, 2):
        c.px(x, y1 + 2, "emerg")


def fixtures_off(c: Canvas) -> None:
    _, y0, x1, _ = WINDOW
    for x in PANEL_LIGHTS:
        c.rect(x - 1, 139, x, 140, "ledoff")
    for x in STATUS_LEDS:
        c.px(x, y0 - 2, "ledoff")
    for y in COMMS_LEDS:
        c.rect(x1 + 2, y, x1 + 3, y + 2, "ledoff")


def wall(c: Canvas) -> None:
    for y in range(H):
        for x in range(c.left, c.right):
            if (x // 40 + y // 45) % 2:
                c.px(x, y, "wall2")
    for x in range(c.left - c.left % 40, c.right, 40):
        c.vline(x, 0, DESK_Y, "wall3")


def window(c: Canvas) -> None:
    x0, y0, x1, y1 = WINDOW
    c.rect(x0 - 4, y0 - 3, x1 + 4, y1 + 4, "frame3")
    c.rect(x0 - 3, y0 - 2, x1 + 3, y1 + 3, "frame")
    c.rect(x0 - 1, y0 - 1, x1 + 1, y1 + 1, "frame2")
    # Three bands of sky, dithered where they meet so there's no hard edge.
    bands = [(y0 + 10, "space2", "space"), (y0 + 56, "space", "void")]
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            colour = "void"
            for edge, above, below in bands:
                if y < edge - 3:
                    colour = above
                    break
                if y < edge + 3:
                    t = (y - (edge - 3)) / 6  # 0 → 1 across the seam
                    colour = below if ((x * 7 + y * 3) % 8) / 8 < t else above
                    break
            c.px(x, y, colour)
    for _ in range(170):
        c.px(c.random.randint(x0, x1), c.random.randint(y0, y1), c.random.choice(["star", "star2", "star3", "star3"]))
    earth(c)
    docking_arm(c)
    for x in range(x0 - 2, x1 + 3, 14):
        c.px(x, y0 - 2, "rivet")
        c.px(x, y1 + 3, "rivet")
    for y in range(y0, y1, 14):
        c.px(x0 - 2, y, "rivet")
        c.px(x1 + 2, y, "rivet")


def earth(c: Canvas) -> None:
    """A big limb rising on the right, so it shows beside and above the monitor."""
    cx, cy, r = 372, 60, 82
    x0, y0, x1, y1 = WINDOW

    def paint(x, y, d):
        if not (x0 <= x <= x1 and y0 <= y <= y1):
            return None
        if d > r - 2:
            return "glow"
        n = math.sin(x * 0.17 + 1.3) * math.cos(y * 0.23) + math.sin((x - y) * 0.07)
        if n > 1.05:
            return "land2" if (x + y) % 5 else "land"
        if n < -1.25:
            return "cloud"
        shade = (x - cx) / r  # the sun is to the left: the far side is darker
        return "earth3" if shade < -0.75 else "earth2" if shade < -0.45 else "earth1"

    c.disc(cx, cy, r + 1.5, lambda x, y, d: "glow" if d > r and x0 <= x <= x1 and y0 <= y <= y1 else None)
    c.disc(cx, cy, r, paint)


def docking_arm(c: Canvas) -> None:
    """A truss reaching in from the left edge, with a docking port at its end."""
    x0, y0, _, _ = WINDOW
    px, py = DOCK_PORT
    c.rect(x0, py - 3, px - 4, py + 3, "truss")
    for x in range(x0, px - 4, 6):
        c.vline(x, py - 3, py + 3, "truss2")
        c.px(x + 3, py - 2, "truss2")
        c.px(x + 3, py + 2, "truss2")
    c.rect(px - 4, py - 5, px - 1, py + 5, "truss2")
    c.rect(px - 1, py - 2, px, py + 2, "port")
    c.px(px, py, "portlit")


def desk(c: Canvas) -> None:
    c.rect(c.left, DESK_Y, c.right - 1, H - 1, "desk")
    first = -40 - 11 * -(c.left // 11)  # on the same 11-pixel pitch as x = -40, however wide
    for x in range(first, c.right, 11):  # the grain runs towards you
        for y in range(DESK_Y + 2, H):
            gx = x + (y - DESK_Y) // 3
            if c.left <= gx < c.right:
                c.px(gx, y, "desk2")
    c.rect(c.left, DESK_Y - 2, c.right - 1, DESK_Y - 1, "deskedge")
    c.hline(c.left, c.right - 1, DESK_Y, "desk3")


def lamp_off(c: Canvas) -> None:
    c.rect(9, 124, 21, 128, "metal")
    c.rect(10, 128, 20, 130, "lampoff")
    c.vline(15, 131, DESK_Y - 3, "metal2")
    c.rect(10, DESK_Y - 3, 20, DESK_Y - 1, "metal")


def lamp(c: Canvas) -> None:
    # A warm pool of light on the wall, thinning out with distance (ordered dither).
    bayer = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]
    c.disc(15, 134, 16, lambda x, y, d: "lampglow" if d > 5 and bayer[y % 4][x % 4] / 16 > 0.35 + (d - 5) / 18 else None)
    c.rect(9, 124, 21, 128, "lamp2")
    c.rect(10, 128, 20, 130, "lamp")
    c.vline(15, 131, DESK_Y - 3, "metal2")
    c.rect(10, DESK_Y - 3, 20, DESK_Y - 1, "metal")


def mug(c: Canvas) -> None:
    x0, y0 = 301, 140
    c.rect(x0, y0, x0 + 11, y0 + 15, "mug")
    c.vline(x0 + 2, y0 + 2, y0 + 13, "mug3")
    c.rect(x0, y0, x0 + 11, y0 + 1, "mug2")
    c.rect(x0 + 1, y0 + 1, x0 + 10, y0 + 2, "coffee")
    c.rect(x0 + 12, y0 + 4, x0 + 14, y0 + 11, "mug")
    c.rect(x0 + 13, y0 + 5, x0 + 13, y0 + 10, "wall2")
    c.hline(x0, x0 + 11, y0 + 15, "mug2")
    for x, y in ((x0 + 4, y0 - 3), (x0 + 5, y0 - 5), (x0 + 4, y0 - 7), (x0 + 7, y0 - 4), (x0 + 8, y0 - 6), (x0 + 7, y0 - 8), (x0 + 6, y0 - 10)):
        c.px(x, y, "steam")


# A tiny 5-high pixel font for the maker's plate; letters are as wide as they need.
FONT = {
    "M": ["X...X", "XX.XX", "X.X.X", "X...X", "X...X"], "E": ["XXX", "X..", "XX.", "X..", "XXX"],
    "R": ["XX.", "X.X", "XX.", "X.X", "X.X"], "I": ["XXX", ".X.", ".X.", ".X.", "XXX"],
    "D": ["XX.", "X.X", "X.X", "X.X", "XX."], "A": [".X.", "X.X", "XXX", "X.X", "X.X"],
    "N": ["X..X", "XX.X", "X.XX", "X..X", "X..X"],
}


def text(c: Canvas, x: int, y: int, word: str, colour: str) -> int:
    for ch in word:
        for dy, row in enumerate(FONT[ch]):
            for dx, bit in enumerate(row):
                if bit == "X":
                    c.px(x + dx, y + dy, colour)
        x += len(FONT[ch][0]) + 1
    return x


def text_width(word: str) -> int:
    return sum(len(FONT[ch][0]) + 1 for ch in word) - 1


def _deck_edges(y: int) -> tuple[int, int]:
    """The deck's left and right edge at row y: it widens towards you."""
    spread = (y - HINGE_Y) * 16 // 25
    return LID[0] - 2 - spread, LID[2] + 2 + spread


def _deck_shape(c: Canvas, top: str) -> None:
    for y in range(HINGE_Y, H):
        x0, x1 = _deck_edges(y)
        c.hline(x0, x1, y, top if y < DECK_FRONT else "caselo")
        c.px(x0, y, "caseedge")
        c.px(x1, y, "caseedge")
    x0, x1 = _deck_edges(DECK_FRONT)
    c.hline(x0, x1, DECK_FRONT, "case3")  # the front edge catches the light


def deck(light: int = FULL) -> Canvas:
    """The laptop open: the base, with its keyboard and trackpad, seen from above."""
    c = Canvas(W, H)
    _deck_shape(c, "case2")
    c.hline(GLASS[0], GLASS[2], HINGE_Y, "caseedge")  # the hinge barrel, under the lid
    for row, y in enumerate((157, 160, 163, 166)):
        x0, x1 = _deck_edges(y)
        left, right = x0 + 20 - row, x1 - 20 + row
        keys = 15
        pitch = (right - left) / keys
        for k in range(keys):
            kx = round(left + k * pitch)
            c.rect(kx, y, round(kx + pitch) - 2, y + 1, "key")
            c.hline(kx, round(kx + pitch) - 2, y + 1, "key3")
    cx = W // 2
    c.rect(cx - 48, 169, cx + 48, 170, "key")  # the space bar
    c.hline(cx - 48, cx + 48, 170, "key3")
    c.rect(cx - 30, 172, cx + 30, DECK_FRONT - 2, "case")  # the trackpad
    c.hline(cx - 30, cx + 30, 172, "caselo")
    _dim(c, light, half=True)
    return c


def lid(light: int = FULL) -> Canvas:
    """The lid, open: a slim gunmetal bezel round the glass, lit from the top left."""
    c = Canvas(W, H)
    x0, y0, x1, y1 = LID
    gx0, gy0, gx1, gy1 = GLASS
    c.rect(x1 + 1, y0 + 3, x1 + 3, y1, "shadow")  # on the window and wall behind
    c.rect(x0, y0, x1, y1, "caseedge")
    c.rect(x0 + 1, y0 + 1, x1 - 1, y1 - 1, "case")
    c.hline(x0 + 1, x1 - 1, y0 + 1, "casehi")
    c.vline(x0 + 1, y0 + 1, y1 - 1, "case3")
    c.hline(x0 + 1, x1 - 1, y1 - 1, "caselo")
    c.vline(x1 - 1, y0 + 1, y1 - 1, "caselo")
    # the recessed lip around the glass: dark, with the light catching its lower edge
    c.rect(gx0 - 2, gy0 - 2, gx1 + 2, gy1 + 2, "lip")
    c.hline(gx0 - 2, gx1 + 2, gy1 + 2, "case2")
    c.vline(gx1 + 2, gy0 - 2, gy1 + 2, "case2")
    c.rect(gx0, gy0, gx1, gy1, "screenback")
    cx = (x0 + x1) // 2
    c.rect(cx - 1, y0 + 2, cx, y0 + 3, "lip")  # the camera
    text(c, cx - text_width("MERIDIAN") // 2, gy1 + 4, "MERIDIAN", "case3")
    tx0, ty0, tx1, ty1 = CLOSE_TAB  # a recessed tab for the close button
    c.rect(tx0, ty0, tx1, ty1, "case2")
    c.hline(tx0, tx1, ty1, "caselo")
    lx, ly = POWER_LIGHT
    c.rect(lx - 2, ly - 2, lx + 2, ly + 2, "ledhouse")
    _dim(c, light, half=True)
    return c


def closed(light: int = FULL) -> Canvas:
    """The laptop shut: the lid's back lying on the deck, the deck's edge in front."""
    c = Canvas(W, H)
    _deck_shape(c, "case")
    c.hline(*_deck_edges(HINGE_Y), HINGE_Y, "caseedge")  # the hinge, at the back
    c.hline(_deck_edges(HINGE_Y + 1)[0] + 1, _deck_edges(HINGE_Y + 1)[1] - 1, HINGE_Y + 1, "casehi")
    for y in range(HINGE_Y + 4, DECK_FRONT - 2, 4):  # brushed metal
        x0, x1 = _deck_edges(y)
        c.hline(x0 + 3, x1 - 3, y, "case2")
    x0, x1 = _deck_edges(DECK_FRONT - 1)
    c.hline(x0 + 1, x1 - 1, DECK_FRONT - 1, "casehi")  # the lid's front lip
    plate_w = text_width("MERIDIAN") + 4
    px0 = W // 2 - plate_w // 2
    c.rect(px0, 163, px0 + plate_w - 1, 169, "plate")
    c.hline(px0, px0 + plate_w - 1, 169, "case3")
    text(c, px0 + 2, 164, "MERIDIAN", "platetext")
    sx, sy = SLEEP_LIGHT
    c.rect(sx - 2, sy - 1, sx + 2, sy + 1, "ledhouse")
    _dim(c, light, half=True)
    return c


# --- Scenery layers (#469) ---------------------------------------------------------------------
# Each is the room's size and transparent but for its own pixels, so it stacks on the room exactly.
# The names are app/scenery.py's LAYERS.
FREIGHTER = (DOCK_PORT[0] + 1, DOCK_PORT[1])  # its docking collar, on the arm's port
FREIGHTER_STERN = FREIGHTER[0] + 76  # past its nozzles: where the shuttle docks (style.css) and the tugs' tether starts


def layer_lamp(c: Canvas) -> None:
    """Life Support: the desk lamp on."""
    lamp(c)


def layer_wall_lights(c: Canvas) -> None:
    """Life Support: warm panel lights on the wall below the window."""
    y1 = WINDOW[3]
    for x in PANEL_LIGHTS:
        c.disc(x - 0.5, 139.5, 7, lambda px, py, d: "lampglow" if d > 1.5 and y1 + 3 < py < DESK_Y - 2 and _BAYER[py % 4][px % 4] / 16 > 0.35 + d / 10 else None)
        c.rect(x - 1, 139, x, 140, "panellit")


def layer_status_strip(c: Canvas) -> None:
    """Life Support: a green status strip along the top of the window frame."""
    for x in STATUS_LEDS:
        c.px(x, WINDOW[1] - 2, "ledg")


def layer_comms_lights(c: Canvas) -> None:
    """Life Support: three comms lights down the frame's right edge."""
    for y in COMMS_LEDS:
        c.rect(WINDOW[2] + 2, y, WINDOW[2] + 3, y + 2, "commlit")


def layer_arm_lights(c: Canvas) -> None:
    """Cargo & Fabrication: the docking arm comes alive, running lights along the truss."""
    px, py = DOCK_PORT
    for x in range(WINDOW[0] + 3, px - 4, 12):
        c.px(x, py - 4, "runlight")
    c.rect(px - 1, py - 2, px, py + 2, "portlit")


def layer_freighter(c: Canvas) -> None:
    """Cargo & Fabrication: a container hauler docked nose-in at the arm, its racks empty."""
    ox, cy = FREIGHTER
    c.rect(ox, cy - 2, ox + 1, cy + 2, "hull3")  # the docking collar
    for i, x in enumerate(range(ox + 2, ox + 14)):  # the cockpit, widening
        h = min(5, 2 + i)
        c.vline(x, cy - h, cy + h, "hull2")
        c.px(x, cy - h, "hull")
        c.px(x, cy + h, "hull3")
    for x in (ox + 7, ox + 9, ox + 11):
        c.px(x, cy - 3, "glass")
    c.px(ox + 4, cy - 3, "navred")
    c.rect(ox + 14, cy - 1, ox + 62, cy + 1, "hull2")  # the spine
    c.hline(ox + 14, ox + 62, cy - 1, "hull")
    c.hline(ox + 14, ox + 62, cy + 1, "hull3")
    for x in _racks():
        for y in (cy - 2, cy + 2):  # the rack's clamps
            c.px(x, y, "hull3")
            c.px(x + 5, y, "hull3")
    c.rect(ox + 63, cy - 6, ox + 72, cy + 6, "hull2")  # the engine block
    c.hline(ox + 63, ox + 72, cy - 6, "hull")
    c.hline(ox + 63, ox + 72, cy + 6, "hull3")
    c.vline(ox + 67, cy - 5, cy + 5, "hull3")
    c.px(ox + 70, cy - 5, "navgreen")
    for ny in (cy - 3, cy + 3):  # two nozzles, cold
        c.vline(ox + 73, ny - 1, ny + 1, "hull3")
        c.rect(ox + 74, ny - 2, ox + 75, ny + 2, "hull3")
        c.px(ox + 75, ny, "thrust")


def _racks() -> range:
    return range(FREIGHTER[0] + 15, FREIGHTER[0] + 15 + 7 * 7, 7)


def _container(c: Canvas, x0: int, y0: int, x1: int, y1: int) -> None:
    c.rect(x0, y0, x1, y1, "pod")
    c.hline(x0, x1, y0, "pod3")
    c.vline((x0 + x1) // 2, y0, y1, "pod2")


def layer_cargo(c: Canvas) -> None:
    """Cargo & Fabrication: the freighter's racks loaded with containers, above and below."""
    cy = FREIGHTER[1]
    for x in _racks():
        _container(c, x, cy - 5, x + 5, cy - 2)
        _container(c, x, cy + 2, x + 5, cy + 5)


def layer_tugs(c: Canvas) -> None:
    """Cargo & Fabrication: tugs towing containers on one tether from the freighter's stern."""
    sx, sy = FREIGHTER_STERN, FREIGHTER[1]
    for tx, ty in ((176, 9), (214, 12), (252, 8)):
        for x in range(sx, tx - 7):
            if x % 2 == 0:
                c.px(x, round(sy + (ty - sy) * (x - sx) / max(1, tx - 7 - sx)), "tether")
        _container(c, tx - 7, ty - 2, tx - 3, ty + 2)
        c.rect(tx, ty - 2, tx + 6, ty + 1, "hull2")
        c.hline(tx, tx + 6, ty - 2, "hull")
        c.px(tx + 6, ty - 1, "glass")
        c.px(tx - 1, ty, "tether")
        c.px(tx + 7, ty, "runlight")
        sx, sy = tx + 8, ty


_SHIP = ["..HHH....", ".HhhhHH..", "GhhhhhhHT", ".HhhhHH..", "..HHH...."]  # a supply ship, nose left
_FLAGSHIP = [
    "......HHHHHHHHHH..............",
    "....HHhhhhhhhhhhHHHHHHHH......",
    "..HHhhhGGGhhhhhhhhhhhhhhHH....",
    "GHhhhhhhhhhhhhhhhhhhhhhhhhHHTT",
    "..HHhhhhhhhhhhhhhhhhhhhhHH..TT",
    "....HHhhhhhhhhhhHHHHHHHH......",
    "......HHHHHHHHHH..............",
]
_SHIP_KEY = {"H": "hull", "h": "hull2", "G": "glass", "T": "thrust"}


def layer_supply_ships(c: Canvas) -> None:
    """Fleet Command: three supply ships in a V, in front of Earth (Unit 3.1's briefing)."""
    for x, y in ((293, 52), (302, 46), (302, 58)):
        c.sprite(x, y, _SHIP, _SHIP_KEY)


def layer_depot(c: Canvas) -> None:
    """Fleet Command: a storage depot on the window's left edge: what the fleet keeps."""
    x0, y0 = 8, 34
    c.rect(x0, y0, x0 + 12, y0 + 30, "hull2")
    c.vline(x0, y0, y0 + 30, "hull")
    c.vline(x0 + 12, y0, y0 + 30, "hull3")
    for y in range(y0 + 4, y0 + 30, 6):
        c.hline(x0 + 1, x0 + 11, y, "hull3")
    c.rect(x0 + 4, y0 - 3, x0 + 8, y0 - 1, "hull3")
    c.px(x0 + 6, y0 - 4, "commlit")
    for y in range(y0 + 2, y0 + 30, 6):
        c.px(x0 + 10, y, "commlit")


def layer_gate(c: Canvas) -> None:
    """Fleet Command: a lit gate below the depot, the one way in, approach lights through it."""
    x0, y0, x1, y1 = 7, 84, 21, 108
    c.rect(x0, y0, x1, y0 + 1, "truss")
    c.rect(x0, y1 - 1, x1, y1, "truss")
    c.rect(x0, y0, x0 + 1, y1, "truss")
    c.rect(x1 - 1, y0, x1, y1, "truss")
    for x, y in ((x0, y0), (x1, y0), (x0, y1), (x1, y1)):
        c.px(x, y, "ledg")
    for y in range(y0 + 5, y1 - 3, 5):
        c.px(x0 + 7, y, "runlight")


def layer_flagship(c: Canvas) -> None:
    """Fleet Command: the flagship takes station, bottom right, in front of Earth."""
    c.sprite(272, 96, _FLAGSHIP, _SHIP_KEY)


def layer_fleet(c: Canvas) -> None:
    """Fleet Command, the deck's end: the fleet scaled out in rows across the window."""
    for row, y in enumerate((40, 54, 68)):
        for i in range(6):
            c.sprite(120 + i * 22 + (row % 2) * 11, y, _SHIP, _SHIP_KEY)


LAYERS = {
    "lamp": layer_lamp, "wall-lights": layer_wall_lights, "status-strip": layer_status_strip,
    "comms-lights": layer_comms_lights, "arm-lights": layer_arm_lights, "freighter": layer_freighter,
    "cargo": layer_cargo, "tugs": layer_tugs, "supply-ships": layer_supply_ships, "depot": layer_depot,
    "gate": layer_gate, "flagship": layer_flagship, "fleet": layer_fleet,
}


def layer(name: str) -> Canvas:
    c = Canvas(W, H)
    LAYERS[name](c)
    return c
