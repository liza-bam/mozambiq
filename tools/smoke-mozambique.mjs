// Headless check of the Mozambique river flood page (Chrome DevTools protocol, no npm dependencies).
//   python3 -m http.server 8000 --bind 127.0.0.1 --directory site   (or just serve, in another shell)
//   node tools/smoke-mozambique.mjs <out dir> [url]
// Exits 1 on a failed check, a console message or a script error; writes screenshots to <out dir>.
// The map library and the background map come from the network; without them the page must still work.
import { spawn } from "node:child_process";
import { mkdirSync, readFileSync, writeFileSync } from "node:fs";

const CHROME = process.env.CHROME || "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome";
const [S, URL = "http://127.0.0.1:8000/mozambique/"] = process.argv.slice(2);
const port = Number(process.env.CDP_PORT) || 9347; mkdirSync(S, { recursive: true });
const chrome = spawn(CHROME, ["--headless=new", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--no-sandbox", `--remote-debugging-port=${port}`, `--user-data-dir=${S}/cdp-profile-mozambique`, "about:blank"], { stdio: "ignore" });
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

await size(1440, 900); await open();
check("page loaded", (await ev("document.body.dataset.ready")) === "1", await ev("document.body.dataset.error"));
check("the shared header marks Mozambique river flood and its map page", (await ev("document.querySelector('.proj[aria-current]').textContent")) === "Mozambique river flood" && (await ev("document.querySelector('.pages a[aria-current]').textContent")) === "Flood map");
check("the disclaimer is printed", (await ev("document.getElementById('disclaimer').textContent")) === META.disclaimer);
check("every limitation is printed", (await ev("document.querySelectorAll('#limits li').length")) === META.limitations.length);
check("a How computed link leads to the M1 report", (await ev("[...document.querySelectorAll('a')].some((a) => a.textContent.startsWith('How computed') && a.href.endsWith('MZ1-jrc-hazard.md'))")));
check("it opens on the whole country at 100 years", (await ev("JSON.stringify([window.__mozambique.state.view, window.__mozambique.state.rp])")) === JSON.stringify(["country", 100]));
check("seven return periods to pick from", (await ev("document.querySelectorAll('#rp button').length")) === 7);
const ref = await ev("window.__mozambique.countWet('country', 100)");
check("the 100-year image has the reference number of wet 1 km cells", ref === META.reference.value, [ref, META.reference.value]);
const area = META.computed.periods["100"].area_km2.toLocaleString("en-GB");
check("the panel states the 100-year area from meta.json", (await ev("document.getElementById('rp-figure').textContent")).includes(`${area} km²`), area);
check("the legend has the publisher's four depth classes", (await ev("document.querySelectorAll('#legend .row').length")) === 4 + 2);
const table = JSON.parse(await ev("JSON.stringify([...document.querySelectorAll('#rp-table tbody tr')].map((r) => [r.cells[0].textContent, r.cells[1].textContent, r.className]))"));
const landOf = (rp) => META.computed.periods[String(rp)].land_km2 ?? META.computed.periods[String(rp)].area_km2;
check("Read the chart values: one row per return period from meta.json, the chosen one marked", JSON.stringify(table) === JSON.stringify(LAYERS.periods.map((rp) => [String(rp), landOf(rp).toLocaleString("en-GB"), rp === 100 ? "on" : ""])), table);
const s0 = LAYERS.sources[0];
check("three layers to switch, and each source shows when its data was added, and Draft", (await ev("document.querySelectorAll('#layers li').length")) === 3 && (await ev("document.querySelectorAll('#sources li').length")) === 3 && (await ev("document.getElementById('sources').textContent")).includes("Data added 15 Dec 2026") === (s0.added === "2026-12-15") && (await ev("document.querySelectorAll('#sources .status').length")) === 3);
const mapOk = await ev("!!window.__mozambique.map() && !!window.__mozambique.map().getLayer('depth-country')");
check("the map drew the country depth layer", mapOk);
if (mapOk) check("the country depth and water layers are visible, the Chókwè ones hidden", (await ev("['depth-country','water-country','depth-chokwe','water-chokwe'].map((l) => window.__mozambique.map().getLayoutProperty(l, 'visibility')).join()")) === "visible,visible,none,none");
await shot("mozambique-1440");
await ev("document.querySelector('#rp button[data-id=\"500\"]').click()");
await sleep(800);
check("choosing 500 years changes the legend and the figure", (await ev("document.getElementById('legend').textContent")).includes("1 in 500 years") && (await ev("document.getElementById('rp-figure').textContent")).includes(META.computed.periods["500"].area_km2.toLocaleString("en-GB")));
await ev("document.getElementById('to-chokwe').click()");
await sleep(2500);
if (mapOk) {
  check("the Chókwè view shows the 90 m layers", (await ev("['depth-country','depth-chokwe','water-chokwe'].map((l) => window.__mozambique.map().getLayoutProperty(l, 'visibility')).join()")) === "none,visible,visible");
  const c = await ev("JSON.stringify(window.__mozambique.map().getCenter())");
  const ctr = JSON.parse(c);
  check("the map moved to Chókwè and Guijá", ctr.lng > 32.5 && ctr.lng < 33.5 && ctr.lat > -25 && ctr.lat < -24, ctr);
}
if (mapOk) check("around the box the country layer continues, with the box cut out, and the dashed outline stays", (await ev("['depth-frame','water-frame','chokwe-box','chokwe-label'].map((l) => window.__mozambique.map().getLayoutProperty(l, 'visibility')).join()")) === "visible,visible,visible,none");
check("the Chókwè view says so in the panel", (await ev("window.__mozambique.state.view")) === "chokwe" && (await ev("document.getElementById('to-chokwe').textContent")).startsWith("Back"));
await shot("mozambique-chokwe-1440");
await ev("document.querySelector('#layers input[data-group=water]').click()");
check("the permanent-water layer can be turned off", !mapOk || (await ev("window.__mozambique.map().getLayoutProperty('water-chokwe', 'visibility')")) === "none");
if (META.exposure && META.exposure.status === "done") check("the exposure note is one line, its caveats under Limits of these counts", (await ev("document.querySelectorAll('#exposure-limits li').length")) === (META.exposure.caveats || []).length + META.exposure.items.filter((x) => x.note).length && !(await ev("document.getElementById('exposure-limits').open")));
check("no lab person named", !(await ev("/Yuri|Shlyakht/.test(document.body.innerText)")));
await size(390, 844); await open();
const overflow = await ev("document.documentElement.scrollWidth - document.documentElement.clientWidth");
check("no sideways scroll of the page at 390 px", overflow <= 0, overflow);
check("at 390 px the map comes first, with height", await ev("(() => { const m = document.querySelector('.mapwrap').getBoundingClientRect(), p = document.querySelector('.pane').getBoundingClientRect(); return m.height > 300 && m.top < p.top; })()"));
check("at 390 px the headline figure is on the first screen (the sheet's peek)", await ev("document.querySelector('#rp-figure .big').getBoundingClientRect().bottom <= innerHeight"), await ev("document.querySelector('#rp-figure .big').getBoundingClientRect().bottom"));
check("at 390 px the Overview pill is one line", await ev("(() => { const c = document.getElementById('detail-chip'); return !c.textContent || c.getBoundingClientRect().height < 2 * parseFloat(getComputedStyle(c).lineHeight || 20) + 12; })()"), await ev("document.getElementById('detail-chip').getBoundingClientRect().height"));
await shot("mozambique-390");
check("no console messages or script errors", messages.length === 0, messages);
ws.close(); chrome.kill();
if (failures.length) { console.error(`${failures.length} check(s) failed`); process.exit(1); }
