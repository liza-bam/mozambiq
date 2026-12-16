// Headless check of the Mozambique river flood story (Chrome DevTools protocol, no npm dependencies). The same harness
// as tools/smoke-mozambique.mjs; checks of docs/flood/work-items/mozambique-page-redesign.md, step R3.
//   python3 -m http.server 8000 --bind 127.0.0.1 --directory site   (or just serve, in another shell)
//   node tools/smoke-mozambique-story.mjs <out dir> [url]
// Exits 1 on a failed check, a console message or a script error; writes screenshots to <out dir>.
// The map library and the background map come from the network; without them the page must still work.
import { spawn } from "node:child_process";
import { mkdirSync, readFileSync, writeFileSync } from "node:fs";

const CHROME = process.env.CHROME || "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome";
const [S, URL = "http://127.0.0.1:8000/mozambique/story/"] = process.argv.slice(2);
const port = Number(process.env.CDP_PORT) || 9348; mkdirSync(S, { recursive: true });
const chrome = spawn(CHROME, ["--headless=new", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--no-sandbox", `--remote-debugging-port=${port}`, `--user-data-dir=${S}/cdp-profile-mozambique-story`, "about:blank"], { stdio: "ignore" });
process.on("exit", () => chrome.kill());
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
let targets; for (let i = 0; i < 50 && !targets; i++) { try { targets = await (await fetch(`http://127.0.0.1:${port}/json`)).json(); } catch { await sleep(200); } }
const ws = new WebSocket(targets.find((t) => t.type === "page").webSocketDebuggerUrl); await new Promise((r) => (ws.onopen = r));
let id = 0; const pending = new Map(); const messages = [];
ws.onmessage = (ev) => { const m = JSON.parse(ev.data);
  if (m.id && pending.has(m.id)) { pending.get(m.id)(m); pending.delete(m.id); }
  if (m.method === "Runtime.consoleAPICalled" && !["debug", "warning"].includes(m.params.type)) messages.push(`${m.params.type}: ${m.params.args.map((a) => a.value ?? a.description).join(" ").slice(0, 300)}`);
  if (m.method === "Runtime.exceptionThrown") messages.push((m.params.exceptionDetails.exception?.description || m.params.exceptionDetails.text).slice(0, 300));
  if (m.method === "Log.entryAdded" && m.params.entry.level === "error" && !/favicon|openfreemap|404/.test(m.params.entry.text + m.params.entry.url)) messages.push(`${m.params.entry.source}: ${m.params.entry.text} ${m.params.entry.url || ""}`); };
const send = (method, params = {}) => new Promise((r) => { const i = ++id; pending.set(i, r); ws.send(JSON.stringify({ id: i, method, params })); });
const ev = async (e) => { const r = await send("Runtime.evaluate", { expression: e, returnByValue: true, awaitPromise: true }); return r.result?.result?.value ?? r.result?.exceptionDetails?.exception?.description; };
await send("Runtime.enable"); await send("Page.enable"); await send("Log.enable");
const size = (width, height) => send("Emulation.setDeviceMetricsOverride", { width, height, deviceScaleFactor: 1, mobile: width < 600 });
const shot = async (name) => { const s = await send("Page.captureScreenshot", { format: "png" }); writeFileSync(`${S}/${name}.png`, Buffer.from(s.result.data, "base64")); };
const open = async (url = URL) => { await send("Page.navigate", { url }); for (let i = 0; i < 150; i++) { await sleep(200); if (await ev("document.body.dataset.ready || document.body.dataset.error || ''")) break; } await sleep(2500); };
const failures = []; const check = (name, ok, got) => { console.log(`${ok ? "ok  " : "FAIL"} ${name}${ok ? "" : ` — got ${JSON.stringify(got)}`}`); if (!ok) failures.push(name); };

const META = JSON.parse(readFileSync(new globalThis.URL("../site/mozambique/data/meta.json", import.meta.url)));
const LAYERS = JSON.parse(readFileSync(new globalThis.URL("../site/mozambique/data/layers.json", import.meta.url)));
const per = (rp) => META.computed.periods[String(rp)];
const landOf = (rp) => per(rp).land_km2 ?? per(rp).area_km2;
const RPS = LAYERS.periods, DEF = LAYERS.default_period, MAX = RPS[RPS.length - 1];

// scroll step i to the middle of the screen and wait for the story to follow
const toStep = async (i) => { await ev(`(() => { const el = document.querySelectorAll('.scrolly-step')[${i}]; const r = el.getBoundingClientRect(); scrollTo(0, scrollY + r.top + r.height / 2 - innerHeight / 2); })()`);
  for (let k = 0; k < 25; k++) { await sleep(120); if ((await ev("document.body.dataset.step")) === String(i)) break; } await sleep(900); };

await size(1440, 900); await open();
// 1. loaded, header
check("story loaded", (await ev("document.body.dataset.ready")) === "1", await ev("document.body.dataset.error"));
check("the shared header marks Mozambique river flood and Story", (await ev("document.querySelector('.proj[aria-current]').textContent")) === "Mozambique river flood" && (await ev("document.querySelector('.pages a[aria-current]').textContent")) === "Story");
// 2. figures
const empty = await ev("[...document.querySelectorAll('[data-n]')].filter((e) => !e.textContent.trim()).length");
check("every [data-n] figure is filled", empty === 0 && (await ev("document.querySelectorAll('[data-n]').length")) > 0, empty);
const heroWant = landOf(DEF).toLocaleString("en-GB");
const heroGot = await ev("document.querySelector('.hero-figure [data-n^=\"land:\"]').textContent");
check("the hero figure is the land under water at the default period", heroGot === heroWant, [heroGot, heroWant]);
check("the disclaimer is printed", (await ev("document.getElementById('disclaimer').textContent")) === META.disclaimer);
const HEROES = Object.values(META.story_hero_files || (META.story_hero ? { [DEF]: META.story_hero } : {}));
const heroSrc = () => ev("document.getElementById('hero-img').getAttribute('src')");
if (HEROES.length) check("the title card shows a dark-palette hero image", HEROES.includes((await heroSrc()).split("/").pop()) && (await ev("document.getElementById('hero-img').naturalWidth")) > 0, await heroSrc());
await shot("story-hero-1440");
// the animated title card (follow-up step 6): plays through the periods, pauses off-screen, stops for good on input
if (META.story_hero_files) {
  const ms = await ev("window.__mozambiqueStory.heroFrameMs");
  const seen = new Set();
  for (let k = 0; k < 4; k++) { seen.add((await heroSrc()).split("/").pop()); await sleep(ms); }
  check("the title card plays through the return periods on its own", (await ev("window.__mozambiqueStory.hero.playing")) && seen.size >= 3, [...seen]);
  check("its caption names the period shown and its land figure from meta.json", await ev(`(() => { const rp = window.__mozambiqueStory.hero.rp; const want = ${JSON.stringify(Object.fromEntries(RPS.map((rp) => [rp, landOf(rp).toLocaleString("en-GB")])))}[rp]; return document.getElementById('hero-rp').textContent.includes('Once in ' + rp + ' years') && document.getElementById('hero-rp').textContent.includes(want); })()`));
  check("the Pause button is hidden without reduced motion", await ev("document.getElementById('hero-pause').hidden"));
  await send("Input.dispatchKeyEvent", { type: "keyDown", key: "Shift", code: "ShiftLeft" }); await send("Input.dispatchKeyEvent", { type: "keyUp", key: "Shift", code: "ShiftLeft" });
  await sleep(400);
  const after = await heroSrc(); await sleep(ms * 1.5);
  check("the first key press stops it for good, on the default period", !(await ev("window.__mozambiqueStory.hero.playing")) && (await ev("window.__mozambiqueStory.hero.stopped")) && after.endsWith(META.story_hero_files[String(DEF)]) && (await heroSrc()) === after, [after, await heroSrc()]);
}
// 3. chapters
// chapter 2 has three steps; chapters 3, 5 and 6 two each (so that each card fits a phone); chapter 4 one, three with M3
const STEPS = META.satellite ? 13 : 11;
const at = async (id) => ev(`[...document.querySelectorAll('.scrolly-step')].indexOf(document.getElementById('${id}'))`);
const CH4 = await at("chapter-4"), CH4SAT = await at("chapter-4-satellite"), CH3CHART = await at("chapter-3-chart"), CH6 = await at("chapter-6-code"), CH7 = await at("chapter-7");
check(`${STEPS} scroll steps in seven chapters`, (await ev("document.querySelectorAll('.scrolly-step').length")) === STEPS);
check("seven return-period bars", (await ev("document.querySelectorAll('#bars button').length")) === RPS.length && RPS.length === 7);
// 4, 5. steps in order, state follows each step, map layers
const mapOk = await ev("!!window.__mozambiqueStory.map() && !!window.__mozambiqueStory.map().getLayer('depth-country')");
check("the map drew the depth layers", mapOk);
const order = [];
for (let i = 0; i < STEPS; i++) {
  await toStep(i);
  order.push(await ev("document.body.dataset.step"));
  const want = await ev(`(() => { const el = document.querySelectorAll('.scrolly-step')[${i}]; return JSON.stringify([el.dataset.rp, el.dataset.view]); })()`);
  const [rpKey, view] = JSON.parse(want);
  const rp = { min: RPS[0], default: DEF, max: MAX, sat: META.satellite ? META.satellite.period : DEF }[rpKey] ?? Number(rpKey);
  const got = JSON.parse(await ev("JSON.stringify([window.__mozambiqueStory.state.rp, window.__mozambiqueStory.state.view])"));
  check(`step ${i}: the story state is ${rp} years, ${view}`, got[0] === rp && got[1] === view, got);
  if (mapOk && i === 2) check("at chapter 2's last step the depth image is the 500-year file", (await ev("window.__mozambiqueStory.map().getSource('depth-country').url")).endsWith(LAYERS.layers.find((l) => l.id === "depth-country").files[String(MAX)]));
  if (mapOk && i === CH4) check("at chapter 4 the 90 m Chókwè depth shows and the country one is hidden", (await ev("['depth-chokwe','depth-country'].map((l) => window.__mozambiqueStory.map().getLayoutProperty(l, 'visibility')).join()")) === "visible,none");
  if (mapOk && META.satellite && i === CH4SAT + 1) check("chapter 4's second satellite step keeps the outcome map", (await ev("window.__mozambiqueStory.map().getLayoutProperty('satellite', 'visibility')")) === "visible");
  if (mapOk && META.satellite && i === CH4SAT) {
    check("chapter 4's satellite step shows the outcome map instead of the depth", (await ev("['satellite','depth-chokwe','depth-frame'].map((l) => window.__mozambiqueStory.map().getLayoutProperty(l, 'visibility')).join()")) === "visible,none,none");
    check("it states the M3 scores from meta.json", (await ev("document.getElementById('sat-tiles').textContent")).includes(META.satellite.scores.csi.toFixed(2)) && (await ev("document.getElementById('sat-text').textContent")).includes(META.satellite.observed_km2.toLocaleString("en-GB")) && (await ev("document.getElementById('sat-match').textContent")).includes(`${Math.round(100 * META.satellite.scores.hit_rate)}%`));
    await shot("story-chapter4-satellite-1440");
  }
  if (i === CH3CHART) await shot("story-chapter3-1440");
  if (i === CH6) { await ev("document.getElementById('crc-code').open = true"); await sleep(300); await shot("story-chapter6-1440"); }
  if (i === CH7) await shot("story-chapter7-1440");
}
check(`the active step follows 0..${STEPS - 1} in order`, order.join() === [...Array(STEPS).keys()].join(), order);
// chapter text structure: a filled figure caption in every chapter, a "Try this" line in every chapter
const capChapters = await ev(`JSON.stringify([...document.querySelectorAll('details.caption .cap')].filter((c) => c.textContent.includes('Source:')).map((c) => c.closest('.scrolly-card').querySelector('.kicker').textContent.split(' · ')[0]))`);
const tryChapters = await ev(`JSON.stringify([...document.querySelectorAll('.scrolly-card .try')].filter((t) => !t.hidden && t.textContent.startsWith('Try this:')).map((t) => t.closest('.scrolly-card').querySelector('.kicker').textContent.split(' · ')[0]))`);
const want = ["Chapter 2", "Chapter 3", "Chapter 4", "Chapter 5", "Chapter 6", "Chapter 7"];
check("chapters 2 to 6 have a figure caption ending in a Source (chapter 7: its counts' note and limits)", want.slice(0, 5).every((c) => JSON.parse(capChapters).includes(c)), capChapters);
check("every chapter 2 to 7 has a Try this line", want.every((c) => JSON.parse(tryChapters).includes(c)), tryChapters);
const table = JSON.parse(await ev("JSON.stringify([...document.querySelectorAll('#bars-table tbody tr')].map((r) => [r.cells[0].textContent, r.cells[1].textContent]))"));
check("Read the chart values: one row per return period with the chart's value from meta.json", JSON.stringify(table) === JSON.stringify(RPS.map((rp) => [String(rp), landOf(rp).toLocaleString("en-GB")])), table);
if (META.exposure && META.exposure.report) check("chapter 7 names the source of the counts", (await ev("document.querySelector('#exposure-note a').href")) === META.exposure.report);
// 6. limits and sources
check("every limitation is printed, over chapter 5's two steps", (await ev("document.querySelectorAll('#limits li, #limits-more li').length")) === META.limitations.length);
const distinct = new Set(LAYERS.layers.map((l) => l.source_id)).size;
check("one line per distinct source", (await ev("document.querySelectorAll('#sources li').length")) === distinct, distinct);
if (META.crc) check("chapter 6 shows the crc-sdk call from meta.json", (await ev("document.querySelector('#crc-code-body code').textContent")) === META.crc.call);
if (META.exposure && META.exposure.status === "done") {
  const ppl = META.exposure.items.find((x) => x.id === "people").values[String(DEF)].toLocaleString("en-GB");
  check("chapter 7 shows the M2 exposure at the default period", (await ev("document.getElementById('exposure').textContent")).includes(ppl), ppl);
}
// 8. no lab person named
check("no stand-in for outside context shows on the public page", !(await ev("document.body.innerText.includes('[Context')")) && (await ev("document.querySelectorAll('.standin').length")) > 0);
check("no lab person named", !(await ev("/Yuri|Shlyakht/.test(document.body.innerText)")));
// 7. phone
await size(390, 844); await open();
const overflow = await ev("document.documentElement.scrollWidth - document.documentElement.clientWidth");
check("no sideways scroll of the page at 390 px", overflow <= 0, overflow);
await toStep(3);
const top = await ev("(() => { const c = document.querySelector('.scrolly-step.is-active .scrolly-card'); return c ? c.getBoundingClientRect().top - innerHeight / 2 : null; })()");
check("at 390 px the active card starts below half the screen", top != null && top > 0, top);
await shot("story-chapter3-390");
// stand-ins show with ?draft=1 (owner's decision of 16 Dec 2026)
await size(1440, 900); await open(`${URL}${URL.includes("?") ? "&" : "?"}draft=1`);
check("with ?draft=1 every stand-in shows", (await ev("document.body.innerText.includes('[Context, sourced later:')")) && (await ev("[...document.querySelectorAll('.standin')].every((e) => e.offsetParent !== null || e.getClientRects().length > 0)")));
if (META.story_hero_files) {
  // reduced motion: the title card steps without a fade and shows a Pause button; scrolling away pauses it
  await send("Emulation.setEmulatedMedia", { features: [{ name: "prefers-reduced-motion", value: "reduce" }] });
  await size(1440, 900); await open();
  check("under reduced motion the title card still plays, with a visible Pause button", (await ev("window.__mozambiqueStory.hero.playing")) && !(await ev("document.getElementById('hero-pause').hidden")));
  await ev("document.getElementById('hero-pause').click()"); await sleep(300);
  const held = await heroSrc(); await sleep((await ev("window.__mozambiqueStory.heroFrameMs")) * 1.5);
  check("Pause holds the image", !(await ev("window.__mozambiqueStory.hero.playing")) && (await heroSrc()) === held && (await ev("document.getElementById('hero-pause').textContent")) === "Play");
  await shot("story-hero-reduced-1440");
  await send("Emulation.setEmulatedMedia", { features: [] });
}
check("no console messages or script errors", messages.length === 0, messages);
ws.close(); chrome.kill();
if (failures.length) { console.error(`${failures.length} check(s) failed`); process.exit(1); }
