// Browser QA for a scroll story. Adapted from StanAlt/interactivedatastory scripts/qa-scrolly.cjs (MIT, see
// LICENSE-interactivedatastory): takes any URL instead of a Vite route, runs the three widths in one call, and adds
// one check, cards that do not fit the screen.
//
//   node qa-scrolly.cjs <url> [--sizes 1440x1000,390x844,320x780] [--out qa]
//        [--stages ".scrolly"] [--steps ".scrolly-step"] [--cards ".scrolly-card"] [--figures "#bars,#chart"]
//        [--card-max 0.75] [--wait 1800]
//
// For each size: scrolls every step of every stage to the middle of the screen, waits, screenshots; then each
// figure. Fails (exit 2) on sideways scroll, console errors, or an active card taller than card-max x viewport height (default 0.75: on phones the stage must stay visible above the card)
// or whose top is above the viewport. Read every screenshot afterwards: the checks do not see design faults.
// Needs Playwright in the folder you run from (npm i playwright). Browser: CHROMIUM_PATH, else Playwright's own.
// Console errors from hosts in QA_IGNORE (comma-separated substrings) are not counted, e.g. a CDN blocked in a sandbox.
const fs = require('fs');

const argv = process.argv.slice(2);
const url = argv[0];
const opt = (name, fallback) => {
  const i = argv.indexOf(`--${name}`);
  return i > 0 && argv[i + 1] ? argv[i + 1] : fallback;
};
if (!url || url.startsWith('--')) {
  console.error('usage: node qa-scrolly.cjs <url> [--sizes 1440x1000,390x844,320x780] [--out qa] [--stages sel] [--steps sel] [--cards sel] [--figures sel,sel] [--card-max 0.75] [--wait 1800]');
  process.exit(2);
}
const { chromium } = require(require.resolve('playwright', { paths: [process.cwd()] }));
const sizes = opt('sizes', '1440x1000,390x844,320x780').split(',').map((s) => s.split('x').map(Number));
const out = opt('out', 'qa');
const stages = opt('stages', '.scrolly').split(',');
const stepSel = opt('steps', '.scrolly-step');
const cardSel = opt('cards', '.scrolly-card');
const figures = opt('figures', '').split(',').filter(Boolean);
const cardMax = +opt('card-max', 0.75);
const wait = +opt('wait', 1800);
const ignore = (process.env.QA_IGNORE || '').split(',').filter(Boolean);

(async () => {
  fs.mkdirSync(out, { recursive: true });
  const launch = process.env.CHROMIUM_PATH ? { executablePath: process.env.CHROMIUM_PATH } : {};
  const browser = await chromium.launch(launch);
  let failed = false;
  for (const [W, H] of sizes) {
    const tag = `${W}`;
    const page = await browser.newPage({ viewport: { width: W, height: H } });
    const errors = [];
    page.on('console', (m) => m.type() === 'error' && !ignore.some((h) => (m.location().url || m.text()).includes(h)) && errors.push(m.text()));
    page.on('pageerror', (e) => errors.push('PAGEERROR ' + e.message));
    await page.goto(url, { waitUntil: 'load' });
    await page.evaluate(() => document.fonts.ready);
    await page.waitForTimeout(2500);
    let shots = 0;
    const tall = [];
    for (const [si, stage] of stages.entries()) {
      const n = await page.locator(`${stage} ${stepSel}`).count();
      for (let i = 0; i < n; i++) {
        const box = await page.evaluate(([stage, stepSel, cardSel, i]) => {
          const el = document.querySelectorAll(`${stage} ${stepSel}`)[i];
          const r = el.getBoundingClientRect();
          window.scrollTo(0, window.scrollY + r.top + r.height / 2 - window.innerHeight / 2);
          const c = el.querySelector(cardSel);
          return c ? null : 'no card';
        }, [stage, stepSel, cardSel, i]);
        await page.waitForTimeout(wait);
        const fit = await page.evaluate(([stage, stepSel, cardSel, i]) => {
          const c = document.querySelectorAll(`${stage} ${stepSel}`)[i].querySelector(cardSel);
          if (!c) return null;
          const r = c.getBoundingClientRect();
          return { top: Math.round(r.top), height: Math.round(r.height), vh: window.innerHeight };
        }, [stage, stepSel, cardSel, i]);
        if (fit && (fit.height > cardMax * fit.vh || fit.top < 0)) tall.push(`stage ${si} step ${i}: card ${fit.height}px tall, top ${fit.top}px, screen ${fit.vh}px`);
        if (box) tall.push(`stage ${si} step ${i}: ${box}`);
        await page.screenshot({ path: `${out}/${tag}-stage${si}-step${i}.png` });
        shots++;
      }
    }
    for (const sel of figures) {
      const el = page.locator(sel).first();
      if (!(await el.count())) continue;
      await el.scrollIntoViewIfNeeded();
      await page.waitForTimeout(800);
      await el.screenshot({ path: `${out}/${tag}-${sel.replace(/[^a-z0-9]+/gi, '-').replace(/^-|-$/g, '')}.png` });
      shots++;
    }
    const overflow = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
    console.log(`${W}x${H}: ${shots} screenshots | sideways scroll px: ${overflow} | console errors: ${errors.length ? errors.join(' | ') : 'none'} | cards that do not fit: ${tall.length ? '\n  ' + tall.join('\n  ') : 'none'}`);
    if (overflow > 0 || errors.length || tall.length) failed = true;
    await page.close();
  }
  await browser.close();
  process.exit(failed ? 2 : 0);
})().catch((e) => {
  console.error('QA FAILED', e.message);
  process.exit(1);
});
