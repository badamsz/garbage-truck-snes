"""Synthesizes all sound and writes res/effects.it and res/song.it
(Impulse Tracker files, which PVSnesLib's smconv turns into a sound bank)."""
import os, struct
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RATE = 12000            # effects play at pitch 3 = 12 kHz
rng = np.random.default_rng(5)


# --------------------------------------------------------------- effects
def t(sec):
    return np.arange(int(sec * RATE)) / RATE


def saw(phase, n=8):
    return sum(np.sin(2 * np.pi * phase * k) / k for k in range(1, n + 1)) * .6


def phase(f):
    return np.cumsum(f) / RATE


def smooth(x, n):
    return np.convolve(x, np.ones(n) / n, "same")


def fade(x, a=.005, r=.03):
    x = x.copy()
    na, nr = int(a * RATE), int(r * RATE)
    x[:na] *= np.linspace(0, 1, na)
    x[-nr:] *= np.linspace(1, 0, nr)
    return x


def noise(n):
    return rng.uniform(-1, 1, n)


def bell(f, sec, d=7):
    x = t(sec)
    return (np.sin(2 * np.pi * f * x) + .4 * np.sin(2 * np.pi * f * 2.76 * x) * np.exp(-9 * x)) * np.exp(-d * x)


def seq(parts, total):
    out = np.zeros(int(total * RATE))
    for at, x in parts:
        i = int(at * RATE)
        out[i:i + len(x)] += x[:len(out) - i]
    return out


def make_effects():
    x = t(.5)
    horn = fade(saw(311 * x) + saw(392 * x) + .5 * saw(155.5 * x), .01, .08)
    x = t(.26)
    beep = fade(np.sin(2 * np.pi * 1050 * x) + .25 * np.sin(2 * np.pi * 2100 * x), .004, .02)
    x = t(.5)
    f = 110 + 150 * (x / .5) ** .7
    whirr = fade(saw(phase(f), 6) * .7 + .25 * np.sin(2 * np.pi * phase(f * 4)) + .15 * smooth(noise(len(x)), 3), .03, .1)
    x = t(.42)
    gate = sum(np.exp(-((x - c) / .022) ** 2) for c in (.03, .09, .14, .22, .29, .35))
    crunch = fade(smooth(noise(len(x)), 3) * gate * 1.4 + .7 * np.sin(2 * np.pi * phase(95 - 50 * x)) * np.exp(-5 * x))
    x = t(.18)
    clunk = fade(np.sin(2 * np.pi * phase(150 * np.exp(-9 * x) + 50)) * np.exp(-14 * x) + .5 * smooth(noise(len(x)), 2) * np.exp(-60 * x))
    x = t(.09)
    pop = fade(np.sin(2 * np.pi * phase(320 + 5200 * x)) * np.exp(-14 * x), .002, .02)
    ding = fade(seq([(0, bell(1046.5, .5)), (.09, bell(1568, .45))], .55))
    x = t(.1)
    chug = fade(smooth(noise(len(x)), 9) * 1.6 * np.exp(-22 * x) + .6 * np.sin(2 * np.pi * 62 * x) * np.exp(-14 * x))
    yay = fade(seq([(i * .085, bell(fr, .5, 5)) for i, fr in enumerate((523.3, 659.3, 784, 1046.5, 1318.5))], .8))
    x = t(.35)
    skid = fade(smooth(noise(len(x)), 2) * (.6 + .4 * np.sin(2 * np.pi * 38 * x)) * np.linspace(1, .2, len(x)) +
                .5 * np.sin(2 * np.pi * phase(620 - 300 * x)), .02, .12)
    can = fade(seq([(0, clunk * 1.2), (.1, bell(430, .3, 12) * .6), (.16, clunk * .8), (.2, bell(610, .25, 14) * .5), (.29, clunk * .5),
                    (.33, bell(520, .2, 16) * .35)], .55))
    x = t(.7)
    wind = fade(smooth(smooth(noise(len(x)), 7), 5) * np.sin(np.pi * x / .7) ** 2, .05, .1)
    return [(n, norm(v)) for n, v in (("horn", horn), ("beep", beep), ("whirr", whirr), ("crunch", crunch), ("clunk", clunk),
                                      ("pop", pop), ("ding", ding), ("chug", chug), ("yay", yay),
                                      ("skid", skid), ("can", can), ("wind", wind))]


def norm(x, peak=.9):
    return x / np.abs(x).max() * peak


# ----------------------------------------------------------- IT writer
def it_sample(name, data, speed, loop, vol, ptr):
    return (b"IMPS" + name.encode().ljust(12, b"\0")[:12] + b"\0" + bytes([64, 1 | 2 | (16 if loop else 0), vol]) +
            name.encode().ljust(26, b"\0")[:26] + bytes([1, 32]) +
            struct.pack("<IIIIIII", len(data), 0, len(data) if loop else 0, speed, 0, 0, ptr) + bytes(4))


def it_instrument(name, sample, env):
    nodes = b"".join(struct.pack("<BH", y, x) for x, y in env).ljust(75, b"\0")
    ve = bytes([1, len(env), 0, 0, 0, 0]) + nodes + b"\0"
    off = bytes([0, 0, 0, 0, 0, 0]) + bytes(75) + b"\0"
    return (b"IMPI" + name.encode().ljust(12, b"\0")[:12] + b"\0" + bytes([0, 0, 0]) + struct.pack("<H", 64) +
            bytes([0, 60, 128, 32 | 128, 0, 0]) + struct.pack("<H", 0x214) + bytes([1, 0]) +
            name.encode().ljust(26, b"\0")[:26] + bytes([0, 0, 0, 0]) + struct.pack("<H", 0) +
            b"".join(bytes([n, sample]) for n in range(120)) + ve + off + off)


def write_it(path, title, samples, instruments, patterns, orders, speed=6, tempo=125):
    """samples: (name, float data, c5speed, loop, volume). patterns: list of row lists of
    (channel, note, instrument, volume, command, parameter)."""
    orders = bytes(orders) + b"\xff"
    if len(orders) % 2:
        orders += b"\xff"
    tab = 192 + len(orders)
    pos = tab + 4 * (len(instruments) + len(samples) + len(patterns))
    ins_b, ins_o = [], []
    for i in instruments:
        b = it_instrument(*i)
        ins_o.append(pos); ins_b.append(b); pos += len(b)
    smp_o = [pos + 80 * i for i in range(len(samples))]
    pos += 80 * len(samples)
    pat_b, pat_o = [], []
    for rows in patterns:
        d = bytearray()
        for row in rows:
            for ch, note, ins, vol, cmd, par in row:
                m = (1 if note is not None else 0) | (2 if ins else 0) | (4 if vol is not None else 0) | (8 if cmd else 0)
                d += bytes([(ch + 1) | 0x80, m])
                if m & 1: d.append(note)
                if m & 2: d.append(ins)
                if m & 4: d.append(vol)
                if m & 8: d += bytes([cmd, par])
            d.append(0)
        b = struct.pack("<HHI", len(d), len(rows), 0) + bytes(d)
        pat_o.append(pos); pat_b.append(b); pos += len(b)
    smp_b, raw = [], []
    for name, data, sp, loop, vol in samples:
        r = np.clip(np.round(data * 32000), -32767, 32767).astype("<i2").tobytes()
        smp_b.append(it_sample(name, data, sp, loop, vol, pos)); raw.append(r); pos += len(r)
    head = (b"IMPM" + title.encode().ljust(26, b"\0") + struct.pack("<H", 0x1004) +
            struct.pack("<HHHHHHHH", len(orders), len(instruments), len(samples), len(patterns), 0x214, 0x214, 1 | 4 | 8, 0) +
            bytes([128, 48, speed, tempo, 128, 0]) + struct.pack("<HII", 0, 0, 0) + bytes([32] * 64) + bytes([64] * 64))
    assert len(head) == 192
    with open(path, "wb") as f:
        f.write(head + orders + struct.pack(f"<{len(ins_o + smp_o + pat_o)}I", *ins_o, *smp_o, *pat_o) +
                b"".join(ins_b + smp_b + pat_b + raw))


# ------------------------------------------------------------------ song
N = dict(C=0, D=2, E=4, F=5, G=7, A=9, B=11)
LEAD, PLUCK, BASS, KICK, SNARE, HAT = 1, 2, 3, 4, 5, 6
MAJ = dict(C=("C", "E", "G"), F=("F", "A", "C"), G=("G", "B", "D"), A=("A", "C", "E"), D=("D", "F", "A"))

TUNE_A = ["E5:2 G5:1 G5:1 A5:2 G5:2", "F5:2 A5:1 A5:1 C6:2 A5:2", "G5:2 E5:1 E5:1 G5:2 E5:2", "D5:2 E5:1 F5:1 D5:3 -:1"]
TUNE_A2 = TUNE_A[:2] + ["G5:1 G5:1 F5:1 F5:1 E5:2 D5:2", "C5:2 E5:1 G5:1 C5:3 -:1"]
TUNE_B = ["A5:2 C6:2 A5:3 G5:1", "F5:1 G5:1 A5:2 F5:4", "G5:2 C6:2 G5:3 F5:1", "D5:1 E5:1 F5:2 G5:4"]
TUNE_C = ["A5:1 -:1 A5:1 -:1 A5:1 B5:1 C6:2", "G5:1 -:1 G5:1 -:1 G5:1 A5:1 G5:2", "F5:1 -:1 F5:1 -:1 F5:1 G5:1 A5:2", "G5:2 A5:1 B5:1 G5:3 -:1"]
PARTY_1 = ["C5:1 C5:1 C5:1 E5:1 G5:2 E5:1 G5:1", "C6:3 A5:1 F5:2 A5:2", "G5:1 E5:1 C5:1 E5:1 G5:2 G5:2", "G5:1 A5:1 B5:1 G5:1 D6:2 B5:2"]
PARTY_2 = ["C6:3 G5:1 E5:2 G5:2", "A5:1 A5:1 C6:1 A5:1 F5:2 A5:2", "G5:1 F5:1 D5:1 F5:1 G5:2 B5:2", "C6:2 G5:2 C6:3 -:1"]

COZY_1 = ["E5:3 C5:1 A4:2 C5:2", "F5:3 C5:1 A4:2 C5:2", "G5:3 E5:1 C5:2 E5:2", "D5:2 G5:2 B4:3 -:1"]
COZY_2 = ["A5:3 E5:1 C5:2 E5:2", "A5:2 G5:1 F5:1 C5:3 -:1", "G5:2 E5:2 D5:2 E5:2", "C5:6 -:2"]


def note(s):
    return N[s[0]] + 12 * int(s[1])


def pattern(tune, chords, jump=None, party=False, soft=False):
    rows = [[] for _ in range(64)]
    add = lambda r, ch, n, i, v: rows[r].append([ch, n, i, v, 0, 0])
    for bar, line in enumerate(tune):
        r, end = bar * 16, None
        for tok in line.split():
            n, d = tok.split(":")
            if n == "-":
                add(r, 0, 254, 0, None)
            else:
                add(r, 0, note(n), LEAD, 48)
            r += 2 * int(d)
        ch = MAJ[chords[bar]]
        root = N[ch[0]] + 36
        fifth = root + 7 if root + 7 < 48 else root - 5
        b = bar * 16
        for k, n in ((0, root), (8, fifth)):
            add(b + k, 1, n, BASS, 56)
        if party:
            add(b + 6, 1, root, BASS, 44); add(b + 12, 1, root, BASS, 50)
        for k in (4, 12) if not party else (2, 4, 10, 12):
            for c, nm in ((2, ch[1]), (3, ch[2])):
                n = N[nm] + 48
                add(b + k, c, n + (12 if n < 52 else 0), PLUCK, 34)
        for k in (0,) if soft else (0, 8) if not party else (0, 4, 8, 12):
            add(b + k, 4, 60, KICK, 52)
        for k in () if soft else (4, 12):
            add(b + k, 5, 60, SNARE, 30)
        for k in (2, 6, 10, 14):
            add(b + k, 5, 60, HAT, 18)
    if jump is not None:
        rows[63].append([5, None, 0, None, 2, jump])   # Bxx: jump to order
    return rows


def cycle(amps):
    x = np.arange(64) / 64
    return norm(sum(a * np.sin(2 * np.pi * (k + 1) * x) for k, a in enumerate(amps)), .8)


def make_song(path):
    C5 = 16744                                    # one 64-sample cycle = middle C
    n = np.arange(1600) / 16000
    kick = norm(np.sin(2 * np.pi * np.cumsum(140 * np.exp(-28 * n) + 45) / 16000) * np.exp(-24 * n))
    m = np.arange(1280) / 16000
    snare = norm((noise(1280) * .8 + np.sin(2 * np.pi * 190 * m) * .6) * np.exp(-32 * m))
    h = noise(480)
    hat = norm((h - np.roll(h, 1)) * np.exp(-np.arange(480) / 110))
    samples = [("lead", cycle([1, .1, .45, .05, .2, 0, .08]), C5, True, 64),
               ("pluck", cycle([1, .5, .1, .25]), C5, True, 64),
               ("bass", cycle([1, .6, .3, .12]), C5, True, 64),
               ("kick", kick, 16000, False, 64), ("snare", snare, 16000, False, 64), ("hat", hat, 16000, False, 64)]
    hold = [(0, 64), (200, 64)]
    ins = [("lead", 1, [(0, 40), (2, 64), (12, 44), (60, 30), (120, 0)]), ("pluck", 2, [(0, 64), (6, 30), (24, 0)]),
           ("bass", 3, [(0, 64), (10, 48), (40, 0)]), ("kick", 4, hold), ("snare", 5, hold), ("hat", 6, hold)]
    pats = [pattern(TUNE_A, "CFCG"), pattern(TUNE_A2, "CFGC"), pattern(TUNE_B, "AFCG"), pattern(TUNE_C, "FCDG"),
            pattern(TUNE_A2, "CFGC", jump=0), pattern(PARTY_1, "CFCG", party=True), pattern(PARTY_2, "CFGC", jump=6, party=True),
            pattern(COZY_1, "AFCG", soft=True), pattern(COZY_2, "AFCC", jump=8, soft=True)]
    write_it(path, "Bin Day", samples, ins, pats, [0, 1, 2, 1, 3, 4, 5, 6, 7, 8])


def main():
    fx = make_effects()
    write_it(os.path.join(ROOT, "res", "effects.it"), "effects", [(n, d, RATE, False, 64) for n, d in fx],
             [(n, i + 1, [(0, 64), (200, 64)]) for i, (n, _) in enumerate(fx)], [[[] for _ in range(4)]], [0])
    make_song(os.path.join(ROOT, "res", "song.it"))
    print("effects:", ", ".join(f"{n} {len(d) / RATE:.2f}s" for n, d in fx))


main()
