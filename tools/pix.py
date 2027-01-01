"""Drawing helpers and SNES format conversion."""
import math
import numpy as np
from PIL import Image, ImageDraw

S = 8  # supersampling: shapes are drawn big, then reduced by majority vote


def rgb(h):
    h = h.lstrip("#")
    # Snap to the SNES 5-bit-per-channel range so previews match the console.
    return tuple((int(h[i:i + 2], 16) >> 3) << 3 for i in (0, 2, 4))


def snes(c):
    return (c[0] >> 3) | ((c[1] >> 3) << 5) | ((c[2] >> 3) << 10)


class Cv:
    """Canvas. Coordinates are in final pixels; `tf` transforms every point."""

    def __init__(self, w, h):
        self.w, self.h = w, h
        self.im = Image.new("L", (w * S, h * S), 0)
        self.d = ImageDraw.Draw(self.im)
        self.cols = [None]
        self.tf = None

    def idx(self, c):
        if c is None:
            return 0
        c = rgb(c)
        if c not in self.cols:
            self.cols.append(c)
        return self.cols.index(c)

    def poly(self, pts, c):
        if self.tf:
            pts = [self.tf(*p) for p in pts]
        self.d.polygon([(x * S - .5, y * S - .5) for x, y in pts], fill=self.idx(c))

    def rect(self, x0, y0, x1, y1, c):
        self.poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], c)

    def ell(self, cx, cy, rx, ry, c, a0=0, a1=360):
        n = 40
        pts = [(cx + rx * math.cos(math.radians(a0 + (a1 - a0) * i / n)),
                cy + ry * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]
        self.poly(pts, c)

    def rr(self, x0, y0, x1, y1, r, c, corners="1111"):
        """Rounded rectangle; corners = TL TR BR BL."""
        pts = []
        for on, cx, cy, a in zip(corners, (x0 + r, x1 - r, x1 - r, x0 + r), (y0 + r, y0 + r, y1 - r, y1 - r), (180, 270, 0, 90)):
            if on == "1":
                pts += [(cx + r * math.cos(math.radians(a + i * 15)), cy + r * math.sin(math.radians(a + i * 15))) for i in range(7)]
            else:
                pts.append({180: (x0, y0), 270: (x1, y0), 0: (x1, y1), 90: (x0, y1)}[a])
        self.poly(pts, c)

    def line(self, x0, y0, x1, y1, w, c):
        L = math.hypot(x1 - x0, y1 - y0) or 1
        nx, ny = -(y1 - y0) / L * w / 2, (x1 - x0) / L * w / 2
        self.poly([(x0 + nx, y0 + ny), (x1 + nx, y1 + ny), (x1 - nx, y1 - ny), (x0 - nx, y0 - ny)], c)

    def star(self, cx, cy, r, c, inner=.45, rot=-90, n=5):
        self.poly([(cx + (r if i % 2 == 0 else r * inner) * math.cos(math.radians(rot + i * 180 / n)),
                    cy + (r if i % 2 == 0 else r * inner) * math.sin(math.radians(rot + i * 180 / n))) for i in range(2 * n)], c)

    def done(self, outline=None):
        """Reduce to final size as an RGBA array, optionally outlined."""
        a = np.array(self.im).reshape(self.h, S, self.w, S)
        counts = np.stack([(a == i).sum(axis=(1, 3)) for i in range(len(self.cols))])
        counts[0] = counts[0] * 1.0
        k = counts.argmax(0)
        out = np.zeros((self.h, self.w, 4), np.uint8)
        for i, c in enumerate(self.cols):
            if i:
                out[k == i] = (*c, 255)
        return add_outline(out, outline) if outline else out


def rot(px, py, deg):
    """Transform rotating clockwise (screen) about (px, py)."""
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return lambda x, y: (px + (x - px) * c - (y - py) * s, py + (x - px) * s + (y - py) * c)


def add_outline(a, col):
    op = a[:, :, 3] > 0
    p = np.pad(op, 1)
    near = p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:]
    out = a.copy()
    out[near & ~op] = (*rgb(col), 255)
    return out


def blit(dst, src, x, y):
    h, w = src.shape[:2]
    x0, y0 = max(0, x), max(0, y)
    x1, y1 = min(dst.shape[1], x + w), min(dst.shape[0], y + h)
    if x1 <= x0 or y1 <= y0:
        return
    s = src[y0 - y:y1 - y, x0 - x:x1 - x]
    m = s[:, :, 3] > 0
    dst[y0:y1, x0:x1][m] = s[m]


# ------------------------------------------------------------------ tiles
def planar(t, bpp):
    """8x8 index array -> SNES planar bytes."""
    out = bytearray()
    for p in range(0, bpp, 2):
        for row in t:
            for b in (p, p + 1):
                out.append(sum(((int(v) >> b) & 1) << (7 - i) for i, v in enumerate(row)))
    return bytes(out)


def to_index(a, pal):
    """RGBA -> palette indexes (0 = clear). pal[0] is the unused clear entry."""
    k = np.zeros(a.shape[:2], np.uint8)
    op = a[:, :, 3] > 0
    left = op.copy()
    for i, c in enumerate(pal):
        if i:
            m = op & (a[:, :, :3] == np.array(c, np.uint8)).all(-1)
            k[m] = i
            left &= ~m
    if left.any():
        bad = {tuple(int(v) for v in c) for c in a[left][:, :3]}
        raise ValueError(f"colors missing from palette: {bad}")
    return k


def pack_palettes(sets, n, size=15, tries=3000):
    """Greedy packing of per-tile color sets into n palettes."""
    sets = sorted({frozenset(s) for s in sets}, key=lambda s: (-len(s), sorted(s)))
    sets = [s for s in sets if not any(s < t for t in sets)]
    assert all(len(s) <= size for s in sets), "too many colors in one tile"
    rng = np.random.default_rng(1)
    for attempt in range(tries):
        order = list(sets) if attempt == 0 else [sets[i] for i in rng.permutation(len(sets))]
        pals = []
        while order:
            # Take the set/palette pair that adds the fewest new colors.
            best = None
            for s in order[:12]:
                for p in pals:
                    u = len(p | s)
                    if u <= size and (best is None or u - len(p) < best[0]):
                        best = (u - len(p), s, p)
            if best is None:
                if len(pals) == n:
                    break
                best = (0, order[0], set())
                pals.append(best[2])
            best[2].update(best[1])
            order.remove(best[1])
        if not order:
            return [[None] + sorted(p) for p in pals]
    raise ValueError("too many background colors")


def fit_palettes(imgs, n):
    """Pack the pictures' colors into n palettes, merging the two most similar
    colors (in place) as often as needed."""
    merged = 0
    while True:
        sets = [t for im in imgs for t in tile_sets(im)]
        try:
            return pack_palettes(sets, n, tries=40), merged
        except ValueError:
            pass
        cols = sorted(set().union(*sets))
        use = {c: sum(c in t for t in sets) for c in cols}
        _, a, b = min((sum((p - q) ** 2 for p, q in zip(a, b)), a, b) for i, a in enumerate(cols) for b in cols[i + 1:])
        keep, drop = (a, b) if use[a] >= use[b] else (b, a)
        for im in imgs:
            im[(im[:, :, :3] == drop).all(-1) & (im[:, :, 3] > 0), :3] = keep
        merged += 1


def tile_sets(img):
    for y in range(0, img.shape[0], 8):
        for x in range(0, img.shape[1], 8):
            t = img[y:y + 8, x:x + 8].reshape(-1, 4)
            yield {tuple(int(v) for v in c[:3]) for c in np.unique(t[t[:, 3] > 0], axis=0)}


def bg_convert(img, pals, palbase, bpp=4, prio=None):
    """Image -> (tile bytes, map[rows][cols]) with flip-aware dedupe. Tile 0 is clear."""
    tiles, seen = [np.zeros((8, 8), np.uint8)], {bytes(64): 0}
    psets = [set(p[1:]) for p in pals]
    rows, cols = img.shape[0] // 8, img.shape[1] // 8
    m = np.zeros((rows, cols), np.uint16)
    cache = {}
    for r in range(rows):
        for c in range(cols):
            t = img[r * 8:r * 8 + 8, c * 8:c * 8 + 8]
            key = t.tobytes()
            if key not in cache:
                cs = next(tile_sets(t))
                p = next(i for i, q in enumerate(psets) if cs <= q)
                k = to_index(t, pals[p])
                for fl, v in ((0, k), (0x4000, k[:, ::-1]), (0x8000, k[::-1]), (0xC000, k[::-1, ::-1])):
                    b = v.tobytes()
                    if b in seen:
                        cache[key] = seen[b] | fl | ((p + palbase) << 10)
                        break
                else:
                    seen[k.tobytes()] = len(tiles)
                    tiles.append(k)
                    cache[key] = (len(tiles) - 1) | ((p + palbase) << 10)
            m[r, c] = cache[key] | (0x2000 if prio is not None and prio[r, c] else 0)
    return b"".join(planar(t, bpp) for t in tiles), m, len(tiles)


def pal_bytes(p, size=16):
    out = bytearray()
    for i in range(size):
        v = snes(p[i]) if i < len(p) and p[i] else 0
        out += v.to_bytes(2, "little")
    return bytes(out)


# ------------------------------------------------------------------ sprites
class ObjSheet:
    """16x32 tile sprite sheet. Images are cut into 32x32 and 16x16 pieces."""

    def __init__(self, reserve_rows=0):
        self.cells = np.zeros((32, 16), np.uint8)  # occupancy
        self.pix = np.zeros((256, 128), np.uint8)
        self.cells[:reserve_rows] = 1
        self.cache = {}

    def _place(self, k):
        for v, fl in ((k, 0), (k[:, ::-1], 0x4000), (k[::-1], 0x8000), (k[::-1, ::-1], 0xC000)):
            if v.tobytes() in self.cache:  # reuse, mirrored if need be
                return self.cache[v.tobytes()] | fl
        key = k.tobytes()
        n = k.shape[0] // 8
        step = n
        rows = range(0, 32, step)
        for r in rows if n == 4 else reversed(rows):  # big from the top, small from the bottom
            for c in range(0, 16, step):
                if not self.cells[r:r + n, c:c + n].any():
                    self.cells[r:r + n, c:c + n] = 1
                    self.pix[r * 8:(r + n) * 8, c * 8:(c + n) * 8] = k
                    self.cache[key] = r * 16 + c
                    return r * 16 + c
        raise ValueError("sprite sheet full")

    def add(self, k, big=True):
        """Return [(dx, dy, tile, size)] pieces for an index image."""
        return cut(k, self._place, big)

    def data(self):
        return b"".join(planar(self.pix[r * 8:r * 8 + 8, c * 8:c * 8 + 8], 4) for r in range(32) for c in range(16))


def cut(k, place, big=True):
    h, w = k.shape
    H, W = -(-h // 16) * 16, -(-w // 16) * 16
    p = np.zeros((H, W), np.uint8)
    p[:h, :w] = k
    out, used = [], np.zeros((H // 16, W // 16), bool)
    full = lambda y, x: p[y:y + 16, x:x + 16].any()
    if big:
        for y in range(0, H - 31, 16):
            for x in range(0, W - 31, 16):
                cells = [(y + a, x + b) for a in (0, 16) for b in (0, 16)]
                if all(full(*c) and not used[c[0] // 16, c[1] // 16] for c in cells):
                    for c in cells:
                        used[c[0] // 16, c[1] // 16] = True
                    out.append((x, y, place(p[y:y + 32, x:x + 32]), 2))
    for y in range(0, H, 16):
        for x in range(0, W, 16):
            if full(y, x) and not used[y // 16, x // 16]:
                out.append((x, y, place(p[y:y + 16, x:x + 16]), 0))
    return out
