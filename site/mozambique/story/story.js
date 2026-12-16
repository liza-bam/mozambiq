// Mozambique river flood, story. Reads ../data/layers.json and ../data/meta.json (the map page's files, written by
// python -m flood_lab.page_mozambique) and types no number: every figure is a <span data-n="kind:which"> filled here.
// It computes only date text and bar heights. Steps carry data-rp ("min" | "default" | "max") and data-view
// ("country" | "chokwe"); scrolly.js says which step is active and this file sets the map to match.
// Fields from the 15 Dec 2026 redesign (land_km2, reference_area, crc, exposure, chokwe_land_km2, chokwe_events,
// story_hero) are read when the generator has written them and replaced by stand-ins or [P] otherwise.
"use strict";
// [Context, sourced later: ...] stand-ins (class "standin") show only with ?draft=1; story.css hides them otherwise
if (new URLSearchParams(location.search).get("draft") === "1") document.documentElement.classList.add("draft");
(async () => {
  const LIB = "https://cdn.jsdelivr.net/npm/maplibre-gl@6.16.0/dist/maplibre-gl.mjs";
  const LIB_CSS = "https://cdn.jsdelivr.net/npm/maplibre-gl@6.16.0/dist/maplibre-gl.css";
  const STYLE = "https://tiles.openfreemap.org/styles/positron";
  const DATA = "../data/";

  const $ = (id) => document.getElementById(id);
  const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
  const int = (v) => Number(v).toLocaleString("en-GB");
  const css = (name) => getComputedStyle(document.documentElement).getPropertyValue(name).trim();
  const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
  const day = (iso) => { const d = new Date(`${String(iso).slice(0, 10)}T00:00:00Z`); return `${d.getUTCDate()} ${MONTHS[d.getUTCMonth()]} ${d.getUTCFullYear()}`; };
  const list = (xs) => xs.length < 2 ? xs.join("") : `${xs.slice(0, -1).join(", ")} and ${xs[xs.length - 1]}`;
  const narrow = () => matchMedia("(max-width: 760px)").matches;

  let L, M;
  try {
    [L, M] = await Promise.all(["layers.json", "meta.json"].map((f) => fetch(DATA + f).then((r) => { if (!r.ok) throw new Error(f); return r.json(); })));
  } catch (e) {
    document.body.dataset.error = "data";
    $("disclaimer").textContent = `The story's data did not load (${e.message}). Run python -m flood_lab.page_mozambique.`;
    return;
  }
  const sources = new Map(L.sources.map((s) => [s.id, s]));
  const per = (rp) => M.computed.periods[String(rp)];
  const hasLand = L.periods.every((rp) => per(rp).land_km2 != null);
  const landOf = (rp) => (hasLand ? per(rp).land_km2 : per(rp).area_km2);
  const SAT = M.satellite || null;
  const RP = { min: L.periods[0], default: L.default_period, max: L.periods[L.periods.length - 1], sat: SAT ? SAT.period : L.default_period };
  const rpOf = (which) => RP[which] ?? Number(which);
  const chokweTitle = L.views.chokwe.title;
  const jrc = sources.get("jrc-flood-maps");
  const layerOf = (group, view) => L.layers.find((l) => l.group === group && (l.view == null || l.view === view));
  const state = { rp: RP.default, view: "country", layer: null };

  // ---------- numbers and text ----------
  for (const el of document.querySelectorAll("[data-n]")) {
    const [kind, which] = el.dataset.n.split(":");
    const rp = rpOf(which);
    el.textContent = kind === "rp" ? String(rp) : kind === "land" ? int(landOf(rp)) : "";
  }
  if (!hasLand) {
    for (const el of document.querySelectorAll(".land-missing")) el.hidden = false;
    for (const el of document.querySelectorAll(".land-word")) el.textContent = el.textContent.replace("land under water", "area with a flood depth").replace(/^land$/, "area, lakes and rivers included,");
  }
  $("disclaimer").textContent = M.disclaimer;

  // ---------- title card: the flood for every return period, in turn ----------
  // Plays on its own from the default period; stops for good, back on the default period (the figure beside it), on the
  // first pointer, key, wheel or scroll input; pauses off-screen and in a hidden tab. Under reduced motion it steps
  // without a fade and shows a Pause button. Without story_hero_files it shows one image and does not play.
  const hero = $("hero-img");
  const heroFiles = M.story_hero_files || null;
  const heroUrl = (rp) => (heroFiles ? DATA + heroFiles[String(rp)] : M.story_hero ? DATA + M.story_hero : DATA + layerOf("depth", "country").files[String(rp)]);
  if (!heroFiles && !M.story_hero) hero.classList.add("tinted");
  const heroState = { rp: RP.default, playing: false, stopped: !heroFiles, paused: false, onScreen: true };
  const reducedMotion = matchMedia("(prefers-reduced-motion: reduce)");
  const FRAME_MS = 1600;
  let heroTimer = null, heroFade = null;
  function showHero(rp) {
    heroState.rp = rp;
    hero.src = heroUrl(rp);
    hero.alt = `Mozambique with the once-in-${rp}-years river flood drawn in light blue`;
    $("hero-rp").innerHTML = `<b>Once in ${rp} years</b> · ${int(landOf(rp))} km² ${hasLand ? "of land under water" : "with a flood depth"}`;
  }
  function heroStep() {
    const next = L.periods[(L.periods.indexOf(heroState.rp) + 1) % L.periods.length];
    if (reducedMotion.matches) { showHero(next); return; }
    hero.classList.add("fading");
    clearTimeout(heroFade);
    heroFade = setTimeout(() => { showHero(next); hero.classList.remove("fading"); }, 250);
  }
  function heroRun() {
    const go = !heroState.stopped && !heroState.paused && heroState.onScreen && !document.hidden;
    if (go && !heroTimer) heroTimer = setInterval(heroStep, FRAME_MS);
    if (!go && heroTimer) { clearInterval(heroTimer); heroTimer = null; }
    heroState.playing = !!heroTimer;
  }
  const STOP_ON = ["pointerdown", "keydown", "wheel", "touchstart", "scroll"];
  function heroStop(e) {
    if (e && e.target && e.target.closest && e.target.closest("#hero-pause")) return;
    heroState.stopped = true; heroRun();
    clearTimeout(heroFade); hero.classList.remove("fading");
    if (heroState.rp !== RP.default) showHero(RP.default);
    $("hero-pause").hidden = true;
    for (const t of STOP_ON) removeEventListener(t, heroStop, { capture: true });
  }
  showHero(RP.default);
  if (heroFiles) {
    for (const rp of L.periods) new Image().src = heroUrl(rp);
    for (const t of STOP_ON) addEventListener(t, heroStop, { capture: true, passive: true });
    new IntersectionObserver((es) => { heroState.onScreen = es.some((x) => x.isIntersecting); heroRun(); }).observe(document.querySelector(".hero"));
    document.addEventListener("visibilitychange", heroRun);
    const pause = $("hero-pause");
    pause.hidden = !reducedMotion.matches;
    pause.onclick = () => { heroState.paused = !heroState.paused; pause.textContent = heroState.paused ? "Play" : "Pause"; pause.setAttribute("aria-pressed", String(heroState.paused)); heroRun(); };
    heroRun();
  }

  $("chokwe-title").textContent = `${chokweTitle}, on the Limpopo`;
  {
    const ev = Array.isArray(M.chokwe_events) && M.chokwe_events.length ? `The river flooded here in ${list(M.chokwe_events)}. ` : "";
    const c = per(RP.default).chokwe_land_km2;
    $("chokwe-text").innerHTML = `${esc(ev)}Here the map shows every 90 m pixel of the published map, not 1 km squares.`
      + (c != null ? ` Once in ${RP.default} years, <b>${int(c)} km²</b> of land in this box is under water.` : "")
      + ` <span class="standin">[Context, sourced later: who lives and farms here.]</span>`;
  }
  // chapter 4, second step: the published map against the satellite outline (stage M3)
  {
    const pct = (x) => `${Math.round(100 * x)}%`;
    if (SAT) {
      const s = SAT.scores, iv = SAT.intervals;
      $("sat-text").innerHTML = `On ${esc(day(SAT.acquired))}, ${esc(SAT.sensors.join(", "))} radar imaged the flood for the ${esc(SAT.service)}. `
        + `Along the stretch of the Limpopo it mapped (${pct(SAT.share_of_box)} of this box), the satellite saw <b>${int(SAT.observed_km2)} km²</b> under water.`;
      $("sat-match").innerHTML = `Of the ${L.periods.length} published maps, the flood that comes once in <b>${SAT.period}</b> years matches it best: it covers <b>${pct(s.hit_rate)}</b> of what the satellite saw flooded, `
        + `but also floods land the satellite saw dry, <b>${pct(s.false_alarm_ratio)}</b> of the map's flood there.`;
      const tiles = [
        [s.csi.toFixed(2), `agreement (critical success index; 95% range ${iv.csi.low.toFixed(2)}–${iv.csi.high.toFixed(2)})`],
        [SAT.terrain_fill.csi.toFixed(2), "agreement of a terrain-only guess, for comparison"],
        [pct(s.hit_rate), "of the satellite's flood is on the map"],
        [pct(s.false_alarm_ratio), "of the map's flood was seen dry"],
      ];
      $("sat-tiles").innerHTML = tiles.map(([n, k]) => `<li><span class="n">${esc(n)}</span><span class="k">${esc(k)}</span></li>`).join("");
      $("sat-legend").innerHTML = SAT.image.legend.map((x) => `<li><span class="sw" style="background:var(${esc(x.token)})"></span>${esc(x.label)}</li>`).join("");
      const sw = (id) => { const x = SAT.image.legend.find((l) => l.id === id); return x ? `<span class="sw inline" style="background:var(${esc(x.token)})" title="${esc(x.label)}"></span>` : ""; };
      $("sat-try").innerHTML = `<b>Try this:</b> follow the river and compare where the map missed water the satellite saw ${sw("miss")} with where it flooded land the satellite saw dry ${sw("false_alarm")}.`;
      $("sat-try").hidden = false;
    } else {
      $("sat-text").innerHTML = `<span class="placeholder">[P] The satellite comparison appears here once the page generator writes it.</span>`;
    }
  }
  // chapter 5 spreads the limitations over two steps, so that each card fits a phone screen
  {
    const li = (l) => `<li>${esc(l)}</li>`, half = Math.ceil(M.limitations.length / 2);
    $("limits").innerHTML = M.limitations.slice(0, half).map(li).join("");
    $("limits-more").innerHTML = M.limitations.slice(half).map(li).join("");
  }

  {
    const sdk = M.versions["crc-sdk (M1)"];
    $("crc-text").textContent = `Every flood depth in this story comes from the ${jrc.short} (${jrc.provider}). Climate Risk Commons reads them with the single call below, `
      + `and a second, independent reader of the published files returned the same depths.`;
    const more = `Reading the whole country through Climate Risk Commons is slow, so the maps and figures here are drawn from those same published files `
      + `by that independent reader, and generated from them and the stage records: none is typed by hand.`;
    $("crc-more").textContent = more;
    $("crc-try").innerHTML = M.crc
      ? `<b>Try this:</b> open “Show the code”: with crc-sdk ${esc(M.crc.sdk_version)} installed, the same call reads these maps for a box you choose.`
      : `<b>Try this:</b> open “Show the code” to see how the maps are read.`;
    const tiles = [["1", "call to crc-sdk"], [sdk, "crc-sdk version"]];
    if (M.crc) tiles.push([int(M.crc.matched_pixels), "pixels matched"], [day(M.crc.checked_on), "checked on"]);
    else tiles.push(["[P]", "pixels matched (from the check record)"], [day(M.built_at), "page data built"]);
    $("crc-tiles").innerHTML = tiles.map(([n, k]) => `<li><span class="n${n === "[P]" ? " p" : ""}">${esc(n)}</span><span class="k">${esc(k)}</span></li>`).join("");
    $("crc-code-body").innerHTML = M.crc
      ? `<pre><code>${esc(M.crc.call)}</code></pre><p class="fine">The call as it ran, written by the page generator.</p>`
      : `<p class="placeholder">[P] The exact call appears here once the page generator writes it from the code that ran.</p>`;
    const links = `Built with Climate Risk Commons · <a href="${esc(M.how_computed)}" target="_blank" rel="noopener">How computed ↗</a> · `
      + `<a href="${esc(M.generator)}" target="_blank" rel="noopener">The generator ↗</a> · <a href="../../flood/tests/">Test gallery</a>`;
    $("crc-links").innerHTML = links;
  }
  {
    const E = M.exposure || { status: "placeholder", stage: "M2", items: [
      { id: "people", label: "People" }, { id: "buildings", label: "Buildings" },
      { id: "cropland", label: "Cropland (ha)" }, { id: "infrastructure", label: "Infrastructure" }] };
    $("exposure").innerHTML = E.items.map((it) => {
      const v = it.values ? it.values[String(RP.default)] : undefined;
      if (v == null && it.note) return `<li title="${esc(it.note)}"><span class="n">–</span><span class="k">${esc(it.label)}: not computed</span></li>`;
      return `<li><span class="n${v == null ? " p" : ""}">${v == null ? "[P]" : int(v)}</span><span class="k">${esc(it.label)}</span></li>`;
    }).join("");
    // a one-line caption; the caveats and the notes of items not computed go into "Limits of these counts"
    const limits = [...(E.caveats || []), ...E.items.filter((it) => it.note).map((it) => it.note)];
    $("exposure-note").innerHTML = E.status === "placeholder"
      ? `Placeholders: these counts come with stage ${esc(E.stage)} of the study.`
      : `In water once in ${RP.default} years, from stage ${esc(E.stage)} of the study.`
        + (E.report ? ` Source: <a href="${esc(E.report)}" target="_blank" rel="noopener">how the counts were made ↗</a>` : "");
    $("exposure-caveats").innerHTML = limits.map((l) => `<li>${esc(l)}</li>`).join("");
    $("exposure-limits").hidden = E.status === "placeholder" || !limits.length;
  }
  // ---------- figure captions: definitions, period, what the figure does not show, source ----------
  {
    const caveat = (i) => (jrc.caveats && jrc.caveats[i]) || M.limitations[i] || "";
    const src = (s) => `${esc(s.title)}, ${esc(s.provider)}`;
    const how = `<a href="${esc(M.how_computed)}" target="_blank" rel="noopener">How computed ↗</a>`;
    const depth = layerOf("depth", "country").legend, water = layerOf("water", "country").legend;
    const classes = depth.classes.map((c) => `<span class="sw inline" style="background:var(${esc(c.token)})"></span>${esc(c.label)}`).join(", ");
    const waterKey = water.classes.map((c) => `<span class="sw inline" style="background:var(${esc(c.token)})"></span>${esc(water.title.toLowerCase())} (${esc(c.label)})`).join("");
    const period = (rp) => `A flood that comes once in ${rp} years on average has a 1 in ${rp} chance of being reached or exceeded in any year.`;
    const cap = (id, parts) => { const el = $(id); if (el) el.innerHTML = parts.filter(Boolean).map((p) => `<p>${p}</p>`).join(""); };
    cap("cap-country", [
      `<b>Map:</b> modelled river flood depth in the publisher's ${depth.classes.length} classes (${classes}), and ${waterKey}. Each square is about 1 km and shows the deepest water in it.`,
      period(RP.min) + " Each card names its return period.",
      `<b>Not shown:</b> ${esc(caveat(0))} ${esc(caveat(1))}`,
      `<b>Source:</b> ${src(jrc)}. ${how}`,
    ]);
    cap("cap-chart", [
      `<b>Chart:</b> ${hasLand ? "land under water, permanent lakes and rivers left out" : "area with a flood depth, permanent lakes and rivers included"}, in km², for the whole country, one bar per return period.`,
      period(RP.default),
      `<b>Not shown:</b> how deep the water is, or where it is: the map shows that.`,
      `<b>Source:</b> ${src(jrc)}; areas from stage ${esc(M.record.id.toUpperCase())} of this study. ${how}`,
    ]);
    cap("cap-chokwe", [
      `<b>Map:</b> inside the dashed box, every 90 m pixel of the published map; outside it, squares of about 1 km showing the deepest water in each. Depth classes as in chapter 2.`,
      period(RP.default),
      `<b>Not shown:</b> ${esc(caveat(0))}`,
      `<b>Source:</b> ${src(jrc)}. ${how}`,
    ]);
    if (SAT) cap("cap-satellite", [
      `<b>Map:</b> the published map for a flood that comes once in ${SAT.period} years, scored against the satellite's flood outline of ${esc(day(SAT.acquired))}, over the part of the box the satellite mapped. `
        + `Agreement (critical success index) is the share of pixels flooded on both among those flooded on either; 1 is perfect agreement.`,
      `<b>Not shown:</b> water that had drained before the image was taken: it was taken a few days after the river's peak.`,
      `<b>Source:</b> <a href="${esc(SAT.product_url)}" target="_blank" rel="noopener">${esc(SAT.service)}, product ${esc(SAT.product)} ↗</a>; ${src(jrc)}; `
        + `<a href="${esc(SAT.report)}" target="_blank" rel="noopener">how it was scored ↗</a>.`,
    ]);
    cap("cap-limits", [
      `<b>Map behind:</b> the flood that comes once in ${RP.default} years, for the whole country, as in chapter 2.`,
      `<b>Source:</b> ${src(jrc)}. Licence: ${esc(jrc.licence)}. ${how}`,
    ]);
    cap("cap-crc", [
      `<b>Figures:</b> ${M.crc ? `the pixels of a test box (${M.crc.box.join(", ")}, degrees west, south, east, north) that crc-sdk returned and that matched ${esc(M.crc.compared_with)}, and the day of the check.` : "the check's figures appear once the page generator writes them."}`,
      `<b>Not shown:</b> a check of the whole country through Climate Risk Commons: the country figures come from the independent reader.`,
      `<b>Source:</b> stage ${esc(M.record.id.toUpperCase())} record of this study. ${how}`,
    ]);
  }
  $("sources").innerHTML = [...new Set(L.layers.map((l) => l.source_id))].map((id) => {
    const s = sources.get(id);
    return `<li>${esc(s.title)}, ${esc(s.provider)}. <span class="meta">Data added ${day(s.added)}. Licence: ${esc(s.licence)}.</span> `
      + `<span class="status">${esc(s.status === "draft" ? "Draft" : s.status)}</span></li>`;
  }).join("");
  $("foot").innerHTML = `Built ${esc(M.built_at.slice(0, 10))} from the stage ${esc(M.record.id.toUpperCase())} check. `
    + `<a href="../">Flood map</a> · <a href="${esc(M.how_computed)}" target="_blank" rel="noopener">How computed ↗</a>`;

  // "Read the chart values": the chart's numbers as a table, from meta.json
  $("bars-table").innerHTML = `<table><thead><tr><th scope="col">Once in … years</th><th scope="col">${hasLand ? "Land under water, km²" : "Area with a flood depth, km²"}</th>`
    + `${hasLand ? `<th scope="col">With permanent water, km²</th>` : ""}</tr></thead><tbody>`
    + L.periods.map((rp) => `<tr><th scope="row">${rp}</th><td>${int(landOf(rp))}</td>${hasLand ? `<td>${int(per(rp).area_km2)}</td>` : ""}</tr>`).join("")
    + `</tbody></table>`;
  // captions are open on wide screens and folded on phones, where a card must stay under 75% of the screen
  if (!narrow()) for (const d of document.querySelectorAll("details.caption")) d.open = true;

  // ---------- return-period bars (chapter 3) ----------
  function bars() {
    const max = Math.max(...L.periods.map(landOf));
    $("bars").innerHTML = L.periods.map((rp) => {
      const v = landOf(rp), h = Math.max(2, Math.round((v / max) * 86));
      return `<button type="button" data-rp="${rp}" aria-pressed="${state.rp === rp}" aria-label="Once in ${rp} years: ${int(v)} km²">`
        + `<span class="v">${int(v)}</span><span class="bar" style="height:${h}px"></span><span class="t">${rp}</span></button>`;
    }).join("");
  }
  $("bars").onclick = (e) => { const b = e.target.closest("button"); if (b) { state.rp = Number(b.dataset.rp); bars(); paint(); } };

  // ---------- map ----------
  let map = null, stage = null;
  const pad = () => {
    if (narrow()) return { top: 48, left: 16, right: 16, bottom: Math.round(innerHeight * 0.5) };
    const card = Math.min(560, innerWidth * 0.4);
    return { top: 48, bottom: 32, right: 64, left: Math.round(innerWidth * 0.06 + card + 32) };
  };
  const bbox = (v) => { const b = L.views[v].bounds; return [[b[0], b[1]], [b[2], b[3]]]; };
  const imageUrl = (view, group) => { const l = layerOf(group, view); return DATA + (l.files ? l.files[String(state.rp)] : l.file); };
  // the country images with the Chókwè box cut out, drawn around the 90 m images
  const frameUrl = (group) => { const l = layerOf(group, "country"); return DATA + (l.frame_files ? l.frame_files[String(state.rp)] : l.frame_file); };
  const hasFrame = (group) => { const l = layerOf(group, "country"); return !!(l.frame_files || l.frame_file); };
  async function makeMap() {
    const link = document.createElement("link"); link.rel = "stylesheet"; link.href = LIB_CSS;
    const cssReady = new Promise((res) => { link.onload = res; link.onerror = res; setTimeout(res, 5000); });
    document.head.appendChild(link);
    let lib;
    try { lib = await import(LIB); } catch (e) { return false; }
    await cssReady;
    const maplibregl = lib.default || lib;
    map = new maplibregl.Map({ container: "map", style: STYLE, bounds: bbox("country"), fitBoundsOptions: { padding: pad() },
      scrollZoom: false, dragRotate: false, cooperativeGestures: true,
      attributionControl: { compact: true, customAttribution: `Flood depth: JRC / Copernicus EMS global river flood maps ${M.versions.jrc_maps} · Boundaries: OCHA COD-AB${SAT ? " · Satellite outline: Copernicus EMS (© European Union)" : ""}` } });
    map.addControl(new maplibregl.NavigationControl({ showCompass: false }), "top-right");
    const ok = await new Promise((res) => { map.on("load", () => res(true)); map.on("error", () => {}); setTimeout(() => res(map.loaded()), 15000); });
    if (!ok) return false;
    document.querySelector(".maplibregl-ctrl-attrib.maplibregl-compact-show")?.classList.remove("maplibregl-compact-show");
    const before = (map.getStyle().layers.find((l) => l.type === "symbol") || {}).id;
    for (const view of ["country", "frame", "chokwe"]) for (const group of ["depth", "water"]) {
      if (view === "frame" && !hasFrame(group)) continue;
      const l = layerOf(group, view === "frame" ? "country" : view), id = `${group}-${view}`;
      map.addSource(id, { type: "image", url: view === "frame" ? frameUrl(group) : imageUrl(view, group), coordinates: l.coordinates });
      map.addLayer({ id, type: "raster", source: id, layout: { visibility: "none" },
        paint: { "raster-resampling": "nearest", "raster-fade-duration": 300, "raster-opacity": group === "depth" ? 0.9 : 0.85 } }, before);
    }
    if (SAT) {
      map.addSource("satellite", { type: "image", url: DATA + SAT.image.file, coordinates: SAT.image.coordinates });
      map.addLayer({ id: "satellite", type: "raster", source: "satellite", layout: { visibility: "none" },
        paint: { "raster-resampling": "nearest", "raster-fade-duration": 300, "raster-opacity": 0.95 } }, before);
    }
    const geo = await fetch(DATA + layerOf("provinces").file).then((r) => r.json());
    map.addSource("provinces", { type: "geojson", data: geo });
    map.addLayer({ id: "provinces", type: "line", source: "provinces", filter: ["==", ["get", "kind"], "outline"],
      paint: { "line-color": css("--ink-2"), "line-width": 1, "line-opacity": 0.6 } }, before);
    const b = L.views.chokwe.bounds;
    map.addSource("chokwe-box", { type: "geojson", data: { type: "Feature", properties: {}, geometry: { type: "LineString",
      coordinates: [[b[0], b[1]], [b[2], b[1]], [b[2], b[3]], [b[0], b[3]], [b[0], b[1]]] } } });
    map.addLayer({ id: "chokwe-box", type: "line", source: "chokwe-box", paint: { "line-color": css("--ink"), "line-width": 1.5, "line-dasharray": [3, 2] } });
    stage = ScrollyMapLibre.create(map, { padding: pad, duration: 1400 });
    return true;
  }
  let shownRp = null;
  function paint() {
    const v = state.view;
    $("stage-chip").innerHTML = `<b>1 in ${state.rp} years</b> · ${v === "chokwe" ? `${esc(chokweTitle)} · 90 m inside the box, about 1 km outside` : "whole country · about 1 km"}`;
    if (!map || !map.getSource("depth-country")) return;
    if (shownRp !== state.rp) {
      for (const view of ["country", "chokwe"]) map.getSource(`depth-${view}`).updateImage({ url: imageUrl(view, "depth") });
      if (map.getSource("depth-frame")) map.getSource("depth-frame").updateImage({ url: frameUrl("depth") });
      shownRp = state.rp;
    }
    // the dashed box stays in the detail view, where it marks the edge of the 90 m images
    const vis = { "depth-country": v === "country", "water-country": v === "country", "depth-chokwe": v === "chokwe", "water-chokwe": v === "chokwe", "chokwe-box": true };
    for (const group of ["depth", "water"]) if (map.getLayer(`${group}-frame`)) vis[`${group}-frame`] = v === "chokwe";
    // the satellite step: the outcome map replaces the depth images, whose blues it would otherwise share
    const sat = state.layer === "satellite" && !!map.getLayer("satellite");
    vis.satellite = sat;
    if (sat) { vis["depth-chokwe"] = false; vis["depth-frame"] = false; }
    stage.apply({ visible: vis }, { reduced: true });
  }
  function onStep(i, el, info) {
    state.rp = rpOf(el.dataset.rp || "default");
    const view = el.dataset.view || "country", moved = view !== state.view;
    state.view = view;
    state.layer = el.dataset.layer || null;
    bars(); paint();
    if (stage && (moved || i === 0)) stage.apply({ bounds: bbox(view) }, info);
    document.body.dataset.step = String(i);
  }

  // ---------- progress bar ----------
  const bar = $("progress-bar");
  const progress = () => { const h = document.documentElement.scrollHeight - innerHeight; bar.style.width = `${h > 0 ? (100 * scrollY) / h : 0}%`; };
  addEventListener("scroll", progress, { passive: true }); progress();

  bars(); paint();
  const ok = await makeMap();
  if (!ok) $("stage-msg").textContent = "The map could not be loaded: the map library or the background map did not answer. The story's text and figures work without it.";
  const scrolly = Scrolly.create({ root: document.querySelector(".scrolly"), onStep });
  paint();
  addEventListener("resize", () => { if (stage) stage.apply({ bounds: bbox(state.view) }, { reduced: true }); });
  window.__mozambiqueStory = { state, meta: M, layers: L, map: () => map, scrolly, hero: heroState, heroFrameMs: FRAME_MS };
  document.body.dataset.ready = "1";
})();
