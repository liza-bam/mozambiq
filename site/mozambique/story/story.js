// Mozambique river flood, story: "a story told with maps" (docs/flood/work-items/mozambique-story-maps-design.md).
// Reads ../data/layers.json and ../data/meta.json (written by python -m flood_lab.page_mozambique) and types no figure.
// The words come from story-text.html, filled by story-text.js (shared with the illustrated article, illustrated/);
// this file inserts them, then runs the cover, the map, its legend and the charts in the panel. The page computes only
// date text, bar lengths, mark sizes and the corners of the 20 km squares.
// URL flags: ?still=1 hides everything but the map, for the stills of the illustrated article (capture-stills.mjs, which
// sets each still with window.__mozambiqueStory.still()).
// ?places=long: the first places chapter, one step per place, then Chókwè. The steps come from story-text.js, which
// reads the flag, so the illustrated article follows it too.
// Steps carry data-place (country | chokwe | places | hotspot-<n>), data-layer (what the map shows) and data-rp
// ("min" | "default" | "max" | "sat"). The camera flies only when the place changes, and layers fade;
// with reduced motion a step switches the map at once. Sizes, colours and times are tokens of story.css.
"use strict";
(async () => {
  const LIB = "https://cdn.jsdelivr.net/npm/maplibre-gl@6.16.0/dist/maplibre-gl.mjs";
  const LIB_CSS = "https://cdn.jsdelivr.net/npm/maplibre-gl@6.16.0/dist/maplibre-gl.css";
  const STYLE = "https://tiles.openfreemap.org/styles/positron";
  const DATA = "../data/";

  const $ = (id) => document.getElementById(id);
  const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
  const int = (v) => Number(v).toLocaleString("en-GB");
  const css = (name) => getComputedStyle(document.body).getPropertyValue(name).trim();
  // a size or a time of the design system as a number; Chrome may shorten 400ms to .4s
  const num = (name) => { const v = css(name); return parseFloat(v) * (/\ds$/.test(v) ? 1000 : 1); };
  const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
  const day = (iso) => { const d = new Date(`${String(iso).slice(0, 10)}T00:00:00Z`); return `${d.getUTCDate()} ${MONTHS[d.getUTCMonth()]} ${d.getUTCFullYear()}`; };
  const narrow = () => matchMedia("(max-width: 760px)").matches;
  const small = () => matchMedia("(max-width: 760px), (max-height: 500px)").matches || (!STILL && !started()); // the key is short

  const STILL = new URLSearchParams(location.search).has("still");
  document.body.classList.toggle("still", STILL);
  // two design systems on one page, Classic map and Crazy map: ?theme= picks one and the choice is remembered; the map
  // reads its colours once, so a switch loads the page again (the links in the header)
  const THEMES = ["classic", "crazy"];
  const asked = new URLSearchParams(location.search).get("theme");
  let THEME = THEMES.includes(asked) ? asked : null;
  try { if (THEME) localStorage.setItem("moz-theme", THEME); else THEME = THEMES.includes(localStorage.getItem("moz-theme")) ? localStorage.getItem("moz-theme") : "classic"; } catch { THEME ||= "classic"; }
  if (STILL) THEME = "classic";
  document.body.classList.toggle("crazy", THEME === "crazy");
  for (const a of document.querySelectorAll(".themes .theme")) {
    a.setAttribute("aria-current", String(a.dataset.theme === THEME));
    a.href = `?theme=${a.dataset.theme}${location.hash}`;
    a.addEventListener("click", () => { a.href = `?theme=${a.dataset.theme}${location.hash}`; });
  }
  // the stills belong to the illustrated article, so they follow its steps
  const VIEW = STILL ? "article" : "story";
  let L, M, T;
  try {
    T = await MozStoryText.load("./");
    ({ L, M } = T);
  } catch (e) {
    document.body.dataset.error = "data";
    $("hero-text").insertAdjacentHTML("afterbegin", `<p>The story's data did not load (${esc(e.message)}). Run python -m flood_lab.page_mozambique.</p>`);
    return;
  }
  // the words: cover, steps, then limits and method with the credits as the last step
  $("hero-text").prepend(...T.part("hero", VIEW).childNodes);
  {
    const last = document.createElement("div");
    last.className = "scrolly-step"; last.id = "beat-8"; Object.assign(last.dataset, { place: "country", layer: "depth", rp: "default" });
    const card = document.createElement("div"); card.className = "scrolly-card after";
    card.append(...T.part("after", VIEW).childNodes, ...T.part("end", VIEW).childNodes);
    last.append(card);
    $("steps").append(...T.steps(VIEW), last);
  }
  T.fill(document);
  // every step of the story opens on its Try this note and its own words; whatever is secondary folds into one See more.
  // data-open: a note the story tells at once
  if (!STILL) for (const card of document.querySelectorAll("#steps .scrolly-card")) {
    const tip = card.querySelector(":scope > .try"); if (tip) card.prepend(tip);
    for (const d of card.querySelectorAll(":scope > details[data-open]")) d.replaceWith(...d.querySelector(":scope > div").childNodes);
    const notes = [...card.querySelectorAll(":scope > details")]; if (!notes.length) continue;
    const more = document.createElement("details"), body = document.createElement("div");
    more.className = "see-more"; more.innerHTML = "<summary>See more</summary>"; more.append(body);
    notes.at(-1).before(more);
    for (const d of notes) { d.querySelector(":scope > summary").remove(); body.append(...d.childNodes); d.remove(); }
  }
  // on a phone a step shows its heading alone and leaves the map the room: its words open under See more, and what is
  // secondary under the second See more inside them. On a wider screen the words stay open.
  const PHONE = matchMedia("(max-width: 760px)"), reads = [];
  if (!STILL) for (const card of document.querySelectorAll("#steps .scrolly-card")) {
    const h = card.querySelector(":scope > h2"); if (!h || !h.nextElementSibling) continue;
    const read = document.createElement("details"), body = document.createElement("div");
    read.className = "read"; read.innerHTML = "<summary>See more</summary>"; read.append(body);
    const tip = card.querySelector(":scope > .try");
    // the credits and the closing link stay open after the words: the page ends on them
    body.append(...[...card.children].filter((el) => el !== h && el !== tip && !el.matches(".kicker, .credits, .crc-close") && (h.compareDocumentPosition(el) & Node.DOCUMENT_POSITION_FOLLOWING)));
    h.after(read); reads.push(read);
  }
  // one button under the words of a step opens it one level at a time: See more (the words, on a phone), See even more
  // (what is secondary), and at the last level See less, which folds the step back. It is the only control; it says
  // what it will do, and it is always at the end of what is open.
  const levels = [];
  for (const read of reads) {
    const extra = read.querySelector(".see-more"), btn = document.createElement("button");
    btn.type = "button"; btn.className = "more"; read.after(btn);
    const lv = { read, extra, btn, at: 0 };
    lv.min = () => (PHONE.matches ? 0 : 1);
    lv.max = () => (extra ? 2 : 1);
    lv.show = () => {
      read.open = lv.at >= 1; if (extra) extra.open = lv.at >= 2;
      btn.hidden = lv.max() === lv.min();
      btn.textContent = lv.at >= lv.max() ? "See less" : lv.at === 0 ? "See more" : PHONE.matches ? "See even more" : "See more";
      btn.setAttribute("aria-expanded", String(lv.at > lv.min()));
    };
    btn.addEventListener("click", () => { lv.at = lv.at >= lv.max() ? lv.min() : lv.at + 1; lv.show(); });
    levels.push(lv);
  }
  const unfold = () => { for (const lv of levels) { lv.at = lv.min(); lv.show(); } };
  unfold(); PHONE.addEventListener("change", unfold);
  const S = M.story;
  const SAT = M.satellite;
  const RP = { min: L.periods[0], default: L.default_period, max: L.periods[L.periods.length - 1], sat: SAT.period };
  const rpOf = (which) => RP[which] ?? Number(which);
  const layer = (id) => L.layers.find((l) => l.id === id);
  const layerOf = (group, view) => L.layers.find((l) => l.group === group && (l.view == null || l.view === view));
  const peopleAt = (rp) => S.people.by_period[String(rp)];
  const HOT = S.hotspots.places, CH = S.hotspots.chokwe;
  const SHOWN = S.events.filter((e) => e.state === "shown");
  const E26 = SHOWN[SHOWN.length - 1];
  const PV = S.provinces, CROP = S.cropland;
  const state = { rp: RP.default, place: "country", layer: null, province: null, event: E26 ? E26.id : null };

  // ---------- people per return period ----------
  function bars() {
    const max = Math.max(...L.periods.map((rp) => peopleAt(rp).total));
    $("bars").innerHTML = L.periods.map((rp) => {
      const v = peopleAt(rp).total, h = (v / max).toFixed(3);
      return `<button type="button" data-rp="${rp}" aria-pressed="${state.rp === rp}" aria-label="Once in ${rp} years: ${int(v)} people">`
        + `<span class="v">${int(v)}</span><span class="bar" style="--h:${h}"></span><span class="t">${rp}</span></button>`;
    }).join("");
  }
  // ---------- one place, flood by flood: from the most frequent to the rarest, each laid over the last ----------
  let growing = 0;
  const growBar = () => { if ($("periods")) $("periods").innerHTML = L.periods.map((rp) => `<button type="button" data-rp="${rp}" class="${rp <= state.rp ? "on" : ""}" aria-pressed="${state.rp === rp}" aria-label="Once in ${rp} years">${rp}</button>`).join(""); };
  const growTo = (rp) => { state.rp = rp; growBar(); paint(); };
  const growStop = () => clearTimeout(growing);
  function growFrom(k, wait) {
    growStop(); growTo(L.periods[k]);
    if (k < L.periods.length - 1) growing = setTimeout(() => growFrom(k + 1, num("--grow")), wait);
  }
  if ($("periods")) $("periods").onclick = (e) => { const b = e.target.closest("button"); if (!b) return; growStop(); growTo(Number(b.dataset.rp)); $("periods").querySelector(`[data-rp="${state.rp}"]`).focus(); };
  $("bars").onclick = (e) => { const b = e.target.closest("button"); if (!b) return; state.rp = Number(b.dataset.rp); bars(); paint(); $("bars").querySelector(`[data-rp="${state.rp}"]`).focus(); };

  // ---------- provinces ----------
  function provinceBars() {
    const max = PV.ranked[0].people;
    $("province-bars").innerHTML = PV.ranked.map((r) => `<button type="button" data-name="${esc(r.name)}" aria-pressed="${state.province === r.name}">`
      + `<span class="n">${esc(r.name)}</span><span class="track"><span class="bar" style="width:${Math.max(1, Math.round((100 * r.people) / max))}%;--sw:var(${esc(PV.tokens[r.class])})"></span></span>`
      + `<span class="v">${int(r.people)}</span></button>`).join("");
  }
  $("province-bars").onclick = (e) => {
    const b = e.target.closest("button"); if (!b) return;
    const name = b.dataset.name; state.province = state.province === name ? null : name; provinceBars(); paint();
    [...$("province-bars").children].find((x) => x.dataset.name === name).focus();
  };

  // ---------- places ----------
  const hotOf = (k) => (k === "chokwe" ? null : HOT.find((p) => String(p.rank) === String(k)));
  const placeSteps = () => [...document.querySelectorAll(".scrolly-step.hot")];
  for (const box of document.querySelectorAll(".places")) {
    const mine = box.closest(".scrolly-step").dataset.hot;
    box.innerHTML = placeSteps().map((st) => {
      const k = st.dataset.hot, p = hotOf(k);
      return `<button type="button" data-hot="${esc(k)}" aria-pressed="${k === mine}">${p ? `${p.rank} · ${esc(p.district)}` : esc(CH.name)}</button>`;
    }).join("");
    box.onclick = (e) => { const b = e.target.closest("button"); if (!b) return; const i = STEPS.findIndex((st) => st.dataset.hot === b.dataset.hot); if (i >= 0) goTo(i); };
  }
  // in the default places chapter only Chókwè is a place step, and one button would lead nowhere
  if (placeSteps().length < 2) for (const box of document.querySelectorAll(".places")) box.remove();

  // ---------- map ----------
  let map = null, fitZoom = 6, hideTip = () => {};
  let stillPad = { top: 32, bottom: 32, left: 32, right: 32 }, stillOnly = null; // set by still(), below
  // the map runs under the tabs, the panel and the cover's words; what a step is about keeps clear of them, with air round it
  const pad = () => {
    if (STILL) return stillPad;
    const tabs = $("chapters").offsetHeight, low = innerHeight < 500;
    const sheet = $("panel").offsetHeight;
    // the cover: the country as large as the screen takes. On an upright screen it runs under the title, which lies over Zambia
    if (!started()) return narrow() ? { top: 14, left: 12, right: 12, bottom: $("hero-text").offsetHeight + 14 } : innerHeight > innerWidth ? { top: 18, bottom: $("hero-text").offsetHeight + 100, left: 24, right: 24 } : { top: 18, bottom: 48, left: $("hero-text").offsetWidth + 30, right: 24 };
    // the key is an overlay at the upper right on every step and screen: it takes no room, and the map never moves for it
    if (narrow()) return { top: tabs + 12, left: 12, right: 12, bottom: sheet + 12 };
    return { top: tabs + (low ? 12 : 40), bottom: low ? 12 : 40, left: $("panel").offsetWidth + (low ? 24 : 50), right: low ? 24 : 50 };
  };
  const box = (b) => [[b[0], b[1]], [b[2], b[3]]];
  // beira: the stretch of coast the step about the sea speaks of, a frame and not data
  const PLACES = { country: box(L.views.country.bounds), chokwe: box(L.views.chokwe.bounds), beira: box([32.9, -21.8, 37.6, -17.2]) };
  for (const p of HOT) PLACES[`hotspot-${p.rank}`] = box(p.cell.bounds.map((v, i) => v + [-1, -1, 1, 1][i] * 0.6 * (p.cell.bounds[2] - p.cell.bounds[0])));
  // the three places together: their windows and one window of margin
  {
    const w = HOT.map((p) => p.window), m = w[0][2] - w[0][0];
    PLACES.places = box([Math.min(...w.map((x) => x[0])) - m, Math.min(...w.map((x) => x[1])) - m, Math.max(...w.map((x) => x[2])) + m, Math.max(...w.map((x) => x[3])) + m]);
  }
  // rings: Chókwè (round the box of the detailed model) and the three places (round each place's window); a ring is drawn
  // on the ground, its radius half the diagonal of the box
  const ring = (props, b) => {
    const cx = (b[0] + b[2]) / 2, cy = (b[1] + b[3]) / 2, k = Math.cos((cy * Math.PI) / 180);
    const r = Math.hypot((b[2] - b[0]) * k, b[3] - b[1]) / 2;
    const line = [...Array(65).keys()].map((i) => { const a = (2 * Math.PI * i) / 64; return [cx + (r * Math.cos(a)) / k, cy + r * Math.sin(a)]; });
    return [{ type: "Feature", properties: props, geometry: { type: "LineString", coordinates: line } },
      { type: "Feature", properties: { ...props, label: true }, geometry: { type: "Point", coordinates: [cx, cy + r] } }];
  };
  // in the story the three places wear a square frame: a circle on a map of people reads as a count
  const frame = (props, [w, s, e, n]) => [{ type: "Feature", properties: props, geometry: { type: "LineString", coordinates: [[w, s], [e, s], [e, n], [w, n], [w, s]] } },
    { type: "Feature", properties: { ...props, label: true }, geometry: { type: "Point", coordinates: [(w + e) / 2, n] } }];
  const RINGS = { type: "FeatureCollection", features: [
    ...ring({ kind: "chokwe", name: "Chókwè" }, L.views.chokwe.bounds),
    ...HOT.flatMap((p) => (STILL ? ring : frame)({ kind: "place", name: p.district }, p.window)),
  ] };
  const point = (x, y, properties) => ({ type: "Feature", properties, geometry: { type: "Point", coordinates: [x, y] } });
  const imageUrl = (view, group) => { const l = layerOf(group, view); return DATA + (l.files ? l.files[String(state.rp)] : l.file); };
  const frameUrl = (group) => { const l = layerOf(group, "country"); return DATA + (l.frame_files ? l.frame_files[String(state.rp)] : l.frame_file); };
  // the people of every return period, in squares about 20 km across: the files give each square's centre, its sides come
  // from the grid (the bounds of the first place's square)
  const CROP_EDGES = [500, 2000, 8000], CROP_TOKENS = ["--crop-0", "--crop-1", "--crop-2", "--crop-3"];
  const shade = (prop, edges, tokens) => ["step", ["get", prop], css(tokens[0]), ...edges.flatMap((e, i) => [e, css(tokens[i + 1])])];
  const square = (f) => { const [x, y] = f.geometry.coordinates, h = HALF;
    return { type: "Feature", properties: f.properties, geometry: { type: "Polygon", coordinates: [[[x - h, y - h], [x + h, y - h], [x + h, y + h], [x - h, y + h], [x - h, y - h]]] } }; };
  const HALF = (HOT[0].cell.bounds[2] - HOT[0].cell.bounds[0]) / 2;
  const PEOPLE = {};
  const cellId = (p) => `r${p.cell.row}c${p.cell.col}`;
  async function loadPeople() { // the numbers written on the map of people, for the article's stills
    if (STILL) await Promise.all(L.periods.map(async (rp) => {
      const fc = await fetch(DATA + peopleAt(rp).file).then((r) => r.json());
      const byId = new Map(fc.features.map((f) => [f.properties.id, f.properties.people]));
      PEOPLE[rp] = { type: "FeatureCollection", features: [...HOT].sort((a, b) => a.centre[0] - b.centre[0]).filter((p) => byId.has(cellId(p))).map((p, i) =>
          point(p.centre[0], p.centre[1], { t: `${p.district}\n${int(byId.get(cellId(p)))} people`, sea: i > 0 ? 1 : 0, a: ["bottom-right", "top-left", "left"][i], o: [[-0.9, -0.9], [1.6, 1.5], [2.2, 0.3]][i] })) };
    }));
  }
  // opacity of every map layer, and the paint property that carries it
  const OPACITY = {}, KIND = {};
  const setImage = (id, url) => { const src = map.getSource(id); if (src) src.updateImage({ url }); };
  // the images carry the colours of tokens.css (on :root), made for a white page; this page repaints them in its own
  // (story.css, on body): depth, people, cropland and what the satellite saw, and permanent water, grey in the files, in
  // the colour of the sea. The stills keep the files.
  const rootCss = (name) => getComputedStyle(document.documentElement).getPropertyValue(name).trim();
  const rgb = (hex) => [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16));
  const PAINT = new Map([...[0, 1, 2, 3, 4].flatMap((i) => [`--people-${i}`, `--c${i}`]), ...[0, 1, 2, 3].map((i) => `--crop-${i}`), "--obs"].map((t) => [t, t]).concat([["--mute", "--sea"]])
    .map(([from, to]) => [rgb(rootCss(from)).join(), rgb(css(to))]));
  // the coarse cells round a detailed box, in clean pale blues: they recede without turning grey over the land
  const PALE = new Map([...PAINT, ...[0, 1, 2, 3, 4].map((i) => [rgb(rootCss(`--c${i}`)).join(), rgb(css(STILL ? `--c${i}` : `--pale-${i}`))])]);
  const picture = async (url) => { const img = new Image(); img.src = url; await img.decode(); return img; };
  // within: another image of the same grid; only the cells it fills are kept
  const painted = new Map();
  function repaint(url, within, colours = PAINT) {
    if (STILL) return Promise.resolve(url);
    const key = `${url}|${within || ""}|${colours === PALE}`;
    if (!painted.has(key)) painted.set(key, paintOver(url, within, colours));
    return painted.get(key);
  }
  // an image that follows the return period; a later choice wins over one still being painted
  const setPainted = (id, url, within, colours) => { const rp = state.rp; repaint(url, within, colours).then((u) => { if (rp === state.rp) setImage(id, u); }); };
  async function paintOver(url, within, colours) {
    const [img, mask] = await Promise.all([picture(url), within && picture(within)]);
    const c = document.createElement("canvas"); c.width = img.naturalWidth; c.height = img.naturalHeight;
    const g = c.getContext("2d"); g.drawImage(img, 0, 0);
    const d = g.getImageData(0, 0, c.width, c.height), p = d.data;
    for (let i = 0; i < p.length; i += 4) { if (!p[i + 3]) continue; const to = colours.get(`${p[i]},${p[i + 1]},${p[i + 2]}`); if (to) [p[i], p[i + 1], p[i + 2]] = to; }
    g.putImageData(d, 0, 0);
    if (mask) { g.globalCompositeOperation = "destination-in"; g.drawImage(mask, 0, 0); }
    return URL.createObjectURL(await new Promise((res) => c.toBlob(res)));
  }
  // The images load in turn, not all at once: the cover's first map before the map shows, then the next map of the cover,
  // and so on; a step that needs an image not yet there moves it to the front. Until then a layer holds an empty picture.
  // The stills load everything at once.
  const BLANK = "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR4nGNgYGBgAAAABQABpfZFQAAAAABJRU5ErkJggg==";
  const FILES = {}, loaded = new Set(), queue = [];
  let loading = false, whenLoaded = () => {};
  // the picture of a layer for the flood shown now: [file, mask, colours]
  const fileOf = (id) => ({ "depth-country": [imageUrl("country", "depth")], "depth-chokwe": [imageUrl("chokwe", "depth")], "depth-frame": [frameUrl("depth"), null, PALE],
    extent: [DATA + layer("extent").files[String(state.rp)]], "population-flooded": [DATA + layer("population").file, DATA + layer("extent").files[String(state.rp)]] }[id] || FILES[id]);
  const rastersOf = (ids) => ids.filter((id) => fileOf(id) && !loaded.has(id));
  function want(ids, first = true) {
    const ids2 = rastersOf(ids).filter((id) => !queue.includes(id) || first);
    for (const id of ids2) { const at = queue.indexOf(id); if (at >= 0) queue.splice(at, 1); }
    if (first) queue.unshift(...ids2); else queue.push(...ids2);
    pump();
  }
  async function pump() {
    if (loading || !map) return;
    loading = true;
    while (queue.length) {
      const id = queue.shift();
      if (loaded.has(id)) continue;
      const file = fileOf(id), url = await repaint(...file);
      if (fileOf(id) !== file && fileOf(id).join() !== file.join()) { queue.unshift(id); continue; } // the flood changed meanwhile
      setImage(id, url); loaded.add(id);
    }
    loading = false; whenLoaded();
  }
  const addImage = (id, url, coordinates, opacity, before) => {
    map.addSource(id, { type: "image", url, coordinates });
    map.addLayer({ id, type: "raster", source: id, layout: { visibility: "none" },
      paint: { "raster-resampling": "nearest", "raster-fade-duration": 0, "raster-opacity": opacity } }, before);
    OPACITY[id] = opacity; KIND[id] = "raster";
  };
  // the basemap as an atlas plate: the country in relief, its neighbours without light, a deep sea. Names of our own on the country view
  // (towns set on the land side or in the sea, rivers on their course); the basemap's own towns and villages once the map
  // is close. Positions of names are cartography, not data.
  const TOWN_NAMES = [["Maputo", 32.58, -25.97, "left"], ["Xai-Xai", 33.64, -25.05, "left"], ["Inhambane", 35.38, -23.87, "left"], ["Beira", 34.84, -19.84, "left"],
    ["Quelimane", 36.89, -17.88, "left"], ["Nampula", 39.27, -15.12, "right"], ["Nacala", 40.67, -14.54, "left"], ["Pemba", 40.52, -12.97, "left"],
    ["Lichinga", 35.24, -13.31, "left"], ["Tete", 33.59, -16.16, "right"], ["Chimoio", 33.48, -19.12, "right"]];
  const WATER_NAMES = [["Zambezi", 34.3, -17.05, 0], ["Limpopo", 31.95, -22.75, 0], ["Save", 33.6, -21.2, 0], ["Púnguè", 33.95, -18.85, 0],
    ["Rovuma", 38.4, -11.6, 0], ["Lúrio", 38.6, -13.75, 0], ["Lake\nNiassa", 34.6, -12.1, 1], ["Cahora Bassa", 31.75, -15.4, 0], ["Indian Ocean", 38.4, -21.6, 2]];
  // the story names little and in the page's own type: eight towns, the four long rivers where water is the subject, the
  // ocean, and the neighbours. The stills keep the full list.
  const FEW = ["Maputo", "Inhambane", "Beira", "Quelimane", "Nampula", "Pemba", "Tete", "Lichinga", "Zambezi", "Limpopo", "Save", "Rovuma", "Indian Ocean"];
  const NEIGHBOURS = [["Tanzania", 36.4, -10.4], ["Malawi", 33.75, -13.2], ["Zambia", 30.6, -13.4], ["Zimbabwe", 30.4, -18.9], ["South Africa", 30.2, -24.4], ["Eswatini", 31.5, -26.6], ["Madagascar", 45.6, -19.4]];
  const SOURCE = "https://fonts.gstatic.com/s/sourcesans3/v20/";
  const FACES = { "Source Sans 3": `${SOURCE}nwpBtKy2OAdR1K-IwhWudF-R9QMylBJAV3Bo8Ky461EN.ttf`, "Source Sans 3 Italic": `${SOURCE}nwpDtKy2OAdR1K-IwhWudF-R3woAa8opPOrG97lwqLlO9C4.ttf` };
  // nothing on the story's map is bold
  const FONT = STILL ? { regular: ["Noto Sans Regular"], bold: ["Noto Sans Bold"], italic: ["Noto Sans Italic"] } : { regular: ["Source Sans 3"], bold: ["Source Sans 3"], italic: ["Source Sans 3 Italic"] };
  // towns: a name is set in the sea or on the land, each with its own halo; which side is in TOWN_NAMES
  // on phones the coast is at the edge of the screen (and the key in the corner), so three names move to the land side
  const towns = () => ({ type: "FeatureCollection", features: TOWN_NAMES.filter(([name]) => STILL || FEW.includes(name)).map(([name, x, y, s]) => {
    const side = narrow() && ["Pemba", "Nacala", "Inhambane"].includes(name) ? "right" : s;
    return point(x, y, { name, side, off: side === "left" ? [0.55, 0] : [-0.55, 0], sea: name !== "Lichinga" && side === "left" ? 1 : 0 }); }) });
  const OWN_LABELS = ["province-names", "water-names", "town-dots", "town-names"];
  const BASE_LABELS = ["label_city", "label_city_capital", "label_town", "label_village", "label_other"];
  // the country's outline from its provinces: the sides two provinces share cancel out, the rest join into rings. One hole
  // per province in the mask would leave slivers along the shared sides
  function countryRings(geo) {
    const sides = new Map();
    for (const f of geo.features) {
      if (f.properties.kind !== "outline") continue;
      for (const ring of (f.geometry.type === "Polygon" ? [f.geometry.coordinates] : f.geometry.coordinates).flat()) {
        for (let i = 1; i < ring.length; i++) {
          const a = ring[i - 1], b = ring[i], back = `${b}|${a}`;
          if (sides.has(back)) sides.delete(back); else sides.set(`${a}|${b}`, [a, b]);
        }
      }
    }
    const from = new Map();
    for (const [a, b] of sides.values()) from.set(`${a}`, [...(from.get(`${a}`) || []), b]);
    const rings = [];
    for (const [start, nexts] of from) {
      while (nexts.length) {
        // a point passed twice closes a ring of its own, so no ring touches itself
        const path = [start];
        for (let at = start; from.get(at)?.length;) {
          at = `${from.get(at).pop()}`;
          const seen = path.indexOf(at);
          if (seen >= 0) { const ring = path.splice(seen + 1); if (ring.length > 1) rings.push([at, ...ring, at].map((p) => p.split(",").map(Number))); if (!seen) break; } else path.push(at);
        }
      }
    }
    const area = (r) => r.reduce((s, [x, y], i) => { const [u, v] = r[(i + 1) % r.length]; return s + x * v - u * y; }, 0);
    const way = Math.sign(rings.map(area).reduce((m, a) => (Math.abs(a) > Math.abs(m) ? a : m), 0));
    return rings.filter((r) => Math.sign(area(r)) === way).sort((a, b) => Math.abs(area(b)) - Math.abs(area(a)));
  }
  function restyleBasemap(geo, before) {
    const set = (id, p, v) => { if (map.getLayer(id)) map.setPaintProperty(id, p, v); };
    const lay = (id, p, v) => { if (map.getLayer(id)) map.setLayoutProperty(id, p, v); };
    const z = ["zoom"], close = fitZoom + 1.6;
    const SEA = css("--sea"), NAME = css("--name"), HALO = css("--halo"), SOFT = STILL ? 0 : 1;
    set("background", "background-color", css("--land"));
    set("water", "fill-color", SEA);
    for (const l of map.getStyle().layers) {
      if (["park", "landuse_residential", "landcover_wood", "landcover_ice_shelf", "landcover_glacier", "building", "aeroway-area"].includes(l.id)) lay(l.id, "visibility", "none");
      if (l.type === "line" && ["transportation", "aeroway"].includes(l["source-layer"])) lay(l.id, "visibility", "none");
      if (l.type === "symbol" && !l.id.startsWith("label_")) lay(l.id, "visibility", "none");
      if (l.type === "symbol") { set(l.id, "text-halo-color", HALO); set(l.id, "text-halo-width", 1.5); set(l.id, "text-halo-blur", SOFT); set(l.id, "text-color", NAME); if (!STILL) lay(l.id, "text-font", FONT.regular); }
    }
    // close up, the story names towns only, without the basemap's dots
    if (!STILL) {
      for (const id of ["label_village", "label_other", "label_country_1", "label_country_2", "label_country_3"]) lay(id, "visibility", "none");
      for (const id of ["label_city", "label_city_capital", "label_town"]) { lay(id, "text-size", num("--map-name")); set(id, "text-halo-width", num("--map-halo-close")); set(id, "text-halo-blur", 0); lay(id, "icon-image", ""); lay(id, "text-field", ["get", "name"]); lay(id, "text-padding", 12); }
    }
    for (const id of BASE_LABELS) if (map.getLayer(id)) map.setLayerZoomRange(id, close, 24);
    for (const id of ["label_village", "label_other"]) set(id, "text-color", css("--name-province"));
    // the country's own name is the story's subject and would sit on the data: only the neighbours are named
    for (const id of ["label_country_1", "label_country_2", "label_country_3"]) {
      set(id, "text-opacity", ["case", ["in", ["get", "name:en"], ["literal", ["Mozambique", "Comoros"]]], 0, 1]); set(id, "text-color", css("--name-country")); set(id, "text-halo-width", 0);
      lay(id, "text-field", ["coalesce", ["get", "name:en"], ["get", "name"]]); lay(id, "text-transform", "none"); lay(id, "text-letter-spacing", 0.06); lay(id, "text-size", 13);
    }
    lay("label_state", "visibility", "none");
    set("waterway", "line-color", css("--river"));
    set("waterway", "line-width", ["interpolate", ["linear"], z, 5, 0.4, 8, 0.9, 11, 1.8]);
    for (const id of ["boundary_3", "boundary_disputed"]) lay(id, "visibility", "none");
    set("boundary_2", "line-color", css("--border"));
    const holes = countryRings(geo);
    // close up, the story names the country's own towns only
    if (!STILL) for (const id of ["label_city", "label_city_capital", "label_town"]) if (map.getLayer(id)) map.setFilter(id, ["all", map.getFilter(id) || true, ["within", { type: "MultiPolygon", coordinates: holes.map((r) => [r]) }]]);
    map.addSource("mask", { type: "geojson", data: { type: "Feature", properties: {}, geometry: { type: "Polygon",
      coordinates: [[[-180, -85], [180, -85], [180, 85], [-180, 85], [-180, -85]], holes[0]] } } });
    // one hole, the mainland: many small ones beside it leave slivers. The islands are filled again on top
    map.addSource("islands", { type: "geojson", data: { type: "Feature", properties: {}, geometry: { type: "MultiPolygon", coordinates: holes.slice(1).map((r) => [r]) } } });
    // under the water, so the sea stays one clean colour
    map.addLayer({ id: "mask", type: "fill", source: "mask", paint: { "fill-color": css("--neighbour"), "fill-antialias": false } }, map.getLayer("water") ? "water" : before);
    map.addLayer({ id: "islands", type: "fill", source: "islands", paint: { "fill-color": css("--land"), "fill-antialias": false } }, map.getLayer("water") ? "water" : before);
    // the land's own relief, so the flood plains show as what they are: the low ground. Heights: Mapzen Terrain
    // Tiles (AWS open data); like the basemap it is a background, no figure is read from it
    if (!STILL) {
      map.addSource("relief", { type: "raster-dem", tiles: ["https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png"], encoding: "terrarium", tileSize: 256, maxzoom: 12,
        bounds: [30, -27, 41.1, -10.3], attribution: '<a href="https://github.com/tilezen/joerd/blob/master/docs/attribution.md">Relief: Mapzen Terrain Tiles</a>' });
      map.addLayer({ id: "relief-height", type: "color-relief", source: "relief", paint: { "color-relief-color": ["interpolate", ["linear"], ["elevation"],
        0, css("--relief-0"), 150, css("--relief-1"), 600, css("--relief-2"), 1600, css("--relief-3")] } }, "mask");
      map.addLayer({ id: "relief-shade", type: "hillshade", source: "relief", paint: { "hillshade-exaggeration": 0.55, "hillshade-illumination-direction": 315,
        "hillshade-highlight-color": css("--relief-light"), "hillshade-shadow-color": css("--relief-shade"), "hillshade-accent-color": css("--relief-shade") } }, "mask");
    }
    const { regular: font, bold, italic } = FONT;
    const halo = { "text-halo-color": HALO, "text-halo-width": STILL ? 1.5 : num("--map-halo"), "text-halo-blur": SOFT };
    if (!STILL) {
      map.addSource("neighbour-names", { type: "geojson", data: { type: "FeatureCollection", features: NEIGHBOURS.filter(([name]) => (narrow() ? ["Tanzania", "Malawi"].includes(name) : !["Eswatini", "Madagascar"].includes(name) || innerHeight >= 500)).map(([name, x, y]) => point(x, y, { name })) } });
      map.addLayer({ id: "neighbour-names", type: "symbol", source: "neighbour-names", maxzoom: close, layout: { "text-field": ["get", "name"], "text-font": font, "text-size": num("--map-name"), "text-allow-overlap": true },
        paint: { "text-color": css("--name-country") } });
    }
    map.addSource("province-labels", { type: "geojson", data: { type: "FeatureCollection", features: geo.features.filter((f) => f.properties.kind === "label" && f.properties.name !== "Cidade de Maputo") } });
    map.addLayer({ id: "province-names", type: "symbol", source: "province-labels", maxzoom: close,
      layout: { "text-field": ["get", "name"], "text-font": font, "text-size": 12.5, "text-letter-spacing": 0.04, "text-max-width": 6 },
      paint: { "text-color": css("--name-province"), ...halo } });
    map.addSource("water-names", { type: "geojson", data: { type: "FeatureCollection", features: WATER_NAMES.filter(([name]) => STILL || FEW.includes(name)).map(([name, x, y, sea]) => point(x, y, { name, sea })) } });
    map.addLayer({ id: "water-names", type: "symbol", source: "water-names", maxzoom: close,
      layout: { "text-field": ["get", "name"], "text-font": italic, "text-size": ["match", ["get", "sea"], 2, STILL ? 16 : num("--map-ocean"), STILL ? 13 : num("--map-name")], "text-letter-spacing": ["match", ["get", "sea"], 2, STILL ? 0.12 : 0, STILL ? 0.02 : 0], "text-allow-overlap": true },
      paint: { "text-color": ["match", ["get", "sea"], 0, css("--name-river"), css("--name-water")], "text-halo-color": ["match", ["get", "sea"], 0, HALO, SEA], "text-halo-width": ["match", ["get", "sea"], 0, STILL ? 1.5 : num("--map-halo"), 0], "text-halo-blur": SOFT } });
    map.addSource("town-names", { type: "geojson", data: towns() });
    map.addLayer({ id: "town-dots", type: "circle", source: "town-names", maxzoom: close, paint: { "circle-radius": STILL ? 3 : num("--map-dot"), "circle-color": NAME, "circle-stroke-color": HALO, "circle-stroke-width": STILL ? 1.25 : 0 } });
    map.addLayer({ id: "town-names", type: "symbol", source: "town-names", maxzoom: close,
      layout: { "text-field": ["get", "name"], "text-font": bold, "text-size": STILL ? 13 : num("--map-name"), "text-anchor": ["get", "side"], "text-offset": ["get", "off"], "text-allow-overlap": true, "text-ignore-placement": false },
      paint: { "text-color": ["match", ["get", "sea"], 1, css("--name-sea"), NAME], "text-halo-color": ["match", ["get", "sea"], 1, SEA, HALO], "text-halo-width": STILL ? 1.5 : num("--map-halo"), "text-halo-blur": SOFT } });
  }
  async function makeMap() {
    // what the first map needs is asked for at once, side by side, not one after the other
    const geoP = fetch(DATA + layerOf("provinces").file).then((r) => r.json()), cropP = fetch(DATA + CROP.file).then((r) => r.json());
    if (!STILL) for (const group of ["depth", "water"]) repaint(imageUrl("country", group));
    const styleP = STILL ? Promise.resolve(STYLE) : fetch(STYLE).then((r) => r.json()).catch(() => null);
    const link = document.createElement("link"); link.rel = "stylesheet"; link.href = LIB_CSS;
    const cssReady = new Promise((res) => { link.onload = res; link.onerror = res; setTimeout(res, 5000); });
    document.head.appendChild(link);
    let lib;
    try { lib = await import(LIB); } catch (e) { return false; }
    await cssReady;
    const maplibregl = lib.default || lib;
    // the reader never moves the map: it changes only with the steps of the story. The values under the pointer still show
    let style = await styleP;
    if (!style) return false;
    if (!STILL) style = { ...style, "font-faces": FACES };
    map = new maplibregl.Map({ container: "map", style, bounds: PLACES.country, fitBoundsOptions: { padding: pad() },
      interactive: false, fadeDuration: STILL ? 0 : 300, canvasContextAttributes: { preserveDrawingBuffer: STILL },
      attributionControl: { compact: true, customAttribution: `Flood depth: JRC / Copernicus EMS global river flood maps ${M.versions.jrc_maps} · Population: GHSL · Cropland: ESA WorldCover · Boundaries: OCHA COD-AB · Satellite outline: Copernicus EMS (© European Union)` } });
    const ok = await new Promise((res) => { map.on("load", () => res(true)); map.on("error", () => {}); setTimeout(() => res(map.loaded()), 15000); });
    if (!ok) return false;
    document.querySelector(".maplibregl-ctrl-attrib.maplibregl-compact-show")?.classList.remove("maplibregl-compact-show");
    document.querySelector(".maplibregl-ctrl-attrib")?.removeAttribute("open");
    fitZoom = map.cameraForBounds(PLACES.country, { padding: pad() }).zoom;
    const before = (map.getStyle().layers.find((l) => l.type === "symbol") || {}).id;
    const [geo] = await Promise.all([geoP, loadPeople()]);
    restyleBasemap(geo, before);
    // model depth and permanent water: country, the country less the Chókwè box (frame), Chókwè at 90 m
    const URLS = { "water-country": imageUrl("country", "water"), "water-frame": frameUrl("water"), "water-chokwe": imageUrl("chokwe", "water"), population: DATA + layer("population").file,
      "depth-country": imageUrl("country", "depth"), "depth-frame": frameUrl("depth"), "depth-chokwe": imageUrl("chokwe", "depth"), extent: DATA + layer("extent").files[String(state.rp)],
      "observed-2026": DATA + layer("observed-2026").file, satellite: DATA + SAT.image.file };
    for (const id of ["rice-screen-country", "rice-screen-chokwe", "hotspot-chokwe", ...HOT.map((p) => `hotspot-${p.rank}`)]) URLS[id] = DATA + layer(id).file;
    for (const p of HOT) URLS[`hotspot-${p.rank}-frame`] = DATA + layer(`hotspot-${p.rank}`).frame_file;
    for (const id of Object.keys(URLS)) FILES[id] = [URLS[id], null, /^(depth|hotspot).*frame$/.test(id) ? PALE : PAINT];
    const now = STILL ? Object.keys(URLS) : SHOW[COVER[0]](); // the stills take every picture now; the page the cover's first map
    await Promise.all(Object.keys(URLS).map(async (id) => { URLS[id] = now.includes(id) ? await repaint(...fileOf(id)) : BLANK; if (now.includes(id)) loaded.add(id); }));
    const addWater = (view) => addImage(`water-${view}`, URLS[`water-${view}`], layerOf("water", view === "frame" ? "country" : view).coordinates, STILL ? 0.85 : 1, before);
    // the coarse 1 km cells round a detailed box recede, so the eye stays on the 90 m map inside it
    for (const view of ["country", "frame", "chokwe"]) addImage(`depth-${view}`, URLS[`depth-${view}`],layerOf("depth", view === "frame" ? "country" : view).coordinates, view === "frame" && STILL ? 0.45 : 1, before);
    const pop = layer("population");
    addImage("population", URLS.population, pop.coordinates, 1, before);
    const ext = layer("extent");
    addImage("extent", URLS.extent, ext.coordinates, STILL ? ext.opacity : 0.75, before);
    for (const view of ["country", "frame", "chokwe"]) addWater(view);
    // people per km² in the 1 km squares the flood reaches: the two images, on one grid, put together
    addImage("population-flooded", STILL ? await repaint(DATA + pop.file, DATA + ext.files[String(RP.default)]) : BLANK, pop.coordinates, 1, before);
    for (const id of ["rice-screen-country", "rice-screen-chokwe", "hotspot-chokwe", "observed-2026"]) {
      const l = layer(id); addImage(id, URLS[id],l.coordinates, id === "observed-2026" ? 1 : 0.95, before);
    }
    for (const p of HOT) {
      const l = layer(`hotspot-${p.rank}`);
      addImage(`hotspot-${p.rank}-frame`, URLS[`hotspot-${p.rank}-frame`], layerOf("depth", "country").coordinates, STILL ? 0.45 : 1, before);
      addImage(`hotspot-${p.rank}`, URLS[`hotspot-${p.rank}`], l.coordinates, 0.95, before);
    }
    addImage("satellite", URLS.satellite,SAT.image.coordinates, 0.95, before);
    // a layer of the story: hidden until a step shows it
    const add = (def, kind, opacity, under) => {
      map.addLayer({ ...def, layout: { ...(def.layout || {}), visibility: "none" } }, under);
      OPACITY[def.id] = opacity; KIND[def.id] = kind;
    };
    const crop = await cropP;
    map.addSource("crop-squares", { type: "geojson", data: { type: "FeatureCollection", features: crop.features.map(square) } });
    add({ id: "crop-squares", type: "fill", source: "crop-squares",
      paint: { "fill-color": shade("ha", CROP_EDGES, CROP_TOKENS), "fill-opacity": 0.9, "fill-outline-color": css("--cell-line") } }, "fill", 0.9, before);
    // provinces: shading, outlines (always), the province picked
    map.addSource("provinces", { type: "geojson", data: geo });
    const fill = ["match", ["get", "name"]];
    for (const r of PV.ranked) fill.push(r.name, css(PV.tokens[r.class]));
    fill.push("rgba(0,0,0,0)");
    add({ id: "provinces-fill", type: "fill", source: "provinces", filter: ["==", ["get", "kind"], "outline"], paint: { "fill-color": fill, "fill-opacity": 1 } }, "fill", 1, before);
    map.addLayer({ id: "provinces", type: "line", source: "provinces", filter: ["==", ["get", "kind"], "outline"],
      paint: { "line-color": css("--border-province"), "line-width": 0.6, "line-opacity": 0.9 } }, before);
    add({ id: "province-pick", type: "line", source: "provinces", filter: ["==", ["get", "name"], ""], paint: { "line-color": css("--ink"), "line-width": 3 } }, "line", 1);
    // marks whose area grows with the value, scaled with zoom; k shrinks them where the country is drawn smaller than on a
    // desktop screen, so they cover the same share of the land everywhere
    const [cb0, cb1] = PLACES.country.map((c) => map.project(c));
    const k = Math.min(1, Math.abs(cb0.y - cb1.y) / 780) ** 0.75;
    const at = (f, prop, min) => ["max", min, ["*", f * k, ["sqrt", ["get", prop]]]];
    const scaled = (factor, prop, min) => ["interpolate", ["linear"], ["zoom"],
      fitZoom - 4, at(factor / 16, prop, min), fitZoom, at(factor, prop, min), fitZoom + 2, at(factor * 2.4, prop, min), fitZoom + 8, at(factor * 4, prop, min)];
    // the circles of people: only for the stills of the illustrated article, whose words describe circles
    if (STILL) {
      map.addSource("people-cells", { type: "geojson", data: DATA + peopleAt(state.rp).file });
      add({ id: "people-cells", type: "circle", source: "people-cells", layout: { "circle-sort-key": ["-", ["get", "people"]] },
        paint: { "circle-radius": scaled(S.people.circle_factor, "people", S.people.min_radius_px), "circle-color": css(S.people.colour), "circle-opacity": 0.82, "circle-stroke-color": "#ffffff", "circle-stroke-width": 1 } }, "circle", 0.82);
    }
    {
      const n = 64, c = document.createElement("canvas"); c.width = c.height = n;
      const g = c.getContext("2d"); g.fillStyle = "#ffffff"; g.fillRect(0, 0, n, n); g.fillStyle = css(CROP.colour); g.fillRect(3, 3, n - 6, n - 6);
      map.addImage("crop-square", g.getImageData(0, 0, n, n));
      map.addSource("crop-cells", { type: "geojson", data: DATA + CROP.file });
      add({ id: "crop-cells", type: "symbol", source: "crop-cells", layout: { "icon-image": "crop-square",
        "icon-size": scaled(CROP.square_factor / n, "ha", 3 / n), "icon-allow-overlap": true, "icon-ignore-placement": true, "symbol-sort-key": ["-", ["get", "ha"]] } }, "icon", 0.92, "town-dots");
    }
    const cov = layer("coverage-2026");
    map.addSource("coverage-2026", { type: "geojson", data: DATA + cov.file });
    add({ id: "coverage-2026", type: "line", source: "coverage-2026", paint: { "line-color": css(cov.colour), "line-width": 1.5, "line-dasharray": [3, 2] } }, "line", 1);
    // the data's own numbers written on the map: the three places by people, every province's count, the three squares
    // with most cropland; text from meta.json and the cells files, never typed
    {
      const note = (id, data, colour, extra = {}) => {
        map.addSource(id, { type: "geojson", data });
        add({ id, type: "symbol", source: id, layout: { "text-field": ["get", "t"], "text-font": FONT.bold, "text-size": STILL ? 13 : num("--map-name"),
          "text-anchor": "left", "text-offset": [1.4, 0], "text-justify": "left", "text-allow-overlap": true, "text-ignore-placement": true, ...extra },
          paint: { "text-color": colour, "text-halo-color": css("--halo"), "text-halo-width": STILL ? 2 : 1.5, "text-halo-blur": STILL ? 0 : 1 } }, "text", 1);
      };
      if (STILL) {
        note("people-notes", PEOPLE[state.rp], ["match", ["get", "sea"], 1, css("--name-sea"), css("--name")], { "text-anchor": ["get", "a"], "text-offset": ["get", "o"], "text-justify": "auto" });
        map.setPaintProperty("people-notes", "text-halo-color", ["match", ["get", "sea"], 1, css("--sea"), css("--halo")]);
      }
      const ranked = Object.fromEntries(PV.ranked.map((r) => [r.name, r]));
      note("province-counts", { type: "FeatureCollection", features: geo.features.filter((f) => f.properties.kind === "label" && ranked[f.properties.name])
        .map((f) => point(...f.geometry.coordinates, { name: f.properties.name, t: `${f.properties.name}\n${int(ranked[f.properties.name].people)}` })) }, css("--ink"),
        { "text-anchor": "center", "text-offset": [0, 0], "text-justify": "center", "text-size": STILL ? 12.5 : num("--map-name"), "text-allow-overlap": false, "text-ignore-placement": false });
      if (!STILL) { // light words on the dark provinces, dark ones on the lightest class; the halo is the province's own colour
        const CITY = "Cidade de Maputo"; // too small for its name, which runs over the sea: light, with the sea's halo
        const light = PV.ranked.filter((r) => r.class > 0 || r.name === CITY).map((r) => r.name);
        map.setPaintProperty("province-counts", "text-color", ["case", ["in", ["get", "name"], ["literal", light]], "#ffffff", css("--ink")]);
        map.setPaintProperty("province-counts", "text-halo-color", ["match", ["get", "name"], ...PV.ranked.filter((r) => r.name !== CITY).flatMap((r) => [r.name, css(PV.tokens[r.class])]), css("--sea")]);
      }
      const top = [...crop.features].sort((a, b) => b.properties.ha - a.properties.ha).slice(0, 3);
      note("crop-notes", { type: "FeatureCollection", features: top.map((f) => point(...f.geometry.coordinates, { t: `${int(f.properties.ha)} ha` })) }, css("--ink"));
    }
    const b = L.views.chokwe.bounds;
    map.addSource("chokwe-box", { type: "geojson", data: { type: "Feature", properties: {}, geometry: { type: "LineString",
      coordinates: [[b[0], b[1]], [b[2], b[1]], [b[2], b[3]], [b[0], b[3]], [b[0], b[1]]] } } });
    add({ id: "chokwe-box", type: "line", source: "chokwe-box", paint: { "line-color": css("--ink"), "line-width": 1.5, "line-dasharray": [3, 2] } }, "line", 1);
    // rings and their names, on top of everything
    map.addSource("rings", { type: "geojson", data: RINGS });
    for (const kind of ["chokwe", "place"]) {
      add({ id: `ring-${kind}`, type: "line", source: "rings", filter: ["all", ["==", ["get", "kind"], kind], ["!", ["has", "label"]]],
        paint: { "line-color": css("--ink"), "line-width": 2 } }, "line", 1);
      add({ id: `ring-${kind}-label`, type: "symbol", source: "rings", filter: ["all", ["==", ["get", "kind"], kind], ["has", "label"]],
        layout: { "text-field": ["get", "name"], "text-font": FONT.bold, "text-size": STILL ? 15 : num("--map-place"), "text-anchor": "bottom", "text-offset": [0, -0.3],
          "text-allow-overlap": true, "text-ignore-placement": true },
        paint: { "text-color": css("--name"), "text-halo-color": css("--halo"), "text-halo-width": STILL ? 2 : 1.5, "text-halo-blur": STILL ? 0 : 1 } }, "text", 1);
    }
    // the value of the square or the province under the pointer (or the finger); the same numbers are in the panel's tables
    // or written on the map for the largest
    if (!STILL) {
      const tip = new maplibregl.Popup({ closeButton: false, closeOnClick: false, offset: 10, maxWidth: "240px" });
      const provincePeople = Object.fromEntries(PV.ranked.map((r) => [r.name, r.people]));
      const READ = {
        "crop-squares": (p) => [`${int(p.ha)} ha`, "of cropland on flooded land in this square"],
        "provinces-fill": (p) => (provincePeople[p.name] == null ? null : [int(provincePeople[p.name]), `people on flooded land in ${p.name}`]),
      };
      const read = (e) => {
        const ids = Object.keys(READ).filter((id) => state.visible.includes(id));
        const f = ids.length && map.queryRenderedFeatures(e.point, { layers: ids })[0], t = f && READ[f.layer.id](f.properties);
        map.getCanvas().style.cursor = t ? "pointer" : "";
        if (!t) { tip.remove(); return; }
        const el = document.createElement("div"), b = document.createElement("b"); b.textContent = t[0]; el.append(b, t[1]);
        tip.setLngLat(e.lngLat).setDOMContent(el).addTo(map);
      };
      map.on("mousemove", read); map.on("click", read); map.on("mouseout", () => tip.remove());
      hideTip = () => tip.remove();
    }
    return true;
  }

  // what each data-layer shows
  const SHOW = {
    project: () => ["ring-chokwe", "ring-chokwe-label"],
    "project-extent": () => ["extent", "ring-chokwe", "ring-chokwe-label"],
    coast: () => ["extent"],
    places: () => [...(STILL ? ["population", "extent"] : ["extent", "population-flooded"]), "ring-place", "ring-place-label"],
    observed: () => ["observed-2026", "coverage-2026"],
    population: () => ["population"],
    depth: () => ["depth-country", "water-country"],
    people: () => (STILL ? ["population", "extent", "people-cells", ...(state.rp === RP.default ? ["people-notes"] : [])] : ["extent", "population-flooded"]), // the story: the 1 km heat map, cut to the flood of the step
    provinces: () => ["provinces-fill", "province-counts", ...(state.province ? ["province-pick"] : [])],
    hotspot: () => (state.place === "chokwe" ? ["depth-frame", "water-frame", "hotspot-chokwe", "chokwe-box"] : [`${state.place}-frame`, state.place]),
    crop: () => (STILL ? ["extent", "crop-cells", "crop-notes"] : ["extent", "crop-squares"]),
    screen: () => ["extent", "rice-screen-country"],
    "screen-chokwe": () => ["rice-screen-chokwe", "chokwe-box"],
    "screen-observed": () => ["rice-screen-chokwe", "observed-2026", "coverage-2026"],
    grow: () => [...L.periods.filter((rp) => rp <= state.rp).map((rp) => `grow-${rp}`).filter((id) => map?.getLayer(id)), "water-chokwe", "chokwe-box"],
    satellite: () => ["satellite", "water-chokwe", "chokwe-box"],
  };
  // the map's title and key, on the map: [title, line under it, key rows]
  const sw = (token, cls = "") => `<span class="sw ${cls}" style="--sw:var(${esc(token)})"></span>`;
  const row = (swatch, label) => `<li>${swatch}<span>${esc(label)}</span></li>`;
  const ramp = (tokens, from, to, name = "") => `<li class="ramp">${name ? `<span>${esc(name)}</span>` : ""}<span class="swatches">${tokens.map((t) => sw(t)).join("")}</span><span class="ends"><span>${esc(from)}</span><span>${esc(to)}</span></span></li>`;
  const rampOf = (classes, name) => ramp(classes.map((c) => c.token), classes[0].label, classes[classes.length - 1].label, name);
  const legendOf = (group, view) => layerOf(group, view).legend.classes;
  const FLOOD = () => row(sw("--c0", "faint"), "Land the flood reaches");
  const WATER = () => row(sw("--sea"), "Permanent water");
  const once = () => (small() ? `Once in ${state.rp} years` : `A flood that comes once in ${state.rp} years`);
  const over = () => (small() ? "or more" : "and over");
  const LEGEND = {
    project: () => ["Mozambique", "", row(`<span class="sw ring"></span>`, "The area of the detailed model")],
    "project-extent": () => ["River floods", once(), FLOOD() + row(`<span class="sw ring"></span>`, "The area of the detailed model")],
    coast: () => ["The coast around Beira", `River floods, ${once().toLowerCase()}`, FLOOD() + WATER()],
    places: () => [started() || STILL || COVER[coverAt] !== "places" ? "People where the flood reaches" : "Three places with many people on flooded land", once(), rampOf(S.population.legend.classes, "People per km², in squares of about 1 km") + FLOOD() + WATER()],
    observed: () => ["Water seen by satellite", E26 ? day(E26.date) : "", row(sw("--obs", "obs"), "Water") + row(`<span class="sw edge"></span>`, "Edge of the image")],
    population: () => [S.population.legend.title, "", rampOf(S.population.legend.classes)],
    depth: () => ["Flood depth", once(), rampOf(legendOf("depth", "country")) + WATER()],
    grow: () => ["Flood depth", once(), rampOf(legendOf("depth", "chokwe")) + WATER()],
    people: () => LEGEND.places(),
    provinces: () => ["People on flooded land", once(), ramp(PV.tokens, PV.labels[0], PV.labels[PV.labels.length - 1].replace("and over", over()),"People in each province")],
    hotspot: () => ["People and flood depth", once(), rampOf(S.hotspots.legend.people, started() || STILL ? "People per km² on flooded land" : "People per km²") + rampOf(S.hotspots.legend.depth, started() || STILL ? "Flood depth where few people live" : "Flood depth") + WATER()],
    crop: () => ["Cropland on flooded land", once(), ramp(CROP_TOKENS, `under ${int(CROP_EDGES[0])}`, `${int(CROP_EDGES[CROP_EDGES.length - 1])} ${over()}`, "Hectares in each square") + FLOOD()],
    screen: () => ["Cropland under deep water", once(), rampOf(layer("rice-screen-country").legend.classes, "In each 1 km square") + FLOOD()],
    "screen-chokwe": () => ["Cropland under deep water", once(), rampOf(layer("rice-screen-chokwe").legend.classes, "Share of the land that is cropland")],
    "screen-observed": () => ["Fields and the 2026 flood", "", rampOf(layer("rice-screen-chokwe").legend.classes, "Cropland under deep water, by share of the land") + row(sw("--obs", "obs"), `Water seen on ${E26 ? day(E26.date) : ""}`) + row(`<span class="sw edge"></span>`, "Edge of the image")],
    satellite: () => ["Map against satellite", `Once in ${SAT.period} years, and ${day(SAT.acquired)}`, SAT.image.legend.map((x, i) => row(sw(x.token), started() || STILL ? x.label : ["Water on both", "Only the satellite", "Only the map"][i])).join("")],
  };
  let shownRp = null;
  // the cover is alive: it shows the maps of the story in turn, each melting slowly into the next. The country stays whole;
  // so it shows the maps of the whole country; those of Chókwè alone wait for their step
  const COVER = ["depth", "people", "provinces", "crop", "population", "places", "screen", "project-extent"];
  // the key changes with the map; on the cover as softly as the map does
  let keyShown = "", keyWait = 0;
  function showKey(html, soft) {
    if (html === keyShown) return;
    keyShown = html; clearTimeout(keyWait);
    const set = () => { $("legend").innerHTML = html; $("legend").classList.remove("out"); };
    if (!soft) return set();
    $("legend").classList.add("out"); keyWait = setTimeout(set, COVER_FADE_MS / 2);
  }
  const COVER_MS = num("--cover-hold");
  let coverAt = 0, coverHeld = false;
  const FADE_MS = num("--fade"), COVER_FADE_MS = num("--cover-fade"), FLY_MS = num("--fly"), reduced = matchMedia("(prefers-reduced-motion: reduce)"), fading = {};
  function started() { return document.body.classList.contains("started"); }
  function paint() {
    const cover = !started() && !STILL;
    const kind = cover ? COVER[coverAt] : SHOW[state.layer] ? state.layer : "depth";
    const [title, sub, rows] = LEGEND[kind]();
    showKey(`<p class="title">${esc(title)}</p>${sub ? `<p class="sub">${esc(sub)}</p>` : ""}<ul>${rows}</ul>`, cover && document.body.dataset.map);
    state.visible = SHOW[kind]();
    if (!STILL && state.visible.includes("extent")) state.visible.push("water-country"); // lakes stay water, not flood
    if (stillOnly) state.visible = state.visible.filter((id) => stillOnly.includes(id));
    if (!map || !map.getSource("rings")) return;
    if (shownRp !== state.rp && kind !== "grow") { // that step has a layer of its own for every return period; one not loaded yet takes it when it loads
      for (const id of ["depth-country", "depth-chokwe", "depth-frame", "extent", ...(STILL ? [] : ["population-flooded"])]) if (STILL || loaded.has(id)) setPainted(id, ...fileOf(id));
      if (STILL) {
        map.getSource("people-notes").setData(PEOPLE[state.rp]);
        map.getSource("people-cells").setData(DATA + peopleAt(state.rp).file);
      }
      shownRp = state.rp;
    }
    if (!STILL) want(state.visible);
    if (kind === "grow") whenLoaded(); // the growing flood, now if it has not started
    map.setFilter("province-pick", ["==", ["get", "name"], state.province || ""]);
    // a chapter that writes its own names makes room: the names it repeats step aside
    const hideNames = { provinces: OWN_LABELS, people: ["province-names"], crop: ["province-names"], places: ["province-names"], project: ["province-names"], "project-extent": ["province-names"] }[kind] || [];
    const phoneRing = narrow() && kind.startsWith("project") ? ["Inhambane"] : []; // its name would run into the ring
    const hideTowns = { people: narrow() ? ["Quelimane", "Tete"] : ["Quelimane"], places: ["Quelimane"] }[!cover || kind === "places" ? kind : ""] || phoneRing;
    const tiny = innerWidth <= 360 && state.place === "country"; // the smallest phones: three towns, no rivers
    if (tiny) hideTowns.push("Lichinga", "Pemba", "Tete", "Quelimane", "Inhambane");
    // where the story frames and names its own places, the basemap's towns step aside
    for (const id of BASE_LABELS) if (map.getLayer(id)) for (const what of ["text", "icon"]) map.setPaintProperty(id, `${what}-opacity`, kind === "places" ? 0 : 1);
    for (const id of OWN_LABELS) map.setLayoutProperty(id, "visibility", hideNames.includes(id) || (id === "province-names" && (narrow() || !STILL)) ? "none" : "visible");
    map.setFilter("water-names", ["!", ["in", ["get", "name"], ["literal", tiny ? WATER_NAMES.map(([name]) => name) : cover && (innerWidth < 1200 || innerHeight < 500) ? ["Indian Ocean"] : []]]]); // the key is there
    for (const id of ["town-dots", "town-names"]) map.setFilter(id, ["!", ["in", ["get", "name"], ["literal", hideTowns]]]);
    const on = new Set(state.visible), quick = STILL || reduced.matches || !document.body.dataset.map, ms = started() ? FADE_MS : COVER_FADE_MS;
    for (const id of Object.keys(OPACITY)) {
      if (!map.getLayer(id)) continue;
      const visible = map.getLayoutProperty(id, "visibility") === "visible", prop = `${KIND[id]}-opacity`;
      clearTimeout(fading[id]);
      if (!STILL) map.setPaintProperty(id, `${prop}-transition`, { duration: quick ? 0 : ms, delay: 0 });
      if (on.has(id)) {
        if (!visible) map.setLayoutProperty(id, "visibility", "visible");
        map.setPaintProperty(id, prop, OPACITY[id]);
      } else if (visible) {
        if (!STILL) map.setPaintProperty(id, prop, 0);
        if (quick) map.setLayoutProperty(id, "visibility", "none");
        else fading[id] = setTimeout(() => map.setLayoutProperty(id, "visibility", "none"), ms + 40);
      }
    }
  }
  // the camera travels to the frame of the step; with reduced motion, or under the cover, it is simply there
  function moveTo(place, travel = false) {
    if (!started() && !STILL) place = "country";
    const cam = map && PLACES[place] && map.cameraForBounds(PLACES[place], { padding: pad() });
    if (!cam) return;
    if (travel && !STILL && !reduced.matches) map.flyTo({ ...cam, duration: FLY_MS, essential: false });
    else map.jumpTo(cam);
  }

  // ---------- chapters and steps: tabs along the top, Back and Next in the panel, the arrow keys ----------
  // a chapter is the run of steps whose kicker carries the same chapter number; its tab is named by data-tab or the kicker
  const STEPS = [...document.querySelectorAll("#steps .scrolly-step")];
  const CHAPTERS = [];
  for (const [i, st] of STEPS.entries()) {
    const [num, name] = (st.querySelector(".kicker")?.textContent || "").split(" · ");
    const last = CHAPTERS[CHAPTERS.length - 1];
    if (last && last.num === num) last.steps.push(i); else CHAPTERS.push({ num, name: st.dataset.tab || name || num, steps: [i] });
    if (!st.id) st.id = `step-${i}`;
  }
  const chapterOf = (i) => CHAPTERS.findIndex((c) => c.steps.includes(i));
  // under each name one bar per step of the chapter, lit as far as the reader has come
  $("tabs").innerHTML = CHAPTERS.map((c, k) => `<button type="button" data-k="${k}"><span>${esc(c.name)}</span><span class="marks" aria-hidden="true">${"<i></i>".repeat(c.steps.length)}</span></button>`).join("");
  $("tabs").onclick = (e) => { const b = e.target.closest("button"); if (b) { openMenu(false); goTo(CHAPTERS[Number(b.dataset.k)].steps[0]); } };
  // where the tabs do not fit the chapters are a small slideshow: the arrows flip them one at a time, a tap on the name
  // opens the list of all
  for (const [id, by] of [["chapter-prev", -1], ["chapter-next", 1]]) $(id).onclick = () => { openMenu(false); const c = CHAPTERS[chapterOf(current) + by]; if (c) goTo(c.steps[0]); };
  const openMenu = (open) => { $("chapters").classList.toggle("open", open); $("menu").setAttribute("aria-expanded", String(open)); };
  $("menu").onclick = () => openMenu($("menu").getAttribute("aria-expanded") !== "true");
  addEventListener("pointerdown", (e) => { if (!e.target.closest?.("#chapters")) openMenu(false); });
  // on phones the panel is a sheet as tall as its words, up to half the screen; the key and the map stay above it
  const fitSheet = () => { for (const [name, id] of [["--sheet", "panel"], ["--cover-strip", "hero-text"]]) document.body.style.setProperty(name, `${narrow() ? $(id).offsetHeight : 0}px`); };
  $("steps").addEventListener("toggle", () => { if (!narrow()) return; fitSheet(); moveTo(state.place, true); }, true);
  let current = -1;  function goTo(i) {
    i = Math.max(0, Math.min(STEPS.length - 1, i));
    if (i === current) return;
    current = i;
    const el = STEPS[i], k = chapterOf(i), c = CHAPTERS[k], n = c.steps.indexOf(i);
    for (const [j, st] of STEPS.entries()) { st.hidden = j !== i; st.classList.toggle("is-active", j === i); }
    for (const b of $("tabs").children) if (Number(b.dataset.k) === k) b.setAttribute("aria-current", "step"); else b.removeAttribute("aria-current");
    for (const [j, m] of [...$("tabs").querySelectorAll("i")].entries()) m.classList.toggle("on", j <= i);
    $("menu-name").textContent = c.name; $("menu-count").textContent = `${k + 1} of ${CHAPTERS.length}`;
    $("menu-marks").innerHTML = CHAPTERS.map((_, j) => `<i${j <= k ? ' class="on"' : ""}></i>`).join("");
    $("chapter-prev").disabled = k === 0; $("chapter-next").disabled = k === CHAPTERS.length - 1;
    $("count").textContent = c.steps.length > 1 ? `${n + 1} of ${c.steps.length}` : "";
    $("next").textContent = i === STEPS.length - 1 ? "Start again" : "Next";
    $("steps").scrollTop = 0; hideTip();
    if (started()) history.replaceState(null, "", `#${el.id}`);
    const place = el.dataset.place || "country", moved = place !== state.place || i === 0;
    Object.assign(state, { rp: rpOf(el.dataset.rp || "default"), layer: el.dataset.layer || null, place });
    growStop(); bars(); growBar(); paint(); fitSheet();
    if (state.layer === "grow" && started() && !reduced.matches && !STILL) growFrom(0, FLY_MS + num("--grow"));
    if (moved || narrow()) moveTo(place, started());
    document.body.dataset.step = String(i);
  }
  // the cover lies over the viewer until the reader starts (or arrives with a step in the address)
  function setStarted(on) {
    document.body.classList.toggle("started", on); $("viewer").inert = !on && !STILL;
    if (!on) { history.replaceState(null, "", location.pathname + location.search); $("start").focus({ preventScroll: true }); }
    growStop(); openMenu(false);
    $("legend").setAttribute("aria-live", on ? "polite" : "off");
    // the cover shows the flood of the default period; a step that is opened again starts as it did the first time
    if (on) { const i = Math.max(0, current); current = -1; goTo(i); } else state.rp = RP.default;
    if (map) { paint(); moveTo(state.place, true); }
  }
  $("start").onclick = () => { setStarted(true); history.replaceState(null, "", `#${STEPS[Math.max(0, current)].id}`); $("steps").focus({ preventScroll: true }); };
  $("home").onclick = () => setStarted(false);
  $("prev").onclick = () => (current <= 0 ? setStarted(false) : goTo(current - 1));
  $("next").onclick = () => goTo(current === STEPS.length - 1 ? 0 : current + 1);
  addEventListener("keydown", (e) => {
    if (e.altKey || e.ctrlKey || e.metaKey || !started() || e.target.closest("input, textarea, select, #map")) return;
    if (e.key === "ArrowRight") { e.preventDefault(); goTo(current + 1); }
    if (e.key === "ArrowLeft") { e.preventDefault(); goTo(current - 1); }
    if (e.key === "Escape" && $("menu").getAttribute("aria-expanded") === "true") { openMenu(false); $("menu").focus(); }
  });
  const first = Math.max(0, STEPS.findIndex((st) => `#${st.id}` === location.hash));
  if (location.hash === `#${STEPS[first].id}`) { document.body.classList.add("started"); $("legend").setAttribute("aria-live", "polite"); }
  $("viewer").inert = !started() && !STILL;

  provinceBars(); goTo(first);
  const ok = await makeMap();
  if (!ok) $("stage-msg").textContent = "The map could not be loaded: the map library or the background map did not answer. The story's text and figures work without it.";
  paint(); moveTo(state.place);
  // the cover clears once, over a finished map; then its layers take turns, until the reader starts
  // when all is drawn, or after --cover-wait at most while the relief still comes in; the stills wait for everything
  let revealed = false;
  if (ok && !STILL) setTimeout(() => map.fire("idle"), num("--cover-wait"));
  if (ok) map.on("idle", () => {
    if (revealed) return;
    revealed = true;
    document.body.dataset.map = "1";
    if (STILL) return;
    // the growing flood at Chókwè loads last, unless the reader gets there first
    const grow = () => { whenLoaded = () => {}; for (const rp of L.periods) repaint(DATA + layerOf("depth", "chokwe").files[String(rp)]).then((url) => {
      const id = `grow-${rp}`, above = L.periods.map((x) => `grow-${x}`).find((x) => L.periods.indexOf(Number(x.slice(5))) > L.periods.indexOf(rp) && map.getLayer(x));
      addImage(id, url, layerOf("depth", "chokwe").coordinates, 1, above || "water-chokwe");
      map.setPaintProperty(id, "raster-opacity", 0);
      if (state.layer === "grow" && started()) paint();
    }); };
    whenLoaded = grow;
    for (const id of Object.keys(OPACITY)) if (map.getLayer(id) && map.getLayoutProperty(id, "visibility") === "none") map.setPaintProperty(id, `${KIND[id]}-opacity`, 0);
    // the maps of the cover in their order, then the rest
    want(COVER.flatMap((k) => SHOW[k]()).concat(Object.keys(OPACITY)), false);
    // the cover moves on once the next map's pictures are there
    if (!reduced.matches) setInterval(() => {
      if (started() || document.hidden || coverHeld) return;
      const next = (coverAt + 1) % COVER.length, need = rastersOf(SHOW[COVER[next]]());
      if (need.length) return want(need);
      coverAt = next; paint();
    }, COVER_MS);
  });
  addEventListener("resize", () => { fitSheet(); if (!ok) return; map.resize(); map.getSource("town-names").setData(towns()); paint(); moveTo(state.place); });

  // ---------- ?still=1: one calm still per chapter for the illustrated article ----------
  // still({ only, labels, bounds, pad }) sets the map of the current step for a still: only = the step's layers to keep
  // (the rest are hidden); labels = a pattern of the basemap label layers to keep (for example "city|town"; "" keeps
  // none), and roads, railways and buildings are hidden; bounds = [w, s, e, n] or a place key; fit = a GeoJSON layer
  // of layers.json to frame instead; pad = padding in px.
  // Called by capture-stills.mjs with the options of each still (tools/mozambique-illustrated-capture.json).
  const ROADS = /road|highway|street|path|rail|tunnel|bridge|aeroway|transit|ferry|building/i;
  async function geoBounds(id) {
    const data = await fetch(DATA + layer(id).file).then((r) => r.json());
    const b = [180, 90, -180, -90];
    const walk = (c) => { if (typeof c[0] === "number") { b[0] = Math.min(b[0], c[0]); b[1] = Math.min(b[1], c[1]); b[2] = Math.max(b[2], c[0]); b[3] = Math.max(b[3], c[1]); } else c.forEach(walk); };
    for (const f of data.features || [data]) walk(f.geometry.coordinates);
    return box(b);
  }
  async function still(o = {}) {
    if (!STILL || !map) return false;
    stillOnly = o.only || null;
    if (o.pad != null) stillPad = typeof o.pad === "number" ? { top: o.pad, bottom: o.pad, left: o.pad, right: o.pad } : o.pad;
    const keep = o.labels == null ? null : new RegExp(o.labels || "^$", "i");
    for (const l of map.getStyle().layers) {
      if (OPACITY[l.id] || ["provinces", "province-pick"].includes(l.id) || l.type === "background") continue;
      const hide = ROADS.test(l.id) || (keep && l.type === "symbol" && !keep.test(l.id));
      map.setLayoutProperty(l.id, "visibility", hide ? "none" : "visible");
    }
    paint();
    const target = o.fit ? await geoBounds(o.fit) : o.bounds ? (typeof o.bounds === "string" ? PLACES[o.bounds] : box(o.bounds)) : PLACES[state.place];
    const cam = target && map.cameraForBounds(target, { padding: stillPad });
    if (cam) map.jumpTo(cam);
    return true;
  }
  if (STILL) $("stage-msg").insertAdjacentHTML("afterend", `<p class="still-credit">© OpenStreetMap contributors · OpenMapTiles · OpenFreeMap</p>`);

  window.__mozambiqueStory = { still, state,
    setRp: (rp) => { state.rp = rp; bars(); paint(); }, goPlace: (place) => { state.place = place; moveTo(place); },
    meta: M, layers: L, map: () => map, goTo, cover: (k) => { if (k != null) { coverHeld = true; coverAt = k % COVER.length; paint(); } return COVER.length; }, steps: STEPS, places: PLACES, managed: () => Object.keys(OPACITY) };
  document.body.dataset.ready = "1";
})();
