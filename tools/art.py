"""Draws every picture in the game and converts it for the SNES.

Run `python3 tools/art.py` to write res/*.bin, src/gfx.asm, src/gfx.h and
preview PNGs in build/preview/."""
import math, os
import numpy as np
from PIL import Image
from pix import *

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES, PREV = os.path.join(ROOT, "res"), os.path.join(ROOT, "build", "preview")
os.makedirs(RES, exist_ok=True)
os.makedirs(PREV, exist_ok=True)

INK = "#181830"
WHITE = "#f8f8f8"

WORLD_W = 3840
BINS = [420 + 352 * i for i in range(8)]  # bin centre, world x
PIT_X = 3584                              # big container at the dump
KIDS = [300 + 704 * i for i in range(5)]   # children who wave


def save(name, a, scale=3):
    Image.fromarray(a).resize((a.shape[1] * scale, a.shape[0] * scale), Image.NEAREST).save(os.path.join(PREV, name + ".png"))


# =================================================================== truck
GREEN = dict(main="#30b048", light="#70e070", dark="#188038", deep="#105028")
T = dict(**GREEN, grey="#b8c0c8", mid="#788090", dark2="#404858", glass="#68c0f0", shine="#c8f0f8",
         amber="#f8a020", red="#e83838", skin="#f0b888", yellow="#f8d030")
PAL_TRUCK = [None] + [rgb(c) for c in (INK, WHITE, T["grey"], T["mid"], T["dark2"], T["main"], T["light"], T["dark"],
                                     T["deep"], T["glass"], T["shine"], T["amber"], T["red"], T["skin"], T["yellow"])]


def wheel(c, x, y):
    c.ell(x, y, 11.5, 11.5, INK)
    c.ell(x, y, 10, 10, T["dark2"])
    c.ell(x, y, 7.5, 7.5, INK)


def draw_cab():
    """Cab, chassis and wheels: 128x64, facing right."""
    c = Cv(128, 64)
    c.rect(4, 49, 122, 56, T["dark2"])               # chassis, kept below row 48 (see BOX)
    c.rect(4, 49, 122, 50.5, T["mid"])
    c.rect(44, 51, 68, 58, T["mid"])                 # tank
    c.rect(44, 51, 68, 53, T["grey"])
    c.rr(89, 12, 124, 53, 7, T["main"], "1111")      # cab body
    c.rr(89, 12, 122, 17, 4, T["light"], "1100")
    c.rect(89, 44, 124, 53, T["dark"])
    c.poly([(97, 18), (119, 18), (122, 33), (97, 33)], INK)
    c.poly([(98, 19), (118, 19), (121, 32), (98, 32)], T["glass"])
    # driver
    c.ell(106, 27, 5, 5.5, T["skin"])
    c.rr(100.5, 19.5, 111, 24, 3, T["amber"], "1100")
    c.rect(106, 22.6, 114, 24.4, T["amber"])
    c.rect(108, 25.5, 109.4, 28, INK)                # eye
    c.rect(107, 30, 110.4, 31, T["red"])             # smile
    c.rect(98, 31, 112, 32.2, T["dark2"])
    c.poly([(114, 19), (116.5, 19), (119.5, 32), (117, 32)], T["shine"])
    c.rect(97, 37, 103, 39, T["deep"])               # handle
    c.rect(95, 35, 95.9, 52, T["deep"])              # door line
    c.rect(89, 41, 124, 43, WHITE)                   # stripe
    c.rr(118, 44, 125, 50, 2, WHITE)                 # headlight
    c.rect(120, 46, 125, 49, T["amber"])
    c.rr(108, 51, 127, 57, 2, T["grey"])             # bumper
    c.rect(108, 54, 127, 57, T["mid"])
    c.rr(100, 7, 110, 12.5, 3, T["amber"], "1100")   # beacon
    c.rect(102, 8, 104, 10.5, WHITE)
    for x in (24, 103):                              # wheel arches
        c.ell(x, 52, 14, 14, INK, 180, 360)
        wheel(c, x, 52)
    a = c.done(INK)
    a[:48, :80] = 0  # the box pictures carry the top of the rear wheel
    return a


def rear_wheel_top():
    c = Cv(48, 64)
    c.ell(24, 52, 14, 14, INK, 180, 360)
    wheel(c, 24, 52)
    return c.done(INK)[:48]


def draw_hub(a):
    c = Cv(16, 16)
    c.tf = rot(8, 8, a)
    c.ell(8, 8, 6, 6, T["grey"])
    c.ell(8, 8, 4.6, 4.6, WHITE)
    for k in range(0, 360, 120):
        b = math.radians(k)
        c.ell(8 + 3.1 * math.cos(b), 8 + 3.1 * math.sin(b), 1.35, 1.35, T["dark2"])
    c.ell(8, 8, 1.3, 1.3, T["amber"])
    return c.done()


BOX_OX, BOX_OY = 16, 64  # room around the box for tipping


SIDE, FRONT, REAR, FLOOR = range(4)                # FLOOR: the tipping-floor scene
TRUCK_KINDS = ("side", "front", "rear", "floor")


def draw_side_arm(c, grabber):
    """The side loader's arm folded against the truck, drawn in the truck's own colors."""
    c.rect(70, -5, 80, 46, INK)                      # striped pole, taller than the truck
    c.rect(71.4, -3.6, 78.6, 46, T["yellow"])
    c.rect(76.4, -3.6, 78.6, 46, T["amber"])
    for y in range(0, 46, 8):
        c.rect(73, y, 76.6, y + 3, INK)
    if grabber:
        c.rect(62, 23, 88, 35, INK)
        c.rect(63, 24.4, 87, 33.6, T["yellow"])
        c.rect(63, 29.6, 87, 33.6, T["amber"])
        for x in (60, 80):                           # its two hands
            c.rr(x, 20, x + 9, 38, 2, INK)
            c.rr(x + 1.4, 21.4, x + 7.6, 36.6, 1.4, T["yellow"])
            c.rect(x + 2, 31, x + 7, 36, T["amber"])


def draw_box(deg, kind=SIDE, grabber=True):
    """Garbage box. Returns an image whose origin is (-BOX_OX, -BOX_OY) from the truck's."""
    c = Cv(128, 128)
    t = rot(6, 46, -deg)
    c.tf = lambda x, y: (lambda p: (p[0] + BOX_OX, p[1] + BOX_OY))(t(x, y))
    if kind == SIDE:
        c.poly([(8, 5), (58, 5), (64, 13), (86, 13), (86, 46), (6, 46), (5, 16)], T["main"])
        c.poly([(8, 5), (58, 5), (61, 9), (7, 9)], T["light"])
        c.rect(64, 13, 86, 17, T["dark2"])           # hopper opening
        c.rect(62, 13, 65, 24, T["light"])
        c.rect(65, 17, 86, 19, T["light"])
        ribs, bx = (20, 62), 41
    elif kind == FRONT:
        c.poly([(8, 3), (50, 3), (56, 12), (80, 12), (84, 8), (87, 8), (87, 46), (6, 46), (5, 14)], T["main"])
        c.poly([(8, 3), (50, 3), (53, 7), (7, 7)], T["light"])
        c.poly([(56, 12), (80, 12), (78, 18), (58, 18)], T["dark2"])   # wide open top
        c.rect(83, 8, 87, 46, T["light"])
        c.rect(57, 18, 83, 20, T["light"])
        ribs, bx = (16, 52), 35
    else:
        c.poly([(20, 2), (80, 2), (87, 9), (87, 46), (8, 46), (8, 22)], T["main"])
        c.poly([(20, 2), (80, 2), (84, 6), (17, 6)], T["light"])
        ribs, bx = (30, 76), 54
    c.poly([(5 if kind != REAR else 8, 39), (87 if kind != SIDE else 86, 39), (87 if kind != SIDE else 86, 46), (6 if kind != REAR else 8, 46)], T["dark"])
    for x in ribs:
        c.rect(x, 9, x + 2, 39, T["dark"])
    c.ell(bx, 24, 12.5, 12.5, WHITE)                 # badge: smiling bin-day star
    c.star(bx, 25, 11, T["amber"], inner=.55)
    c.rect(bx - 3, 22, bx - 1.4, 25, INK)
    c.rect(bx + 1.6, 22, bx + 3.2, 25, INK)
    c.poly([(bx - 3.5, 27), (bx + 3.7, 27), (bx + 2, 30), (bx - 1.8, 30)], T["red"])
    if kind == SIDE:
        draw_side_arm(c, grabber)
    px, py = (7, 9) if kind != REAR else (20, 4)     # tailgate hinge
    if deg:
        if kind == REAR:
            c.poly([(20, 4), (25, 6), (20, 46), (8, 46), (8, 22)], INK)
        else:
            c.poly([(5, 16), (10, 12), (12, 46), (6, 46)], INK)   # open back
        hinge = t(px, py)
        h = rot(hinge[0], hinge[1], min(deg, 34) * .9)
        c.tf = lambda x, y: (lambda p: (p[0] + BOX_OX, p[1] + BOX_OY))(h(x - px + hinge[0], y - py + hinge[1]))
    if kind == REAR:                                 # deep back with an open mouth
        c.poly([(20, 3), (25, 3), (25, 39), (20, 46), (1, 46), (1, 40), (6, 22)], T["dark"])
        c.poly([(20, 3), (22, 3), (8, 23), (6, 22)], T["light"])
        c.poly([(7, 24), (18, 24), (15, 41), (1.5, 41)], INK)
        c.poly([(9, 26), (15, 26), (13, 31), (7, 31)], T["dark2"])
        c.rect(1, 41, 17, 46, T["mid"]); c.rect(1, 41, 17, 42.4, T["grey"])
        c.rect(18, 40, 22, 44, T["red"])
    elif deg:
        c.rr(3, 8, 10, 46, 3, T["dark"])
        c.rect(4, 14, 6, 40, T["light"])
    else:
        c.rr(3, 9, 11, 46, 3, T["dark"])
        c.rect(4.5, 14, 6.5, 40, T["light"])
        c.rect(3, 40, 8, 44, T["red"])
    a = c.done(INK)
    blit(a, rear_wheel_top(), BOX_OX, BOX_OY)
    return a


# Front loader arm: turns about ARM_P; the load sits at LOAD from the truck's corner.
ARM_OX, ARM_OY = 32, 80
ARM_P = (84, 38)
LOAD = (150, 66)
LIFTS = [12.5 * i for i in range(11)]


def draw_arm(deg, rest=False):
    """Lift arm with forks. Origin is (-ARM_OX, -ARM_OY) from the truck's."""
    c = Cv(224, 160)
    t = rot(*ARM_P, -deg)
    c.tf = lambda x, y: (lambda p: (p[0] + ARM_OX, p[1] + ARM_OY))(t(x, y))
    px, py = ARM_P
    c.line(px, py, 132, 36, 5, T["amber"])
    if rest:                                         # forks folded up in front of the cab
        c.line(133, 36, 133, 47, 5, T["amber"])
        c.line(137, 46, 137, 22, 2.6, T["grey"])
        c.line(133, 45, 137, 45, 3, T["mid"])
    else:
        c.line(132, 36, 132, 70, 5, T["amber"])
        c.line(132, 71, 148, 71, 3, T["grey"])             # the rest is behind the dumpster
    c.line(px + 4, py - 1.4, 130, 34.8, 1, WHITE)
    c.ell(132, 36, 3.6, 3.6, T["amber"]); c.ell(132, 36, 1.4, 1.4, T["dark2"])
    c.ell(px, py, 4.4, 4.4, T["mid"]); c.ell(px, py, 1.8, 1.8, WHITE)
    return c.done(INK)


def lift_spot(deg):
    """Centre of the dumpster, from the truck's corner, with the arm turned."""
    return rot(*ARM_P, -deg)(*LOAD)


def front_cab():
    """Cab with the resting arm painted on (saves sprites), and what sticks out in front."""
    arm = draw_arm(0, rest=True)
    cab = draw_cab()
    blit(cab, arm, -ARM_OX, -ARM_OY)
    arm[:, :ARM_OX + 128] = 0
    return cab, arm


# ============================================================ bins and trash
B = dict(main="#3078e8", light="#70b0f8", dark="#1850b0", deep="#103070", steel="#a0a8b8", yellow="#f8d030",
         gold="#d08818", brown="#905028", red="#e84038", green="#58c048", pink="#f898b0")
PAL_BIN = [None] + [rgb(c) for c in (INK, WHITE, B["main"], B["light"], B["dark"], B["deep"], B["steel"], B["yellow"],
                                   B["gold"], B["brown"], B["red"], B["green"], B["pink"])]


def draw_bin(deg=0, lid=0, happy=False):
    """Wheelie bin with a face, 32x32, turned about its middle."""
    c = Cv(32, 32)
    c.tf = rot(16, 17, deg)
    body = [(6.5, 8), (25.5, 8), (23, 29), (9, 29)]
    c.poly([(7, 7), (11.4, 7), (12.4, 31), (9.4, 31)], INK)
    c.poly(body, B["main"])
    c.poly([(6.5, 8), (10, 8), (11.6, 29), (9, 29)], B["light"])
    c.poly([(22.4, 8), (25.5, 8), (23, 29), (20.6, 29)], B["dark"])
    c.ell(10.5, 29, 2.6, 2.6, B["deep"])
    c.ell(21.5, 29, 2.6, 2.6, B["deep"])
    for x in (12.6, 18.8):
        c.rr(x - 1.6, 12.4, x + 1.8, 17.2, 1.4, WHITE)
        c.rect(x - .2, 13.8, x + 1.5, 16.6, INK)
    if happy:
        c.poly([(12, 19.5), (20.4, 19.5), (18.6, 23.6), (13.8, 23.6)], INK)
        c.rect(14, 22, 18.4, 23.6, B["red"])
    else:
        c.rect(13, 20.2, 19.6, 21.5, INK)
        c.rect(12, 19, 13.4, 20.6, INK)
        c.rect(19.2, 19, 20.6, 20.6, INK)
    base = c.tf
    if lid:
        h = rot(7, 8, lid)
        c.tf = lambda x, y: base(*h(x, y))
    c.rr(5, 4, 27, 8.6, 2, B["light"])
    c.rect(5.5, 7, 26.5, 8.6, B["dark"])
    return c.done(INK)


def draw_dumpster(deg=0, lid=0, happy=False):
    """Steel dumpster with a face, 32x32."""
    c = Cv(32, 32)
    c.tf = rot(16, 17, deg)
    c.poly([(2, 9), (30, 9), (30, 20), (27, 28.5), (5, 28.5), (2, 20)], B["main"])
    c.poly([(2, 9), (5, 9), (5, 20), (7, 28.5), (5, 28.5), (2, 20)], B["light"])
    c.poly([(27, 9), (30, 9), (30, 20), (27, 28.5), (25, 28.5), (27, 20)], B["dark"])
    for x in (1, 25.5):                                # fork pockets
        c.rect(x, 21, x + 5.5, 25, B["gold"]); c.rect(x, 21, x + 5.5, 22.4, B["yellow"])
    c.ell(8, 29, 2.3, 2.3, B["deep"]); c.ell(24, 29, 2.3, 2.3, B["deep"])
    for x in (11.6, 19.6):
        c.rr(x - 1.8, 11.6, x + 2, 17, 1.5, WHITE)
        c.rect(x - .2, 13, x + 1.7, 16.2, INK)
    if happy:
        c.poly([(11, 19), (21.4, 19), (19, 24), (13.4, 24)], INK)
        c.rect(13.6, 22.2, 19, 24, B["red"])
    else:
        c.rect(12.6, 20.4, 20, 21.8, INK)
        c.rect(11.4, 19, 13, 20.8, INK); c.rect(19.6, 19, 21.2, 20.8, INK)
    base = c.tf
    if lid:
        h = rot(3, 9, lid)
        c.tf = lambda x, y: base(*h(x, y))
    c.rr(1, 5, 31, 9.6, 2, B["deep"])
    c.rect(2, 5.6, 30, 7, B["steel"])
    return c.done(INK)


def draw_claw():
    """Grabber, drawn behind the bin: only the two hands show."""
    c = Cv(32, 16)
    c.rect(3, 4, 29, 11, B["yellow"])
    c.rect(3, 8.5, 29, 11, B["gold"])
    c.rr(1, 2, 7.6, 14, 2, B["yellow"])
    c.rr(24.4, 2, 31, 14, 2, B["yellow"])
    c.rect(2.4, 9.5, 6.4, 13, B["gold"])
    c.rect(25.6, 9.5, 29.6, 13, B["gold"])
    return c.done(INK)


def draw_mast():
    c = Cv(16, 16)
    c.rect(4, 0, 12, 16, INK)
    c.rect(5, 0, 11, 16, B["yellow"])
    c.rect(9, 0, 11, 16, B["gold"])
    c.rect(6.5, 5, 9.5, 8, INK)
    c.rect(6.5, 13, 9.5, 16, INK)
    return c.done()


def draw_trash(i):
    c = Cv(16, 16)
    if i == 0:    # bag
        c.ell(8, 10, 5.6, 4.9, B["deep"])
        c.ell(6.2, 8.5, 1.8, 1.6, B["light"])
        c.poly([(5, 2), (11, 2), (9, 6), (7, 6)], B["deep"])
        c.rect(6, 5, 10, 6.2, B["yellow"])
    elif i == 1:  # banana peel
        c.line(8, 3, 8, 7, 3, B["gold"])
        for a, b in ((2.5, 12), (8, 14), (13.5, 12)):
            c.line(8, 6, a, b, 3.6, B["yellow"])
        c.ell(8, 6.5, 2.6, 2, B["yellow"])
    elif i == 2:  # apple core
        c.ell(8, 5, 4.6, 2.6, B["red"])
        c.ell(8, 12.4, 4.6, 2.4, B["red"])
        c.rect(6.2, 5, 9.8, 13, WHITE)
        c.rect(7.4, 8, 8.6, 10, B["brown"])
        c.line(8, 4, 10, 1.4, 1.4, B["brown"])
    elif i == 3:  # fish bone
        c.line(3, 8, 13, 8, 1.6, WHITE)
        for x in (6, 8.5, 11):
            c.line(x, 4.5, x, 11.5, 1.2, WHITE)
        c.poly([(1.4, 8), (4.6, 4.6), (4.6, 11.4)], WHITE)
        c.poly([(12.6, 8), (15, 4.8), (15, 11.2)], WHITE)
    else:         # can
        c.rr(4, 3, 12, 14, 1.5, B["steel"])
        c.rect(4, 5.5, 12, 11.5, B["red"])
        c.ell(8, 8.5, 2, 2, WHITE)
    return c.done(INK)


def draw_heap(i):
    """Heap of trash to push around the tipping floor, 32x16."""
    c = Cv(32, 24)
    c.ell(16, 25, 14.5, 15, B[("brown", "dark", "deep")[i]])
    for x, y, q, col in (((9, 17, 5.5, "deep"), (22, 18, 5, "dark"), (16, 14, 4.5, "green")), ((8, 18, 5, "brown"), (23, 17, 5.5, "deep"), (15, 14, 4.5, "pink")),
                         ((8, 18, 5, "dark"), (24, 18, 5, "brown"), (16, 14, 4.5, "gold")))[i]:
        c.ell(x, y, q, q * .85, B[col]); c.ell(x - q * .35, y - q * .35, q * .3, q * .25, B["light"])
    a = c.done(INK)
    t = draw_trash((1, 2, 4)[i])
    blit(a, t[:, ::-1] if i == 1 else t, 14 if i else 4, 8)
    a[23:] = a[22:23]
    return a[8:24]


def draw_pile():
    c = Cv(96, 32)
    c.ell(48, 34, 38, 26, B["brown"])
    c.ell(28, 20, 12, 9, B["deep"]); c.ell(25, 17, 3, 2.4, B["light"])
    c.ell(64, 17, 13, 10, B["dark"]); c.ell(60, 13, 3.4, 2.6, B["light"])
    c.ell(46, 13, 9, 8, B["deep"]); c.ell(43, 10, 2.4, 2, B["light"])
    c.ell(82, 26, 10, 7, B["green"])
    c.ell(17, 27, 7, 6, B["pink"])
    a = c.done(INK)
    for i, x, y in ((1, 34, 14), (2, 52, 16), (4, 72, 16), (3, 12, 15), (1, 82, 17)):
        blit(a, draw_trash(i), x, y)
    a[31:] = a[30:31]
    a[:, 48:] = a[:, 47::-1]  # mirrored to save sprite tiles
    return a[:, 8:88]


# ==================================================================== cars
def car_pal(main, light, dark):
    return [None] + [rgb(c) for c in (INK, WHITE, main, light, dark, "#68c0f0", "#c8f0f8", "#404858", "#b8c0c8",
                                    "#f8d860", "#f8a020", "#f0b888", "#784020")]


CAR = ("#e84040", "#f89080", "#a82030")


def draw_car():
    c = Cv(64, 32)
    m, l, d = CAR
    c.rr(3, 13, 61, 26, 5, m)
    c.poly([(14, 14), (21, 3), (42, 3), (51, 14)], m)
    c.poly([(21, 3), (42, 3), (43.5, 5), (19.7, 5)], l)
    c.poly([(18, 14), (23, 6), (31, 6), (31, 14)], "#68c0f0")
    c.poly([(34, 6), (41, 6), (47, 14), (34, 14)], "#68c0f0")
    c.ell(39.4, 11, 2.8, 3.2, "#f0b888")
    c.rr(36, 6.6, 42, 9.4, 1.4, "#784020")
    c.poly([(21.6, 11), (25, 6), (27, 6), (22.6, 13)], "#c8f0f8")
    c.rect(4, 14.5, 58, 16, l)
    c.rect(4, 22, 60, 26, d)
    c.rect(57, 16, 61, 20, "#f8d860")
    c.rect(3, 16, 5.6, 20, "#f8a020")
    for x in (16, 48):
        c.ell(x, 25, 6.4, 6.4, INK)
        c.ell(x, 25, 5, 5, "#404858")
        c.ell(x, 25, 2.6, 2.6, "#b8c0c8")
    return c.done(INK)


# =============================================================== FX and HUD
F = dict(yellow="#f8e040", orange="#f89020", red="#e83040", pink="#f870b0", cyan="#58d8f8", green="#58d858", purple="#a060f0",
         dark="#a01828", cream="#f8f0b0", grey="#c0c8d8")
PAL_FX = [None] + [rgb(c) for c in (INK, WHITE, *F.values())]


def draw_star(r, col=F["yellow"]):
    c = Cv(16, 16)
    c.star(8, 8.6, r, col, inner=.5)
    c.star(7.6, 8, r * .5, F["cream"], inner=.5)
    return c.done(INK)


def draw_confetti(a, b):
    c = Cv(16, 16)
    c.tf = rot(5, 8, 25)
    c.rect(1.5, 6, 6.5, 9.5, a)
    c.tf = rot(11, 8, -35)
    c.rect(9, 6, 14, 9.5, b)
    return c.done()


def draw_puff(r):
    c = Cv(16, 16)
    for x, y, q in ((6, 9, .6), (10, 9, .55), (8, 6.5, .6)):
        c.ell(x, y, r * q, r * q, WHITE)
    c.ell(9, 10, r * .4, r * .35, F["grey"])
    return c.done()


def draw_button(down):
    """Big red push button, 32x32."""
    c = Cv(32, 32)
    y = 5 if down else 0
    c.ell(16, 23, 14, 6.5, F["grey"])
    c.ell(16, 21.5, 14, 6.5, WHITE)
    c.ell(16, 20, 11, 5.4, F["dark"])
    c.rect(5, 12 + y, 27, 20, F["dark"])
    c.ell(16, 12 + y, 11, 6, F["red"])
    c.ell(13, 10.4 + y, 4.6, 1.9, F["pink"])
    return c.done(INK)


def draw_arrow():
    c = Cv(32, 32)
    c.poly([(3, 11), (15, 11), (15, 4), (29, 16), (15, 28), (15, 21), (3, 21)], F["orange"])
    c.poly([(3, 11), (15, 11), (15, 4), (27, 14.6), (15, 14.6), (3, 14.6)], F["yellow"])
    return c.done(INK)


def draw_glow(r):
    c = Cv(32, 32)
    for i in range(8):
        a = math.radians(i * 45 + 22)
        c.line(16 + 7 * math.cos(a), 16 + 7 * math.sin(a), 16 + r * math.cos(a), 16 + r * math.sin(a), 2.4, F["yellow"])
    c.ell(16, 16, 5.5, 5.5, F["cream"])
    c.ell(16, 16, 3, 3, WHITE)
    a = c.done()
    a[:, 16:] = a[:, 15::-1]
    a[16:] = a[15::-1]
    return a


def draw_note():
    c = Cv(16, 16)
    c.ell(5, 12, 3, 2.4, F["purple"])
    c.rect(6.4, 2.5, 8.2, 12, F["purple"])
    c.poly([(7, 2.5), (13, 5), (13, 8), (8, 6)], F["purple"])
    return c.done(INK)


def draw_hudbin():
    """Little bin for the row at the top; grey or blue by palette."""
    c = Cv(16, 16)
    c.poly([(3, 5.4), (13, 5.4), (11.6, 14), (4.4, 14)], B["main"])
    c.poly([(3, 5.4), (5.2, 5.4), (6, 14), (4.4, 14)], B["light"])
    c.rr(2, 2.4, 14, 5.6, 1.2, B["light"])
    c.rect(6.2, 7.6, 7.4, 10, WHITE)
    c.rect(9.2, 7.6, 10.4, 10, WHITE)
    return c.done(INK)


PAL_GREY = [None] + [rgb(c) for c in (INK, "#e0e0e8", "#a8a8b8", "#c8c8d4", "#808090", "#606070", "#a0a0a8", "#c0c0c0",
                                    "#909090", "#707070", "#888888", "#989898", "#b0b0b0")]

K = dict(skin="#f0b888", hair="#784020", shirt="#f8d030", pants="#4060d0", shoe="#e84038", dark="#c08860", mouth="#c03040")
PAL_KID = [None] + [rgb(c) for c in (INK, WHITE, *K.values(), "#f87820", "#f8f840", "#283868")]


def draw_helper(pose):
    """Pickup person, 16x32, facing right. 0 riding or standing, 1 and 2 walking, 3 arms up."""
    vest, strip, trousers = "#f87820", "#f8f840", "#283868"
    c = Cv(16, 32)
    legs = ((6.4, 6.4, 9.6, 9.6), (6.6, 3.8, 9.4, 12), (8.4, 9.2, 7.6, 6.6), (6.4, 5.4, 9.6, 10.6))[pose]
    for a, b in (legs[:2], legs[2:]):
        c.line(a, 21, b, 28, 3, trousers)
        c.rr(b - 1.8, 27.4, b + 2.8, 30.6, 1, INK)
    c.rr(4, 13.6, 12, 22.6, 2, vest)
    c.rect(4, 18, 12, 19.6, strip); c.rect(7.2, 13.8, 8.8, 18, strip)
    if pose == 3:
        c.line(5, 15, 3, 7, 2.4, K["skin"]); c.line(11, 15, 13.6, 7, 2.4, K["skin"])
    elif pose == 0:
        c.line(10, 15.4, 14, 13, 2.4, K["skin"])       # holding the rail
    else:
        d = 1 if pose == 1 else -1
        c.line(8, 15.4, 8 + 4.6 * d, 20, 2.4, K["skin"])
    c.ell(8, 9, 4.6, 4.8, K["skin"])
    c.ell(8, 6.6, 5, 4, strip, 180, 360)               # cap
    c.rect(3, 5.4, 15, 7, vest)
    c.rect(9.6, 8.4, 11, 10.6, INK)
    c.rect(8.6, 11.6, 11.6, 12.6, K["mouth"])
    return c.done(INK)


def draw_kid(wave):
    """Child on the sidewalk, 16x32. wave: 0 standing, 1 and 2 waving."""
    c = Cv(16, 32)
    c.rect(5, 22, 7.4, 29, K["pants"]); c.rect(8.6, 22, 11, 29, K["pants"])
    c.rect(4.4, 28, 7.6, 30.4, K["shoe"]); c.rect(8.4, 28, 11.6, 30.4, K["shoe"])
    c.rr(4.4, 14.5, 11.6, 23, 2, K["shirt"])
    if wave:
        for s in (-1, 1):
            e = 8 + s * (6.4 if wave == 1 else 4.9)
            c.line(8 + s * 3, 16, e, 9 if wave == 1 else 6, 2.4, K["skin"])
    else:
        c.line(4.4, 16, 2.6, 21, 2.2, K["skin"]); c.line(11.6, 16, 13.4, 21, 2.2, K["skin"])
    c.ell(8, 9, 5, 5.2, K["skin"])
    c.ell(8, 6.6, 5.2, 3.6, K["hair"], 180, 360)
    c.rect(3, 5.6, 13, 7.2, K["hair"])
    c.rect(5.4, 8.6, 6.8, 10.8, INK); c.rect(9.2, 8.6, 10.6, 10.8, INK)
    c.rect(6.4, 11.6, 9.8, 13 if wave else 12.4, K["mouth"])
    return c.done(INK)


# ================================================================== street
SUMMER = dict(grass="#58b840", grassl="#88d858", grassd="#388830", walk="#d8d0c0", walkd="#b0a898", walkl="#f0e8d8",
              road="#606878", roadd="#505868", line="#f8e060", curb="#989088", leaf="#58b840", leafl="#88d858", leafd="#388830")
SEASONS = [
    dict(SUMMER, name="spring", grass="#70c850", grassl="#a8e870", road="#586880", roadd="#485870"),
    dict(SUMMER, name="summer"),
    dict(SUMMER, name="fall", grass="#a8a848", grassl="#d0c860", grassd="#787030", leaf="#f08828", leafl="#f8c040", leafd="#b84820"),
    dict(SUMMER, name="winter", grass="#e8f0f8", grassl="#f8f8f8", grassd="#a8c8e0", walk="#d0e0f0", walkd="#a8c0d8", walkl="#f8f8f8",
         road="#8890a8", roadd="#7880a0", curb="#a8b8c8"),
    dict(SUMMER, name="night", grass="#305858", grassl="#407070", grassd="#204048", walk="#686890", walkd="#505078", walkl="#8080a8",
         road="#383850", roadd="#303048", line="#d8b850", curb="#484868", leaf="#307058", leafl="#409068", leafd="#205048")]
G = dict(SUMMER)
SNOW, SNOWD = "#f8f8f8", "#b8d8f0"


def snowcap(a, depth=5):
    """Lay snow on the top edge of everything in a picture."""
    a = a.copy()
    for x in range(a.shape[1]):
        ys = np.where(a[:, x, 3] > 0)[0]
        if len(ys):
            d = depth + (1 if x % 8 in (2, 3, 4) else 0)
            y = ys[0] + 1
            a[y:y + d, x] = (*rgb(SNOW), 255)
            a[y + d:y + d + 1, x] = (*rgb(SNOWD), 255)
    return a


def dusk(a):
    """Night-time version of a daytime picture."""
    a = a.copy()
    m = a[:, :, 3] > 0
    c = a[:, :, :3].astype(float) * (.42, .45, .62) + (0, 2, 18)
    a[m, :3] = ((c[m]).astype(np.uint8) >> 3) << 3
    return a



def house(w, h, wall, walls, roof, roofd, door, style):
    """Front view house, w x h, standing on the bottom edge."""
    c = Cv(w, h)
    rh = 32
    c.rect(8, rh, w - 8, h, wall)
    c.rect(8, rh, w - 8, rh + 4, walls)
    c.rect(8, h - 8, w - 8, h, walls)
    if style == "gable":
        c.poly([(w / 2, 2), (w - 1, rh), (1, rh)], roof)
        c.poly([(w / 2, 12), (w - 20, rh), (20, rh)], wall)
        c.poly([(1, rh - 3), (w - 1, rh - 3), (w - 1, rh + 1), (1, rh + 1)], roofd)
        c.ell(w / 2, 23, 5, 5, WHITE); c.ell(w / 2, 23, 3.6, 3.6, "#68c0f0")
    elif style == "flat":
        c.rect(4, rh - 10, w - 4, rh, roof)
        c.rect(4, rh - 3, w - 4, rh, roofd)
        for x in range(8, w - 8, 16):                   # awning
            c.rr(x, h - 36, x + 8, h - 26, 3, roof, "0011")
            c.rr(x + 8, h - 36, x + 16, h - 26, 3, WHITE, "0011")
    else:
        c.poly([(14, 4), (w - 14, 4), (w - 1, rh), (1, rh)], roof)
        for y in range(8, rh - 2, 8):
            c.rect(14 - 13 * (y - 4) / 28 + 1, y + 2, w - 14 + 13 * (y - 4) / 28 - 1, y + 3, roofd)
        c.rect(1, rh - 2, w - 1, rh + 1, roofd)
        c.rect(w - 36, 0, w - 24, 12, roofd); c.rect(w - 38, 0, w - 22, 3, roof)
    def window(x, y, ww=16, hh=16):
        c.rect(x, y, x + ww, y + hh, WHITE)
        c.rect(x + 2, y + 2, x + ww - 2, y + hh - 2, "#68c0f0")
        c.poly([(x + 3, y + hh - 3), (x + 3, y + 8), (x + 8, y + 3), (x + 11, y + 3)], "#c8f0f8")
        c.rect(x + ww / 2 - 1, y, x + ww / 2 + 1, y + hh, WHITE)
        c.rect(x - 1, y + hh, x + ww + 1, y + hh + 2, walls)
    dx = (w // 2) // 8 * 8 - 8
    if style == "flat":
        window(16, h - 24); window(w - 32, h - 24)
        for x in range(16, w - 24, 24):
            window(x, rh + 8)
    else:
        window(16, rh + 8); window(w - 32, rh + 8)
        if h - rh > 60:
            window(dx, rh + 8)
            window(16, h - 32); window(w - 32, h - 32)
            c.rect(14, h - 14, 34, h - 10, roof); c.rect(w - 34, h - 14, w - 14, h - 10, roof)
    c.rr(dx, h - 24, dx + 16, h, 3, WHITE, "1100")
    c.rr(dx + 2, h - 22, dx + 14, h, 2, door, "1100")
    c.ell(dx + 11.5, h - 11, 1.2, 1.2, G["line"])
    return c.done(INK)


def tree(kind, fruit="#e84038"):
    c = Cv(48, 80)
    c.rect(20, 48, 28, 80, "#905028"); c.rect(25, 48, 28, 80, "#683818")
    if kind == 2:                                      # bare winter tree
        for x0, y0, x1, y1, w in ((24, 56, 24, 20, 6), (24, 44, 10, 26, 4), (24, 40, 38, 22, 4), (24, 30, 16, 10, 3), (24, 28, 32, 8, 3),
                                  (14, 31, 6, 32, 2.5), (34, 27, 43, 28, 2.5)):
            c.line(x0, y0, x1, y1, w, "#683818")
    elif kind == 0:
        for x, y, r in ((24, 18, 15), (14, 32, 13), (34, 32, 13), (24, 40, 14)):
            c.ell(x, y, r, r, G["leafd"])
        for x, y, r in ((22, 16, 12), (12, 30, 9), (31, 30, 9), (22, 36, 9)):
            c.ell(x, y, r, r, G["leaf"])
        for x, y in ((18, 11), (9, 27), (28, 26)):
            c.ell(x, y, 3.4, 2.6, G["leafl"])
        for x, y in ((27, 16), (15, 36), (35, 36), (24, 29)):
            if fruit:
                c.ell(x, y, 2.5, 2.5, fruit)
    else:
        for y, r in ((30, 20), (18, 16), (4, 12)):
            c.poly([(24, y - 4), (24 + r, y + 24), (24 - r, y + 24)], "#287048")
            c.poly([(23, y - 2), (24 + r * .3, y + 21), (24 - r * .9, y + 21)], "#409858")
    return c.done(INK)


def fence(n):
    c = Cv(n * 8, 24)
    c.rect(0, 9, n * 8, 12, WHITE); c.rect(0, 17, n * 8, 20, WHITE)
    for i in range(n):
        c.poly([(i * 8 + 1, 5), (i * 8 + 3.5, 2), (i * 8 + 6, 5), (i * 8 + 6, 24), (i * 8 + 1, 24)], WHITE)
        c.rect(i * 8 + 5, 5, i * 8 + 6, 24, "#b8c0c8")
    return c.done(INK)


def bush(dots="#f898b0"):
    c = Cv(32, 24)
    for x, y, r in ((9, 15, 8), (22, 15, 8), (16, 11, 9)):
        c.ell(x, y, r, r, G["leafd"])
    for x, y, r in ((8, 13, 5), (20, 13, 5), (15, 9, 6)):
        c.ell(x, y, r, r, G["leaf"])
    c.rect(1, 19, 31, 24, G["leafd"])
    for x, y in ((9, 15), (17, 8), (23, 15)):
        c.ell(x, y, 1.9, 1.9, dots)
    return c.done(INK)


def lamp():
    c = Cv(16, 88)
    c.rect(7, 12, 9.5, 88, "#606878"); c.rect(5, 80, 11.5, 88, "#606878")
    c.rr(3, 3, 13, 14, 3, G["line"]); c.rect(2, 2, 14, 4.4, "#606878")
    c.rect(5, 6, 7, 11, WHITE)
    return c.done(INK)


def tower(w, h, wall, walls, trim, sign, seed):
    """City building with lit windows."""
    c = Cv(w, h)
    c.rect(4, 8, w - 4, h, wall)
    c.rect(w - 12, 8, w - 4, h, walls)
    c.rect(1, 4, w - 1, 10, trim)
    r = np.random.default_rng(seed)
    for y in range(16, h - 40, 16):
        for x in range(8, w - 12, 16):
            lit = r.random() < .6
            c.rect(x + 1, y, x + 9, y + 10, "#f8d860" if lit else "#283058")
            if lit:
                c.rect(x + 1, y + 7, x + 9, y + 10, "#f0a040")
    y = h - 32                                         # shop
    c.rect(4, y, w - 4, y + 8, INK)
    for x in range(8, w - 8, 8):
        c.rect(x + 1, y + 2, x + 6, y + 6, sign)
    for x in (8, w - 32):
        c.rect(x, h - 20, x + 24, h - 4, "#f8d860"); c.rect(x + 2, h - 18, x + 22, h - 6, "#f8f0b0")
    dx = (w // 2) // 8 * 8 - 8
    c.rect(dx, h - 22, dx + 16, h, trim); c.rect(dx + 2, h - 20, dx + 14, h, "#283058")
    c.ell(dx + 11.5, h - 10, 1.2, 1.2, "#f8d860")
    return c.done(INK)


def puddle(ice=False):
    c = Cv(48, 8)
    c.ell(24, 4, 22, 3.6, "#c0e0f8" if ice else "#7898b8")
    c.ell(20, 3, 12, 1.5, "#f8f8f8" if ice else "#a8c8e0")
    return c.done()


def recycling_centre():
    """Destination building, 224x112."""
    c = Cv(224, 112)
    c.rect(8, 24, 216, 112, "#f0a040")
    c.rect(8, 24, 216, 32, "#c87020")
    c.rect(4, 16, 220, 26, "#c87020"); c.rect(4, 16, 220, 19, "#f8d060")
    c.rect(8, 104, 216, 112, "#c87020")
    for x in (24, 152):                                # big doors
        c.rect(x, 56, x + 48, 112, WHITE)
        c.rect(x + 3, 59, x + 45, 112, "#b8c0c8")
        for y in range(64, 112, 8):
            c.rect(x + 3, y + 2, x + 45, y + 3, "#788090")
    for x in range(16, 200, 32):
        if not 72 <= x < 144:
            c.rect(x, 36, x + 16, 48, WHITE); c.rect(x + 2, 38, x + 14, 46, "#68c0f0")
    c.ell(112, 64, 34, 34, WHITE); c.ell(112, 64, 31, 31, "#388830")
    for k in range(3):                                 # three chasing arrows
        a = k * 120
        t = rot(112, 64, a)
        c.tf = t
        c.poly([(98, 42), (118, 42), (118, 37), (128, 46.5), (118, 56), (118, 51), (103, 51)], WHITE)
        c.tf = None
    return c.done(INK)


def container():
    """Front wall of the container the truck tips into, 96x40."""
    c = Cv(96, 40)
    c.poly([(1, 4), (95, 4), (90, 39), (6, 39)], "#e84038")
    c.poly([(1, 4), (95, 4), (94, 10), (2, 10)], "#f89080")
    c.poly([(5, 30), (91, 30), (90, 39), (6, 39)], "#a82030")
    for x in range(8, 88, 16):
        c.poly([(x, 14), (x + 8, 14), (x + 14, 26), (x + 6, 26)], G["line"])
    return c.done(INK)


def build_street(season):
    G.clear(); G.update(SEASONS[season])
    name = G["name"]
    winter, night = name == "winter", name == "night"
    W = WORLD_W
    img = np.zeros((224, W, 4), np.uint8)
    prio = np.zeros((28, W // 8), bool)

    def fill(y0, y1, col, x0=0, x1=W, step=None, width=None):
        if step:
            for x in range(x0, x1, step):
                img[y0:y1, x:x + width] = (*rgb(col), 255)
        else:
            img[y0:y1, x0:x1] = (*rgb(col), 255)

    fill(120, 128, G["grass"]); fill(120, 121, G["grassd"])
    fill(122, 124, G["grassl"], step=16, width=3)
    fill(128, 136, G["walk"]); fill(128, 129, G["walkl"]); fill(128, 136, G["walkd"], step=32, width=1)
    fill(136, 140, G["curb"]); fill(139, 140, INK)
    fill(140, 192, G["road"]); fill(140, 142, G["roadd"])
    fill(163, 166, G["line"], step=32, width=16)
    fill(150, 151, G["roadd"], x0=5, step=64, width=6); fill(180, 181, G["roadd"], x0=40, step=64, width=8)
    fill(192, 193, INK); fill(193, 196, G["curb"]); fill(196, 210, G["walk"]); fill(196, 197, G["walkl"])
    fill(196, 210, G["walkd"], step=32, width=1)
    fill(210, 224, G["grass"]); fill(210, 211, G["grassd"])
    fill(213, 216, G["grassl"], x0=4, step=16, width=2); fill(217, 220, G["grassl"], x0=10, step=32, width=2)
    if name in ("spring", "summer"):
      fill(216, 219, "#f898b0", x0=20, step=64, width=3); fill(217, 218, G["line"], x0=21, step=64, width=1)
      fill(218, 221, WHITE, x0=52, step=64, width=3); fill(219, 220, G["line"], x0=53, step=64, width=1)

    if name == "spring" or winter:                    # wet or icy patches
        for x in range(160, 3500, 256):
            blit(img, puddle(winter), x, 144); blit(img, puddle(winter), x + 136, 176)
    if name == "fall":                                 # fallen leaves
        for x0, y, col in ((6, 131, "#f08828"), (38, 133, "#d04028"), (21, 145, "#f8c040"), (50, 172, "#d04028"), (9, 184, "#f08828"),
                           (30, 201, "#d04028"), (57, 205, "#f8c040"), (14, 215, "#f08828"), (44, 219, "#d04028"), (26, 221, "#f8c040")):
            fill(y, y + 2, col, x0=x0, step=64, width=3); fill(y + 1, y + 3, col, x0=x0 + 1, step=64, width=3)
    if winter:                                         # snow banks along the curbs
        for x in range(0, W, 32):
            for dx in range(32):
                h = int(2.5 + 1.8 * math.sin(dx * math.pi / 16))
                img[140:140 + h, x + dx] = (*rgb(SNOW), 255)
                img[192 - h:193, x + dx] = (*rgb(SNOW), 255)

    H = [house(112, 88, "#f8d890", "#d8a860", "#e05040", "#a83030", "#3078e8", "gable"),
         house(128, 96, "#a8d8f0", "#70a8d0", "#5060b0", "#384088", "#e84038", "hip"),
         house(96, 80, "#f8b8c0", "#d88898", "#905028", "#683818", "#58b840", "hip"),
         house(128, 88, "#f0e8d8", "#c0b098", "#38a0a0", "#207070", "#f8a020", "flat"),
         house(112, 96, "#b8e0a0", "#80b070", "#c06030", "#883c18", "#a060f0", "gable")]
    if night:
        H = [tower(112, 104, "#484088", "#383070", "#7868c0", "#f070b0", 1), tower(96, 88, "#306078", "#205068", "#50a0b0", "#58e0d8", 2),
             tower(80, 112, "#703860", "#582850", "#b06090", "#f8d860", 3), tower(128, 80, "#484088", "#383070", "#50a0b0", "#58e0d8", 4)]
    T0 = tree(2) if winter else tree(0, {"spring": "#f898c0", "summer": "#e84038", "fall": None, "night": None}[name])
    if name == "spring":                               # cherry blossom
        m = T0.copy()
        for frm, to in ((G["leafd"], "#d868a0"), (G["leaf"], "#f898c0"), (G["leafl"], "#f8d0e0"), ("#f898c0", WHITE)):
            T0[(m[:, :, :3] == rgb(frm)).all(-1) & (m[:, :, 3] > 0)] = (*rgb(to), 255)
    T1, L = tree(1), lamp()
    BU = bush({"fall": "#d04028", "winter": "#e84038"}.get(name, "#f898b0"))
    F, RC = fence, recycling_centre()
    if winter:
        H, T0, T1, BU, L, RC = [snowcap(h) for h in H], snowcap(T0, 2), snowcap(T1, 5), snowcap(BU, 5), snowcap(L, 2), snowcap(RC)
        F = lambda n: snowcap(fence(n), 2)
    if night:
        T0, T1, BU, RC = dusk(T0), dusk(T1), dusk(BU), dusk(RC)
        F = lambda n: dusk(fence(n))
    GY = 128

    def put(a, x):
        blit(img, a, x, GY - a.shape[0])
    x, n = 16, 0
    order = [0, 2, 3, 1, 4, 2, 0, 3, 4, 1]
    order = order[season * 3:] + order[:season * 3] if season != 1 else order
    while x < 3440:
        h = H[order[n % len(order)] % len(H)]
        if x + h.shape[1] > 3456:
            break
        put(h, x)
        x += h.shape[1]
        gap = [64, 48, 80, 56][n % 4]
        put(F(gap // 8), x)
        if n % 2 == 0:
            put(T0 if n % 4 == 0 else T1, x + (gap - 48) // 16 * 8)
        else:
            put(BU, x + (gap - 32) // 16 * 8)
        x += gap
        n += 1
    for lx in range(232, 3400, 704):
        if night:                                      # pool of light
            img[136 - 6:136, lx // 8 * 8 - 16:lx // 8 * 8 + 32] = (*rgb("#f0d890"), 255)
        blit(img, L, lx // 8 * 8, GY + 8 - 88)
    fx = x
    while fx < 3480:
        put(F(1), fx); fx += 8
    put(RC, 3592)
    put(T1, 3488); put(BU, 3544)
    con = container()
    blit(img, con, PIT_X, 176)
    prio[22:27, PIT_X // 8:PIT_X // 8 + 12] = True
    return img, prio


# ================================================================ backdrop
SKY = [  # bands, cloud, cloud shade, far hill, near hill
    (("#88a8d0", "#98b8d8", "#a8c8e0", "#b8d8e8", "#d0e8f0"), "#e0e8f0", "#b0c0d8", "#88c8a8", "#70c070"),
    (("#58b0f8", "#70c0f8", "#88d0f8", "#a0e0f8", "#c0f0f8"), WHITE, "#c0f0f8", "#80d0b0", "#68c070"),
    (("#78b0e0", "#98c0e0", "#b8d0d8", "#d8d8c8", "#f0e0b8"), WHITE, "#e8e0d0", "#d8a860", "#c08040"),
    (("#90b8e0", "#a8c8e8", "#b8d8f0", "#c8e0f8", "#d8f0f8"), WHITE, "#d8e8f8", "#c8d8f0", "#e8f0f8"),
    (("#181848", "#202058", "#302868", "#483078", "#683880"), "#383878", "#302868", "#282058", "#201848")]


def build_sky(season):
    bands, cl, cls, far, near = SKY[season]
    c = Cv(512, 224)
    for y, col in zip((0, 24, 48, 72, 96), bands):
        c.rect(0, y, 512, 224, col)
    if season == 4:                                    # moon and stars
        c.ell(92, 44, 20, 20, "#f8f0b0"); c.ell(99, 38, 4, 4, "#d8c880"); c.ell(84, 54, 3, 3, "#d8c880"); c.ell(103, 52, 2.4, 2.4, "#d8c880")
        c.rect(85, 40, 87.4, 44, INK); c.rect(94, 40, 96.4, 44, INK); c.rect(86, 49, 96, 50.6, INK)
        for i in range(34):
            x, y = (i * 83 + 20) % 512, (i * 37 + 9) % 84
            if abs(x - 92) > 28:
                c.rect(x, y, x + (2 if i % 3 == 0 else 1), y + (2 if i % 3 == 0 else 1), WHITE)
    else:
        c.ell(92, 44, 21, 21, "#f8d030"); c.ell(92, 44, 18, 18, "#f8e878")
        for k in range(8):
            a = math.radians(k * 45 + 10)
            c.line(92 + 24 * math.cos(a), 44 + 24 * math.sin(a), 92 + 29 * math.cos(a), 44 + 29 * math.sin(a), 3, "#f8d030")
        c.rect(85, 38, 87.4, 43, INK); c.rect(96.6, 38, 99, 43, INK)
        c.poly([(84, 48), (100, 48), (96, 54), (88, 54)], "#e84038")
    def cloud(x, y, s):
        for dx, dy, r in ((0, 0, 10), (14, -5, 12), (28, 0, 10), (14, 3, 11)):
            c.ell(x + dx * s, y + dy * s, r * s, r * s * .8, cl)
        c.rect(x - 8 * s, y + 4 * s, x + 36 * s, y + 8 * s, cls)
    cloud(184, 40, 1); cloud(304, 64, .8); cloud(416, 32, 1.1)
    if season == 0:
        cloud(104, 56, 1); cloud(250, 30, 1)
    def hills(base, amp, per, ph, col):
        pts = [(0, 224)] + [(x, base - amp * math.sin(2 * math.pi * (x / per + ph))) for x in range(0, 513, 4)] + [(512, 224)]
        c.poly(pts, col)
    if season == 4:                                    # far skyline
        for i in range(16):
            x, h = i * 32, (40, 24, 52, 32, 44, 20, 56, 36)[i % 8]
            c.rect(x, 120 - h, x + 24 + (i % 2) * 8, 224, far if i % 2 else near)
            for k in range(2):
                c.rect(x + 6 + k * 10, 126 - h, x + 9 + k * 10, 130 - h, "#f8d860")
    else:
        hills(92, 12, 256, .1, far)
        hills(106, 7, 128, .45, near)
    a = c.done()
    a[120:] = (*rgb(near), 255)
    return a


# ============================================================ tipping floor
PIT_EDGE = 216      # trash pushed past here drops into the pit


def build_hall():
    """Inside the recycling centre: one screen. Windows show the sky layer."""
    c = Cv(512, 224)
    wall, wallD, wallL, steel = "#88a8b8", "#607888", "#b0c8d0", "#485868"
    c.rect(0, 0, 512, 112, wall)
    for x in range(0, 512, 32):
        c.rect(x, 24, x + 2, 104, wallD)
    c.rect(0, 0, 512, 20, steel)                       # roof beams
    c.rect(0, 16, 512, 20, "#303848"); c.rect(0, 20, 512, 23, wallL)
    for x in range(0, 512, 32):
        c.line(x, 2, x + 16, 15, 2.4, wallL); c.line(x + 16, 15, x + 32, 2, 2.4, wallL)
    c.rect(0, 92, 512, 112, wallD); c.rect(0, 90, 512, 93, wallL)
    c.ell(128, 60, 24, 24, WHITE); c.ell(128, 60, 22, 22, "#388830")   # sign
    for k in range(3):
        c.tf = rot(128, 60, k * 120)
        c.rect(118, 44, 132, 50, WHITE); c.poly([(131, 40), (140, 47), (131, 54)], WHITE)
    c.tf = None
    c.rect(0, 112, 512, 224, "#b8b0a8")                # floor
    for y in (136, 168, 200):
        c.rect(0, y, 512, y + 1, "#a09890")
    for x in range(0, 512, 64):
        for y0, y1, o in ((112, 136, 0), (136, 168, 32), (168, 200, 0), (200, 224, 32)):
            c.rect(x + o, y0, x + o + 1, y1, "#a09890")
    c.rect(0, 112, 512, 115, "#807870")
    c.rect(PIT_EDGE, 112, 512, 224, "#181830")         # pit
    c.rect(PIT_EDGE + 8, 112, 512, 224, "#282840")
    for y in range(104, 232, 16):                      # warning stripes along its edge
        c.poly([(PIT_EDGE - 8, y), (PIT_EDGE, y - 8), (PIT_EDGE, y), (PIT_EDGE - 8, y + 8)], "#f8d030")
        c.poly([(PIT_EDGE - 8, y + 8), (PIT_EDGE, y), (PIT_EDGE, y + 8), (PIT_EDGE - 8, y + 16)], "#282830")
    a = c.done()
    for x0 in (24, 168):                               # windows
        x1 = x0 + 48
        a[36:80, x0:x1] = (*rgb(steel), 255)
        a[39:77, x0 + 3:x1 - 3] = 0
        a[39:77, x0 + 23:x0 + 25] = (*rgb(steel), 255); a[57:59, x0 + 3:x1 - 3] = (*rgb(steel), 255)
    a[93:112, PIT_EDGE - 8:PIT_EDGE] = (*rgb(wallD), 255)
    return a


def draw_loader():
    """Wheel loader, 64x48, facing right. Wheel hubs are separate pictures."""
    c = Cv(64, 48)
    c.line(36, 28, 54, 37, 5, T["mid"])                # lift arm
    c.rr(2, 16, 24, 34, 4, T["amber"], "1111")         # engine
    c.rect(2, 29, 46, 35, T["amber"])
    c.rect(4, 31, 44, 34, T["dark2"])
    for x in (6, 10, 14):
        c.rect(x, 20, x + 2, 27, T["dark2"])
    c.rect(18, 9, 20.5, 17, T["dark2"])                # exhaust
    c.rr(22, 3, 42, 30, 3, T["amber"])                 # cab
    c.rect(24.5, 7, 40, 21, INK); c.rect(25.5, 8, 39, 20, T["glass"])
    c.ell(32, 15, 4.4, 4.8, T["skin"]); c.rr(27.6, 8.6, 36.6, 12.4, 2, T["main"], "1100"); c.rect(32, 11, 39, 12.6, T["main"])
    c.rect(34, 14, 35.4, 16.4, INK); c.rect(33, 18, 36, 19, T["red"])
    c.poly([(50, 24), (53, 24), (53, 40), (63, 42), (63, 46), (49, 46)], T["grey"])   # bucket
    c.poly([(49, 42), (63, 43.6), (63, 46), (49, 46)], T["mid"])
    for x in (12, 37):
        c.ell(x, 37, 10, 10, INK); c.ell(x, 37, 8.6, 8.6, T["dark2"]); c.ell(x, 37, 6.6, 6.6, INK)
    return c.done(INK)


# =================================================================== title
LETTERS = {  # strokes on a 0..10 x 0..14 grid
    "G": [(9.5, 3, 7.5, 0.5), (7.5, .5, 2.5, .5), (2.5, .5, .5, 3), (.5, 3, .5, 11), (.5, 11, 2.5, 13.5), (2.5, 13.5, 7.5, 13.5), (7.5, 13.5, 9.5, 11.5), (9.5, 11.5, 9.5, 7.5), (9.5, 7.5, 6, 7.5)],
    "A": [(.5, 13.5, .5, 4), (.5, 4, 5, .5), (5, .5, 9.5, 4), (9.5, 4, 9.5, 13.5), (.5, 8.5, 9.5, 8.5)],
    "R": [(.5, 13.5, .5, .5), (.5, .5, 7, .5), (7, .5, 9.5, 2.5), (9.5, 2.5, 9.5, 5), (9.5, 5, 7, 7.5), (7, 7.5, .5, 7.5), (5, 7.5, 9.5, 13.5)],
    "B": [(.5, 13.5, .5, .5), (.5, .5, 7, .5), (7, .5, 9, 2.5), (9, 2.5, 9, 4.5), (9, 4.5, 7, 6.8), (7, 6.8, .5, 6.8), (7, 6.8, 9.5, 9), (9.5, 9, 9.5, 11.5), (9.5, 11.5, 7, 13.5), (7, 13.5, .5, 13.5)],
    "E": [(9, .5, .5, .5), (.5, .5, .5, 13.5), (.5, 13.5, 9, 13.5), (.5, 7, 7.5, 7)],
    "T": [(0, .5, 10, .5), (5, .5, 5, 13.5)],
    "U": [(.5, .5, .5, 11), (.5, 11, 2.5, 13.5), (2.5, 13.5, 7.5, 13.5), (7.5, 13.5, 9.5, 11), (9.5, 11, 9.5, .5)],
    "C": [(9.5, 3, 7.5, .5), (7.5, .5, 2.5, .5), (2.5, .5, .5, 3), (.5, 3, .5, 11), (.5, 11, 2.5, 13.5), (2.5, 13.5, 7.5, 13.5), (7.5, 13.5, 9.5, 11)],
    "K": [(.5, .5, .5, 13.5), (9.5, .5, .5, 7.5), (3.5, 6, 9.5, 13.5)],
}
LOGO = ("#f8d030", "#f88020")


def build_logo():
    c = Cv(256, 96)
    def word(w, x, y, sx, sy, gap):
        for pas, (wd, col) in enumerate(((11, INK), (6.5, "fill"))):
            px = x
            for i, ch in enumerate(w):
                dy = (-1.5 if i % 2 else 1.5)
                for x0, y0, x1, y1 in LETTERS[ch]:
                    for (dd, cc) in (((3, INK), (0, INK)) if pas == 0 else ((0, None),)):
                        k = cc or (LOGO[0])
                        a, b = px + x0 * sx, y + dy + y0 * sy + dd
                        e, f = px + x1 * sx, y + dy + y1 * sy + dd
                        c.line(a, b, e, f, wd, k)
                        c.ell(a, b, wd / 2, wd / 2, k); c.ell(e, f, wd / 2, wd / 2, k)
                px += 10 * sx + gap
    word("GARBAGE", 27, 14, 1.75, 1.75, 12.5)
    word("TRUCK", 52, 58, 2.0, 1.75, 13)
    a = c.done()
    # Lower part of each letter in orange.
    for y0, y1 in ((27, 50), (71, 96)):
        m = (a[y0:y1, :, :3] == rgb(LOGO[0])).all(-1) & (a[y0:y1, :, 3] > 0)
        a[y0:y1][m] = (*rgb(LOGO[1]), 255)
    return a


# ==================================== overlay layer: weather and the menu
def build_weather(kind):
    """Repeating 128x128 pattern, three colors, tiled over the overlay layer."""
    c = Cv(128, 128)
    r = np.random.default_rng(11)
    spots = [((i % 5) * 26 + r.integers(0, 14), (i // 5) * 26 + r.integers(0, 14)) for i in range(25)]
    if kind == "rain":
        pal = ("#d8f0f8", "#a0c8f0", "#78a0d8")
        for i, (x, y) in enumerate(spots):
            for ox in (0, -128):
                for oy in (0, -128):
                    c.line(x + 5 + ox, y + oy, x + ox, y + 12 + oy, 1.5, pal[i % 2])
    elif kind == "leaves":
        pal = ("#e04828", "#f8a030", "#a05020")
        for i, (x, y) in enumerate(spots[::3]):
            for ox in (0, -128):
                for oy in (0, -128):
                    t = rot(x + 4 + ox, y + 4 + oy, i * 50)
                    c.tf = t
                    c.ell(x + 4 + ox, y + 4 + oy, 4.6, 2.6, pal[i % 2])
                    c.line(x - 2 + ox, y + 4 + oy, x + 7 + ox, y + 4 + oy, 1.1, pal[2])
                    c.tf = None
    else:
        pal = ("#f8f8f8", "#d0e8f8", "#a8c8e8")
        for i, (x, y) in enumerate(spots):
            q = (1.1, 1.6, 2.4)[i % 3]
            for ox in (0, -128):
                for oy in (0, -128):
                    c.ell(x + ox + 3, y + oy + 3, q, q, pal[0])
                    if i % 3 == 2:
                        c.rect(x + ox + 2, y + oy + 4.4, x + ox + 4.4, y + oy + 5.4, pal[1])
    a = c.done()
    return np.tile(a, (2, 2, 1)), [[None] + [rgb(p) for p in pal]]


MENU_X = 46     # left edge of the first picture
MENU_DX = 40
MENU_Y = (4, 32, 60, 88)
PAPER = "#383868"
MPAL = [(PAPER, WHITE, "#f870b0"), (PAPER, "#f8e040", "#f89020"), (PAPER, WHITE, "#78d0f8"), (PAPER, "#f8e040", WHITE)]


def build_menu():
    c = Cv(256, 256)
    c.rect(0, 0, 256, 120, PAPER); c.rect(0, 117, 256, 120, MPAL[1][1])
    y = MENU_Y[0] + 16
    X = [MENU_X + 16 + MENU_DX * i for i in range(5)]
    for k in range(5):                                 # flower in the rain
        a = math.radians(k * 72 - 90)
        c.ell(X[0] + 6.5 * math.cos(a), y + 6.5 * math.sin(a), 5, 5, "#f870b0")
    c.ell(X[0], y, 4, 4, WHITE)
    c.ell(X[1], y, 7.5, 7.5, "#f8e040")                # sun
    for k in range(8):
        a = math.radians(k * 45)
        c.line(X[1] + 9 * math.cos(a), y + 9 * math.sin(a), X[1] + 13.5 * math.cos(a), y + 13.5 * math.sin(a), 2.6, "#f89020")
    c.tf = rot(X[2], y, -40)                           # leaf
    c.poly([(X[2] - 12, y), (X[2] - 4, y - 8), (X[2] + 6, y - 7), (X[2] + 13, y), (X[2] + 6, y + 7), (X[2] - 4, y + 8)], "#f89020")
    c.line(X[2] - 14, y, X[2] + 9, y, 1.6, "#f8e040")
    for k in (-4, 2):
        c.line(X[2] + k, y, X[2] + k + 4, y - 4.5, 1.4, "#f8e040"); c.line(X[2] + k, y, X[2] + k + 4, y + 4.5, 1.4, "#f8e040")
    for k in range(6):                                 # snowflake
        c.tf = rot(X[3], y, k * 60)
        c.line(X[3], y, X[3], y - 13, 2.4, WHITE)
        c.line(X[3], y - 7, X[3] - 4, y - 11, 2, "#78d0f8"); c.line(X[3], y - 7, X[3] + 4, y - 11, 2, "#78d0f8")
    c.tf = None
    c.ell(X[4], y, 11.5, 11.5, "#f8e040"); c.ell(X[4] + 6, y - 4, 9.5, 9.5, PAPER)   # moon and star
    c.star(X[4] + 7, y - 3, 5.5, WHITE)
    y = MENU_Y[1] + 16                                 # the three trucks, facing right
    for n in range(3):
        x = MENU_X + 24 + 64 * n
        c.rr(x - 20, y - 5, x + 8, y + 7, 2, "#f8e040")
        c.rr(x + 9, y - 3, x + 20, y + 7, 2, WHITE); c.rect(x + 13, y - 1, x + 18, y + 3, PAPER)
        for wx in (x - 12, x + 13):
            c.ell(wx, y + 8, 4, 4, PAPER); c.ell(wx, y + 8, 2.8, 2.8, WHITE)
        if n == 0:                                     # arm with a bin above
            c.rect(x - 2, y - 7, x + 5, y + 7, PAPER); c.rect(x, y - 7, x + 3, y + 7, WHITE)
            c.rect(x - 8, y - 9, x + 11, y - 6, WHITE)
            for hx in (x - 8, x + 9):
                c.rect(hx, y - 15, hx + 2, y - 6, WHITE)
            c.poly([(x - 4, y - 14), (x + 7, y - 14), (x + 5, y - 10), (x - 2, y - 10)], "#f8e040")
            c.rect(x - 5, y - 16, x + 8, y - 14, "#f8e040")
        elif n == 1:                                   # forks out in front
            c.line(x + 7, y - 6, x + 25, y - 6, 2, WHITE); c.line(x + 25, y - 6, x + 25, y + 6, 2, WHITE)
            c.line(x + 24, y + 6, x + 30, y + 6, 2, WHITE)
        else:                                          # helper on the back
            c.ell(x - 24, y - 6, 2.6, 2.6, WHITE); c.rect(x - 26, y - 3, x - 22, y + 4, WHITE); c.rect(x - 28, y + 4, x - 19, y + 6, WHITE)
    y = MENU_Y[2] + 16                                 # paint pot between two arrows
    c.rr(130, y - 6, 154, y + 13, 2, WHITE); c.rect(128, y - 8, 156, y - 4, WHITE)
    c.rect(131, y - 1, 153, y + 7, "#78d0f8")
    c.poly([(134, y - 8), (138, y - 8), (138, y + 3), (134, y + 3)], "#78d0f8")
    c.line(147, y - 7, 160, y - 14, 3, WHITE)
    c.poly([(104, y - 9), (104, y + 9), (92, y)], WHITE); c.poly([(180, y - 9), (180, y + 9), (192, y)], WHITE)
    y = MENU_Y[3] + 16                                 # one, two, three stars
    for n in range(3):
        x0 = MENU_X + 24 + 64 * n
        for k in range(n + 1):
            c.star(x0 + (k - n / 2) * 15, y + .5, 8.4, "#f8e040", inner=.5)
    a = c.done()
    return a, [[None] + [rgb(p) for p in q] for q in MPAL]


def draw_corner():
    """Quarter of the menu's selection frame."""
    c = Cv(16, 16)
    c.rr(0, 0, 30, 30, 5, INK); c.rr(1, 1, 30, 30, 4, F["yellow"]); c.rr(4, 4, 30, 30, 2, INK)
    c.rr(5, 5, 30, 30, 1, "#00f8f8")
    c.rect(12, 0, 16, 16, "#00f8f8"); c.rect(0, 12, 16, 16, "#00f8f8")
    a = c.done()
    a[(a[:, :, :3] == rgb("#00f8f8")).all(-1)] = 0
    return a


TRUCKS = [GREEN,
          dict(main="#3878e8", light="#80b8f8", dark="#2050a8", deep="#183070"),
          dict(main="#e04038", light="#f88870", dark="#a02028", deep="#601018"),
          dict(main="#f09020", light="#f8c860", dark="#b86010", deep="#704010"),
          dict(main="#9858e0", light="#c8a0f8", dark="#6838a8", deep="#402068"),
          dict(main="#f070a8", light="#f8b0d0", dark="#b84078", deep="#702048")]


def truck_pal(n):
    m = {rgb(GREEN[k]): rgb(TRUCKS[n][k]) for k in GREEN}
    return [m.get(c, c) for c in PAL_TRUCK]


# ================================================================= convert
def sprites(kind):
    """All sprite pictures for one truck: piece lists, sheet, and streamed pictures."""
    sheet = ObjSheet(reserve_rows=8)  # first 8 rows: streamed garbage box and arm
    frames = []  # (name, [(dx, dy, attr, size)])

    def spr(name, img, pal, palno, prio=2, ox=0, oy=0, big=True, flip=False):
        save(name.lower(), img)
        pcs = sheet.add(to_index(img, pal), big)
        attr = palno << 9 | prio << 12
        frames.append((name, [(x + ox, y + oy, t | attr, s) for x, y, t, s in pcs]))
        if flip:
            w = img.shape[1]
            frames.append((name + "_L", [(w - x - (32 if s else 16) + ox, y + oy, (t | attr) ^ 0x4000, s) for x, y, t, s in pcs]))

    none = np.zeros((16, 16, 4), np.uint8)             # for pictures this sheet does not use
    bin_ = draw_dumpster if kind == FRONT else draw_bin if kind != FLOOR else lambda *a, **k: none
    cab, fork = front_cab() if kind == FRONT else (draw_cab(), None)
    spr("CAB", cab if kind != FLOOR else none, PAL_TRUCK, 0, big=kind != FRONT)
    spr("LOADER", draw_loader() if kind == FLOOR else none, PAL_TRUCK, 0)
    spr("CAB_UP", draw_cab() if kind != FLOOR else none, PAL_TRUCK, 0, big=kind != FRONT)     # with the arm away from it
    for i in range(4):
        spr(f"HUB{i}", draw_hub(i * 30), PAL_TRUCK, 0)
    spr("BIN", bin_(), PAL_BIN, 1)
    spr("BIN_WIG", bin_(-9, lid=-14, happy=True), PAL_BIN, 1, flip=True)
    spr("BIN_T1", bin_(-50, happy=True), PAL_BIN, 1, flip=True)
    spr("BIN_T2", bin_(-100, lid=-40, happy=True), PAL_BIN, 1, flip=True)
    spr("BIN_T3", none if kind == REAR else bin_(-125 if kind == FRONT else -150, lid=-75, happy=True), PAL_BIN, 1)
    spr("CLAW", draw_claw() if kind == SIDE else none, PAL_BIN, 1)
    spr("MAST", draw_mast() if kind == SIDE else none, PAL_BIN, 1)
    for i in range(3):
        spr(f"HEAP{i}", draw_heap(i) if kind == FLOOR else none, PAL_BIN, 1, big=False)
    for i in range(4):
        spr(f"HELP{i}", draw_helper(i) if kind in (REAR, FLOOR) else none, PAL_KID, 7, flip=True)
    for i in range(5):
        spr(f"TRASH{i}", draw_trash(i), PAL_BIN, 1)
    spr("PILE", draw_pile(), PAL_BIN, 1, ox=8)
    car = draw_car()[:, ::-1]  # drives left, in two halves so hidden ones can be skipped
    spr("CAR_A", car[:, :32], car_pal(*CAR), 2)
    spr("CAR_B", car[:, 32:], car_pal(*CAR), 2, ox=32)
    spr("STAR", draw_star(7.4), PAL_FX, 5, prio=3)
    spr("STAR_S", draw_star(4.6), PAL_FX, 5, prio=3)
    spr("CONF0", draw_confetti(F["red"], F["cyan"]), PAL_FX, 5, prio=3)
    spr("CONF1", draw_confetti(F["green"], F["purple"]), PAL_FX, 5, prio=3)
    spr("CONF2", draw_confetti(F["yellow"], F["pink"]), PAL_FX, 5, prio=3)
    spr("PUFF", draw_puff(8), PAL_FX, 5)
    spr("BTN0", draw_button(False), PAL_FX, 5, prio=3)
    spr("BTN1", draw_button(True), PAL_FX, 5, prio=3)
    spr("ARROW", draw_arrow(), PAL_FX, 5, prio=3, flip=True)
    spr("GLOW", draw_glow(15), PAL_FX, 5, prio=3, big=False)
    spr("CORNER", draw_corner(), PAL_FX, 5, prio=3)
    spr("NOTE", draw_note(), PAL_FX, 5, prio=3)
    spr("HUDBIN", draw_hudbin(), PAL_BIN, 0, prio=3)  # palette added at run time
    for i in range(3):
        spr(f"KID{i}", draw_kid(i), PAL_KID, 7)

    # Streamed pictures: each has its own 128-tile upload, with a piece list for
    # the box and one for the lift arm.
    poses, lists = [], []
    plan = [(deg, None) for deg in (0, 10, 20, 30, 40)]
    if kind == FRONT:
        plan += [(0, a) for a in LIFTS]
    if kind == SIDE:
        plan += [(0, None)]                            # pole only: the grabber is out working
    for n, (deg, lift) in enumerate(plan):
        sub = ObjSheet()
        sub.cells[8:] = 1
        img = draw_box(deg, kind, grabber=n < 5)
        save(f"box_{TRUCK_KINDS[kind]}{n}", img)
        ys, xs = np.where(img[:, :, 3] > 0)
        x0 = xs.min()
        y0 = ys.max() + 1 - -(-(ys.max() + 1 - ys.min()) // 16) * 16  # pieces end at the bottom edge
        pcs = sub.add(to_index(img[y0:ys.max() + 1, x0:xs.max() + 1], PAL_TRUCK))
        box = [(int(x + x0) - BOX_OX, int(y + y0) - BOX_OY, t | 2 << 12, s) for x, y, t, s in pcs]
        arm = []
        if kind == FRONT:
            a = fork if lift is None else draw_arm(lift)
            save(f"arm{n}", a)
            # Cut on the grid with the fewest pieces side by side, then the fewest in all.
            def cost(ox, oy):
                rows = [sum(a[y:y + 16, x:x + 16, 3].any() for x in range(ox, a.shape[1], 16)) for y in range(oy, a.shape[0], 16)]
                return max(4, *rows), sum(rows), ox, oy
            best = min(cost(ox, oy) for ox in range(16) for oy in range(16) if not a[:oy, :, 3].any() and not a[:, :ox, 3].any())
            _, _, ox, oy = best
            arm = [(int(x + ox) - ARM_OX, int(y + oy) - ARM_OY, t | 2 << 12, s) for x, y, t, s in sub.add(to_index(a[oy:, ox:], PAL_TRUCK), big=False)]
        lists.append((box, arm))
        poses.append(sub.data()[:4096])
    lists += [lists[0]] * (5 + len(LIFTS) - len(lists))
    frames += [(f"BOX{n}", q[0]) for n, q in enumerate(lists)] + [(f"ARM{n}", q[1]) for n, q in enumerate(lists)]
    return frames + [sheet], poses


def main():
    def out(name, b):
        open(os.path.join(RES, name), "wb").write(b)
        return len(b)

    street_info, sizes = [], []
    places = SEASONS + [dict(name="hall")]
    for n, G_ in enumerate(places):
        if n < len(SEASONS):
            (street, prio), sky = build_street(n), build_sky(n)
        else:
            street, prio, sky = build_hall(), None, build_sky(1)
        pals, merged = fit_palettes([street, sky], 7)
        bg1, map1, n1 = bg_convert(street, pals, 1, prio=prio)
        bg2, map2, n2 = bg_convert(sky, pals, 1)
        print(f"{G_['name']}: street tiles {n1}/768, sky tiles {n2}/256, palettes {len(pals)}/7, {merged} colors merged")
        save(f"street_{G_['name']}", street, 1)
        m = np.zeros((224, 1034, 4), np.uint8)
        for i, x in enumerate((0, 900, 2000, 3584)):
            v = np.zeros((224, 256, 4), np.uint8)
            blit(v, sky, -(x // 8) % 256 - 256, 0); blit(v, sky, -(x // 8) % 256, 0); blit(v, street, -x, 0)
            blit(v, draw_box(0), 56 - BOX_OX, 124 - BOX_OY); blit(v, draw_cab(), 56, 124)
            m[:, i * 259:i * 259 + 256] = v
        save(f"_look_{n}", m, 1)
        assert n1 <= 768 and n2 <= 256
        out(f"st{n}_bg1.pic", bg1); out(f"st{n}_bg2.pic", bg2)
        m = np.zeros((street.shape[1] // 8, 32), "<u2"); m[:, :28] = map1.T
        assert out(f"st{n}_bg1.map", m.tobytes()) <= 0x8000
        b2 = np.zeros((2, 32, 32), "<u2")
        b2[0, :28], b2[1, :28] = map2[:, :32], map2[:, 32:]
        out(f"st{n}_bg2.map", b2.tobytes())
        out(f"st{n}.pal", b"".join(pal_bytes(p) for p in pals).ljust(224, b"\0"))
        sizes.append((len(bg1), len(bg2)))

    # --- overlay layer pictures: title, menu, rain, leaves, snow
    lg = np.zeros((256, 256, 4), np.uint8); lg[24:120] = build_logo()
    lpal = [[None, rgb(INK), rgb(LOGO[0]), rgb(LOGO[1])]]
    over = [("title", lg, lpal), ("menu", *build_menu())] + [(k, *build_weather(k)) for k in ("rain", "leaves", "snow")]
    osize = []
    for i, (name, img, pl) in enumerate(over):
        save("over_" + name, img, 2)
        bg3, map3, n3 = bg_convert(img, pl, 0, bpp=2)
        print(f"overlay {name}: {n3}/256 tiles")
        assert n3 <= 256
        out(f"ov{i}.pic", bg3)
        out(f"ov{i}.map", np.where(map3, map3 | (0 if name == "menu" else 0x2000), 0).astype("<u2").tobytes())
        out(f"ov{i}.pal", b"".join(pal_bytes(p, 4) for p in pl).ljust(32, b"\0"))
        osize.append(len(bg3))

    # --- sprites
    # Each truck has its own sheet; every sheet has the same picture names.
    tables, pose_secs = [], []
    for kind, kname in enumerate(TRUCK_KINDS):
        frames, poses = sprites(kind)
        if kind == FLOOR:
            poses = []
        sheet = frames.pop()
        tables.append(frames)
        out(f"obj{kind}.pic", sheet.data()[4096:])
        if poses:
            out(f"box{kind}.pic", b"".join(poses[:8]))
        if len(poses) > 8:
            out(f"box{kind}b.pic", b"".join(poses[8:]))
        pose_secs.append(len(poses))
        print(f"{kname} loader: sprite tiles used", int(sheet.cells.sum()), "/ 512,", len(poses), "box pictures")
    assert len({tuple(n for n, _ in f) for f in tables}) == 1
    img = np.zeros((256, 128, 3), np.uint8)
    for i in range(1, 16):
        img[sheet.pix == i] = (i * 16, 255 - i * 15, (i * 77) % 255)
    Image.fromarray(img).resize((512, 1024), 0).save(os.path.join(PREV, "_sheet.png"))
    opals = [PAL_TRUCK, PAL_BIN, car_pal(*CAR), car_pal("#f8c830", "#f8f0a0", "#c08018"), car_pal("#a868e8", "#d8b0f8", "#6838a8"),
             PAL_FX, PAL_GREY, PAL_KID]
    out("obj.pal", b"".join(pal_bytes(p) for p in opals))
    out("truck.pal", b"".join(pal_bytes(truck_pal(n)) for n in range(len(TRUCKS))))

    with open(os.path.join(ROOT, "src", "gfx.asm"), "w") as f:
        f.write(';; Generated by tools/art.py. Do not edit.\n.include "hdr.asm"\n\n')
        secs = [("objpal", ["obj.pal", "truck.pal"])]
        for k, n in enumerate(pose_secs):
            secs += [(f"obj{k}", [f"obj{k}.pic"]), ] + ([(f"box{k}", [f"box{k}.pic"])] if n else []) + ([(f"box{k}b", [f"box{k}b.pic"])] if n > 8 else [])
        for n in range(len(places)):
            secs += [(f"st{n}map", [f"st{n}_bg1.map"]), (f"st{n}tiles", [f"st{n}_bg1.pic"]), (f"st{n}sky", [f"st{n}_bg2.pic", f"st{n}_bg2.map", f"st{n}.pal"])]
        secs += [(f"ov{i}", [f"ov{i}.pic", f"ov{i}.map", f"ov{i}.pal"]) for i in range(len(over))]
        for sec, items in secs:
            f.write(f'.SECTION ".{sec}" SUPERFREE\n')
            for it in items:
                f.write(f'{it.replace(".", "_")}: .INCBIN "res/{it}"\n')
            f.write(".ENDS\n\n")
        # Copy lists for loadSet: source, bank, size, VRAM address ($FFxx = color xx).
        row = lambda nm, size, dst: f"  .DW {nm}, :{nm}, {size}, ${dst:04X}\n"
        sets = [[(f"st{n}_bg1_pic", a1, 0x2000), (f"st{n}_bg2_pic", a2, 0x5000), (f"st{n}_bg2_map", 4096, 0x6800), (f"st{n}_pal", 224, 0xFF10)]
                for n, (a1, a2) in enumerate(sizes)]
        sets += [[(f"ov{i}_pic", a1, 0x7000), (f"ov{i}_map", 2048, 0x7800), (f"ov{i}_pal", 32, 0xFF00)] for i, a1 in enumerate(osize)]
        sets += [[(f"obj{k}_pic", 12288, 0x0800)] for k in range(len(TRUCK_KINDS))]
        f.write('.SECTION ".loadsets" SUPERFREE\nloadSets:\n')
        pos = 0
        for q in sets:
            f.write(f"  .DW {pos}\n")
            pos += 8 * len(q) + 8
        f.write("loadData:\n" + "".join("".join(row(*r) for r in q) + "  .DW 0, 0, 0, 0\n" for q in sets))
        f.write("streetMaps:\n" + "".join(f"  .DW st{n}_bg1_map, :st{n}_bg1_map\n" for n in range(len(places))))
        f.write("boxPoses:  ; 16 for each truck\n")
        for k, n in enumerate(pose_secs[:3]):
            for i in range(16):
                i = i if i < n else 0
                nm = f"box{k}{'b' if i > 7 else ''}_pic"
                f.write(f"  .DW {nm}+{i % 8 * 4096}, :{nm}\n")
        f.write(".ENDS\n\n")
        f.write('.SECTION ".sprframes" SUPERFREE\nsprFrames:\n')
        pos, body = 0, ""
        for name, pcs in (x for f_ in tables for x in f_):
            f.write(f"  .DW {pos} ; {name}\n")
            for dx, dy, a, s in pcs:
                body += f"  .DW {dx & 0xFFFF}, {dy & 0xFFFF}, {a}, {s}\n"
            body += "  .DW $8000\n"
            pos += 8 * len(pcs) + 2
        f.write("sprData:\n" + body + ".ENDS\n")
    with open(os.path.join(ROOT, "src", "gfx.h"), "w") as f:
        f.write("/* Generated by tools/art.py. Do not edit. */\n#ifndef GFX_H\n#define GFX_H\n")
        for i, (name, _) in enumerate(frames):
            f.write(f"#define FR_{name} {i}\n")
        f.write(f"#define NFRAMES {len(frames)}\n")
        for k, n in enumerate(TRUCK_KINDS):
            f.write(f"#define TRUCK_{n.upper()} {k}\n")
        f.write(f"#define SET_TRUCK {len(places) + len(over)}\n#define NLIFT {len(LIFTS)}\n#define LOAD_X {LOAD[0]}\n")
        for ax, c in ((0, "X"), (1, "Y")):             # top left of the dumpster picture, from the truck's corner
            f.write(f"#define LIFT_{c} {{{', '.join(str(round(lift_spot(a)[ax]) - 16) for a in LIFTS)}}}\n")
        f.write(f"#define WORLD_W {WORLD_W}\n#define WORLD_COLS {WORLD_W // 8}\n#define PIT_X {PIT_X}\n")
        f.write(f"#define BIN_FIRST {BINS[0]}\n#define BIN_STEP {BINS[1] - BINS[0]}\n#define NKIDS {len(KIDS)}\n#define KID_FIRST {KIDS[0]}\n#define KID_STEP {KIDS[1] - KIDS[0]}\n")
        for n, d in enumerate(SEASONS):
            f.write(f"#define STREET_{d['name'].upper()} {n}\n")
        f.write(f"#define NSTREETS {len(SEASONS)}\n#define PLACE_HALL {len(SEASONS)}\n#define PIT_EDGE {PIT_EDGE}\n#define NCOLORS {len(TRUCKS)}\n")
        for i, o in enumerate(over):
            f.write(f"#define OVER_{o[0].upper()} {i + len(places)}\n")
        f.write(f"#define MENU_X {MENU_X}\n#define MENU_DX {MENU_DX}\n#define MENU_Y0 {MENU_Y[0]}\n#define MENU_Y1 {MENU_Y[1]}\n#define MENU_Y2 {MENU_Y[2]}\n#define MENU_Y3 {MENU_Y[3]}\n")
        for s in ("obj_pal", "truck_pal"):
            f.write(f"extern char {s};\n")
        f.write("#endif\n")


if __name__ == "__main__":
    main()
