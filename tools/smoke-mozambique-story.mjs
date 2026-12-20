// Headless check of the Mozambique river flood story (Chrome DevTools protocol, no npm dependencies). The same harness
// as tools/smoke-mozambique.mjs; checks of docs/flood/work-items/mozambique-story-maps-design.md §7 (story v2).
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
const LEDGER = new Map(JSON.parse(readFileSync(new globalThis.URL("../site/mozambique/story/sources.json", import.meta.url))).map((e) => [e.id, e]));
const TEXT = readFileSync(new globalThis.URL("../site/mozambique/story/story-text.html", import.meta.url), "utf8");
const landOf = (rp) => per(rp).land_km2 ?? per(rp).area_km2;
const CRC = "https://github.com/RiskThinking/crc-sdk";
const RPS = LAYERS.periods, DEF = LAYERS.default_period, MAX = RPS[RPS.length - 1];

// open the story at step i
const toStep = async (i) => { await ev("document.body.classList.contains('started') || document.getElementById('start').click()"); await ev(`window.__mozambiqueStory.goTo(${i})`); await sleep(900); };
const ST = META.story;
const geo = (f) => JSON.parse(readFileSync(new globalThis.URL(`../site/mozambique/data/${f}`, import.meta.url)));
const sum = (fc, k) => fc.features.reduce((a, f) => a + f.properties[k], 0);
const record = (id) => META.exposure.items.find((x) => x.id === id).values;

// 0. the files against meta.json and the M2 record (no browser needed); each square is rounded to a whole person or
// hectare, so drawn + left out may differ from the total by half a unit per square
for (const rp of RPS) {
  const p = ST.people.by_period[String(rp)], fc = geo(p.file);
  check(`circles once in ${rp} years: drawn ${p.shown} + left out ${p.dropped} = ${p.total} = M2 record`,
    Math.abs(sum(fc, "people") - p.shown) <= 1 && Math.abs(p.shown + p.dropped - p.total) <= 0.5 * (p.cells + p.dropped_cells) && p.total === p.record && p.record === record("people")[String(rp)] && fc.features.length === p.cells,
    [sum(fc, "people"), p.shown, p.dropped, p.total, record("people")[String(rp)]]);
}
{ const c = ST.cropland, fc = geo(c.file);
  check(`crop squares: drawn ${c.shown_ha} ha + left out ${c.dropped_ha} = ${c.total_ha} = M2 record`,
    Math.abs(sum(fc, "ha") - c.shown_ha) <= 1 && Math.abs(c.shown_ha + c.dropped_ha - c.total_ha) <= 0.5 * (c.cells + c.dropped_cells) && c.total_ha === record("cropland")[String(c.period)],
    [sum(fc, "ha"), c.shown_ha, c.dropped_ha, c.total_ha]); }
{ const fc = geo(ST.people.by_period[String(ST.hotspots.parameters.period)].file), byId = new Map(fc.features.map((f) => [f.properties.id, f.properties.people]));
  const pl = ST.hotspots.places;
  check(`${pl.length} hot spots, each equal to its circle in the ${ST.hotspots.parameters.period}-year file`,
    pl.length === ST.hotspots.parameters.count && pl.every((p) => byId.get(`r${p.cell.row}c${p.cell.col}`) === p.people), pl.map((p) => [p.name, p.people, byId.get(`r${p.cell.row}c${p.cell.col}`)]));
  check("the first hot spot is the largest circle", fc.features[0].properties.people === pl[0].people); }
// the words (story-text.html): every data-src id is an entry checked "S"; no entry used is a lead or contradicted
{
  const used = [...new Set([...TEXT.matchAll(/data-src="([^"]+)"/g)].flatMap((m) => m[1].split(/\s+/)))];
  const bad = used.filter((i) => LEDGER.get(i)?.checked !== "S");
  check(`story-text.html: all ${used.length} data-src ids are sources.json entries checked "S"`, used.length > 0 && bad.length === 0, bad.map((i) => [i, LEDGER.get(i)?.checked ?? "missing"]));
  const e26 = META.story.events.find((e) => e.id === "2026");
  check("the 2026 image date is the one the context sentences of beat 1 assume (18 Jan 2026, C3 and C4)", e26 && e26.date === "2026-01-18" && /18 Jan 2026 14:55 UTC/.test(LEDGER.get("C4").notes), e26 && e26.date);
}
check(`the province table adds up to the national figure (${ST.provinces.variant})`, Math.abs(ST.provinces.ranked.reduce((a, r) => a + r.people, 0) - ST.provinces.province_sum) <= 1);
check("the story is the spurious_masked variant, clipped to the country", ST.variant === "spurious_masked" && META.exposure.variant === "spurious_masked" && !!ST.clipped_to);

await size(1440, 900); await open();
// 1. loaded, header
check("story loaded", (await ev("document.body.dataset.ready")) === "1", await ev("document.body.dataset.error"));
check("the shared header names Mozambique river flood alone, with no way out to the other projects", (await ev("[...document.querySelectorAll('.top a.proj')].map((a) => a.textContent).join()")) === "Mozambique river flood" && (await ev("document.querySelectorAll('.top .pages').length")) === 0);
// 2. figures
const empty = await ev("[...document.querySelectorAll('[data-n]')].filter((e) => !e.textContent.trim()).length");
check("every [data-n] figure is filled", empty === 0 && (await ev("document.querySelectorAll('[data-n]').length")) > 0, empty);
const heroWant = ST.people.by_period[String(DEF)].total.toLocaleString("en-GB");
const heroGot = await ev(`document.querySelector('.hero-figure [data-n="people:${DEF}"]').textContent`);
check("the hero figure is the people on flooded land at the default period", heroGot === heroWant, [heroGot, heroWant]);
check("the disclaimer is printed", (await ev("document.getElementById('disclaimer').textContent")) === META.disclaimer);
// the cover: the live map goes through every map of the story, each with its own key
const coverKeys = async () => { const keys = []; const n = await ev("window.__mozambiqueStory.cover()");
  for (let k = 0; k < n; k++) { await ev(`window.__mozambiqueStory.cover(${k})`); await sleep(1300); keys.push(await ev("document.querySelector('#legend .title').textContent + ' | ' + document.querySelectorAll('#legend li').length")); }
  return keys; };
{ const keys = await coverKeys();
  check(`the cover shows ${keys.length} maps, each with a title and a key of its own`, keys.length === 8 && new Set(keys.map((k) => k.split(" | ")[0])).size === 8 && keys.every((k) => Number(k.split(" | ")[1]) > 0), keys); }
check("the viewer under the cover takes no keyboard focus", await ev("document.getElementById('viewer').inert"));
await shot("story-cover-1440");
await ev("document.getElementById('start').click()");
check("See the maps opens the first step", (await ev("document.body.classList.contains('started') && !document.getElementById('viewer').inert && document.body.dataset.step === '0'")) === true);
check("the page does not scroll", (await ev("document.documentElement.scrollHeight - document.documentElement.clientHeight")) <= 0);
// 3. steps: each step's layers (state and map), its place, its period
const STEPS = await ev("document.querySelectorAll('.scrolly-step').length"), ARTICLE_SECTIONS = 18;
check("19 steps: 18 in the chapters and the limits", STEPS === 19, STEPS);
check("eight chapter tabs", (await ev("document.querySelectorAll('#tabs button').length")) === 8);
// steps by id, so the checks below follow the order of story-text.html
const IDS = JSON.parse(await ev("JSON.stringify([...document.querySelectorAll('.scrolly-step')].map((s) => s.id))"));
const AT = (id) => IDS.indexOf(id);
check("seven return-period bars of people", (await ev("document.querySelectorAll('#bars button').length")) === RPS.length && RPS.length === 7);
const WANT = { project: ["ring-chokwe", "ring-chokwe-label"], "project-extent": ["extent", "ring-chokwe", "ring-chokwe-label", "water-country"],
  places: ["extent", "population-flooded", "ring-place", "ring-place-label", "water-country"], population: ["population"], depth: ["depth-country", "water-country"], people: ["extent", "population-flooded", "water-country"], coast: ["extent", "water-country"],
  provinces: ["provinces-fill", "province-counts"], crop: ["extent", "crop-squares", "water-country"], screen: ["extent", "rice-screen-country", "water-country"], "screen-chokwe": ["rice-screen-chokwe", "chokwe-box"],
  "screen-observed": ["rice-screen-chokwe", "observed-2026", "coverage-2026"], grow: [...RPS.map((rp) => `grow-${rp}`), "water-chokwe", "chokwe-box"], satellite: ["satellite", "water-chokwe", "chokwe-box"] };
const mapOk = await ev("!!window.__mozambiqueStory.map() && !!window.__mozambiqueStory.map().getLayer('population-flooded')");
check("the map drew the story layers", mapOk);
const order = []; const shots = Object.fromEntries([["beat-0", "ch1-project"], ["beat-0b", "ch1-hazard"], ["beat-0c", "ch1-sea"], ["beat-2", "ch3"], ["beat-3", "ch4"], ["beat-3-grow", "ch4-grow"], ["beat-4", "ch5"],
  ["beat-4-bars", "ch5-bars"], ["beat-4b", "ch5-provinces"], ["beat-5-short", "ch6-places"], ["beat-5-chokwe", "ch6-chokwe"], ["beat-6", "ch7"], ["beat-6-screen", "ch7-screen"],
  ["beat-6-observed", "ch7-observed"], ["beat-7", "ch8"], ["beat-7-scores", "ch8-scores"], ["beat-8", "ch9"]].map(([id, n]) => [AT(id), n]));
for (let i = 0; i < STEPS; i++) {
  await toStep(i);
  order.push(await ev("document.body.dataset.step"));
  const [layer, place, rpKey, hot] = JSON.parse(await ev(`JSON.stringify((({ layer, place, rp, hot }) => [layer, place, rp, hot])(document.querySelectorAll('.scrolly-step')[${i}].dataset))`));
  if (layer === "grow") for (let k = 0; k < 30 && (await ev("window.__mozambiqueStory.state.rp")) !== MAX; k++) await sleep(500); // the flood grows by itself to the rarest
  const want = layer === "hotspot" ? (hot === "chokwe" ? ["depth-frame", "water-frame", "hotspot-chokwe", "chokwe-box"] : [`hotspot-${hot}-frame`, `hotspot-${hot}`]) : WANT[layer];
  const st = JSON.parse(await ev("JSON.stringify(window.__mozambiqueStory.state)"));
  const rp = { min: RPS[0], default: DEF, max: MAX, sat: META.satellite ? META.satellite.period : DEF }[rpKey] ?? Number(rpKey);
  check(`step ${i} (${layer}, ${place}, ${rp} years): the story shows ${want.join(" + ")}`, st.layer === layer && st.place === place && st.rp === rp && JSON.stringify(st.visible) === JSON.stringify(want), st);
  if (mapOk) {
    const vis = JSON.parse(await ev(`JSON.stringify((() => { const m = window.__mozambiqueStory.map(); return window.__mozambiqueStory.managed().filter((id) => m.getLayer(id) && m.getLayoutProperty(id, 'visibility') === 'visible'); })())`));
    const extra = vis.filter((v) => !want.includes(v) && v !== "province-pick"), missing = want.filter((w) => !vis.includes(w));
    check(`step ${i}: the map shows exactly those layers`, extra.length === 0 && missing.length === 0, { extra, missing });
  }
  check(`step ${i}: the map has its title and key`, (await ev("document.querySelector('#legend .title').textContent.length > 0 && document.querySelectorAll('#legend li').length > 0")) === true);
  check(`step ${i}: one step and one tab are current`, (await ev("[...document.querySelectorAll('.scrolly-step')].filter((s) => !s.hidden).length === 1 && document.querySelectorAll('#tabs [aria-current]').length === 1")) === true);
  if (shots[i]) await shot(`story-${shots[i]}-1440`);
  if (i === AT("beat-4b")) {
    const names = JSON.parse(await ev("JSON.stringify([...document.querySelectorAll('#province-bars button')].map((b) => b.dataset.name))"));
    check("one bar per province, largest first, as in meta.json", JSON.stringify(names) === JSON.stringify(ST.provinces.ranked.map((r) => r.name)), names);
  }
  if (i === AT("beat-5-short")) {
    check("places: the step comes right before Chókwè", IDS[i + 1] === "beat-5-chokwe", IDS[i + 1]);
    const items = JSON.parse(await ev("JSON.stringify([...document.querySelectorAll('#beat-5-short .place-list li')].map((li) => li.textContent))"));
    check("places: the list names each place with its people from meta.json", items.length === ST.hotspots.places.length && ST.hotspots.places.every((p, k) => items[k].includes(p.name) && items[k].includes(p.people.toLocaleString("en-GB"))), items);
  }
  if (i === AT("beat-7") && META.satellite) check("beat 7 states the M3 score from meta.json", (await ev("document.getElementById('sat-text').textContent")).includes(META.satellite.scores.csi.toFixed(2)));
}
check(`the active step follows 0..${STEPS - 1} in order`, order.join() === [...Array(STEPS).keys()].join(), order);
// 4. the people bars, captions, Try this
const table = JSON.parse(await ev("JSON.stringify([...document.querySelectorAll('#bars-table tbody tr')].map((r) => [r.cells[0].textContent, r.cells[1].textContent]))"));
check("the table under the bars: people per return period from meta.json", JSON.stringify(table) === JSON.stringify(RPS.map((rp) => [String(rp), ST.people.by_period[String(rp)].total.toLocaleString("en-GB")])), table);
const caps = JSON.parse(await ev("JSON.stringify([...document.querySelectorAll('.scrolly-card .cap')].map((c) => c.textContent))"));
const folds = JSON.parse(await ev("JSON.stringify([...document.querySelectorAll('.scrolly-step')].map((s) => [...s.querySelectorAll('details:not(.read) > summary')].map((x) => x.textContent.trim())))"));
check("a step folds at most one thing, and calls it See more", folds.every((f) => f.length <= 1 && f.every((x) => x === "See more")), folds);
check("a step's words fold under See more on a phone and stay open on a wider screen", await ev("[...document.querySelectorAll('.scrolly-step .read')].every((r) => r.open === !matchMedia('(max-width: 760px)').matches && r.querySelector(':scope > summary').textContent === 'See more')"));
check("Try this comes first in its step", await ev("[...document.querySelectorAll('.scrolly-step .try')].every((t) => t.compareDocumentPosition(t.closest('.scrolly-step').querySelector('h2')) & Node.DOCUMENT_POSITION_FOLLOWING)"));
check("every figure has its note, with no reference list in it (no Source: line, no ↗ link)", caps.length >= 10 && caps.every((c) => !c.includes("Source:") && !c.includes("↗")), caps.filter((c) => c.includes("Source:") || c.includes("↗")).map((c) => c.slice(0, 60)));
const kick = (sel) => `JSON.stringify([...new Set([...document.querySelectorAll('${sel}')].map((t) => (t.closest('.scrolly-card, section') .querySelector('.kicker') || {}).textContent?.split(' · ')[0]))])`;
const tries = JSON.parse(await ev(kick(".try"))), chapters = [1, 3, 4, 5, 7, 8, 9].map((n) => `Chapter ${n}`);
check("every chapter but Places has a Try this line",chapters.every((c) => tries.includes(c)), tries);
check("no observed-flood chapter and no circles of people in the story", (await ev("!document.getElementById('beat-1') && !document.getElementById('event-tabs') && !window.__mozambiqueStory.map()?.getLayer('people-cells')")) === true);
// Back on the first step returns to the cover; the arrow keys move through the steps
{
  const key = async (k) => { await send("Input.dispatchKeyEvent", { type: "keyDown", key: k, code: k }); await send("Input.dispatchKeyEvent", { type: "keyUp", key: k, code: k }); await sleep(200); };
  await toStep(0); await ev("document.getElementById('steps').focus()");
  await key("ArrowRight"); check("the right arrow key goes on", (await ev("document.body.dataset.step")) === "1");
  await key("ArrowLeft"); check("the left arrow key goes back", (await ev("document.body.dataset.step")) === "0");
  await ev("document.getElementById('prev').click()");
  check("Back on the first step returns to the cover, with the focus on its button", (await ev("!document.body.classList.contains('started') && document.activeElement.id === 'start'")) === true);
}
// the home button returns to the cover from any chapter
await toStep(AT("beat-6")); await ev("document.getElementById('home').click()");
check("the home button returns to the cover", (await ev("!document.body.classList.contains('started') && document.getElementById('viewer').inert")) === true);
// 5. beat 8: limits; the end: no reference lists, one credits line, then the link to Climate Risk Commons last
check("every limitation is printed", (await ev("document.querySelectorAll('#limits li').length")) === META.limitations.length);
const endOk = () => ev(`(() => { const e = document.getElementById('end') || document.querySelector('#beat-8 .after'), last = e.lastElementChild, c = document.getElementById('credits');
  return !document.querySelector('#sources, #context-sources, #crc-links') && !!c && c.nextElementSibling === last && last.matches('.crc-close') && !!last.querySelector('a[href="${CRC}"]')
    && ['JRC', 'Copernicus Emergency Management Service', 'GHSL', 'ESA WorldCover', 'COD-AB', 'OpenStreetMap'].every((w) => c.textContent.includes(w)); })()`);
check("the page ends with one credits line (JRC, Copernicus EMS, GHSL, WorldCover, COD-AB, OpenStreetMap) and the CRC link", await endOk());
if (META.crc) check("beat 8 shows the crc-sdk call from meta.json", (await ev("document.querySelector('#crc-code-body code').textContent")) === META.crc.call);
// 6. outside context: only inside <span data-src>, each id a sources.json entry checked "S" (the ids stay in the markup;
// the page lists no sources)
{
  const outside = await ev(`(() => { const c = document.body.cloneNode(true); for (const e of c.querySelectorAll('[data-src], script')) e.remove(); return c.textContent; })()`);
  check("no stand-in, and outside-context words only inside data-src spans", !outside.includes("[Context") && (await ev("document.querySelectorAll('.standin').length")) === 0 && !/cassava|staple|IRRI|INE\b|UNICEF|Massingir|Macia/.test(outside), (outside.match(/.{30}(?:cassava|staple|IRRI|INE\b|UNICEF|Massingir|Macia).{30}/) || [])[0]);
  const ids = JSON.parse(await ev("JSON.stringify([...new Set([...document.querySelectorAll('[data-src]')].flatMap((e) => e.dataset.src.split(/\\s+/)))])"));
  check(`every data-src id on the page (${ids.length}) is checked "S" in sources.json`, ids.length > 0 && ids.every((i) => LEDGER.get(i)?.checked === "S") && (await ev("document.querySelectorAll('.src-unchecked').length")) === 0, ids.map((i) => [i, LEDGER.get(i)?.checked]));
}
check("no lab person named", !(await ev("/Yuri|Shlyakht/.test(document.body.innerText)")));
// 7. phones: no sideways scroll; the words show at once, over no more than 55% of the screen; the chapters are a small
// slideshow: arrows, "4 of 8", and a list that opens from the name
for (const [w, h] of [[390, 844], [320, 640]]) {
  await size(w, h); await open();
  check(`at ${w} px the cover shows the map and its key`, await ev("document.querySelector('#legend .title').getBoundingClientRect().height > 0 && document.querySelector('#legend').getBoundingClientRect().bottom <= document.getElementById('hero-text').getBoundingClientRect().top + 1"));
  await shot(`story-cover-${w}`);
  const overflow = await ev("document.documentElement.scrollWidth - document.documentElement.clientWidth");
  check(`no sideways scroll of the page at ${w} px`, overflow <= 0, overflow);
  const tall = [];
  const cut = [];
  for (let i = 0; i < STEPS; i++) {
    await toStep(i);
    if (!(await ev("document.querySelector('.scrolly-step.is-active h2').getBoundingClientRect().bottom <= document.querySelector('.pager').getBoundingClientRect().top + 1"))) cut.push(IDS[i]);
    if (["beat-0", "beat-3", "beat-4", "beat-7"].includes(IDS[i])) await shot(`story-${IDS[i]}-${w}`);
    const r = await ev("document.getElementById('panel').getBoundingClientRect().height / innerHeight"); if (!(r <= 0.55)) tall.push([IDS[i], r]);
  }
  await toStep(0);
  const now = () => ev("document.getElementById('menu-count').textContent.trim()");
  await ev("document.getElementById('chapter-next').click()"); check(`at ${w} px the arrow opens the next chapter`, (await now()).startsWith("2 of 8"), await now());
  await ev("document.getElementById('menu').click()"); await sleep(300);
  check(`at ${w} px the name opens the list of all eight chapters`, (await ev("[...document.querySelectorAll('#tabs button')].filter((b) => getComputedStyle(b).visibility === 'visible' && b.getBoundingClientRect().height >= 44).length")) === 8);
  await ev("document.querySelectorAll('#tabs button')[4].click()"); await sleep(300); check(`at ${w} px the list opens a chapter and closes`, (await now()).startsWith("5 of 8") && (await ev("getComputedStyle(document.getElementById('tabs')).visibility")) === "hidden", await now());
  check(`at ${w} px every headline fits the low sheet`, cut.length === 0, cut);
  check(`at ${w} px the open sheet leaves the map in view`, tall.length === 0, tall);
}
// 8. the map moves with the steps and only with them: it flies to a new place, and the reader cannot drag or zoom it;
// with reduced motion it jumps
await size(1440, 900); await open();
if (mapOk) {
  const fly = (id) => ev(`(() => { window.__mozambiqueStory.goTo(${AT(id)}); return window.__mozambiqueStory.map().isMoving(); })()`);
  const at = () => ev("JSON.stringify([window.__mozambiqueStory.map().getCenter(), window.__mozambiqueStory.map().getZoom()])");
  await ev("document.getElementById('start').click()"); await sleep(600);
  check("the camera flies to a new place", (await fly("beat-5-chokwe")) === true); await sleep(1800);
  const before = await at();
  check("the reader cannot drag or zoom the map", await ev("['dragPan', 'scrollZoom', 'doubleClickZoom', 'touchZoomRotate', 'keyboard', 'boxZoom'].every((h) => !window.__mozambiqueStory.map()[h]?.isEnabled())"));
  await send("Input.dispatchMouseEvent", { type: "mouseWheel", x: 900, y: 450, deltaX: 0, deltaY: -400 }); await sleep(500);
  check("the wheel leaves the map where it is", (await at()) === before);
  await send("Emulation.setEmulatedMedia", { features: [{ name: "prefers-reduced-motion", value: "reduce" }] }); await open();
  await ev("document.getElementById('start').click()"); await sleep(600);
  check("with reduced motion the camera jumps", (await fly("beat-5-chokwe")) === false);
  await send("Emulation.setEmulatedMedia", { features: [] });
}
// the sizes the words compare areas with: each ratio, from the project's figures and the ledger, fits its words
{
  const km2 = (i) => Number(LEDGER.get(i).value), R = ST.rice_screen, sumOf = ST.hotspots.places.reduce((a, p) => a + p.cropland_ha, 0);
  for (const [name, ha, i, lo, hi] of [["cropland, almost twice Luxembourg", ST.cropland.total_ha, "H2", 1.75, 2], ["the rice screen, a little less than Cabo Verde", R.total_ha, "H3", 0.9, 1],
    ["cropland at Chókwè, about the Isle of Man", ST.hotspots.chokwe.cropland_ha, "H4", 0.92, 1.08], ["cropland of the three places, about Malta", sumOf, "H5", 0.92, 1.08],
    ...(R.check ? [["FAO's rice, about a fifth smaller than Liechtenstein", R.check.fao_rice_ha, "H7", 0.75, 0.85], ["the screen's rice, about a fifth smaller than Liechtenstein", R.check.screen_ha, "H7", 0.75, 0.85]] : [])]) {
    const r = ha / 100 / km2(i); check(`comparison: ${name}`, r >= lo && r <= hi, r);
  }
}
// 9. the illustrated article: the same words, at most one calm picture per chapter, links both ways
{
  const ILL = new globalThis.URL("illustrated/", URL).href;
  const MEDIA = JSON.parse(readFileSync(new globalThis.URL("../site/mozambique/story/illustrated/media/media.json", import.meta.url)));
  await size(1440, 900); await open(ILL);
  check("illustrated: loaded", (await ev("document.body.dataset.ready")) === "1", await ev("document.body.dataset.error"));
  const n = await ev("document.querySelectorAll('section.beat').length");
  check(`illustrated: ${ARTICLE_SECTIONS} sections`, n === ARTICLE_SECTIONS, n);
  {
    const perChapter = JSON.parse(await ev(`JSON.stringify((() => { const k = {}; let ch = ""; for (const s of document.querySelectorAll('section.beat')) { const kk = s.querySelector('.kicker'); if (kk) ch = kk.textContent.split(' · ')[0]; k[ch] = (k[ch] || 0) + s.querySelectorAll('figure.still').length; } return k; })())`));
    const pics = Object.values(perChapter).reduce((a, b) => a + b, 0);
    check(`illustrated: at most one picture per chapter, 6 to 8 in all (${pics})`, Object.values(perChapter).every((v) => v <= 1) && pics >= 6 && pics <= 8, perChapter);
  }
  check(`illustrated: media.json has ${MEDIA.steps.length} stills and at most one clip`, MEDIA.steps.length >= 6 && MEDIA.steps.length <= 8 && MEDIA.clips.length <= 1 && MEDIA.clips.every((c) => c.file.endsWith(".mp4") && c.poster));
  await ev("Promise.all([...document.querySelectorAll('figure.still img')].map((i) => { i.loading = 'eager'; return i.complete ? 1 : new Promise((r) => { i.onload = i.onerror = r; }); }))");
  check("illustrated: every still loaded", (await ev("[...document.querySelectorAll('figure.still img')].every((i) => i.naturalWidth > 0)")));
  check("illustrated: clips are muted, looping, inline, with a poster and a pause button", await ev("[...document.querySelectorAll('video')].every((v) => v.muted && v.loop && v.playsInline && v.poster && v.parentElement.querySelector('.clip-toggle'))"));
  check("illustrated: every [data-n] and data-v figure is filled", (await ev("[...document.querySelectorAll('[data-n], [data-v]')].filter((e) => !e.textContent.trim()).length")) === 0);
  // every step of the story has its own heading; the article's headings are among them, but for the chapter only it has
  const words = JSON.parse(await ev("JSON.stringify([...document.querySelectorAll('section.beat:not(#beat-1) h2')].map((h) => h.textContent))"));
  await open();
  const storyWords = JSON.parse(await ev("JSON.stringify([...document.querySelectorAll('.scrolly-card h2')].map((h) => h.textContent))"));
  check("illustrated: its headings are the interactive story's", words.length > 0 && words.every((x) => storyWords.includes(x)), words.filter((x) => !storyWords.includes(x)));
  await open(ILL);
  const ids = JSON.parse(await ev("JSON.stringify([...new Set([...document.querySelectorAll('[data-src]')].flatMap((e) => e.dataset.src.split(/\\s+/)))])"));
  check(`illustrated: every data-src id (${ids.length}) is checked "S"`, ids.length > 0 && ids.every((i) => LEDGER.get(i)?.checked === "S") && (await ev("document.querySelectorAll('.src-unchecked').length")) === 0);
  check("illustrated: ends with the credits line and the CRC link, no reference lists", await endOk());
  check("illustrated: no map chip, place buttons or Try this lines", (await ev("document.querySelectorAll('.stage-chip, .places, .try').length")) === 0);
  check("the article links to the story (its title card and footer)", await ev("!!document.querySelector('a.alt-link[href=\"../\"]') && !!document.querySelector('#end a[href=\"../\"]')"));
  await size(390, 844); await open(ILL);
  check("illustrated: no sideways scroll at 390 px", (await ev("document.documentElement.scrollWidth - document.documentElement.clientWidth")) <= 0);
  await shot("illustrated-390");
}
// 10. ?places=long (the first version): one step per place, then Chókwè
{
  const LONG = `${URL}${URL.includes("?") ? "&" : "?"}places=long`;
  await size(1440, 900); await open(LONG);
  const n = await ev("document.querySelectorAll('.scrolly-step').length");
  check("?places=long: 21 steps (four in Places)", n === 21, n);
  const ids = JSON.parse(await ev("JSON.stringify([...document.querySelectorAll('.scrolly-step')].map((s) => s.id))"));
  const first = ids.indexOf("beat-5");
  check("?places=long: three place steps, then Chókwè", first > 0 && ids[first + 3] === "beat-5-chokwe", ids);
  for (let k = 0; k < 3; k++) {
    const i = first + k, p = ST.hotspots.places[k];
    await toStep(i);
    const st = JSON.parse(await ev("JSON.stringify(window.__mozambiqueStory.state)"));
    check(`?places=long: place ${p.rank} shows hotspot ${p.rank}`, st.place === `hotspot-${p.rank}` && JSON.stringify(st.visible) === JSON.stringify([`hotspot-${p.rank}-frame`, `hotspot-${p.rank}`]), st);
    check(`?places=long: place ${p.rank}: the heading names ${p.name} and its people from meta.json`, (await ev(`document.querySelectorAll('.scrolly-step')[${i}].querySelector('.hot-title').textContent`)).includes(p.district) && (await ev(`document.querySelectorAll('.scrolly-step')[${i}].textContent`)).includes(p.people.toLocaleString("en-GB")));
    if (k === 0) await shot("story-long-place1-1440");
  }
  check("?places=long: place buttons", (await ev("document.querySelectorAll('.places').length")) > 0);
  await open(new globalThis.URL(`illustrated/?places=long`, URL).href);
  check("?places=long: the illustrated article follows the flag (20 sections, no list of the places)", (await ev("document.querySelectorAll('section.beat').length")) === 20 && (await ev("document.querySelectorAll('.place-list li').length")) === 0);
  check("illustrated: the shared header names Mozambique river flood alone", (await ev("[...document.querySelectorAll('.top a.proj')].map((a) => a.textContent).join()")) === "Mozambique river flood");
}
check("no console messages or script errors", messages.length === 0, messages);
ws.close(); chrome.kill();
if (failures.length) { console.error(`${failures.length} check(s) failed`); process.exit(1); }
