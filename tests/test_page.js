// Opens docs/index.html in Chromium and plays: keyboard, touch buttons, pausing, speed.
// Usage: node tests/test_page.js [folder for screenshots]
const { chromium } = require('playwright'), path = require('path');
const url = 'file://' + path.join(path.dirname(__dirname), 'docs/index.html'), out = process.argv[2];
const ok = (c, m) => { if (!c) throw Error(m); console.log('ok   ' + m); };
(async () => {
  const br = await chromium.launch({ args: ['--autoplay-policy=no-user-gesture-required'] });
  for (const [name, o] of [['desktop', { viewport: { width: 1280, height: 860 } }], ['phone', { viewport: { width: 390, height: 844 }, hasTouch: true, isMobile: true }]]) {
    const p = await (await br.newContext(o)).newPage(), errors = [];
    p.on('pageerror', e => errors.push(e.message));
    await p.route('https://fonts.*/**', r => r.abort());
    await p.goto(url);
    const shot = n => out && p.screenshot({ path: path.join(out, `page-${name}-${n}.png`) });
    const frames = () => p.evaluate(() => garbageTruck.frames), wait = ms => p.waitForTimeout(ms);
    const hash = () => p.evaluate(() => { const d = document.getElementById('tv').getContext('2d').getImageData(0, 0, 512, 448).data; let h = 0; for (let i = 0; i < d.length; i += 4) h = h * 31 + d[i] * 65536 + d[i + 1] * 256 + d[i + 2] | 0; return h; });
    await wait(1500); await shot('title');
    ok(await p.evaluate(() => document.documentElement.scrollWidth <= innerWidth), name + ': nothing wider than the screen');
    await p.click('#play'); await wait(500);
    const a = await frames(), t = Date.now(); await wait(3000);
    const fps = (await frames() - a) / (Date.now() - t) * 1000;
    ok(fps > 50 && fps < 64, `${name}: full speed (${fps.toFixed(1)} frames a second)`);
    const push = async (sel, ms) => {
      const b = await (await p.$(sel)).boundingBox();
      await p.mouse.move(b.x + b.width / 2, b.y + b.height / 2); await p.mouse.down(); await wait(ms); await p.mouse.up(); await wait(300);
    };
    if (name === 'desktop') { await p.keyboard.press('Enter', { delay: 120 }); await wait(1200); await shot('menu'); await p.keyboard.press('Enter', { delay: 120 }); }
    else { await push('[data-b="3"]', 120); await wait(1000); await push('[data-b="3"]', 120); }
    await wait(1500);
    const before = await hash();
    if (name === 'desktop') { await p.keyboard.down('ArrowRight'); await wait(2000); await p.keyboard.up('ArrowRight'); }
    else await push('[data-b="7"]', 2000);
    ok(await hash() !== before, name + ': the truck drives'); await shot('drive');
    ok(await p.evaluate(() => garbageTruck.snes.joypad1State === 0), name + ': no button stuck');
    await p.evaluate(() => dispatchEvent(new Event('blur'))); await wait(200);
    const f = await frames(); await wait(400);
    ok(await frames() === f && await p.isVisible('#play'), name + ': pauses when left');
    await p.click('#play'); await wait(500);
    ok(await frames() > f, name + ': goes on again');
    ok(!errors.length, name + ': no script errors ' + errors);
  }
  await br.close();
})().catch(e => { console.log('FAIL ' + e.message); process.exit(1); });
