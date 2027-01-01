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
         amber="#f8a020", red="#e83838", skin="#f0b888")
PAL_TRUCK = [None] + [rgb(c) for c in (INK, WHITE, T["grey"], T["mid"], T["dark2"], T["main"], T["light"], T["dark"],
                                     T["deep"], T["glass"], T["shine"], T["amber"], T["red"], T["skin"])]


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


def draw_box(deg):
    """Garbage box. Returns an image whose origin is (-BOX_OX, -BOX_OY) from the truck's."""
    c = Cv(128, 128)
    t = rot(6, 46, -deg)
    c.tf = lambda x, y: (lambda p: (p[0] + BOX_OX, p[1] + BOX_OY))(t(x, y))
    body = [(8, 5), (58, 5), (64, 13), (86, 13), (86, 46), (6, 46), (5, 16)]
    c.poly(body, T["main"])
    c.poly([(8, 5), (58, 5), (61, 9), (7, 9)], T["light"])
    c.rect(64, 13, 86, 17, T["dark2"])               # hopper opening
    c.rect(62, 13, 65, 24, T["light"])
    c.poly([(5, 39), (86, 39), (86, 46), (6, 46)], T["dark"])
    for x in (20, 62):                               # ribs
        c.rect(x, 9, x + 2, 39, T["dark"])
    c.rect(65, 17, 86, 19, T["light"])
    c.ell(41, 24, 12.5, 12.5, WHITE)                 # badge: smiling bin-day star
    c.star(41, 25, 11, T["amber"], inner=.55)
    c.rect(38, 22, 39.6, 25, INK)
    c.rect(42.6, 22, 44.2, 25, INK)
    c.poly([(37.5, 27), (44.7, 27), (43, 30), (39.2, 30)], T["red"])
    if deg:
        c.poly([(5, 16), (10, 12), (12, 46), (6, 46)], INK)   # open back
        hinge = t(7, 9)
        h = rot(hinge[0], hinge[1], min(deg, 34) * .9)
        c.tf = lambda x, y: (lambda p: (p[0] + BOX_OX, p[1] + BOX_OY))(h(x - 7 + hinge[0], y - 9 + hinge[1]))
        c.rr(3, 8, 10, 46, 3, T["dark"])
        c.rect(4, 14, 6, 40, T["light"])
    else:
        c.rr(3, 9, 11, 46, 3, T["dark"])
        c.rect(4.5, 14, 6.5, 40, T["light"])
        c.rect(3, 40, 8, 44, T["red"])
    a = c.done(INK)
    blit(a, rear_wheel_top(), BOX_OX, BOX_OY)
    return a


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
PAL_KID = [None] + [rgb(c) for c in (INK, WHITE, *K.values())]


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
G = dict(grass="#58b840", grassl="#88d858", grassd="#388830", walk="#d8d0c0", walkd="#b0a898", walkl="#f0e8d8",
         road="#606878", roadd="#505868", line="#f8e060", curb="#989088")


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


def tree(kind):
    c = Cv(48, 80)
    c.rect(20, 48, 28, 80, "#905028"); c.rect(25, 48, 28, 80, "#683818")
    if kind == 0:
        for x, y, r in ((24, 18, 15), (14, 32, 13), (34, 32, 13), (24, 40, 14)):
            c.ell(x, y, r, r, G["grassd"])
        for x, y, r in ((22, 16, 12), (12, 30, 9), (31, 30, 9), (22, 36, 9)):
            c.ell(x, y, r, r, G["grass"])
        for x, y in ((18, 11), (9, 27), (28, 26)):
            c.ell(x, y, 3.4, 2.6, G["grassl"])
        for x, y in ((27, 16), (15, 36), (35, 36), (24, 29)):
            c.ell(x, y, 2.5, 2.5, "#e84038")
    else:
        for y, r in ((30, 20), (18, 16), (4, 12)):
            c.poly([(24, y - 4), (24 + r, y + 24), (24 - r, y + 24)], G["grassd"])
            c.poly([(23, y - 2), (24 + r * .3, y + 21), (24 - r * .9, y + 21)], G["grass"])
    return c.done(INK)


def fence(n):
    c = Cv(n * 8, 24)
    c.rect(0, 9, n * 8, 12, WHITE); c.rect(0, 17, n * 8, 20, WHITE)
    for i in range(n):
        c.poly([(i * 8 + 1, 5), (i * 8 + 3.5, 2), (i * 8 + 6, 5), (i * 8 + 6, 24), (i * 8 + 1, 24)], WHITE)
        c.rect(i * 8 + 5, 5, i * 8 + 6, 24, "#b8c0c8")
    return c.done(INK)


def bush():
    c = Cv(32, 24)
    for x, y, r in ((9, 15, 8), (22, 15, 8), (16, 11, 9)):
        c.ell(x, y, r, r, G["grassd"])
    for x, y, r in ((8, 13, 5), (20, 13, 5), (15, 9, 6)):
        c.ell(x, y, r, r, G["grass"])
    c.rect(1, 19, 31, 24, G["grassd"])
    for x, y in ((9, 15), (17, 8), (23, 15)):
        c.ell(x, y, 1.9, 1.9, "#f898b0")
    return c.done(INK)


def lamp():
    c = Cv(16, 88)
    c.rect(7, 12, 9.5, 88, "#606878"); c.rect(5, 80, 11.5, 88, "#606878")
    c.rr(3, 3, 13, 14, 3, G["line"]); c.rect(2, 2, 14, 4.4, "#606878")
    c.rect(5, 6, 7, 11, WHITE)
    return c.done(INK)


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
    c.ell(112, 64, 34, 34, WHITE); c.ell(112, 64, 31, 31, G["grassd"])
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


def build_street():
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
    fill(216, 219, "#f898b0", x0=20, step=64, width=3); fill(217, 218, G["line"], x0=21, step=64, width=1)
    fill(218, 221, WHITE, x0=52, step=64, width=3); fill(219, 220, G["line"], x0=53, step=64, width=1)

    H = [house(112, 88, "#f8d890", "#d8a860", "#e05040", "#a83030", "#3078e8", "gable"),
         house(128, 96, "#a8d8f0", "#70a8d0", "#5060b0", "#384088", "#e84038", "hip"),
         house(96, 80, "#f8b8c0", "#d88898", "#905028", "#683818", "#58b840", "hip"),
         house(128, 88, "#f0e8d8", "#c0b098", "#38a0a0", "#207070", "#f8a020", "flat"),
         house(112, 96, "#b8e0a0", "#80b070", "#c06030", "#883c18", "#a060f0", "gable")]
    T0, T1, BU, L = tree(0), tree(1), bush(), lamp()
    GY = 128

    def put(a, x):
        blit(img, a, x, GY - a.shape[0])
    x, n = 16, 0
    order = [0, 2, 3, 1, 4, 2, 0, 3, 4, 1]
    while x < 3440:
        h = H[order[n % len(order)]]
        if x + h.shape[1] > 3456:
            break
        put(h, x)
        x += h.shape[1]
        gap = [64, 48, 80, 56][n % 4]
        put(fence(gap // 8), x)
        if n % 2 == 0:
            put(T0 if n % 4 == 0 else T1, x + (gap - 48) // 16 * 8)
        else:
            put(BU, x + (gap - 32) // 16 * 8)
        x += gap
        n += 1
    for lx in range(232, 3400, 704):
        blit(img, L, lx // 8 * 8, GY + 8 - 88)
    fx = x
    while fx < 3480:
        put(fence(1), fx); fx += 8
    put(recycling_centre(), 3592)
    put(T1, 3488); put(BU, 3544)
    con = container()
    blit(img, con, PIT_X, 176)
    prio[22:27, PIT_X // 8:PIT_X // 8 + 12] = True
    return img, prio


# ================================================================ backdrop
def build_sky():
    c = Cv(512, 224)
    bands = [(0, "#58b0f8"), (24, "#70c0f8"), (48, "#88d0f8"), (72, "#a0e0f8"), (96, "#c0f0f8")]
    for i, (y, col) in enumerate(bands):
        c.rect(0, y, 512, 224, col)
    c.ell(92, 44, 21, 21, "#f8d030"); c.ell(92, 44, 18, 18, "#f8e878")     # sun
    for k in range(8):
        a = math.radians(k * 45 + 10)
        c.line(92 + 24 * math.cos(a), 44 + 24 * math.sin(a), 92 + 29 * math.cos(a), 44 + 29 * math.sin(a), 3, "#f8d030")
    c.rect(85, 38, 87.4, 43, INK); c.rect(96.6, 38, 99, 43, INK)
    c.poly([(84, 48), (100, 48), (96, 54), (88, 54)], "#e84038")
    def cloud(x, y, s):
        for dx, dy, r in ((0, 0, 10), (14, -5, 12), (28, 0, 10), (14, 3, 11)):
            c.ell(x + dx * s, y + dy * s, r * s, r * s * .8, WHITE)
        c.rect(x - 8 * s, y + 4 * s, x + 36 * s, y + 8 * s, "#c0f0f8")
    cloud(184, 40, 1); cloud(304, 64, .8); cloud(416, 32, 1.1)
    def hills(base, amp, per, ph, col):
        pts = [(0, 224)] + [(x, base - amp * math.sin(2 * math.pi * (x / per + ph))) for x in range(0, 513, 4)] + [(512, 224)]
        c.poly(pts, col)
    hills(92, 12, 256, .1, "#80d0b0")
    hills(106, 7, 128, .45, "#68c070")
    a = c.done()
    a[120:] = (*rgb("#68c070"), 255)
    return a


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


# ================================================================= convert
def main():
    def out(name, b):
        open(os.path.join(RES, name), "wb").write(b)
        return len(b)

    street, prio = build_street()
    sky = build_sky()
    logo = build_logo()
    save("street", street, 1); save("sky", sky, 2); save("logo", logo, 2)

    pals = pack_palettes(list(tile_sets(street)) + list(tile_sets(sky)), 7)
    bg1, map1, n1 = bg_convert(street, pals, 1, prio=prio)
    bg2, map2, n2 = bg_convert(sky, pals, 1)
    lpal = [None, rgb(INK), rgb(LOGO[0]), rgb(LOGO[1])]
    bg3, map3, n3 = bg_convert(logo, [lpal], 0, bpp=2)
    print(f"street tiles {n1}/768, sky tiles {n2}/256, logo tiles {n3}/256, bg palettes {len(pals)}/7")
    assert n1 <= 768 and n2 <= 256 and n3 <= 256
    out("bg1.pic", bg1); out("bg2.pic", bg2); out("bg3.pic", bg3)
    m = np.zeros((WORLD_W // 8, 32), "<u2"); m[:, :28] = map1.T
    assert out("bg1.map", m.tobytes()) <= 0x8000
    b2 = np.zeros((2, 32, 32), "<u2")
    b2[0, :28], b2[1, :28] = map2[:, :32], map2[:, 32:]
    out("bg2.map", b2.tobytes())
    b3 = np.zeros((32, 32), "<u2"); b3[3:15] = np.where(map3, map3 | 0x2000, 0)
    out("bg3.map", b3.tobytes())
    bgpal = pal_bytes(lpal) + b"".join(pal_bytes(p) for p in pals)
    out("bg.pal", bgpal.ljust(256, b"\0"))

    # --- sprites
    sheet = ObjSheet(reserve_rows=8)  # first 8 rows: streamed garbage box
    frames = []  # (name, [(dx, dy, attr, size)])

    def spr(name, img, pal, palno, prio=2, ox=0, oy=0, big=True, flip=False):
        save(name.lower(), img)
        pcs = sheet.add(to_index(img, pal), big)
        attr = palno << 9 | prio << 12
        frames.append((name, [(x + ox, y + oy, t | attr, s) for x, y, t, s in pcs]))
        if flip:
            w = img.shape[1]
            frames.append((name + "_L", [(w - x - (32 if s else 16) + ox, y + oy, (t | attr) ^ 0x4000, s) for x, y, t, s in pcs]))

    spr("CAB", draw_cab(), PAL_TRUCK, 0)
    for i in range(4):
        spr(f"HUB{i}", draw_hub(i * 30), PAL_TRUCK, 0)
    spr("BIN", draw_bin(), PAL_BIN, 1)
    spr("BIN_WIG", draw_bin(-9, lid=-14, happy=True), PAL_BIN, 1, flip=True)
    spr("BIN_T1", draw_bin(-50, happy=True), PAL_BIN, 1)
    spr("BIN_T2", draw_bin(-100, lid=-40, happy=True), PAL_BIN, 1)
    spr("BIN_T3", draw_bin(-150, lid=-75, happy=True), PAL_BIN, 1)
    spr("CLAW", draw_claw(), PAL_BIN, 1)
    spr("MAST", draw_mast(), PAL_BIN, 1)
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
    spr("ARROW", draw_arrow(), PAL_FX, 5, prio=3)
    spr("GLOW", draw_glow(15), PAL_FX, 5, prio=3, big=False)
    spr("NOTE", draw_note(), PAL_FX, 5, prio=3)
    spr("HUDBIN", draw_hudbin(), PAL_BIN, 0, prio=3)  # palette added at run time
    for i in range(3):
        spr(f"KID{i}", draw_kid(i), PAL_KID, 7)

    # Box frames: each has its own 128-tile upload and piece list.
    boxes = []
    for n, deg in enumerate((0, 10, 20, 30, 40)):
        img = draw_box(deg)
        save(f"box{n}", img)
        ys, xs = np.where(img[:, :, 3] > 0)
        x0 = xs.min()
        y0 = ys.max() + 1 - -(-(ys.max() + 1 - ys.min()) // 16) * 16  # pieces end at the bottom edge
        k = to_index(img[y0:ys.max() + 1, x0:xs.max() + 1], PAL_TRUCK)
        sub = ObjSheet()
        sub.cells[8:] = 1
        pcs = sub.add(k)
        frames.append((f"BOX{n}", [(int(x + x0) - BOX_OX, int(y + y0) - BOX_OY, t | 2 << 12, s) for x, y, t, s in pcs]))
        boxes.append(sub.data()[:4096])
    out("box.pic", b"".join(boxes))
    out("obj.pic", sheet.data())
    img = np.zeros((256, 128, 3), np.uint8)
    for i in range(1, 16):
        img[sheet.pix == i] = (i * 16, 255 - i * 15, (i * 77) % 255)
    Image.fromarray(img).resize((512, 1024), 0).save(os.path.join(PREV, "_sheet.png"))
    print("sprite tiles used", int(sheet.cells.sum()), "/ 512")
    opals = [PAL_TRUCK, PAL_BIN, car_pal(*CAR), car_pal("#f8c830", "#f8f0a0", "#c08018"), car_pal("#a868e8", "#d8b0f8", "#6838a8"),
             PAL_FX, PAL_GREY, PAL_KID]
    out("obj.pal", b"".join(pal_bytes(p) for p in opals))

    with open(os.path.join(ROOT, "src", "gfx.asm"), "w") as f:
        f.write(';; Generated by tools/art.py. Do not edit.\n.include "hdr.asm"\n\n')
        for sec, items in (("bg1tiles", ["bg1.pic"]), ("bg1map", ["bg1.map"]), ("bgmisc", ["bg2.pic", "bg3.pic", "bg2.map", "bg3.map", "bg.pal", "obj.pal"]),
                           ("objtiles", ["obj.pic"]), ("boxtiles", ["box.pic"])):
            f.write(f'.SECTION ".{sec}" SUPERFREE\n')
            for it in items:
                f.write(f'{it.replace(".", "_")}: .INCBIN "res/{it}"\n')
            f.write(".ENDS\n\n")
        f.write('.SECTION ".sprframes" SUPERFREE\nsprFrames:\n')
        pos, body = 0, ""
        for name, pcs in frames:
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
        f.write(f"#define WORLD_W {WORLD_W}\n#define WORLD_COLS {WORLD_W // 8}\n#define PIT_X {PIT_X}\n")
        f.write(f"#define BIN_FIRST {BINS[0]}\n#define BIN_STEP {BINS[1] - BINS[0]}\n#define NKIDS {len(KIDS)}\n#define KID_FIRST {KIDS[0]}\n#define KID_STEP {KIDS[1] - KIDS[0]}\n")
        f.write(f"#define BG1_SIZE {len(bg1)}\n#define BG2_SIZE {len(bg2)}\n#define BG3_SIZE {len(bg3)}\n")
        for s in ("bg1_pic", "bg1_map", "bg2_pic", "bg3_pic", "bg2_map", "bg3_map", "bg_pal", "obj_pal", "obj_pic", "box_pic"):
            f.write(f"extern char {s};\n")
        f.write("#endif\n")

    # Mock-up of the finished screen for a quick look.
    m = np.zeros((224, 256, 4), np.uint8)
    cam = 300
    blit(m, sky, -60, 0); blit(m, street, -cam, 0)
    for fr, x, y in ((draw_car(), 200, 128), (draw_box(0), 44 - BOX_OX, 124 - BOX_OY), (draw_cab(), 44, 124), (draw_bin(happy=True), 180, 174), (draw_kid(1), 216, 104)):
        blit(m, fr, x, y)
    for x in (24, 103):
        blit(m, draw_hub(0), 44 + x - 8, 124 + 44)
    save("_mock", m)
    m = np.zeros((224, 256, 4), np.uint8)
    blit(m, sky, 0, 0); blit(m, street, -3584, 0)
    blit(m, draw_pile(), 8, 160); blit(m, draw_box(40), 92 - BOX_OX, 124 - BOX_OY); blit(m, draw_cab(), 92, 124); blit(m, container(), 0, 176)
    save("_mock2", m)


main()
