"""Record docs/img/play.gif, the moving preview at the top of the README."""
import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, "tools"), os.path.join(ROOT, "tests")]
import test_game as T

T.CORE = "bsnes"
STEP = 5                                               # keep every 5th frame: 12 a second
shots = []


def record(g, done, *buttons, limit=600):
    for i in range(limit):
        if done():
            return
        g.run(1, *buttons)
        if i % STEP == 0:
            shots.append(g.image().convert("RGB"))
    raise SystemExit("recording took too long")


g = T.Game()
record(g, lambda: g.x > 90, "RIGHT")
g.go_to_bin()
g.tap("A")
record(g, lambda: g.state == T.DRIVE)
end = g.frames + 50
record(g, lambda: g.frames >= end, "RIGHT")
pal = shots[len(shots) // 2].quantize(128)
ims = [s.quantize(palette=pal, dither=0).resize((512, 448), 0) for s in shots]
out = os.path.join(ROOT, "docs", "img", "play.gif")
ims[0].save(out, save_all=True, append_images=ims[1:], duration=STEP * 1000 // 60, loop=0, optimize=True)
print(len(ims), "pictures,", os.path.getsize(out) // 1024, "KB")
