// Scroll QA for a scroll story at three screen sizes (Chrome DevTools protocol, no npm dependencies).
// Adapted from the scrolly-data-story skill's scripts/qa-scrolly.cjs (.claude/skills/scrolly-data-story/), itself
// adapted from StanAlt/interactivedatastory scripts/qa-scrolly.cjs (MIT, see the skill's LICENSE-interactivedatastory).
// Same loop and checks as the skill's script; Playwright is replaced by the Chrome/CDP harness of
// tools/smoke-mozambique*.mjs, because this repo's browser checks carry no npm dependencies.
//
//   node tools/qa-scrolly-mozambique.mjs <out dir> [url] [--sizes 1440x1000,390x844,320x780]
//        [--stages ".scrolly"] [--steps ".scrolly-step"] [--cards ".scrolly-card"] [--figures "#bars"]
//        [--card-max 0.75] [--wait 1800]
//
// A page that sets document.body.dataset.ready (or .error) is waited for, up to 30 s; others from their load event.
// For each size: scrolls every step of every stage to the middle of the screen, waits, screenshots; then each figure.
// Fails (exit 2) on sideways scroll, console errors, or an active card taller than card-max x screen height or whose
// top is above the screen. Read every screenshot afterwards: the checks do not see design faults.
// Console errors from hosts in QA_IGNORE (comma-separated substrings) are not counted; the background-map host
// (openfreemap) and favicon requests are ignored as in the smoke tests.
import { spawn } from "node:child_process";
import { mkdirSync, writeFileSync } from "node:fs";

const argv = process.argv.slice(2);
const flags = new Map();
const pos = [];
for (let i = 0; i < argv.length; i++) if (argv[i].startsWith("--")) flags.set(argv[i].slice(2), argv[++i]); else pos.push(argv[i]);
const opt = (name, fallback) => flags.get(name) ?? fallback;
const [OUT, URL = "http://127.0.0.1:8000/mozambique/story/"] = pos;
if (!OUT) { console.error("usage: node tools/qa-scrolly-mozambique.mjs <out dir> [url] [--sizes ...] [--figures sel,sel] [--card-max 0.75]"); process.exit(2); }
const sizes = opt("sizes", "1440x1000,390x844,320x780").split(",").map((s) => s.split("x").map(Number));
const stages = opt("stages", ".scrolly").split(",");
const stepSel = opt("steps", ".scrolly-step");
const cardSel = opt("cards", ".scrolly-card");
const figures = opt("figures", "").split(",").filter(Boolean);
const cardMax = Number(opt("card-max", "0.75"));
const wait = Number(opt("wait", "1800"));
const ignore = ["openfreemap", "favicon", ...(process.env.QA_IGNORE || "").split(",").filter(Boolean)];

const CHROME = process.env.CHROME || "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome";
const port = Number(process.env.CDP_PORT) || 9349; mkdirSync(OUT, { recursive: true });
const chrome = spawn(CHROME, ["--headless=new", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--no-sandbox", `--remote-debugging-port=${port}`, `--user-data-dir=${OUT}/cdp-profile-qa-scrolly`, "about:blank"], { stdio: "ignore" });
process.on("exit", () => chrome.kill());
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
let targets; for (let i = 0; i < 50 && !targets; i++) { try { targets = await (await fetch(`http://127.0.0.1:${port}/json`)).json(); } catch { await sleep(200); } }
const ws = new WebSocket(targets.find((t) => t.type === "page").webSocketDebuggerUrl); await new Promise((r) => (ws.onopen = r));
let id = 0; const pending = new Map(); let errors = [];
const ignored = (s) => ignore.some((h) => s.includes(h));
ws.onmessage = (ev) => { const m = JSON.parse(ev.data);
  if (m.id && pending.has(m.id)) { pending.get(m.id)(m); pending.delete(m.id); }
  if (m.method === "Runtime.consoleAPICalled" && m.params.type === "error") { const t = m.params.args.map((a) => a.value ?? a.description).join(" ").slice(0, 300); if (!ignored(t)) errors.push(t); }
  if (m.method === "Runtime.exceptionThrown") errors.push("PAGEERROR " + (m.params.exceptionDetails.exception?.description || m.params.exceptionDetails.text).slice(0, 300));
  if (m.method === "Log.entryAdded" && m.params.entry.level === "error") { const t = `${m.params.entry.text} ${m.params.entry.url || ""}`; if (!ignored(t)) errors.push(t.slice(0, 300)); } };
const send = (method, params = {}) => new Promise((r) => { const i = ++id; pending.set(i, r); ws.send(JSON.stringify({ id: i, method, params })); });
const ev = async (e) => { const r = await send("Runtime.evaluate", { expression: e, returnByValue: true, awaitPromise: true }); return r.result?.result?.value ?? r.result?.exceptionDetails?.exception?.description; };
await send("Runtime.enable"); await send("Page.enable"); await send("Log.enable");
const shot = async (path, clip) => { const s = await send("Page.captureScreenshot", { format: "png", ...(clip ? { clip: { ...clip, scale: 1 } } : {}) }); writeFileSync(path, Buffer.from(s.result.data, "base64")); };

let failed = false;
for (const [W, H] of sizes) {
  await send("Emulation.setDeviceMetricsOverride", { width: W, height: H, deviceScaleFactor: 1, mobile: W < 600 });
  errors = [];
  await send("Page.navigate", { url: URL });
  for (let i = 0; i < 150; i++) { await sleep(200); if (await ev("document.readyState === 'complete' && !!(document.body.dataset.ready || document.body.dataset.error)")) break; }
  await ev("document.fonts.ready.then(() => true)");
  await sleep(2500);
  let shots = 0;
  const tall = [];
  for (const [si, stage] of stages.entries()) {
    const n = await ev(`document.querySelectorAll(${JSON.stringify(`${stage} ${stepSel}`)}).length`);
    for (let i = 0; i < n; i++) {
      const sel = JSON.stringify(`${stage} ${stepSel}`);
      const box = await ev(`(() => { const el = document.querySelectorAll(${sel})[${i}]; const r = el.getBoundingClientRect();
        scrollTo(0, scrollY + r.top + r.height / 2 - innerHeight / 2); return el.querySelector(${JSON.stringify(cardSel)}) ? null : "no card"; })()`);
      await sleep(wait);
      const fit = await ev(`(() => { const c = document.querySelectorAll(${sel})[${i}].querySelector(${JSON.stringify(cardSel)}); if (!c) return null;
        const r = c.getBoundingClientRect(); return { top: Math.round(r.top), height: Math.round(r.height), vh: innerHeight }; })()`);
      if (fit) console.log(`  ${W}x${H} stage ${si} step ${i}: card ${fit.height}px (${Math.round((100 * fit.height) / fit.vh)}% of ${fit.vh}), top ${fit.top}px`);
      if (fit && (fit.height > cardMax * fit.vh || fit.top < 0)) tall.push(`stage ${si} step ${i}: card ${fit.height}px tall, top ${fit.top}px, screen ${fit.vh}px`);
      if (box) tall.push(`stage ${si} step ${i}: ${box}`);
      await shot(`${OUT}/${W}-stage${si}-step${i}.png`);
      shots++;
    }
  }
  for (const sel of figures) {
    const r = await ev(`(() => { const el = document.querySelector(${JSON.stringify(sel)}); if (!el) return null; el.scrollIntoView({ block: "center" });
      const b = el.getBoundingClientRect(); return { x: b.left + scrollX, y: b.top + scrollY, width: b.width, height: b.height }; })()`);
    if (!r || !r.width) continue;
    await sleep(800);
    const b = await ev(`(() => { const b = document.querySelector(${JSON.stringify(sel)}).getBoundingClientRect(); return { x: b.left, y: b.top, width: b.width, height: b.height }; })()`);
    await shot(`${OUT}/${W}-${sel.replace(/[^a-z0-9]+/gi, "-").replace(/^-|-$/g, "")}.png`, b);
    shots++;
  }
  const overflow = await ev("document.documentElement.scrollWidth - innerWidth");
  console.log(`${W}x${H}: ${shots} screenshots | sideways scroll px: ${overflow} | console errors: ${errors.length ? errors.join(" | ") : "none"} | cards that do not fit: ${tall.length ? "\n  " + tall.join("\n  ") : "none"}`);
  if (overflow > 0 || errors.length || tall.length) failed = true;
}
ws.close(); chrome.kill();
process.exit(failed ? 2 : 0);
