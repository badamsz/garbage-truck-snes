"""Printable art for a real cartridge: docs/case/ gets cartridge labels and a case cover.

Label: North American cartridge shells (Super EverDrive and similar), 83.2 x 44 mm
with a 6.35 mm strip at the top that folds over the edge.
Cover: Stone Age Gamer's BitBox case for SNES, 13.26 x 7.29 in with 1/16 in bleed.
The spine width is not published, so nothing important sits near its edges.
"""
import os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from reportlab.pdfgen import canvas
from reportlab.lib.units import mm, inch
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, "tools"), os.path.join(ROOT, "tests")]
import art
from art import SIDE, FRONT, REAR, rgb
from card import truck, crop
from zaparoo import scene

OUT = os.path.join(ROOT, "docs", "case")
FONT = os.path.join(ROOT, "tools", "fonts", "PressStart2P-Regular.ttf")
S = 12                                                 # printed pixels for one art pixel
INK, YELLOW, WHITE = "#181828", "#f8d030", "#f8f8f8"


class Sheet:
    """A picture measured in art pixels; pieces can be placed at any whole printed size."""
    def __init__(self, w, h, color):
        self.w, self.h = w, h
        self.im = Image.new("RGB", (w * S, h * S), color)
        self.d = ImageDraw.Draw(self.im)

    def put(self, a, x, y, k=S, turn=False):
        """k: printed pixels for one pixel of a. Returns the size in art pixels."""
        i = Image.fromarray(a.astype(np.uint8), "RGBA").resize((a.shape[1] * k, a.shape[0] * k), 0)
        if turn:
            i = i.transpose(Image.Transpose.ROTATE_270)   # reads from top to bottom
        self.im.paste(i, (round(x * S), round(y * S)), i)
        return i.width / S, i.height / S

    def box(self, x0, y0, x1, y1, color):
        self.d.rectangle((round(x0 * S), round(y0 * S), round(x1 * S) - 1, round(y1 * S) - 1), fill=color)

    def oval(self, x, y, rx, ry, color):
        self.d.ellipse(((x - rx) * S, (y - ry) * S, (x + rx) * S, (y + ry) * S), fill=color)

    def stripes(self, x0, x1, y, h=7):
        self.box(x0, y, x1, y + h, INK)
        for x in range(-16, self.w + 16, 16):
            p = [(x, y + h), (x + 8, y + h), (x + 8 + h, y), (x + h, y)]
            self.d.polygon([(px * S, py * S) for px, py in p], fill=YELLOW)

    def text(self, t, x, y, size, color, width=None):
        """Left aligned at x, or centered in width."""
        f = ImageFont.truetype(FONT, round(size * S))
        if width:
            x += (width - self.d.textlength(t, font=f) / S) / 2
        self.d.text((x * S, y * S), t, font=f, fill=color)


def logo():
    """The title with a thin light rim."""
    l = np.pad(art.build_logo(), ((1, 1), (1, 1), (0, 0)))
    m = l[:, :, 3] > 0
    rim = m | np.roll(m, 1, 0) | np.roll(m, -1, 0) | np.roll(m, 1, 1) | np.roll(m, -1, 1)
    l[rim & ~m] = (*rgb(WHITE), 255)
    return crop(l)


def title_line():
    """The title's two words in one row."""
    l = logo()
    # The words overlap by a few rows, so separate them by connected shape.
    plain = crop(art.build_logo())
    gap = min(range(plain.shape[0] // 3, plain.shape[0] * 2 // 3), key=lambda y: (plain[y, :, 3] > 0).sum())
    a, b = crop(plain[:gap]), crop(plain[gap:])
    out = np.zeros((max(a.shape[0], b.shape[0]), a.shape[1] + 14 + b.shape[1], 4), np.uint8)
    out[:a.shape[0], :a.shape[1]] = a
    out[:b.shape[0], -b.shape[1]:] = b
    return out


def load(kind):
    return crop((art.draw_dumpster if kind == FRONT else art.draw_bin)(0, lid=-30, happy=True))


def badge(s, x, y, r):
    star = np.zeros((96, 96, 4), np.uint8)
    from pix import Cv
    c = Cv(96, 96)
    c.ell(48, 48, 46, 46, INK); c.ell(48, 48, 43, 43, WHITE); c.star(48, 51, 38, art.T["amber"], inner=.55)
    c.rect(37, 40, 43, 51, INK); c.rect(53, 40, 59, 51, INK)
    c.poly([(36, 56), (60, 56), (54, 66), (42, 66)], art.T["red"])
    k = max(1, round(r * 2 * S / 96))
    s.put(c.done(), x - 48 * k / S, y - 48 * k / S, k)


# ------------------------------------------------------------------- label
L_MM = (83.236, 44.018)
L_BLEED, L_FOLD, L_CORNER, L_PX = 1.5, 6.35, 3.175, .23


def label(kind, color, season):
    w, h = round((L_MM[0] + 2 * L_BLEED) / L_PX), round((L_MM[1] + 2 * L_BLEED) / L_PX)
    s = Sheet(w, h, "#000000")
    s.put(scene(season, w, h, 16, 148), 0, 0)
    fold = (L_BLEED + L_FOLD) / L_PX
    t = art.TRUCKS[color]
    s.box(0, 0, w, fold, t["dark"])
    line = title_line()
    k = 5
    s.put(line, (w - line.shape[1] * k / S) / 2, L_BLEED / L_PX + (L_FOLD / L_PX - line.shape[0] * k / S) / 2, k)
    # title and can on the left, truck on the right
    l, a, b, k, floor = logo(), crop(truck(kind, color)), load(kind), 18, 192
    tw, th = a.shape[1] * k / S, a.shape[0] * k / S
    x = w - L_BLEED / L_PX - 6 - tw
    s.put(l, max(L_BLEED / L_PX + 4, (x - l.shape[1] * 9 / S) / 2), fold + 7, 9)
    s.oval(x + tw / 2, floor - 1, tw / 2 - 4, 4, "#383848")
    s.put(a, x, floor - th, k)
    s.put(b, x / 2 - b.shape[1] * k / S / 2, floor - b.shape[0] * k / S, k)
    return s.im


# ------------------------------------------------------------------- cover
C_IN, C_BLEED, C_SPINE = (13.26, 7.29), 1 / 16, 1.05
C_H = 336


def cover():
    px = C_IN[1] / C_H
    w, h = round(C_IN[0] / px), C_H
    sp = round(C_SPINE / px)
    x0 = (w - sp) // 2; x1 = x0 + sp                   # spine
    g = art.TRUCKS[0]
    s = Sheet(w, h, g["main"])
    # front: street, title, truck
    fw = w - x1
    s.put(scene(1, fw, h, 40, 216), x1, 0)
    l = logo()
    s.put(l, x1 + (fw - 3 - l.shape[1]) / 2, 24)
    a, b = crop(truck(SIDE, 0)), load(SIDE)
    k, floor = 19, 274
    tw, th = a.shape[1] * k / S, a.shape[0] * k / S
    s.oval(x1 + 14 + tw / 2, floor - 1, tw / 2 - 4, 5, "#383848")
    s.put(a, x1 + 14, floor - th, k)
    s.put(b, x1 + 22 + tw, floor + 2 - b.shape[0] * 18 / S, 18)
    star = crop(art.draw_star(7))
    for sx, sy in ((246, 186), (262, 172), (250, 156)):
        s.put(star, x1 + sx, sy)
    # one band along the bottom of everything
    s.box(0, 292, w, h, g["dark"]); s.stripes(0, w, 288)
    s.text("3 trucks. 5 streets. 0 ways to lose!", x1, 307, 6.5, WHITE, fw - 3)
    # back: what you do, as pictures
    s.text("Drive. Scoop. Tip. Party!", 3, 20, 9, WHITE, x0 - 3)
    pw, kk = 256 * 5 / S, 5
    ph = 224 * 5 / S
    gx = (x0 + 3 - 2 * pw - 12) / 2
    for i, n in enumerate(("fall", "front-loader", "rear-loader", "tipping-floor")):
        im = Image.open(os.path.join(ROOT, "docs", "img", n + ".png")).convert("RGBA").resize((256, 224), 0)
        x, y = gx + i % 2 * (pw + 12), 42 + i // 2 * (ph + 12)
        s.box(x - 3, y - 3, x + pw + 3, y + ph + 3, INK)
        s.put(np.asarray(im), x, y, kk)
    for i, t in enumerate(("For ages 4 and up, 1 player.", "No reading needed.")):
        s.text(t, 3, 252 + i * 13, 7, WHITE, x0 - 3)
    s.text("Homebrew for the SNES. Not made or", 3, 303, 5, WHITE, x0 - 3)
    s.text("licensed by Nintendo. MIT License.", 3, 312, 5, WHITE, x0 - 3)
    # spine
    s.box(x0, 0, x1, 288, g["deep"])
    t = title_line(); k = 7
    s.put(t, x0 + (sp - t.shape[0] * k / S) / 2, 18, k, turn=True)
    badge(s, (x0 + x1) / 2, 312, 15)
    return s.im, x0 * px, x1 * px


def save(im, name, wide_in):
    p = os.path.join(OUT, name)
    dpi = im.width / wide_in
    im.quantize(256, dither=0).save(p, optimize=True, dpi=(dpi, dpi))
    return p


def marks(c, x, y, w, h, b):
    """Cut marks around art at (x, y), w by h, with bleed b (points)."""
    c.setLineWidth(.25)
    for cx in (x + b, x + w - b):
        c.line(cx, y - 12, cx, y - 2); c.line(cx, y + h + 2, cx, y + h + 12)
    for cy in (y + b, y + h - b):
        c.line(x - 12, cy, x - 2, cy); c.line(x + w + 2, cy, x + w + 12, cy)


def main():
    os.makedirs(OUT, exist_ok=True)
    # labels
    pw, ph = 215.9 * mm, 279.4 * mm
    c = canvas.Canvas(os.path.join(OUT, "labels.pdf"), pagesize=(pw, ph), invariant=1)
    c.setTitle("Garbage Truck cartridge labels")
    w, h, b = (L_MM[0] + 2 * L_BLEED) * mm, (L_MM[1] + 2 * L_BLEED) * mm, L_BLEED * mm
    c.setFont("Helvetica", 9)
    c.drawCentredString(pw / 2, ph - 15 * mm, "Print at 100% (actual size) on sticker paper. Cut at the marks and round the corners.")
    c.drawCentredString(pw / 2, ph - 20 * mm, "Fold at the side ticks: the top strip goes over the cartridge's top edge. Try one on plain paper first.")
    for r, (name, kind, color, season) in enumerate((("side", SIDE, 0, 1), ("front", FRONT, 1, 3), ("rear", REAR, 4, 0))):
        p = save(label(kind, color, season), f"label-{name}-loader.png", w / inch)
        x, y = (pw - w) / 2, ph - 32 * mm - (r + 1) * h - r * 14 * mm
        c.drawImage(p, x, y, w, h)
        marks(c, x, y, w, h, b)
        f = y + h - b - L_FOLD * mm
        c.setDash(2, 2); c.line(x - 22, f, x - 2, f); c.line(x + w + 2, f, x + w + 22, f); c.setDash()
    c.line(pw / 2 - 50 * mm, 22 * mm, pw / 2 + 50 * mm, 22 * mm)
    for i in range(11):
        c.line(pw / 2 + (i - 5) * 10 * mm, 20.5 * mm, pw / 2 + (i - 5) * 10 * mm, 23.5 * mm)
    c.drawCentredString(pw / 2, 15 * mm, "This line should measure exactly 10 cm.")
    c.save()
    # cover, on a Legal sheet
    im, s0, s1 = cover()
    p = save(im, "cover.png", C_IN[0])
    pw, ph = 14 * inch, 8.5 * inch
    w, h, b = C_IN[0] * inch, C_IN[1] * inch, C_BLEED * inch
    c = canvas.Canvas(os.path.join(OUT, "cover.pdf"), pagesize=(pw, ph), invariant=1)
    c.setTitle("Garbage Truck case cover")
    x, y = (pw - w) / 2, (ph - h) / 2
    c.drawImage(p, x, y, w, h)
    marks(c, x, y, w, h, b)
    c.setDash(2, 2)
    for f in (s0, s1):
        c.line(x + f * inch, y + h + 2, x + f * inch, y + h + 20); c.line(x + f * inch, y - 20, x + f * inch, y - 2)
    c.setDash(); c.setFont("Helvetica", 8)
    c.drawCentredString(pw / 2, y - 32, "Legal paper (14 x 8.5 in), 100% size. Cut at the marks, fold at the dashes. Fits the BitBox case for SNES.")
    c.save()
    for f in sorted(os.listdir(OUT)):
        print(f, os.path.getsize(os.path.join(OUT, f)) // 1024, "KB")


if __name__ == "__main__":
    main()
