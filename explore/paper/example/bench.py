#!/usr/bin/env python3
"""bench.py OUTDIR -- a worked example of ../solids.py: Chris's electronics bench and printer table as meshes
VMK can draw. The pictures of the test equipment page of 14 December 2026 were drawn from these.

Writes into OUTDIR: bench.obj (the whole wall), solder.obj, computer.obj, power.obj (one table each) and
printers.obj, scaled down for drawing (DRAW_SCALE below says why); the same five at full size in
OUTDIR/fullsize; and anchors.json (each scene's scale, a point inside each device and inside each piece of
wood, in mm). It prints, for each scene, the --join and --paint words board_vmk.py needs, at the drawn scale.
To draw one, in OUTDIR (P is ../ from here, PY is ~/.vmk-venv/bin/python):

    $PY $P/example/bench.py .
    $PY $P/board_vmk.py still power power --palette $P/highlighter.palette.json --wobble 0.12,16 \
        --size 700x630 --dist 1.06 --pads 22,22,22,48 <the words bench.py printed for power>

--wobble because this is furniture drawn small (the README's Traps). A device is painted by its point
(X,Y,Z=orange); change a colour name in the printed words to pick a device out or leave it plain.

Frame: x right along the wall, y away from the viewer (pegboard face at y = 0), z up, mm, floor at z = 0.
What is measured and what is guessed is said beside each number: a maker's figure is marked (maker), a size
read off the video against the pegboard's 25.4 mm hole pitch is marked (video).
A device floats G above what it sits on and off what it hangs on, so board_vmk.py sees it as its own part.
"""
import json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from solids import Scene, rounded                              # noqa: E402

G = 0.5
TOP = 915.0            # table surface (video: a guess, a common prep-table height)
DEPTH = 610.0          # table depth (video)
PEG = 610.0            # pegboard height above the table (video: about 24 holes)
SHELF_T, SHELF_D = 45.0, 275.0
TABLES = {"C": (0.0, 1220.0), "B": (1370.0, 2590.0), "A": (2630.0, 4155.0)}     # widths (video, rough)
ZONES = {"bench": (-60.0, 4215.0), "power": (-60.0, 1300.0), "computer": (1320.0, 2610.0), "solder": (2575.0, 4215.0)}
SHELF = TOP + PEG + SHELF_T + G        # the top of the plank over the pegboard


# --- furniture ------------------------------------------------------------------------------------------------
def room(S, x0, x1, cut=None):
    """The whole wall stands on a floor. A close-up of one table is cut off `cut` below the table's surface:
    no floor, and a narrower strip of wall, so the devices are drawn larger."""
    if cut is None:
        S.box("floor", x0 - 480, -DEPTH - 330, -3, x1 + 150, 40, 0)
        S.box("wall.back", x0 - 480, 6 + G, 0.5, x1 + 150, 40, TOP + PEG + SHELF_T + 260)
    else:
        S.box("wall.back", x0 - 230, 6 + G, TOP - cut, x1 + 60, 40, TOP + PEG + SHELF_T + 200)
    S.box("wall.pegboard", x0, 0, TOP, x1, 6, TOP + PEG)
    S.box("shelf.plank", x0, -SHELF_D, TOP + PEG + G, x1, 5.5, TOP + PEG + G + SHELF_T)


def table(S, name, x0, x1, cut=None):
    S.box(f"{name}.top", x0, -DEPTH - 10, TOP - 40, x1, -10, TOP)                      # stainless top
    z = TOP - 40 - G
    low = 0 if cut is None else TOP - cut
    for i, lx in enumerate((x0 + 45, x1 - 115)):
        for j, ly in enumerate((-DEPTH + 25, -95)):
            S.box(f"{name}.leg{i}{j}", lx, ly, low, lx + 70, ly + 70, z)                # wood legs
    for j, ly in enumerate((-DEPTH + 25 + 20, -95 + 20)):
        S.box(f"{name}.apron{j}", x0 + 115, ly, z - 95, x1 - 115, ly + 30, z)
        if cut is None:
            S.box(f"{name}.rail{j}", x0 + 115, ly, 150, x1 - 115, ly + 30, 220)
    for i, lx in enumerate((x0 + 45 + 20, x1 - 115 + 20)):
        S.box(f"{name}.side{i}", lx, -DEPTH + 95, z - 95, lx + 30, -95, z)
        if cut is None:
            S.box(f"{name}.foot{i}", lx, -DEPTH + 95, 150, lx + 30, -95, 220)


def tray(S, name, x0, y0, x1, y1, h=35.0, t=18.0, z=TOP + G):
    S.box(f"{name}.base", x0 + t, y0 + t, z, x1 - t, y1 - t, z + 6)
    S.box(f"{name}.front", x0, y0, z, x1, y0 + t, z + h)
    S.box(f"{name}.back", x0, y1 - t, z, x1, y1, z + h)
    S.box(f"{name}.left", x0, y0 + t, z, x0 + t, y1 - t, z + h)
    S.box(f"{name}.right", x1 - t, y0 + t, z, x1, y1 - t, z + h)


# --- the catalogued devices ------------------------------------------------------------------------------------
def weller(S, x0, z0):
    """Weller WES51 power unit, 114 x 91 x 150 mm (maker), hung on the pegboard, face to the room"""
    yf = -152.0
    S.box("wes51.body", x0, yf, z0, x0 + 114, -2, z0 + 91)
    S.box("wes51.panel", x0 + 3, yf - 2, z0 + 3, x0 + 111, yf + 0.5, z0 + 88)
    S.cyl("wes51.skirt", (x0 + 78, yf - 1.5, z0 + 42), (x0 + 78, yf - 6, z0 + 42), 23)
    S.cyl("wes51.knob", (x0 + 78, yf - 5.5, z0 + 42), (x0 + 78, yf - 22, z0 + 42), 15, r1=13)
    S.box("wes51.switch", x0 + 10, yf - 6, z0 + 56, x0 + 27, yf - 1.5, z0 + 80)
    S.cyl("wes51.socket", (x0 + 20, yf - 1.5, z0 + 22), (x0 + 20, yf - 24, z0 + 22), 10)
    S.cyl("wes51.led", (x0 + 62, yf - 1.5, z0 + 74), (x0 + 62, yf - 4, z0 + 74), 5, n=12)
    S.anchor("wes51", x0 + 57, -77, z0 + 45)


def iron(S, x0, y0):
    """the PES51 pencil in its stand, with the brass-wool tip cleaner"""
    z = TOP + G
    S.box("iron.stand", x0, y0, z, x0 + 78, y0 + 160, z + 14)
    S.cyl("iron.holder", (x0 + 39, y0 + 130, z + 34), (x0 + 39, y0 + 70, z + 80), 14, r1=17)
    S.cyl("iron.handle", (x0 + 39, y0 + 74, z + 77), (x0 + 39, y0 - 45, z + 168), 9.5)
    S.cyl("iron.post", (x0 + 39, y0 + 130, z + 13.5), (x0 + 39, y0 + 130, z + 36), 5, n=12)
    S.sphere("iron.brass", (x0 + 39, y0 + 32, z + 13 + 27), 28)
    S.anchor("iron", x0 + 39, y0 + 80, z + 7)


def sf303d(S, x0):
    """SparkFun 303D hot-air station, 126 x 110 x 224 mm (maker), on the plank, wand in its holder on the right"""
    z = SHELF + G
    yf = -250.0
    S.box("303d.body", x0, yf, z, x0 + 126, yf + 224, z + 110)
    S.box("303d.display", x0 + 12, yf - 2.5, z + 62, x0 + 72, yf + 0.5, z + 94)
    S.box("303d.switch", x0 + 90, yf - 6, z + 62, x0 + 110, yf + 0.5, z + 90)
    S.cyl("303d.air", (x0 + 64, yf + 0.5, z + 30), (x0 + 64, yf - 14, z + 30), 10.5)
    S.cyl("303d.temp", (x0 + 100, yf + 0.5, z + 30), (x0 + 100, yf - 14, z + 30), 10.5)
    S.cyl("303d.outlet", (x0 + 24, yf + 0.5, z + 30), (x0 + 24, yf - 12, z + 30), 11)
    xw = x0 + 126 + 26
    S.box("303d.holder", x0 + 125.5, yf + 34, z + 70, xw + 18, yf + 56, z + 78)
    S.cyl("303d.wand", (xw, yf + 46, z + 74), (xw, yf + 30, z + 236), 16)
    S.cyl("303d.nozzle", (xw, yf + 46, z + 76), (xw, yf + 52, z + 14), 7, n=12)
    # the hose: out of the front, down in front of the plank, round and back up to the wand. Every piece
    # stays clear of the plank, so the station is its own part
    S.tube("303d.hose", [(x0 + 24, yf - 11, z + 30), (x0 + 24, yf - 52, z + 30), (x0 + 30, yf - 58, z - 240),
                         (x0 + 100, yf - 58, z - 345), (x0 + 172, yf - 58, z - 240), (xw, yf - 52, z + 72),
                         (xw, yf + 30, z + 234)], 9)
    S.anchor("303d", x0 + 63, yf + 112, z + 55)


def klein(S, x0, y0):
    """Klein Tools MM300, 80 x 152 x 45 mm (maker), flat on the plank"""
    z = SHELF + G
    S.prism("mm300.body", rounded(x0, y0, x0 + 80, y0 + 152, 12), z, z + 45, axis="z")
    S.box("mm300.display", x0 + 13, y0 + 100, z + 44.5, x0 + 67, y0 + 138, z + 47)
    S.cyl("mm300.dial", (x0 + 40, y0 + 52, z + 44.5), (x0 + 40, y0 + 52, z + 52), 25)
    S.box("mm300.pointer", x0 + 36, y0 + 30, z + 51.5, x0 + 44, y0 + 74, z + 57)
    S.anchor("mm300", x0 + 40, y0 + 76, z + 22)


def fnirsi(S, x0, y0):
    """FNIRSI 2C53T, 89 x 167 x 35 mm (maker), flat on the table"""
    z = TOP + G
    S.prism("2c53t.body", rounded(x0, y0, x0 + 89, y0 + 167, 11), z, z + 35, axis="z")
    S.box("2c53t.screen", x0 + 14, y0 + 104, z + 34.5, x0 + 75, y0 + 152, z + 36.5)
    S.cyl("2c53t.pad", (x0 + 44.5, y0 + 68, z + 34.5), (x0 + 44.5, y0 + 68, z + 38), 19)
    for i, jx in enumerate((16, 35, 54, 73)):
        S.cyl(f"2c53t.jack{i}", (x0 + jx, y0 + 20, z + 34.5), (x0 + jx, y0 + 20, z + 37.5), 6, n=12)
    S.anchor("2c53t", x0 + 44.5, y0 + 83, z + 17)


def hiyiton(S, x0, y0):
    """Hiyiton V6 balance charger on its carton. Sizes from the video: about 135 x 145 x 38 mm on a 215 x 165 x 70 box"""
    z = TOP + G
    S.box("v6.carton", x0, y0, z, x0 + 215, y0 + 165, z + 70)
    c = z + 70 + G
    S.box("v6.body", x0 + 40, y0 + 12, c, x0 + 175, y0 + 157, c + 38)
    S.box("v6.lcd", x0 + 68, y0 + 80, c + 37.5, x0 + 147, y0 + 108, c + 40)
    for i in range(4):
        S.cyl(f"v6.key{i}", (x0 + 72 + 24 * i, y0 + 48, c + 37.5), (x0 + 72 + 24 * i, y0 + 48, c + 41), 6, n=12)
    S.anchor("v6", x0 + 107, y0 + 84, c + 19)


def rigol(S, x0, z0):
    """Rigol DS2102A, 362 x 180 x 131 mm (maker), hung on the pegboard"""
    yf = -135.0
    S.box("ds2102a.body", x0, yf, z0, x0 + 362, -4, z0 + 180)
    S.box("ds2102a.screen", x0 + 14, yf - 2, z0 + 46, x0 + 214, yf + 0.5, z0 + 164)
    S.box("ds2102a.keys", x0 + 219, yf - 3, z0 + 46, x0 + 233, yf + 0.5, z0 + 164)
    front = lambda n, px, pz, r, l=13: S.cyl(f"ds2102a.{n}", (x0 + px, yf + 0.5, z0 + pz), (x0 + px, yf - l, z0 + pz), r)
    front("multi", 330, 140, 16, 16)
    front("hscale", 256, 142, 9); front("hpos", 290, 142, 9)
    front("v1pos", 256, 100, 8); front("v1scale", 256, 66, 11)
    front("v2pos", 294, 100, 8); front("v2scale", 294, 66, 11)
    front("trig", 334, 96, 8)
    for i, px in enumerate((256, 294, 334)):
        front(f"bnc{i}", px, 24, 7.5, 16)
    S.box("ds2102a.usb", x0 + 60, yf - 2, z0 + 12, x0 + 110, yf + 0.5, z0 + 30)
    for i, px in enumerate((24, 298)):
        S.box(f"ds2102a.foot{i}", x0 + px, yf, z0 - 12, x0 + px + 40, yf + 60, z0 + 0.5)
    S.anchor("ds2102a", x0 + 181, -70, z0 + 90)


def owon(S, x0, y0):
    """OWON SPS3081, 82 x 142 x 226 mm (maker), on the table, face to the room"""
    z = TOP + G
    S.box("sps3081.body", x0, y0, z, x0 + 82, y0 + 226, z + 142)
    S.box("sps3081.panel", x0 + 4, y0 - 2, z + 6, x0 + 78, y0 + 0.5, z + 137)
    S.box("sps3081.display", x0 + 11, y0 - 3.5, z + 80, x0 + 71, y0 - 1.5, z + 126)
    S.cyl("sps3081.knob", (x0 + 57, y0 - 1.5, z + 52), (x0 + 57, y0 - 17, z + 52), 13)
    for i, pz in enumerate((62, 48, 34)):
        S.box(f"sps3081.keya{i}", x0 + 10, y0 - 4, z + pz, x0 + 22, y0 - 1.5, z + pz + 8)
        S.box(f"sps3081.keyb{i}", x0 + 27, y0 - 4, z + pz, x0 + 39, y0 - 1.5, z + pz + 8)
    for i, px in enumerate((16, 41, 66)):
        S.cyl(f"sps3081.post{i}", (x0 + px, y0 - 1.5, z + 18), (x0 + px, y0 - 22, z + 18), 7)
    S.anchor("sps3081", x0 + 41, y0 + 113, z + 71)


def skytop(S, x0, z0):
    """SkyTopPower STP6005D hung on the pegboard, its face to the left. Sizes from the video: about 260 x 155 x 85 mm"""
    y0, y1 = -89.0, -4.0
    S.box("stp6005d.body", x0, y0, z0, x0 + 260, y1, z0 + 155)
    S.box("stp6005d.terminals", x0 - 14, y0, z0, x0 + 0.5, y1, z0 + 34)
    S.box("stp6005d.display", x0 - 2.5, y0 + 8, z0 + 96, x0 + 0.5, y1 - 8, z0 + 148)
    for i, (py, pz) in enumerate(((-68, 80), (-30, 74), (-68, 56), (-30, 50))):
        S.cyl(f"stp6005d.knob{i}", (x0 + 0.5, py, z0 + pz), (x0 - 17, py, z0 + pz), 9)
    for i, py in enumerate((-72, -46, -20)):
        S.cyl(f"stp6005d.post{i}", (x0 - 13.5, py, z0 + 17), (x0 - 32, py, z0 + 17), 6.5)
    for i in range(3):                                           # the three banks of vent slots on the side
        S.box(f"stp6005d.vent{i}", x0 + 60, y0 - 1.2, z0 + 22 + 44 * i, x0 + 130, y0 + 0.5, z0 + 50 + 44 * i)
    S.anchor("stp6005d", x0 + 130, -46, z0 + 78)


def adi2(S, x0, yf):
    """RME ADI-2 Pro EX, 215 x 44 x 160 mm (maker), on the table with its face to the front; yf is the face"""
    z = TOP + G
    S.box("adi2.body", x0, yf, z + 5, x0 + 215, yf + 160, z + 44)
    for i, (px, py) in enumerate(((18, 18), (197, 18), (18, 142), (197, 142))):
        S.cyl(f"adi2.foot{i}", (x0 + px, yf + py, z), (x0 + px, yf + py, z + 5.5), 8, n=12)
    front = lambda n, px, pz, r, l: S.cyl(f"adi2.{n}", (x0 + px, yf + 0.5, z + pz), (x0 + px, yf - l, z + pz), r, n=16)
    front("standby", 14, 24.5, 4.5, 2)
    front("phones0", 34, 24.5, 6, 2.5); front("phones1", 56, 24.5, 6, 2.5)
    front("volume", 88, 24.5, 13, 14)
    S.box("adi2.screen", x0 + 110, yf - 1, z + 11, x0 + 160, yf + 0.5, z + 38)
    for i, (px, pz) in enumerate(((169, 31), (181, 31), (169, 18), (181, 18))):
        S.box(f"adi2.key{i}", x0 + px - 4, yf - 1.5, z + pz - 4, x0 + px + 4, yf + 0.5, z + pz + 4)
    front("enc1", 200, 33, 5.5, 9); front("enc2", 200, 16, 5.5, 9)
    S.anchor("adi2", x0 + 107, yf + 80, z + 25)


def computer(S, x_mini, x_mon):
    """what else is on the middle table: a Mac mini (127 mm square, 50 tall), a monitor and webcam, the hubs"""
    z = TOP + G
    S.prism("macmini.body", rounded(x_mini, -360, x_mini + 127, -233, 26), z, z + 50, axis="z")
    S.box("monitor.foot", x_mon - 95, -300, z, x_mon + 95, -125, z + 9)
    S.box("monitor.neck", x_mon - 32, -166, z + 8.5, x_mon + 32, -150, z + 330)
    S.box("monitor.panel", x_mon - 270, -180, z + 105, x_mon + 270, -165.5, z + 430)
    S.box("monitor.glass", x_mon - 262, -181.5, z + 118, x_mon + 262, -179.5, z + 422)
    S.box("monitor.webcam", x_mon + 150, -200, z + 429.5, x_mon + 245, -168, z + 458)
    S.cyl("monitor.lens", (x_mon + 198, -199.5, z + 444), (x_mon + 198, -206, z + 444), 9, n=12)
    S.box("hub.long", x_mini - 60, -330, z, x_mini - 25, -220, z + 13)
    S.box("hub.a", x_mini - 180, -470, z, x_mini - 115, -405, z + 16)
    S.box("hub.b", x_mini - 165, -580, z, x_mini - 100, -515, z + 16)


# --- the three tables ------------------------------------------------------------------------------------------
def power_table(S, cut=None):
    x0, x1 = TABLES["C"]
    table(S, "tablec", x0, x1, cut)
    tray(S, "trayc", x0 + 560, -440, x0 + 1040, -90)
    S.box("breadboard", x0 + 700, -210, TOP + G + 6 + G, x0 + 865, -155, TOP + G + 6 + G + 9)
    owon(S, x1 - 110, -330)
    skytop(S, x1 - 330, TOP + 250)


def computer_table(S, cut=None):
    x0, x1 = TABLES["B"]
    table(S, "tableb", x0, x1, cut)
    rigol(S, x0 + 110, TOP + 260)
    # left of the monitor (its panel starts at x1 - 545): the RME converter, and the Mac mini beside that
    adi2(S, x1 - 545 - 30 - 215, -390)
    computer(S, x1 - 545 - 30 - 215 - 25 - 127, x1 - 275)


def solder_table(S, cut=None):
    x0, x1 = TABLES["A"]
    table(S, "tablea", x0, x1, cut)
    hiyiton(S, x0 + 40, -340)
    fnirsi(S, x0 + 380, -560)
    tray(S, "trayb", x0 + 620, -330, x0 + 1070, -40)
    tray(S, "traya", x0 + 700, -615, x0 + 1220, -355)
    z = TOP + G + 6 + G
    S.ring("tape", (x0 + 930, -480, z), 62, 38, 48)
    S.cyl("spool.core", (x0 + 1080, -545, z), (x0 + 1080, -545, z + 44), 16)
    S.cyl("spool.lower", (x0 + 1080, -545, z), (x0 + 1080, -545, z + 4), 31)
    S.cyl("spool.upper", (x0 + 1080, -545, z + 40), (x0 + 1080, -545, z + 44), 31)
    iron(S, x0 + 1262, -315)
    weller(S, x0 + 1345, TOP + 230)
    sf303d(S, x0 + 1070)
    klein(S, x0 + 20, -205)
    # on the pegboard, plain: the T-square over the gap, a shelf with the wire boxes and a lens, the painted
    # board, the marker shelf, the screwdriver rail
    xg = x0 - 20
    S.box("tsquare.blade", xg - 17, -5, TOP - 70, xg + 17, -2, TOP + 470)
    S.prism("tsquare.head", [(xg - 165, TOP + 432), (xg + 165, TOP + 432), (xg + 40, TOP + 487), (xg - 40, TOP + 487)],
            -9, -2, axis="y")
    S.box("wires.shelf", x0 + 150, -112, TOP + 330, x0 + 450, -0.5, TOP + 348)
    S.box("wires.box0", x0 + 170, -90, TOP + 348.5, x0 + 330, -15, TOP + 408)
    S.box("wires.box1", x0 + 185, -92, TOP + 408.5, x0 + 340, -17, TOP + 466)
    S.cyl("wires.lens", (x0 + 385, -55, TOP + 348.5), (x0 + 385, -55, TOP + 400), 32)
    S.prism("art.board", rounded(x0 + 520, TOP + 2, x0 + 740, TOP + 345, 30), -16, -1, axis="y")
    S.box("pens.shelf", x0 + 780, -100, TOP + 250, x0 + 1020, -0.5, TOP + 268)
    S.box("pens.block0", x0 + 800, -40, TOP + 268.5, x0 + 875, -28, TOP + 350)
    S.box("pens.block1", x0 + 890, -40, TOP + 268.5, x0 + 965, -28, TOP + 350)
    S.box("drivers.rail", x0 + 930, -48, TOP + 520, x0 + 1230, -0.5, TOP + 536)
    S.cyl("drivers.d0", (x0 + 990, -24, TOP + 536.5), (x0 + 1150, -24, TOP + 548), 9, n=12)


CUT = 300.0            # a close-up shows this much of the table under its surface


def bench(zone):
    S = Scene(f"electronics bench, zone {zone}; sizes: makers' figures for the catalogued devices, the rest read off the video")
    cut = None if zone == "bench" else CUT
    room(S, *ZONES[zone], cut=cut)
    if zone in ("bench", "power"):
        power_table(S, cut)
    if zone in ("bench", "computer"):
        computer_table(S, cut)
    if zone in ("bench", "solder"):
        solder_table(S, cut)
    return S


# --- the printer table -----------------------------------------------------------------------------------------
def printers():
    """Bambu Lab P1S, 389 x 389 x 458 mm (maker), and X2D, 392 x 406 x 478 mm (maker), with an AMS 2 Pro on the
    X2D (size from the video: about 370 x 280 x 225 mm). The table is a wood top on a dark metal frame (video)."""
    S = Scene("printer table; sizes: makers' figures for the two printers, the rest read off the video")
    T = 760.0
    W, D = 1200.0, 560.0
    S.box("ptable.top", 0, -D, T - 36, W, 0, T)
    for i, lx in enumerate((30, W - 62)):
        for j, ly in enumerate((-D + 30, -62)):
            S.box(f"ptable.leg{i}{j}", lx, ly, 0, lx + 32, ly + 32, T - 36 - G)
        S.box(f"ptable.side{i}", lx, -D + 62, T - 36 - G - 32, lx + 32, -62, T - 36 - G)
        S.box(f"ptable.low{i}", lx, -D + 62, 120, lx + 32, -62, 152)
    S.box("ptable.back", 62, -62, 120, W - 62, -30, 152)
    z = T + G

    def printer(name, x0, w, d, h, y_front):
        S.box(f"{name}.body", x0, y_front, z, x0 + w, y_front + d, z + h)
        S.box(f"{name}.door", x0 + 22, y_front - 3, z + 34, x0 + w - 22, y_front + 0.5, z + h - 76)
        S.box(f"{name}.handle", x0 + w - 60, y_front - 12, z + h * 0.42, x0 + w - 32, y_front - 2.5, z + h * 0.42 + 12)
        S.box(f"{name}.lid", x0 + 14, y_front + 14, z + h - 0.5, x0 + w - 14, y_front + d - 14, z + h + 6)
        return x0, y_front

    # P1S on the left, its small screen at the top left of the front
    px, py = printer("p1s", 120, 389, 389, 458, -470)
    S.box("p1s.screen", px + 18, py - 14, z + 458 - 58, px + 104, py + 0.5, z + 458 - 26)
    S.cyl("p1s.dial", (px + 84, py - 13.5, z + 458 - 42), (px + 84, py - 19, z + 458 - 42), 9, n=12)
    S.anchor("p1s", px + 194, py + 194, z + 229)

    # X2D on the right with the AMS 2 Pro on top; its touch screen leans at the top left of the front
    xx, xy = printer("x2d", 600, 392, 406, 478, -500)
    S.prism("x2d.screen", [(xy - 2.5, z + 478 - 62), (xy - 38, z + 478 - 50), (xy - 30, z + 478 - 26), (xy + 0.5, z + 478 - 30)][::-1],
            xx + 20, xx + 150, axis="x")
    S.box("x2d.spoolarm", xx + 392 - 0.5, xy + 150, z + 300, xx + 392 + 60, xy + 170, z + 320)
    S.cyl("x2d.spool", (xx + 392 + 22, xy + 160, z + 310), (xx + 392 + 60, xy + 160, z + 310), 95, n=24)
    S.anchor("x2d", xx + 196, xy + 203, z + 239)
    az = z + 478 + 6 + G
    ax, ay = xx + 10, xy + 60
    S.box("ams.base", ax, ay, az, ax + 372, ay + 280, az + 110)
    half = [(ay + 140 + 138 * __import__("math").cos(__import__("math").radians(a)),
             az + 109.5 + 118 * __import__("math").sin(__import__("math").radians(a))) for a in range(0, 181, 15)]
    S.prism("ams.lid", half, ax + 6, ax + 366, axis="x")
    for i in range(4):
        S.box(f"ams.feeder{i}", ax + 30 + 84 * i, ay - 6, az + 28, ax + 78 + 84 * i, ay + 0.5, az + 92)
    S.anchor("ams", ax + 186, ay + 140, az + 55)
    return S


def volume(verts, faces):
    return sum((verts[a][0] * (verts[b][1] * verts[c][2] - verts[b][2] * verts[c][1])
                - verts[a][1] * (verts[b][0] * verts[c][2] - verts[b][2] * verts[c][0])
                + verts[a][2] * (verts[b][0] * verts[c][1] - verts[b][1] * verts[c][0])) for a, b, c in faces) / 6


# The meshes VMK draws are scaled down. The pen boils when wiggle's knob is turned, and that knob stands on the
# floor 60 units right of the model's middle (draw.py clicks it there), so a drawn model has to be narrower than
# about 96 units. A board is; a 4.9 m bench is not. The full-size meshes (1 unit = 1 mm) go to OUTDIR/fullsize.
DRAW_SCALE = {"bench": 1 / 52, "solder": 1 / 22, "computer": 1 / 22, "power": 1 / 22, "printers": 1 / 15}
# a point inside each piece of wood (table bases, trays, the plank), by scene, in mm
WOOD = {
    "power": [(80, -550, 700), (600, -430, TOP + 10), (600, -200, TOP + 610 + 20)],
    "computer": [(1450, -550, 700), (1900, -200, TOP + 610 + 20)],
    "solder": [(2710, -550, 700), (3260, -320, TOP + 10), (3340, -605, TOP + 10), (3300, -200, TOP + 610 + 20)],
    "printers": [],
}
WOOD["bench"] = WOOD["power"][:2] + WOOD["computer"][:1] + WOOD["solder"]


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "."
    os.makedirs(f"{out}/fullsize", exist_ok=True)
    anchors = {}
    for name in ("bench", "solder", "computer", "power", "printers"):
        S = printers() if name == "printers" else bench(name)
        inside_out = [n for n, v, f in S.solids if volume(v, f) <= 0]
        if inside_out:
            sys.exit(f"bench.py: {name}: solids wound inside out: {' '.join(inside_out)}")
        k = DRAW_SCALE[name]
        S.write(f"{out}/fullsize/{name}.obj")
        n, v = S.write(f"{out}/{name}.obj", scale=k)
        xs = [p[0] * k for _, verts, _ in S.solids for p in verts]
        anchors[name] = {"scale": k, "gap": G * k, "at": S.anchors, "wood": WOOD[name]}
        print(f"{name}.obj  {n} solids, {v} vertices, drawn at 1:{round(1 / k)}, {max(xs) - min(xs):.1f} units wide")
        pt = lambda p: ",".join("%.5f" % (c * k) for c in p)
        words = [f"--join {0.2 * G * k:.5f}"] + [f"--paint {pt(p)}=orange" for p in S.anchors.values()] \
            + [f"--paint {pt(p)}=grey" for p in WOOD[name]] + (["--paint board=grey"] if name == "printers" else [])
        print("  " + " ".join(words))
        print("  in that order: " + " ".join(S.anchors))
    json.dump(anchors, open(f"{out}/anchors.json", "w"), indent=1)


if __name__ == "__main__":
    main()
