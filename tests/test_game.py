"""Plays the ROM in emulators and checks what happens.

    python3 tests/test_game.py            every test, both emulator cores
    python3 tests/test_game.py NAME CORE  one test
"""
import os, random, subprocess, sys
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from emu import Emu
import numpy as np

TITLE, DRIVE, PICK, TIP, PARTY, FADE, MENU, KNOCK, FLOOR = range(9)
SIDE, FRONT, REAR = range(3)
SPRING, SUMMER, FALL, WINTER, NIGHT = range(5)
CORE = "bsnes"


class Game(Emu):
    def __init__(self, start=True, street=SUMMER, diff=0, truck=SIDE):
        super().__init__(core=CORE)
        self.worst = (0, 0)
        self.lag = 0
        self.was = TITLE
        for _ in range(300):
            self.run(1)
            if self.booted():
                break
        self.run(30)
        self.lag0 = self.u16("lag_frame_counter")
        if start:
            self.to_menu()
            self.pick_street(street)
            self.tap("DOWN")
            for _ in range(truck):
                self.tap("RIGHT")
                self.until(lambda: self.state == MENU and self.u16("bright") == 15)
            self.tap("DOWN"); self.tap("DOWN")
            for _ in range(diff):
                self.tap("RIGHT")
            self.go()
            assert self.u16("street") == street and self.u16("diff") == diff and self.u16("truck") == truck

    def to_menu(self):
        self.tap("START")
        self.until(lambda: self.state == MENU and self.u16("bright") == 15)

    def pick_street(self, n):
        while self.u16("street") != n:
            self.tap("RIGHT" if self.u16("street") < n else "LEFT")
            self.until(lambda: self.state == MENU and self.u16("bright") == 15)

    def go(self):
        self.tap("START")
        self.until(lambda: self.state == DRIVE)
        self.run(20)
        self.lag0 = self.u16("lag_frame_counter")

    def booted(self):
        return self.u16("frame") in range(2, 30) and self.u16("bright") == 15

    state = property(lambda s: s.u16("state"))
    x = property(lambda s: s.s16("truckX"))
    bins = property(lambda s: s.u16("binCount"))

    def until(self, cond, *buttons, limit=1500):
        for _ in range(limit):
            if cond():
                return
            self.run(1, *buttons)
        raise AssertionError(f"timed out: state {self.state} x {self.x} bins {self.bins}")

    def go_to_bin(self):
        self.until(lambda: self.s16("nearBin") >= 0, "RIGHT")

    def collect(self, button="A"):
        n = self.bins
        self.go_to_bin()
        self.tap(button)
        assert self.state == PICK
        self.until(lambda: self.state == DRIVE)
        assert self.bins == n + 1

    def offset(self):
        """How far the next bin is ahead of the arm."""
        full = [self.s16("binX", i) for i in range(8) if not self.u16("binDone", i)]
        return min((b - self.x - self.s16("reachX") for b in full), key=abs)

    def line_up(self, tol, limit=4000):
        """Drive like a careful player: creep until the bin is within tol."""
        for _ in range(limit):
            d, v = self.offset(), self.s16("truckV")
            if abs(d) <= tol and v == 0:
                return
            stop = v * abs(v) / 2 / 16 / (self.u16("brakeQ") / 8)
            if d > stop + 2 and v < max(4, min(30, d // 2)):
                self.run(1, "RIGHT")
            elif d < stop - 2 and v > -max(4, min(18, -d // 2)):
                self.run(1, "LEFT")
            else:
                self.run(1)
        raise AssertionError(f"could not line up: off by {d}, speed {v}")

    def go_to_dump(self):
        self.until(lambda: self.state == TIP, "RIGHT", limit=3000)

    def tip_out(self):
        self.until(lambda: self.state == FLOOR, "B")
        self.run(5)
        self.tap("START")
        self.until(lambda: self.state == PARTY)

    def sprite_load(self):
        """Worst (sprites, tiles) on any line, as the console counts them."""
        m, a = self.peek(self.addr("oamMemory"), 544), 0
        spr, til = [0] * 240, [0] * 240
        for i in range(128):
            x, y = m[a + i * 4], m[a + i * 4 + 1]
            hi = m[a + 512 + i // 4] >> (i % 4 * 2)
            x -= (hi & 1) << 8
            size = 32 if hi & 2 else 16
            if x <= -size:
                continue
            cols = sum(1 for c in range(0, size, 8) if -8 < x + c < 256)
            for l in range(y, y + size):
                if l % 256 < 224:
                    spr[l % 256] += 1
                    til[l % 256] += cols
        self.line = til.index(max(til))
        return max(spr), max(til)

    def watch(self, n, *buttons):
        for _ in range(n):
            before, loading = self.u16("lag_frame_counter"), self.was == FADE
            self.was = self.state
            self.run(1, *buttons)
            if not loading:                            # new scenes load with the screen off
                self.lag += self.u16("lag_frame_counter") - before
            s, t = self.sprite_load()
            if t > self.worst[1] or s > self.worst[0]:
                self.worst = (max(s, self.worst[0]), max(t, self.worst[1]))
                if t > 34 or s > 32:
                    print("over limit:", s, t, "line", self.line, "state", self.state, "pick", self.u16("pickT"), "tip", self.s16("tip"), "car", self.u16("carOn"), "honk", self.u16("honkTimer"))


# --------------------------------------------------------------------- tests
def test_header():
    d = open(os.path.join(ROOT, "garbagetruck.sfc"), "rb").read()
    h = d[0x7FC0:0x8000]
    assert len(d) == 1048576
    assert h[:21] == b"GARBAGE TRUCK".ljust(21), h[:21]
    assert h[0x15] == 0x20 and h[0x16] == 0 and h[0x17] == 10 and h[0x18] == 0
    assert h[0x19] == 1, "North America"
    comp, ck = int.from_bytes(h[0x1C:0x1E], "little"), int.from_bytes(h[0x1E:0x20], "little")
    assert comp ^ ck == 0xFFFF and sum(d) & 0xFFFF == ck


def test_boots_clean():
    g = Game(start=False)
    assert g.state == TITLE and g.x == 20
    for v in ("honkTimer", "waveT", "beepT", "hudPop", "binCount", "rounds", "pNext"):
        assert g.u16(v) == 0, v
    assert len(g.image().getcolors(60000)) > 20


def test_any_button_starts():
    g = Game(start=False)
    g.run(60)
    g.tap("B")
    g.until(lambda: g.state == MENU)
    g.run(20)
    g.tap("B")
    g.until(lambda: g.state == DRIVE)


def test_drive_and_reverse():
    g = Game()
    g.run(60, "RIGHT")
    a = g.x
    assert a > 60
    g.run(60)
    a = g.x
    g.run(1)
    assert g.x == a, "coasts to a stop"
    g.run(60, "LEFT")
    assert g.x < a - 20


def test_street_ends():
    g = Game()
    g.run(200, "LEFT")
    assert g.x == 20 and g.s16("camX") == 0
    g.go_to_dump()
    g.run(200, "RIGHT")
    assert g.x == 3676 and g.s16("camX") == 3840 - 256
    g.run(100, "LEFT")
    assert g.x == 3676


def test_every_button_collects():
    g = Game()
    for b in "ABXY":
        g.collect(b)


def test_held_button_collects():
    g = Game()
    g.until(lambda: g.bins == 2, "RIGHT", "A", limit=2500)


def test_edges_of_reach():
    g = Game()
    g.go_to_bin()
    g.tap("A")
    g.until(lambda: g.state == DRIVE)
    assert g.x + 75 == g.s16("binX", 0), "truck lined up"
    g.until(lambda: g.s16("nearBin") == 1, "RIGHT")
    g.until(lambda: g.s16("nearBin") < 0, "RIGHT")     # drive past it
    g.run(40)
    g.until(lambda: g.s16("nearBin") == 1, "LEFT")     # and back up to it
    g.tap("Y")
    g.until(lambda: g.state == DRIVE)
    assert g.bins == 2


def test_press_away_from_bin():
    g = Game()
    for b in "ABXY":
        g.tap(b)
    assert g.state == DRIVE and g.bins == 0


def test_honk_any_time():
    g = Game(start=False)
    g.run(30)
    g.tap("L")
    assert g.u16("honkTimer") > 0 and g.state == TITLE
    g.to_menu()
    g.go()
    g.tap("R")
    assert g.u16("honkTimer") > 0
    g.go_to_bin()
    g.tap("A")
    g.run(40)
    g.tap("L")
    assert g.u16("honkTimer") > 0 and g.state == PICK


def test_full_round_and_next():
    g = Game()
    for i in range(8):
        g.collect("ABXY"[i % 4])
    g.go_to_dump()
    g.until(lambda: g.state == FLOOR, "B")
    assert g.s16("pileMax") == 30
    g.tip_out()
    g.run(300, "B")                                    # still holding
    assert g.state == PARTY, "held button must not skip the party"
    g.run(10)
    g.tap("A")
    g.until(lambda: g.state == DRIVE)
    g.run(40)
    assert g.bins == 0 and g.x == 20 and g.u16("bright") == 15
    assert g.u16("street") == FALL, "the next street comes up"
    assert all(g.u16("binDone", i) == 0 for i in range(8))
    g.collect()


def test_skip_every_bin():
    g = Game()
    g.go_to_dump()
    assert g.bins == 0
    g.tip_out()
    assert g.s16("pileH") > 0


def test_let_go_while_tipping():
    g = Game()
    g.go_to_dump()
    g.run(40)
    last = 0
    for _ in range(40):
        g.run(5, "A")
        a = g.s16("tip")
        g.run(7)
        if g.state not in (TIP, PARTY):
            return
        assert g.s16("tip") >= a >= last
        last = a
    g.until(lambda: g.state == FLOOR, "A")


def test_early_party_press_ignored():
    g = Game()
    g.go_to_dump()
    g.tip_out()
    g.run(20)
    g.tap("A")
    g.run(60)
    assert g.state == PARTY


def test_cars_come_and_wait():
    g = Game()
    g.run(120, "RIGHT")
    seen = waited = 0
    random.seed(4)
    for i in range(8):
        g.go_to_bin()
        for _ in range(900):                           # wait here for a car to come near
            g.run(1)
            if g.u16("carOn") and g.s16("carX") > g.x + 150:
                seen += 1
                break
        g.tap("A")
        while g.state == PICK:
            g.run(1)
            waited += g.u16("carWait")
        if waited:
            break
    assert seen and waited, (seen, waited)
    g.until(lambda: not g.u16("carOn"))                # and it drives on afterwards


def whole_round(street, diff, truck=SIDE):
    """Play a round with honking, and at 2 or 3 stars one knock, watching every frame."""
    g = Game(street=street, diff=diff, truck=truck)
    honk = lambda b: [b] if g.frames % 50 < 3 else []
    for i in range(8):
        if diff:
            if i == 1:
                while g.s16("nearBin") < 0:
                    g.watch(1, "RIGHT")
                while abs(g.offset()) > 40:
                    g.watch(1, "RIGHT")
                g.watch(3, "A")
                assert g.state == KNOCK
                while g.state == KNOCK:
                    g.watch(1, *honk("R"))
            g.line_up({1: 12, 2: 7}[diff])
        else:
            while g.s16("nearBin") < 0:
                g.watch(1, "RIGHT", *honk("L"))
        g.watch(3, "A")
        assert g.state == PICK
        while g.state == PICK:
            g.watch(1, *honk("R"))
    while g.state != FLOOR:
        g.watch(1, *(["RIGHT"] if g.state == DRIVE else ["B"]), *honk("L"))
    clear_floor(g)
    while g.state != PARTY:
        g.watch(1)
    g.watch(300)
    g.watch(60, "L")
    lag = g.lag
    print("worst line: %d sprites, %d tiles; lag %d" % (*g.worst, lag))
    assert g.worst[0] <= 32 and g.worst[1] <= 34
    assert lag == 0
    assert g.u16("stars") == (2 if diff else 3)


def clear_floor(g):
    """Push every heap into the pit, lane by lane."""
    for _ in range(3000):
        if g.state != FLOOR or g.u16("floorEnd"):
            break
        heaps = [(g.s16("trX", i), g.s16("trY", i)) for i in range(12) if g.u16("trOn", i) == 1]
        if not heaps:
            g.watch(1)
            continue
        x, y = min(heaps, key=lambda h: (abs(h[1] - 32 - g.s16("ldY")) > 12, h[0]))
        dy = y - 32 - g.s16("ldY")
        if x < g.s16("ldX") + 50:
            g.watch(1, "LEFT")
        elif abs(dy) > 8:
            g.watch(1, "DOWN" if dy > 0 else "UP")
        else:
            g.watch(1, "RIGHT")
    assert g.u16("trLeft") == 0, g.u16("trLeft")


def test_round_front_hard(): whole_round(WINTER, 2, FRONT)
def test_round_front_easy(): whole_round(SPRING, 0, FRONT)
def test_round_rear_hard(): whole_round(FALL, 2, REAR)
def test_round_rear_easy(): whole_round(NIGHT, 0, REAR)


def floor(**k):
    g = Game(**k)
    g.go_to_dump()
    g.until(lambda: g.state == FLOOR, "B")
    g.run(20)
    return g


def test_side_arm_folds_on_the_truck():
    """The grabber shows on the truck while driving, and leaves it to work."""
    g = Game()
    g.run(60, "RIGHT")
    assert g.u16("boxFrame") == 0
    im = np.asarray(g.image().convert("RGB")).astype(int)
    x = g.x - g.s16("camX")
    k = im.shape[1] // 256
    arm = im[(124 + 21) * k:(124 + 36) * k, (x + 61) * k:(x + 87) * k]
    yellow = (arm[..., 0] > 200) & (arm[..., 1] > 130) & (arm[..., 2] < 90)
    assert yellow.mean() > .4, yellow.mean()
    g.go_to_bin()
    g.tap("A")
    g.until(lambda: g.u16("pickT") == 60)
    assert g.u16("boxFrame") == 5
    g.until(lambda: g.state == DRIVE)
    assert g.u16("boxFrame") == 0, "folded again"


def test_floor_can_be_skipped():
    g = floor()
    n = g.u16("trLeft")
    assert n == 4
    g.run(5)
    g.tap("START")
    g.until(lambda: g.state == PARTY)
    assert g.s16("pileH") > 0 and g.u16("stars") == 3


def test_floor_just_holding_the_button():
    g = floor()
    g.until(lambda: g.state == PARTY, "B", limit=1400)
    assert g.u16("trLeft") == 0, "the first lane is all there is without bins"


def test_floor_ends_by_itself():
    g = floor(truck=REAR)
    g.until(lambda: g.state == PARTY, limit=1000)
    g.run(200)
    g.tap("A")
    g.until(lambda: g.state == DRIVE)
    assert g.u16("truck") == REAR, "same truck on the next street"


def test_floor_random_driving():
    """Wild driving: nothing leaves the screen, and sprites stay within limits."""
    random.seed(5)
    g = Game(truck=FRONT)
    for _ in range(8):
        g.collect()
    g.go_to_dump()
    g.until(lambda: g.state == FLOOR, "B")
    left = g.u16("trLeft")
    assert left == 12
    while g.state == FLOOR:
        g.watch(random.randint(5, 40), *random.choice((["RIGHT"], ["RIGHT", "UP"], ["RIGHT", "DOWN"], ["LEFT"], ["UP"], ["DOWN"], ["B"])))
        assert 0 <= g.s16("ldX") <= 164 and 96 <= g.s16("ldY") <= 166
        assert g.u16("trLeft") <= left
        left = g.u16("trLeft")
    print("worst line: %d sprites, %d tiles; %d heaps left" % (*g.worst, left))
    assert g.worst[1] <= 34 and g.worst[0] <= 32
    g.until(lambda: g.state == PARTY)


def test_trucks_collect_and_knock():
    for t in (FRONT, REAR):
        code = f"import test_game as t; t.CORE={CORE!r}; t.knock_and_collect({t})"
        p = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, cwd=os.path.dirname(os.path.abspath(__file__)))
        assert p.returncode == 0, p.stderr[-300:]


def knock_and_collect(truck):
    g = Game(diff=1, truck=truck)
    g.go_to_bin()
    g.tap("A")
    assert g.state == KNOCK
    g.until(lambda: g.state == DRIVE)
    assert g.bins == 0
    g.line_up(14)
    g.tap("A")
    assert g.state == PICK
    g.until(lambda: g.state == DRIVE)
    assert g.bins == 1 and g.u16("boxFrame") == 0, "arm back at rest"


def test_round_spring_hard(): whole_round(SPRING, 2)
def test_round_summer_easy(): whole_round(SUMMER, 0)
def test_round_fall_hard(): whole_round(FALL, 2)
def test_round_winter_hard(): whole_round(WINTER, 2)
def test_round_winter_easy(): whole_round(WINTER, 0)
def test_round_night_medium(): whole_round(NIGHT, 1)


def stopping(street, diff):
    """Pixels a truck at full speed needs to stop after letting go."""
    g = Game(street=street, diff=diff)
    g.until(lambda: g.s16("truckV") >= g.s16("vMax") and g.s16("gustV") == 0, "RIGHT")
    a = g.x
    g.until(lambda: g.s16("truckV") == 0)
    return g.x - a


def test_weather_changes_stopping():
    # One emulator core per process, so each measurement is its own process.
    def m(s, d):
        code = f"import test_game as t; t.CORE={CORE!r}; print('D', t.stopping({s},{d}))"
        o = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, cwd=os.path.dirname(os.path.abspath(__file__)))
        return int(o.stdout.split("D ")[1])
    with ThreadPoolExecutor(2) as ex:
        dry, rain, snow, rain3, snow3 = ex.map(lambda a: m(*a), ((SUMMER, 0), (SPRING, 0), (WINTER, 0), (SPRING, 2), (WINTER, 2)))
    print("stops in px: dry", dry, "rain", rain, "snow", snow, "| 3 stars: rain", rain3, "snow", snow3)
    assert dry < rain < snow < snow3 and rain < rain3 < snow3


def test_wind_pushes():
    g = Game(street=FALL, diff=2)
    g.run(100, "RIGHT")
    g.until(lambda: g.s16("truckV") == 0)
    g.until(lambda: g.s16("gustV") != 0)
    a, s = g.x, g.s16("gustV")
    g.run(60)
    assert (g.x - a) * s > 0 and abs(g.x - a) > 15, "a parked truck is shoved at 3 stars"


def test_menu():
    g = Game(start=False)
    g.to_menu()
    def framed(x, y):                                  # the yellow selection frame is really on screen
        box = g.image().convert("RGB").crop((x, y, x + 32, y + 5))
        return sum(r > 200 and v > 160 and b < 110 for r, v, b in box.getdata()) > 30
    for n in (FALL, WINTER, NIGHT):
        g.pick_street(n)
        assert framed(46 + 40 * n, 6) and not framed(46, 6)
    assert framed(40, 90), "difficulty frame"
    assert framed(40, 34), "truck frame"
    g.tap("RIGHT")
    g.run(20)
    assert g.u16("street") == NIGHT and g.state == MENU, "stops at the end of the row"
    for n in (WINTER, FALL, SUMMER, SPRING):
        g.pick_street(n)
    g.tap("UP")
    assert g.u16("menuRow") == 0
    g.tap("DOWN")
    for want in (FRONT, REAR, REAR, FRONT):
        g.tap("RIGHT" if want == REAR or g.u16("truck") == SIDE else "LEFT")
        g.until(lambda: g.state == MENU and g.u16("bright") == 15)
        assert g.u16("truck") == want
    g.tap("DOWN")
    for i in range(7):
        assert g.u16("color") == i % 6
        g.tap("RIGHT")
    g.tap("DOWN"); g.tap("DOWN")
    for want in (1, 2, 2):
        g.tap("RIGHT")
        assert g.u16("diff") == want
    g.go()
    assert (g.u16("street"), g.u16("color"), g.u16("diff"), g.u16("truck")) == (SPRING, 1, 2, FRONT)


def test_knock_over_then_collect():
    g = Game(diff=1)
    g.go_to_bin()
    assert g.u16("lined") == 0
    g.tap("A")
    assert g.state == KNOCK and g.u16("knocks") == 1
    g.until(lambda: g.state == DRIVE)
    assert g.bins == 0 and g.u16("binDone", 0) == 0, "still full"
    g.line_up(14)
    assert g.u16("lined") == 1
    g.tap("A")
    assert g.state == PICK
    g.until(lambda: g.state == DRIVE)
    assert g.bins == 1


def test_grab_too_fast_knocks():
    g = Game(diff=1)
    g.go_to_bin()
    g.until(lambda: abs(g.offset()) <= 4, "RIGHT")
    assert g.s16("truckV") > 12
    g.tap("A", hold=2)
    assert g.state == KNOCK


def test_holding_does_not_knock():
    g = Game(diff=2)
    g.run(20, "A")
    g.until(lambda: g.offset() < -60, "RIGHT", "A")
    assert g.u16("knocks") == 0 and g.bins == 0


def test_easy_never_knocks():
    g = Game(street=WINTER, diff=0)
    for i in range(3):
        g.until(lambda: g.state == PICK, "RIGHT", "B")
        g.until(lambda: g.state == DRIVE)
    assert g.u16("knocks") == 0 and g.bins == 3


def test_stars_floor_at_one():
    g = Game(diff=2)
    for i in range(5):
        g.go_to_bin() if g.s16("nearBin") < 0 else None
        g.until(lambda: g.s16("truckV") == 0)
        if g.u16("lined"):
            g.run(12, "RIGHT"); g.until(lambda: g.s16("truckV") == 0)
        g.tap("X")
        g.until(lambda: g.state == DRIVE)
    assert g.u16("knocks") > 3, g.u16("knocks")
    g.go_to_dump()
    g.tip_out()
    assert g.u16("stars") == 1


def test_hold_start_for_menu():
    g = Game()
    for _ in range(10):
        g.tap("START")
    g.run(60, "START")
    g.run(5)
    assert g.state == DRIVE, "short presses do nothing"
    g.run(95, "START")
    g.until(lambda: g.state == MENU)


def test_mashing():
    """Three minutes of a small child with a controller, then finish the round."""
    g = Game(start=False)
    r = random.Random(7)
    allb = ["A", "B", "X", "Y", "L", "R", "START", "SELECT", "UP", "DOWN", "LEFT", "RIGHT", "RIGHT"]
    for _ in range(700):
        g.run(r.randint(1, 30), *r.sample(allb, r.randint(0, 5)))
        assert g.state <= FLOOR and 20 <= g.x <= 3676 and g.bins <= 8
    f = g.u16("frame")
    g.run(10)
    assert g.u16("frame") == (f + 10) & 0xFFFF, "still running"
    for _ in range(6000):                              # a patient grown-up takes over
        if g.state == TIP:
            break
        g.run(1, "RIGHT", *(["A"] if g.frames % 20 == 0 else []))
    g.until(lambda: g.state == PARTY, "B", limit=6000)


def melody(a, n, start=None, step=.24, rate=48000):
    """Note names of the loudest pitch in each of n eighth notes."""
    m = a[:, 0].astype(float)
    on = int(np.argmax(np.abs(m) > 300))
    out = []
    for i in range(n):
        x = m[on + int(i * step * rate) + 1500:][:7500]
        sp, f = np.abs(np.fft.rfft(x * np.hanning(len(x)), 65536)), np.fft.rfftfreq(65536, 1 / rate)
        k = (f > 250) & (f < 1100)
        p = int(round(69 + 12 * np.log2(f[k][sp[k].argmax()] / 440)))
        out.append("C C# D D# E F F# G G# A A# B".split()[p % 12])
    return " ".join(out)


def test_sound():
    if CORE != "bsnes":
        return                                         # the other core uses a different sample rate
    g = Game(start=False)
    g.take_audio()
    g.run(560)
    a = g.take_audio()
    assert np.abs(a).max() > 3000
    # The song starts again at the next round, which gives a clean first note.
    g.to_menu()
    g.go()
    g.go_to_dump()
    g.tip_out()
    g.take_audio()
    g.run(200, "L")
    a = g.take_audio()
    assert 5000 < np.abs(a).max() < 32000, "loud enough, not clipping"
    g.tap("A")
    g.until(lambda: g.state == DRIVE)
    g.take_audio()
    g.run(300)
    notes = melody(g.take_audio(), 16)
    print(notes)
    assert notes.startswith("E E G G A A G G F F A A C C A A"), notes


TESTS = [n for n in list(globals()) if n.startswith("test_")]


def main():
    global CORE
    if len(sys.argv) == 3:
        CORE = sys.argv[2]
        globals()[sys.argv[1]]()
        return
    jobs = [(t, c) for t in TESTS for c in (("bsnes", "snes9x") if t != "test_header" else ("bsnes",))]

    def one(j):
        p = subprocess.run([sys.executable, __file__, *j], capture_output=True, text=True)
        return j, p
    bad = 0
    with ThreadPoolExecutor(os.cpu_count()) as ex:
        for (t, c), p in ex.map(one, jobs):
            out = [l for l in p.stdout.splitlines() if "Map_" not in l]
            print("ok  " if p.returncode == 0 else "FAIL", c.ljust(7), t, " | ".join(out[-3:]), flush=True)
            if p.returncode:
                bad += 1
                print("     ", (p.stderr.strip().splitlines() or ["crashed"])[-1])
    print(f"{len(jobs) - bad}/{len(jobs)} passed")
    sys.exit(bad > 0)


if __name__ == "__main__":
    main()
