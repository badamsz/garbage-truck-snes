// Plays a round with each truck in SnesJs, the emulator behind the web page.
// Usage: node tests/test_web.js [truck 0-2]   (no number: all three at once)
const fs = require('fs'), path = require('path'), vm = require('vm'), cp = require('child_process');
const root = path.dirname(__dirname);
if (process.argv[2] === undefined) {
  let bad = 0, left = 3;
  for (const k of [0, 1, 2])
    cp.execFile(process.execPath, [__filename, k], (err, out, e) => {
      console.log(err ? 'FAIL truck ' + k + '\n' + e : out.trim());
      bad += !!err;
      if (!--left) process.exit(bad ? 1 : 0);
    });
} else {
  const kind = +process.argv[2];
  global.log = () => {};
  global.getByteRep = global.getWordRep = global.getLongRep = x => x.toString(16);
  global.clearArray = a => a.fill(0);
  for (const f of ['cart', 'dsp', 'spc', 'apu', 'pipu', 'cpu', 'snes'])
    vm.runInThisContext(fs.readFileSync(path.join(root, 'web/snesjs', f + '.js'), 'utf8'), f);
  const s = new Snes(), ok = (c, m) => { if (!c) throw Error(m); };
  ok(s.loadRom(new Uint8Array(fs.readFileSync(path.join(root, 'garbagetruck.sfc'))), false), 'ROM refused');
  s.reset(true);
  const syms = {};
  for (const l of fs.readFileSync(path.join(root, 'garbagetruck.sym'), 'utf8').split('\n')) {
    const m = l.match(/^(?:00)?([0-9a-f]{2}):?([0-9a-f]{4}) (\w+)\s*$/i);
    if (m) syms[m[3]] = (parseInt(m[1], 16) & 1) << 16 | parseInt(m[2], 16);
  }
  const u16 = n => (ok(n in syms, 'no symbol ' + n), 0) || s.ram[syms[n]] | s.ram[syms[n] + 1] << 8;
  const L = new Float64Array(800), R = new Float64Array(800);
  let peak = 0;
  const frame = () => { s.runFrame(false); s.setSamples(L, R, 800); for (const v of L) peak = Math.max(peak, Math.abs(v)); };
  const wait = n => { while (n--) frame(); };
  const until = (c, b, max) => {
    if (b >= 0) s.setPad1ButtonPressed(b);
    for (let n = 0; !c(); n++) { ok(n < max, 'stuck in state ' + u16('state')); frame(); }
    if (b >= 0) s.setPad1ButtonReleased(b);
  };
  const tap = (b, after = 70) => { s.setPad1ButtonPressed(b); wait(6); s.setPad1ButtonReleased(b); wait(after); };
  // The sprite pictures in video memory must match the files they came from.
  const pictures = k => {
    const d = fs.readFileSync(path.join(root, 'res', `obj${k}.pic`));
    for (let i = 0; i < d.length / 2; i++) ok(s.ppu.vram[0x800 + i] === d.readUInt16LE(i * 2), 'sprite pictures damaged at ' + i);
  };
  const [B, START, DOWN, RIGHT, A] = [0, 3, 5, 7, 8], [DRIVE, TIP, PARTY, FLOOR] = [1, 3, 4, 8];
  wait(200); tap(START); tap(DOWN);
  for (let i = 0; i < kind; i++) tap(RIGHT);
  tap(START);
  until(() => u16('state') === DRIVE, -1, 300); pictures(kind);
  until(() => u16('lined') && u16('nearBin') < 8, RIGHT, 900); wait(40); tap(A, 1);
  until(() => u16('state') === DRIVE, -1, 400); ok(u16('binCount') === 1, 'bin not emptied');
  until(() => u16('state') === TIP, RIGHT, 4000);
  until(() => u16('state') === FLOOR, B, 1500); wait(40); pictures(3);
  tap(START);
  until(() => u16('state') === PARTY, -1, 300); wait(60); pictures(kind);
  ok(peak > .1, 'no sound');
  console.log('ok   web truck ' + kind);
}
