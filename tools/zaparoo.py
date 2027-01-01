"""Make the pictures and details the Zaparoo menu on MiSTer shows for the game.

Writes mister/games/SNES/: the game under its display name, media/ pictures
where Zaparoo looks for them, and gamelist-entry.xml for tools/install_mister.py.
Needs the bsnes test core (see README) for the screenshots.
"""
import os
import shutil
import sys

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, "tools"), os.path.join(ROOT, "tests")]
import art
import test_game as T
from pix import Cv, blit, rgb

NAME = "Garbage Truck"
DOCS = os.path.join(ROOT, "docs", "img")            # pictures for the README
OUT = os.path.join(ROOT, "mister", "games", "SNES")


def put(kind, img):
    path = os.path.join(OUT, "media", kind, NAME + ".png")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    img.save(path, optimize=True)
    print(kind, img.size, os.path.getsize(path) // 1024, "KB")


def image(a, scale):
    im = Image.fromarray(a.astype(np.uint8), "RGBA")
    return im.resize((im.width * scale, im.height * scale), 0)


def grow(a, n):
    return a.repeat(n, 0).repeat(n, 1)


def truck():
    """The whole truck with its hubs, as the game puts it together."""
    a = np.zeros((96, 192, 4), np.uint8)
    blit(a, art.draw_box(0), 32 - art.BOX_OX, 24 - art.BOX_OY)
    blit(a, art.draw_cab(), 32, 24)
    hub = art.draw_hub(0)
    blit(a, hub, 32 + 16, 24 + 44)
    blit(a, hub, 32 + 95, 24 + 44)
    return a


def scene(season, w, h, x, ground):
    """Part of a street: w by h pixels, the sidewalk's edge at line `ground`."""
    a = np.zeros((h, w, 4), np.uint8)
    street, _ = art.build_street(season)
    sky = art.build_sky(season)
    dy = ground - 128
    a[:] = sky[0, 0]
    for k in range(-1, w // 512 + 2):
        blit(a, sky, k * 512 - 20, dy)
    blit(a, street, -x, dy)
    return a


def box():
    """Box front, in the landscape shape of North American SNES boxes."""
    w, h = 304, 226
    a = scene(1, w, h, 16, 158)
    big = grow(truck(), 2)
    ys, xs = np.where(big[:, :, 3] > 0)
    big = big[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    shade = Cv(w, h); shade.ell(138, 215, 122, 6, "#383848"); blit(a, shade.done(), 0, 0)
    blit(a, big, 10, 216 - big.shape[0])
    # the title goes in front of the truck's arm
    logo = art.build_logo()
    for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):  # thin light rim so the letters stand out
        m = np.zeros_like(logo); m[logo[:, :, 3] > 0] = (*rgb("#f8f8f8"), 255)
        blit(a, m, (w - 256) // 2 + dx, 2 + dy)
    blit(a, logo, (w - 256) // 2, 2)
    blit(a, grow(art.draw_bin(0, lid=-30, happy=True), 2), 238, 155)
    for x, y in ((262, 136), (281, 146), (276, 120)):
        blit(a, art.draw_star(7), x, y)
    f = Cv(w, h)                                       # frame
    f.rect(0, 0, w, h, "#181828"); f.rect(3, 3, w - 3, h - 3, "#f8d030"); f.rect(5, 5, w - 5, h - 5, "#00f8f8")
    f = f.done(); f[(f[:, :, :3] == rgb("#00f8f8")).all(-1)] = 0
    blit(a, f, 0, 0)
    return a


def panorama():
    """All five seasons side by side, 16:9, as a menu background."""
    w, h = 480, 270
    a = np.zeros((h, w, 4), np.uint8)
    for i in range(5):
        s = scene(i, w, h, 200 + 260 * i, 174)
        lo, hi = i * 96, i * 96 + 96
        for y in range(h):                             # slanted joins
            d = (h // 2 - y) // 5
            l, r = (0 if i == 0 else lo + d), (w if i == 4 else hi + d)
            a[y, max(0, l):r] = s[y, max(0, l):r]
    big = grow(truck(), 2)
    blit(a, big, 50, 88)
    return a


def shots():
    """Real screens from the running game."""
    T.CORE = "bsnes"
    g = T.Game(start=False)
    g.run(40)
    def grab():
        return g.image().convert("RGB").resize((256 * 4, 224 * 4), 0)
    def doc(name):
        g.image().convert("RGB").resize((512, 448), 0).save(os.path.join(DOCS, name + ".png"), optimize=True)
    def menu(street, color, stars, truck=T.SIDE):
        """From a round or the title: choose, and stop on the menu."""
        if g.state == T.TITLE:
            g.to_menu()
        else:
            g.until(lambda: g.state == T.DRIVE)
            g.run(100, "START")
            g.until(lambda: g.state == T.MENU and g.u16("bright") == 15)
        for _ in range(3):
            g.tap("UP")
        g.pick_street(street)
        g.tap("DOWN")
        while g.u16("truck") != truck:
            g.tap("RIGHT" if g.u16("truck") < truck else "LEFT")
            g.until(lambda: g.state == T.MENU and g.u16("bright") == 15)
        g.tap("DOWN")
        while g.u16("color") != color:
            g.tap("RIGHT")
        g.tap("DOWN")
        while g.u16("diff") != stars - 1:
            g.tap("RIGHT" if g.u16("diff") < stars - 1 else "LEFT")
    put("titleshot", grab())
    doc("title")
    menu(T.SPRING, 1, 1)
    g.run(8)
    doc("menu")
    g.go(); g.run(130, "RIGHT")
    doc("spring")
    menu(T.WINTER, 2, 2)
    g.go(); g.go_to_bin()
    g.tap("A"); g.until(lambda: g.u16("knockT") > 50)
    doc("winter-knock")
    menu(T.SPRING, 4, 1, T.REAR)
    g.go(); g.go_to_bin(); g.tap("A"); g.until(lambda: g.u16("pickT") > 90)
    doc("rear-loader")
    menu(T.SUMMER, 2, 1, T.FRONT)
    g.go(); g.go_to_bin(); g.tap("A"); g.until(lambda: g.u16("pickT") > 50)
    doc("front-loader")
    menu(T.NIGHT, 3, 1)
    g.go(); g.run(110, "RIGHT")
    doc("night")
    menu(T.SUMMER, 4, 1)
    g.go()
    for _ in range(4):
        g.collect()
    g.go_to_dump()
    g.until(lambda: g.state == T.FLOOR, "B")
    g.until(lambda: g.s16("ldX") > 60, "RIGHT")
    doc("tipping-floor")
    g.tap("START"); g.until(lambda: g.state == T.PARTY); g.run(125)
    doc("party")
    g.run(80); g.tap("START", hold=4); g.until(lambda: g.state == T.MENU and g.u16("bright") == 15)
    g.tap("UP"); g.tap("UP"); g.tap("UP"); g.pick_street(T.FALL); g.tap("DOWN"); g.tap("DOWN")
    while g.u16("color"):
        g.tap("RIGHT")
    g.go()
    g.go_to_bin()
    g.until(lambda: g.state == T.PICK, "RIGHT", "A")
    g.until(lambda: g.u16("pickT") > 88)
    put("screenshot", grab())
    doc("fall")


def main():
    os.makedirs(OUT, exist_ok=True)
    shutil.copy(os.path.join(ROOT, "garbagetruck.sfc"), os.path.join(OUT, NAME + ".sfc"))
    os.makedirs(DOCS, exist_ok=True)
    cover = image(box(), 4)
    put("boxart", cover)
    cover.resize((608, 452), 0).save(os.path.join(DOCS, "box.png"), optimize=True)
    put("fanart", image(panorama(), 4))
    logo = art.build_logo()
    ys, xs = np.where(logo[:, :, 3] > 0)
    put("wheel", image(logo[ys.min():ys.max() + 1, xs.min():xs.max() + 1], 4))
    shots()
    with open(os.path.join(ROOT, "mister", "gamelist-entry.xml"), "w") as f:
        f.write(f"""  <game>
    <path>./{NAME}.sfc</path>
    <name>{NAME}</name>
    <desc>Drive the garbage truck down the street, empty every bin and tip out the load at the recycling centre. Then it's party time! Three trucks: a side loader with a grabber, a front loader that lifts dumpsters over the cab, and a rear loader with a helper on the back. Push the trash into the pit with the wheel loader, too. Five streets to clean up: spring rain, summer sun, autumn wind, winter snow and the city at night. Pick your truck's color and one, two or three stars of challenge. There is nothing to read and no way to lose.</desc>
    <image>./media/screenshot/{NAME}.png</image>
    <boxart2d>./media/boxart/{NAME}.png</boxart2d>
    <screenshot>./media/screenshot/{NAME}.png</screenshot>
    <titleshot>./media/titleshot/{NAME}.png</titleshot>
    <wheel>./media/wheel/{NAME}.png</wheel>
    <fanart>./media/fanart/{NAME}.png</fanart>
    <releasedate>20270101T000000</releasedate>
    <genre>Racing, Driving</genre>
    <players>1</players>
  </game>
""")


if __name__ == "__main__":
    main()
