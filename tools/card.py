"""Printable art for Zaparoo NFC cards: docs/card/*.png and a sheet to print, cards.pdf.

Cards are bank card size (85.6 x 54 mm). The pictures have 3 mm of bleed all
round, so cut (or let the card printer trim) through the art.
"""
import os, sys
import numpy as np
from PIL import Image
from reportlab.pdfgen import canvas
from reportlab.lib.units import mm
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, "tools"), os.path.join(ROOT, "tests")]
import art
from art import SIDE, FRONT, REAR, blit, rgb
from pix import Cv
from zaparoo import grow, scene

OUT = os.path.join(ROOT, "docs", "card")
CARD_W, CARD_H, BLEED, CORNER = 85.6, 53.98, 3, 3.18    # mm
PX = .23                                               # one art pixel, mm
W, H = 398, 261                                        # with bleed
SCALE = 6
INK = "#181828"
CARDS = [("side", SIDE, 0, 1), ("front", FRONT, 1, 3), ("rear", REAR, 4, 0)]   # name, truck, color, season


def recolor(a, n):
    """Paint the green truck in another of the game's colors."""
    out = a.copy()
    for k in art.GREEN:
        out[(a[:, :, :3] == rgb(art.GREEN[k])).all(-1) & (a[:, :, 3] > 0), :3] = rgb(art.TRUCKS[n][k])
    return out


def truck(kind, color):
    """The whole truck, its top left corner at (48, 32)."""
    a = np.zeros((112, 240, 4), np.uint8)
    x, y = 48, 32
    blit(a, art.draw_box(0, kind), x - art.BOX_OX, y - art.BOX_OY)
    if kind == FRONT:
        cab, fork = art.front_cab()
        blit(a, fork, x - art.ARM_OX, y - art.ARM_OY)
    else:
        cab = art.draw_cab()
    blit(a, cab, x, y)
    for hx in (16, 95):
        blit(a, art.draw_hub(0), x + hx, y + 44)
    a = recolor(a, color)
    if kind == REAR:
        blit(a, art.draw_helper(0), x - 13, y + 16)
    return a


def front(kind, color, season):
    a = scene(season, W, H, 16, 172)
    logo = art.build_logo()
    lx, ly = (W - 256) // 2, 18
    for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        m = np.zeros_like(logo); m[logo[:, :, 3] > 0] = (*rgb("#f8f8f8"), 255)
        blit(a, m, lx + dx, ly + dy)
    big = grow(truck(kind, color), 2)
    ys, xs = np.where(big[:, :, 3] > 0)
    big = big[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    x, floor = {SIDE: 32, FRONT: 32, REAR: 30}[kind], 228
    load = grow((art.draw_dumpster if kind == FRONT else art.draw_bin)(0, lid=-30, happy=True), 2)
    s = Cv(W, H)
    s.ell(x + big.shape[1] / 2, floor - 1, big.shape[1] / 2 - 4, 5, "#383848"); s.ell(332, floor + 1, 30, 4, "#383848")
    blit(a, s.done(), 0, 0)
    blit(a, big, x, floor - big.shape[0])
    ys, xs = np.where(load[:, :, 3] > 0)
    load = load[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    blit(a, load, 332 - load.shape[1] // 2, floor + 2 - load.shape[0])
    for sx, sy in ((322, 138), (344, 150), (336, 122)):
        blit(a, art.draw_star(7), sx, sy)
    blit(a, logo, lx, ly)
    return a


def back(color):
    t = art.TRUCKS[color]
    a = np.zeros((H, W, 4), np.uint8); a[:] = (*rgb(t["main"]), 255)
    c = Cv(W, H)
    c.rect(0, 0, W, 34, t["dark"]); c.rect(0, H - 34, W, H, t["dark"])
    for y in (30, H - 38):                             # warning stripes
        c.rect(0, y, W, y + 8, INK)
        for x in range(-8, W, 18):
            c.poly([(x, y + 8), (x + 9, y + 8), (x + 17, y), (x + 8, y)], "#f8d030")
    cx, cy = W / 2 - 34, H / 2
    c.ell(cx, cy, 72, 72, INK); c.ell(cx, cy, 68, 68, "#f8f8f8")
    c.star(cx, cy + 4, 60, art.T["amber"], inner=.55)
    c.rect(cx - 17, cy - 13, cx - 8, cy + 4, INK); c.rect(cx + 8, cy - 13, cx + 17, cy + 4, INK)
    c.poly([(cx - 20, cy + 12), (cx + 20, cy + 12), (cx + 11, cy + 27), (cx - 11, cy + 27)], art.T["red"])
    for r in (22, 42, 62):                             # tap sign, like on a bank card
        for t in np.linspace(-.8, .8, 160):
            c.ell(cx + 70 + r * np.cos(t), cy + r * np.sin(t), 4.5, 4.5, "#f8f8f8")
    blit(a, c.done(), 0, 0)
    return a


def image(a):
    return Image.fromarray(a[:, :, :3]).resize((W * SCALE, H * SCALE), 0)


def main():
    os.makedirs(OUT, exist_ok=True)
    dpi = SCALE / PX * 25.4
    pairs = []
    for name, kind, color, season in CARDS:
        pair = []
        for side, a in (("front", front(kind, color, season)), ("back", back(color))):
            p = os.path.join(OUT, f"{name}-loader-{side}.png")
            image(a).quantize(256, dither=0).save(p, optimize=True, dpi=(dpi, dpi))
            pair.append(p)
        pairs.append(pair)
    # Letter page; everything also lies inside A4.
    pw, ph = 215.9, 279.4
    c = canvas.Canvas(os.path.join(OUT, "cards.pdf"), pagesize=(pw * mm, ph * mm), invariant=1)
    c.setTitle("Garbage Truck NFC cards")
    aw, ah = W * PX, H * PX
    for r, pair in enumerate(pairs):
        for k, p in enumerate(pair):
            x, y = (pw - 2 * aw - 8) / 2 + k * (aw + 8), ph - 24 - (r + 1) * ah - r * 10
            c.drawImage(p, x * mm, y * mm, aw * mm, ah * mm)
            l, b = x + (aw - CARD_W) / 2, y + (ah - CARD_H) / 2
            c.setLineWidth(.25)
            for cx in (l, l + CARD_W):                 # cut marks, just outside the art
                c.line(cx * mm, (y - 3.5) * mm, cx * mm, (y - .5) * mm); c.line(cx * mm, (y + ah + .5) * mm, cx * mm, (y + ah + 3.5) * mm)
            for cy in (b, b + CARD_H):
                c.line((x - 3.5) * mm, cy * mm, (x - .5) * mm, cy * mm); c.line((x + aw + .5) * mm, cy * mm, (x + aw + 3.5) * mm, cy * mm)
    c.setFont("Helvetica", 9)
    c.drawCentredString(pw / 2 * mm, (ph - 13) * mm, "Print at 100% (actual size), not \u201cfit to page\u201d. Cut at the marks. Each card is 85.6 \u00d7 54 mm.")
    y = 27
    c.line(57.95 * mm, y * mm, 157.95 * mm, y * mm)
    for i in range(11):
        c.line((57.95 + i * 10) * mm, (y - 1.5) * mm, (57.95 + i * 10) * mm, (y + 1.5) * mm)
    c.drawCentredString(pw / 2 * mm, (y - 6) * mm, "This line should measure exactly 10 cm.")
    c.drawCentredString(pw / 2 * mm, (y - 12) * mm, "Write this to the card in the Zaparoo app:  @SNES/Garbage Truck")
    c.save()
    for f in sorted(os.listdir(OUT)):
        print(f, os.path.getsize(os.path.join(OUT, f)) // 1024, "KB")


if __name__ == "__main__":
    main()
