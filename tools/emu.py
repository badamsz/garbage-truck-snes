"""Tiny libretro front end: runs the ROM headless, presses buttons, reads game
variables by symbol name, and saves screenshots and audio."""
import ctypes as C, os, re, wave
import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CORES = {
    "bsnes": os.environ.get("BSNES_CORE", "/opt/snes/bsnes/bsnes_libretro.so"),
    "snes9x": os.environ.get("SNES9X_CORE", "/opt/snes/s9x/libretro/snes9x_libretro.so"),
}
BTN = dict(B=0, Y=1, SELECT=2, START=3, UP=4, DOWN=5, LEFT=6, RIGHT=7, A=8, X=9, L=10, R=11)


class GameInfo(C.Structure):
    _fields_ = [("path", C.c_char_p), ("data", C.c_void_p), ("size", C.c_size_t), ("meta", C.c_char_p)]


ENV = C.CFUNCTYPE(C.c_bool, C.c_uint, C.c_void_p)
VID = C.CFUNCTYPE(None, C.c_void_p, C.c_uint, C.c_uint, C.c_size_t)
AUD1 = C.CFUNCTYPE(None, C.c_int16, C.c_int16)
AUDN = C.CFUNCTYPE(C.c_size_t, C.POINTER(C.c_int16), C.c_size_t)
POLL = C.CFUNCTYPE(None)
INP = C.CFUNCTYPE(C.c_int16, C.c_uint, C.c_uint, C.c_uint, C.c_uint)


class Emu:
    """One emulator instance. Cores keep global state, so use one per process."""

    def __init__(self, rom=None, core="bsnes", symfile=None):
        rom = rom or os.path.join(ROOT, "garbagetruck.sfc")
        self.lib = C.CDLL(CORES[core])
        self.held, self.fmt, self.frame, self.audio = set(), 0, None, []
        self.frames = 0
        self._cb = (ENV(self._env), VID(self._video), AUD1(self._a1), AUDN(self._an), POLL(lambda: None), INP(self._input))
        L = self.lib
        for name, cb in zip(("environment", "video_refresh", "audio_sample", "audio_sample_batch", "input_poll", "input_state"), self._cb):
            getattr(L, "retro_set_" + name)(cb)
        L.retro_init()
        data = open(rom, "rb").read()
        self._buf = C.create_string_buffer(data, len(data))
        info = GameInfo(os.path.abspath(rom).encode(), C.cast(self._buf, C.c_void_p), len(data), None)
        L.retro_load_game.restype = C.c_bool
        assert L.retro_load_game(C.byref(info)), "core refused the ROM"
        L.retro_set_controller_port_device(0, 1)
        L.retro_get_memory_data.restype = C.c_void_p
        L.retro_get_memory_size.restype = C.c_size_t
        self.syms = {}
        sym = symfile or os.path.splitext(rom)[0] + ".sym"
        for line in open(sym, errors="replace"):
            m = re.match(r"(?:00)?([0-9a-fA-F]{2}):?([0-9a-fA-F]{4}) (\S+)", line)
            if m:
                self.syms[m[3]] = (int(m[1], 16), int(m[2], 16))

    # --- callbacks
    def _env(self, cmd, data):
        cmd &= 0xFFFF
        if cmd == 10:
            self.fmt = C.cast(data, C.POINTER(C.c_int))[0]
            return True
        if cmd in (9, 31):
            C.cast(data, C.POINTER(C.c_char_p))[0] = b"/tmp"
            return True
        return False

    def _video(self, data, w, h, pitch):
        if data:
            self.frame = (C.string_at(data, pitch * h), w, h, pitch)

    def _a1(self, l, r):
        self.audio.append(np.array([l, r], np.int16))

    def _an(self, p, n):
        self.audio.append(np.ctypeslib.as_array(p, (n * 2,)).copy())
        return n

    def _input(self, port, dev, idx, bid):
        if port:
            return 0
        if bid == 256:
            return sum(1 << BTN[b] for b in self.held)
        return int(any(BTN[b] == bid for b in self.held))

    # --- driving
    def run(self, n=1, *buttons):
        self.held = set(buttons)
        for _ in range(n):
            self.lib.retro_run()
            self.frames += 1
        self.held = set()

    def tap(self, *buttons, hold=4, after=4):
        self.run(hold, *buttons)
        self.run(after)

    def mem(self, kind=2):
        n = self.lib.retro_get_memory_size(kind)
        return C.string_at(self.lib.retro_get_memory_data(kind), n)

    def peek(self, a, n):
        return C.string_at(self.lib.retro_get_memory_data(2) + a, n)

    def addr(self, name):
        bank, a = self.syms[name]
        return a if bank in (0, 0x80) else ((bank & 1) << 16) | a

    def u8(self, name, i=0):
        return self.peek(self.addr(name) + i, 1)[0]

    def u16(self, name, i=0):
        a = self.addr(name) + i * 2
        return int.from_bytes(self.peek(a, 2), "little")

    def s16(self, name, i=0):
        v = self.u16(name, i)
        return v - 65536 if v & 0x8000 else v

    # --- output
    def image(self):
        data, w, h, pitch = self.frame
        if self.fmt == 1:
            a = np.frombuffer(data, np.uint8).reshape(h, pitch)[:, :w * 4].reshape(h, w, 4)
            rgb = a[:, :, 2::-1]
        else:
            a = np.frombuffer(data, np.uint16).reshape(h, pitch // 2)[:, :w]
            if self.fmt == 2:
                rgb = np.stack([(a >> 11) << 3, ((a >> 5) & 63) << 2, (a & 31) << 3], -1)
            else:
                rgb = np.stack([((a >> 10) & 31) << 3, ((a >> 5) & 31) << 3, (a & 31) << 3], -1)
        im = Image.fromarray(rgb.astype(np.uint8))
        if w == 512:
            im = im.resize((256, h if h < 300 else h // 2), Image.NEAREST)
        return im

    def shot(self, path, scale=1):
        im = self.image()
        im.resize((im.width * scale, im.height * scale), Image.NEAREST).save(path)

    def take_audio(self):
        a = np.concatenate([x.reshape(-1, 2) for x in self.audio]) if self.audio else np.zeros((0, 2), np.int16)
        self.audio = []
        return a

    def save_wav(self, path, a, rate=32040):
        with wave.open(path, "wb") as w:
            w.setnchannels(2); w.setsampwidth(2); w.setframerate(rate); w.writeframes(a.astype("<i2").tobytes())
