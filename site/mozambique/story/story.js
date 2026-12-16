// Mozambique river flood, story v2: "a story told with maps" (docs/flood/work-items/mozambique-story-maps-design.md).
// Reads ../data/layers.json and ../data/meta.json (written by python -m flood_lab.page_mozambique) and types no number:
// every figure is a <span data-n="kind:which"> or a list filled here from meta.json. The page computes only date text,
// bar lengths and mark sizes (circle radius and square side from the factors in meta.json).
// Steps carry data-place (country | chokwe | hotspot-<n>), data-layer (what the map shows) and data-rp
// ("min" | "default" | "max" | "sat"). The camera moves only when the place changes; within a place, layers crossfade
// over 400 ms (instant under reduced motion).
"use strict";
(async () => {
  const LIB = "https://cdn.jsdelivr.net/npm/maplibre-gl@6.16.0/dist/maplibre-gl.mjs";
  const LIB_CSS = "https://cdn.jsdelivr.net/npm/maplibre-gl@6.16.0/dist/maplibre-gl.css";
  const STYLE = "https://tiles.openfreemap.org/styles/positron";
  const DATA = "../data/";
  const FADE_MS = 400, FLY_MS = 1200;

  const $ = (id) => document.getElementById(id);
  const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
  const int = (v) => Number(v).toLocaleString("en-GB");
  const pct = (x) => `${Math.round(100 * x)}%`;
  const css = (name) => getComputedStyle(document.documentElement).getPropertyValue(name).trim();
  const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
  const day = (iso) => { const d = new Date(`${String(iso).slice(0, 10)}T00:00:00Z`); return `${d.getUTCDate()} ${MONTHS[d.getUTCMonth()]} ${d.getUTCFullYear()}`; };
  const list = (xs) => xs.length < 2 ? xs.join("") : `${xs.slice(0, -1).join(", ")} and ${xs[xs.length - 1]}`;
  const upper = (s) => s.charAt(0).toUpperCase() + s.slice(1);
  const narrow = () => matchMedia("(max-width: 760px)").matches;
  const reducedMotion = matchMedia("(prefers-reduced-motion: reduce)");
  const sw = (token, cls = "") => `<span class="sw ${cls}" style="--sw:var(${esc(token)})"></span>`;
  const P = `<span class="p" title="Placeholder: the generator has not written this number yet">[P]</span>`;

  let L, M;
  try {
    [L, M] = await Promise.all(["layers.json", "meta.json"].map((f) => fetch(DATA + f).then((r) => { if (!r.ok) throw new Error(f); return r.json(); })));
  } catch (e) {
    document.body.dataset.error = "data";
    $("disclaimer").textContent = `The story's data did not load (${e.message}). Run python -m flood_lab.page_mozambique.`;
    return;
  }
  const S = M.story;
  const sources = new Map(L.sources.map((s) => [s.id, s]));
  const per = (rp) => M.computed.periods[String(rp)];
  const SAT = M.satellite;
  const RP = { min: L.periods[0], default: L.default_period, max: L.periods[L.periods.length - 1], sat: SAT.period };
  const rpOf = (which) => RP[which] ?? Number(which);
  const layer = (id) => L.layers.find((l) => l.id === id);
  const layerOf = (group, view) => L.layers.find((l) => l.group === group && (l.view == null || l.view === view));
  const jrc = sources.get("jrc-flood-maps");
  const peopleAt = (rp) => S.people.by_period[String(rp)];
  const HOT = S.hotspots.places, CH = S.hotspots.chokwe;
  const EV = S.events, SHOWN = EV.filter((e) => e.state === "shown");
  const E26 = SHOWN[SHOWN.length - 1];
  const R = S.rice_screen, RC = R.check, PV = S.provinces, CROP = S.cropland;
  const state = { rp: RP.default, place: "country", layer: null, province: null, event: E26 ? E26.id : null };

  // ---------- numbers ----------
  for (const el of document.querySelectorAll("[data-n]")) {
    const [kind, which] = el.dataset.n.split(":");
    const rp = rpOf(which);
    el.textContent = kind === "rp" ? String(rp) : kind === "land" ? int(per(rp).land_km2) : kind === "people" ? int(peopleAt(rp).total)
      : kind === "population" ? int(S.population.total) : kind === "crop" ? int(CROP.total_ha) : kind === "cellkm" ? String(S.people.cell_km) : "";
  }
  $("disclaimer").textContent = M.disclaimer;

  // ---------- title card: the flood for every return period, in turn ----------
  const hero = $("hero-img");
  const heroFiles = M.story_hero_files;
  const heroUrl = (rp) => DATA + heroFiles[String(rp)];
  const heroState = { rp: RP.default, playing: false, stopped: false, paused: false, onScreen: true };
  const FRAME_MS = 1600;
  let heroTimer = null, heroFade = null;
  function showHero(rp) {
    heroState.rp = rp;
    hero.src = heroUrl(rp);
    hero.alt = `Mozambique with the once-in-${rp}-years river flood drawn in light blue; lakes in grey`;
    $("hero-rp").innerHTML = `<b>Once in ${rp} years</b> · ${int(per(rp).land_km2)} km² of land under water`;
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
  for (const rp of L.periods) new Image().src = heroUrl(rp);
  for (const t of STOP_ON) addEventListener(t, heroStop, { capture: true, passive: true });
  new IntersectionObserver((es) => { heroState.onScreen = es.some((x) => x.isIntersecting); heroRun(); }).observe(document.querySelector(".hero"));
  document.addEventListener("visibilitychange", heroRun);
  {
    const pause = $("hero-pause");
    pause.hidden = !reducedMotion.matches;
    pause.onclick = () => { heroState.paused = !heroState.paused; pause.textContent = heroState.paused ? "Play" : "Pause"; pause.setAttribute("aria-pressed", String(heroState.paused)); heroRun(); };
  }
  heroRun();

  // ---------- keys (legends in the card, never over the map) ----------
  const key = (id, items) => { const el = $(id); if (el) el.innerHTML = items.map(([sws, label]) => `<li>${sws}<span>${label}</span></li>`).join(""); };
  const ramp = (legend) => legend.classes.map((c) => sw(c.token)).join("");
  const depthLegend = layerOf("depth", "country").legend, waterLegend = layerOf("water", "country").legend;
  const extentKey = [sw("--c0", "faint"), `Model flood extent, once in ${RP.default} years`];
  const obsKey = [sw("--obs", "obs"), `Water seen by the satellite, ${E26 ? esc(day(E26.date)) : P}`];
  const edgeKey = [`<span class="sw edge"></span>`, "Edge of the satellite image"];
  key("b1-key", [obsKey, edgeKey]);
  key("b2-key", [[ramp(S.population.legend), `${esc(S.population.legend.title)}: ${esc(S.population.legend.classes[0].label)} to ${esc(S.population.legend.classes.at(-1).label)}`]]);
  key("b3-key", [[ramp(depthLegend), `Model flood depth: ${esc(depthLegend.classes[0].label)} to ${esc(depthLegend.classes.at(-1).label)}`],
    [sw(waterLegend.classes[0].token), `${esc(waterLegend.title)}`]]);
  key("b4-key", [extentKey, [sw(S.people.colour, "circle"), "People on flooded land, per square"]]);
  key("b6-key", [extentKey, [sw(CROP.colour, "square"), "Cropland on flooded land, per square"]]);
  const riceLegend = layer("rice-screen-country").legend;
  key("b6b-key", [extentKey, [ramp(riceLegend), `${esc(riceLegend.title)}: ${esc(riceLegend.classes[0].label)} to ${esc(riceLegend.classes.at(-1).label)}`]]);
  key("b6d-key", [[ramp(layer("rice-screen-chokwe").legend), "Cropland under deep water (the screen)"], obsKey]);
  key("sat-legend", SAT.image.legend.map((x) => [sw(x.token), esc(x.label)]));

  // ---------- 1. observed floods ----------
  const ES = S.events_summary;
  $("b1-title").textContent = `The Limpopo has flooded Chókwè ${ES.count_words} times since ${ES.first_year}`;
  {
    const later = EV.filter((e) => e.state !== "shown").map((e) => String(e.year));
    $("b1-text").innerHTML = E26
      ? `Dark grey is the water a radar satellite saw on ${esc(day(E26.date))}: <b>${int(E26.observed_km2)} km²</b> where it imaged the box, taken ${P} days after the peak.`
        + (later.length ? ` The ${list(later)} floods join this map when their outlines are built.` : "")
      : `${P} The satellite outlines appear here once the generator writes them.`;
    const chip = (e) => {
      const label = `${e.month} ${e.year}` + (e.state === "in_preparation" ? " · outline in preparation" : e.state === "not_found" ? " · no satellite outline found" : "");
      return `<button type="button" class="chip ${e.state}" data-event="${esc(e.id)}" aria-pressed="${state.event === e.id}"${e.state === "shown" ? "" : " disabled"}>${esc(label)}</button>`;
    };
    $("event-chips").innerHTML = [...EV].reverse().map(chip).join("");
    $("event-tabs").innerHTML = [...EV].reverse().map((e) => `<button type="button" role="tab" class="chip ${e.state}" aria-selected="${state.event === e.id}"${e.scored ? "" : " disabled"}>${esc(`${e.month} ${e.year}`)}${e.scored ? "" : " · in preparation"}</button>`).join("");
  }

  // ---------- 4. people per return period ----------
  function bars() {
    const max = Math.max(...L.periods.map((rp) => peopleAt(rp).total));
    $("bars").innerHTML = L.periods.map((rp) => {
      const v = peopleAt(rp).total, h = Math.max(2, Math.round((v / max) * 86));
      return `<button type="button" data-rp="${rp}" aria-pressed="${state.rp === rp}" aria-label="Once in ${rp} years: ${int(v)} people">`
        + `<span class="v">${int(v)}</span><span class="bar" style="height:${h}px"></span><span class="t">${rp}</span></button>`;
    }).join("");
  }
  $("bars").onclick = (e) => { const b = e.target.closest("button"); if (b) { state.rp = Number(b.dataset.rp); bars(); paint(); } };
  $("bars-table").innerHTML = `<table><thead><tr><th scope="col">Once in … years</th><th scope="col">People on flooded land</th></tr></thead><tbody>`
    + L.periods.map((rp) => `<tr><th scope="row">${rp}</th><td>${int(peopleAt(rp).total)}</td></tr>`).join("") + `</tbody></table>`;

  // ---------- 4b. provinces ----------
  $("b4b-title").textContent = `${upper(PV.top.count_words)} provinces hold ${PV.top.words} of them`;
  function provinceBars() {
    const max = PV.ranked[0].people;
    $("province-bars").innerHTML = PV.ranked.map((r) => `<button type="button" data-name="${esc(r.name)}" aria-pressed="${state.province === r.name}">`
      + `<span class="n">${esc(r.name)}</span><span class="track"><span class="bar" style="width:${Math.max(1, Math.round((100 * r.people) / max))}%;--sw:var(${esc(PV.tokens[r.class])})"></span></span>`
      + `<span class="v">${int(r.people)}</span></button>`).join("");
  }
  $("province-bars").onclick = (e) => { const b = e.target.closest("button"); if (!b) return; state.province = state.province === b.dataset.name ? null : b.dataset.name; provinceBars(); paint(); };
  $("province-table").innerHTML = `<table><thead><tr><th scope="col">Province</th><th scope="col">People on flooded land</th></tr></thead><tbody>`
    + PV.ranked.map((r) => `<tr><th scope="row">${esc(r.name)}</th><td>${int(r.people)}</td></tr>`).join("")
    + `<tr><th scope="row">Mozambique</th><td>${int(PV.national)}</td></tr></tbody></table>`;

  // ---------- 5. places ----------
  const hotOf = (k) => (k === "chokwe" ? null : HOT.find((p) => String(p.rank) === String(k)));
  const hotKey = `<span class="minikey">${S.hotspots.legend.people.map((c) => sw(c.token)).join("")} people per km² on flooded land · `
    + `${S.hotspots.legend.depth.map((c) => sw(c.token)).join("")} depth · ${sw(S.hotspots.legend.water.token)} permanent water</span>`;
  for (const step of document.querySelectorAll(".scrolly-step.hot")) {
    const k = step.dataset.hot, p = hotOf(k);
    const title = step.querySelector(".hot-title"), text = step.querySelector(".hot-text");
    if (p) {
      title.textContent = `${p.name}: ${int(p.people)} people on flooded land`;
      text.innerHTML = `Place ${p.rank} of ${HOT.length}. In this square, about ${S.people.cell_km} km across, ${int(p.people)} people and ${int(p.cropland_ha)} ha of cropland lie on land that floods once in ${S.hotspots.parameters.period} years. ${hotKey}`;
    } else {
      title.textContent = `${CH.name}: ${int(CH.people)} people on flooded land`;
      text.innerHTML = `Not one of the places the rule picked: it is here as ${esc(CH.why)}. In the box, ${int(CH.people)} people and ${int(CH.cropland_ha)} ha of cropland lie on land that floods once in ${S.hotspots.parameters.period} years. ${hotKey}`;
    }
  }
  const placeSteps = () => [...document.querySelectorAll(".scrolly-step.hot")];
  for (const box of document.querySelectorAll(".places")) {
    const mine = box.closest(".scrolly-step").dataset.hot;
    box.innerHTML = placeSteps().map((st) => {
      const k = st.dataset.hot, p = hotOf(k);
      return `<button type="button" data-hot="${esc(k)}" aria-pressed="${k === mine}">${p ? `${p.rank} · ${esc(p.district)}` : esc(CH.name)}</button>`;
    }).join("");
    box.onclick = (e) => { const b = e.target.closest("button"); if (!b || !scrolly) return; const i = scrolly.steps.findIndex((st) => st.dataset.hot === b.dataset.hot); if (i >= 0) scrolly.goTo(i); };
  }

  // ---------- 6. fields ----------
  $("b6b-text").innerHTML = `Where that cropland lies under ${R.depth_m} m of water or more, the study's rice screen flags it: <b>${int(R.total_ha)} ha</b>, `
    + `${pct(R.share_of_cropland_in_water)} of the cropland on flooded land. The land-cover map does not separate rice, so the screen marks possible rice fields, not rice fields.`;
  $("b6c-text").innerHTML = RC
    ? `At Chókwè the screen can be checked against a rice map. FAO's map of the irrigation scheme for 2025 has <b>${int(RC.fao_rice_ha)} ha</b> of rice; the screen flags <b>${int(RC.screen_ha)} ha</b> there. `
      + `${pct(RC.share_of_fao_rice_flagged)} of FAO's rice lies on pixels the screen flags, and ${pct(RC.share_of_screen_on_fao_rice)} of what the screen flags lies on FAO's rice.`
    : `At Chókwè, the screen marks possible rice fields under deep water. It has not been checked against a rice map yet.`;
  $("b6d-text").innerHTML = E26 ? `On top, the water the satellite saw on ${esc(day(E26.date))}, where it imaged the scheme.` : P;

  // ---------- 7. the satellite check ----------
  {
    const s = SAT.scores;
    $("sat-text").innerHTML = `Dark blue: both agree. Light blue: the map has water the satellite did not see. Black: the satellite saw water the map missed. `
      + `Against the published map for a flood that comes once in <b>${SAT.period}</b> years, agreement is <b>${s.csi.toFixed(2)}</b> on a scale where 1 is perfect.`;
    const swOf = (id) => { const x = SAT.image.legend.find((l) => l.id === id); return x ? sw(x.token, "inline") : ""; };
    $("sat-try").innerHTML = `<b>Try this:</b> follow the river and compare where the map missed water ${swOf("miss")} with where it drew water the satellite saw dry ${swOf("false_alarm")}.`;
    const iv = SAT.intervals;
    $("sat-tiles").innerHTML = [
      [s.csi.toFixed(2), `agreement (critical success index; 95% range ${iv.csi.low.toFixed(2)}–${iv.csi.high.toFixed(2)})`],
      [SAT.terrain_fill.csi.toFixed(2), "agreement of a terrain-only guess, for comparison"],
      [pct(s.hit_rate), "of the satellite's flood is on the map"],
      [pct(s.false_alarm_ratio), "of the map's flood was seen dry"],
    ].map(([n, k]) => `<li><span class="n">${esc(n)}</span><span class="k">${esc(k)}</span></li>`).join("");
  }

  // ---------- 8. limits and method ----------
  $("limits").innerHTML = M.limitations.map((l) => `<li>${esc(l)}</li>`).join("");
  {
    const E = M.exposure;
    const caveats = [...(E.caveats || []), `Squares of about ${S.people.cell_km} km under ${int(S.people.min_people)} people, or ${int(CROP.min_ha)} ha of cropland, are not drawn; the totals count them.`,
      `The figures leave out the publisher's spurious-depth areas (M2 variant ${esc(S.variant)}), and everything outside Mozambique's outline.`];
    $("exposure-caveats").innerHTML = caveats.map((l) => `<li>${esc(l)}</li>`).join("");
  }
  {
    const sdk = M.versions["crc-sdk (M1)"];
    $("crc-text").textContent = `Every flood depth in this story comes from the ${jrc.short} (${jrc.provider}). Climate Risk Commons reads them with the single call below, `
      + `and a second, independent reader of the published files returned the same depths. Reading the whole country that way is slow, so the maps here are drawn by that reader.`;
    $("crc-tiles").innerHTML = [["1", "call to crc-sdk"], [sdk, "crc-sdk version"], [int(M.crc.matched_pixels), "pixels matched"], [day(M.crc.checked_on), "checked on"]]
      .map(([n, k]) => `<li><span class="n">${esc(n)}</span><span class="k">${esc(k)}</span></li>`).join("");
    $("crc-code-body").innerHTML = `<pre><code>${esc(M.crc.call)}</code></pre><p class="fine">The call as it ran, written by the page generator. With crc-sdk ${esc(M.crc.sdk_version)} installed, it reads these maps for a box you choose.</p>`;
    $("crc-links").innerHTML = `Built with Climate Risk Commons · <a href="${esc(M.how_computed)}" target="_blank" rel="noopener">How computed ↗</a> · `
      + `<a href="${esc(M.generator)}" target="_blank" rel="noopener">The generator ↗</a> · <a href="${esc(M.exposure.report)}" target="_blank" rel="noopener">How the counts were made ↗</a> · <a href="../../flood/tests/">Test gallery</a>`;
  }

  // ---------- figure captions: definitions, period, what the figure does not show, source ----------
  {
    const src = (s) => `${esc(s.title)}, ${esc(s.provider)}`;
    const how = `<a href="${esc(M.how_computed)}" target="_blank" rel="noopener">How computed ↗</a>`;
    const counts = `<a href="${esc(M.exposure.report)}" target="_blank" rel="noopener">How the counts were made ↗</a>`;
    const period = (rp) => `A flood that comes once in ${rp} years on average has a 1 in ${rp} chance of being reached or exceeded in any year.`;
    const cap = (id, parts) => { const el = $(id); if (el) el.innerHTML = parts.filter(Boolean).map((p) => `<p>${p}</p>`).join(""); };
    const ems = sources.get("copernicus-ems"), ghsl = sources.get("ghsl-pop"), cod = sources.get("cod-ab-moz");
    if (E26) cap("cap-b1", [
      `<b>Map:</b> observed water, drawn from the satellite outline at about 30 m and not smoothed. Sensor: ${esc(E26.sensors.join(", "))}; image of ${esc(day(E26.date))}, ${P} days from the peak. The image covers ${pct(E26.share_of_box)} of the Chókwè and Guijá box.`,
      `<b>Not shown:</b> water that had drained before the image was taken: an image taken after the peak shows less water than the peak did. The town and the fields have changed since 2000.`,
      `<b>Source:</b> <a href="${esc(E26.product_url)}" target="_blank" rel="noopener">${esc(E26.source)} ↗</a>. Observed, not modelled.`,
    ]);
    cap("cap-b2", [
      `<b>Map:</b> people per km² in squares of about 1 km, inside Mozambique's outline only. GHSL 2025 population is modelled, not counted: a census total spread over built-up land, so a square's count is an estimate.`,
      `<b>Source:</b> ${src(ghsl)}. ${counts}`,
    ]);
    cap("cap-b3", [
      `<b>Map:</b> modelled river flood depth in the publisher's ${depthLegend.classes.length} classes, and permanent water in grey. Each square is about 1 km and shows the deepest water in it. A model, not an observation.`,
      period(RP.default),
      `<b>Not shown:</b> ${esc(jrc.caveats[0])} ${esc(jrc.caveats[1])}`,
      `<b>Source:</b> ${src(jrc)}. ${how}`,
    ]);
    const d = peopleAt(RP.default);
    cap("cap-b4", [
      `<b>Map:</b> people (GHSL 2025, modelled) on flooded land (the JRC map), summed over squares about ${S.people.cell_km} km across; a circle's area grows with its count. Permanent water and the publisher's spurious-depth areas are left out, and so is everything outside Mozambique.`,
      `Squares under ${int(S.people.min_people)} people are not drawn: once in ${RP.default} years, ${int(d.dropped)} people in ${int(d.dropped_cells)} squares. The headline counts them.`,
      `<b>Not shown:</b> harm. Screening only: a person on flooded land is not a person harmed.`,
      `<b>Source:</b> ${src(jrc)}; ${src(ghsl)}; this study, stage ${esc(M.exposure.stage)}. ${counts}`,
    ]);
    cap("cap-b4b", [
      `<b>Map:</b> provinces shaded by people on land that floods once in ${PV.period} years. ${esc(list(PV.top.names))} hold ${int(PV.top.people)} of Mozambique's ${int(PV.national)}.`,
      `${esc(PV.note)}`,
      `<b>Source:</b> province outlines: ${src(cod)}. Counts: the stage ${esc(M.exposure.stage)} province table (variant ${esc(PV.variant)}). ${counts}`,
    ]);
    cap("cap-b5", [
      `<b>How the places were picked:</b> ${esc(S.hotspots.rule)}`,
      `<b>Map:</b> every 90 m pixel inside the window around each place; about 1 km outside it.`,
      `<b>Source:</b> ${src(jrc)}; ${src(ghsl)}; names: ${src(cod)}. ${counts}`,
    ]);
    cap("cap-b6", [
      `<b>Map:</b> cropland (ESA WorldCover 2021, all crops) on land that floods once in ${CROP.period} years, summed over squares about ${S.people.cell_km} km across. Squares under ${int(CROP.min_ha)} ha are not drawn: ${int(CROP.dropped_ha)} ha in ${int(CROP.dropped_cells)} squares.`,
      `<b>Source:</b> ESA WorldCover 2021; ${src(jrc)}; this study, stage ${esc(M.exposure.stage)}. ${counts}`,
    ]);
    cap("cap-b6b", [
      `<b>Map:</b> ${esc(R.what)} The ${R.depth_m} m depth is a placeholder of this study, not a sourced value. A screen, not a field map.`,
      `<b>Source:</b> ESA WorldCover 2021; ${src(jrc)}; this study, stage ${esc(M.exposure.stage)}. ${counts}`,
    ]);
    if (RC) cap("cap-b6c", [
      `<b>Map:</b> the rice screen at 90 m in the Chókwè and Guijá box, shaded by the share of each pixel that is cropland.`,
      `<b>The check:</b> FAO's ${esc(RC.against)}, inside ${esc(RC.scheme)} (${int(RC.scheme_km2)} km²), compared with the screen on the same 90 m pixels. ${pct(RC.share_of_fao_rice_on_cropland)} of FAO's rice lies on pixels the land-cover map calls cropland. The years differ: land cover 2021, rice 2025.`,
      `<b>Source:</b> <a href="${esc(RC.source_url)}" target="_blank" rel="noopener">FAO WaPOR rice crop mask ↗</a>; ESA WorldCover 2021; ${src(jrc)}; this study.`,
    ]);
    else cap("cap-b6c", [`<b>Map:</b> ${esc(R.what)}`, `<b>Source:</b> ESA WorldCover 2021; ${src(jrc)}; this study.`]);
    cap("cap-b7", [
      `<b>Map:</b> the published map for a flood that comes once in ${SAT.period} years, scored against the satellite's flood outline of ${esc(day(SAT.acquired))}, over the part of the box the satellite mapped. `
        + `Agreement (critical success index) is the share of pixels flooded on both among those flooded on either. The 2026 image is used only to check the map, never to tune it.`,
      `<b>Not shown:</b> water that had drained before the image was taken.`,
      `<b>Source:</b> <a href="${esc(SAT.product_url)}" target="_blank" rel="noopener">${esc(SAT.service)}, product ${esc(SAT.product)} ↗</a>; ${src(jrc)}; `
        + `<a href="${esc(SAT.report)}" target="_blank" rel="noopener">how it was scored ↗</a>.`,
    ]);
  }
  $("sources").innerHTML = [...new Set(L.layers.map((l) => l.source_id))].map((id) => {
    const s = sources.get(id);
    return `<li>${esc(s.title)}, ${esc(s.provider)}. <span class="meta">Data added ${day(s.added)}. Licence: ${esc(s.licence)}.</span> `
      + `<span class="status">${esc(s.status === "draft" ? "Draft" : s.status)}</span></li>`;
  }).join("");
  $("foot").innerHTML = `Built ${esc(M.built_at.slice(0, 10))} from the stage records of this study. `
    + `<a href="../">Flood map</a> · <a href="${esc(M.how_computed)}" target="_blank" rel="noopener">How computed ↗</a>`;
  // captions are open on wide screens and folded on phones, where a card must stay under 75% of the screen
  if (!narrow()) for (const d of document.querySelectorAll(".scrolly-card details.caption")) d.open = true;

  // ---------- map ----------
  let map = null, stage = null, scrolly = null, fitZoom = 6;
  const pad = () => {
    if (narrow()) return { top: 56, left: 16, right: 16, bottom: Math.round(innerHeight * 0.5) };
    const card = Math.min(440, innerWidth * 0.4);
    return { top: 56, bottom: 32, right: 64, left: Math.round(innerWidth * 0.06 + card + 32) };
  };
  const box = (b) => [[b[0], b[1]], [b[2], b[3]]];
  const PLACES = { country: box(L.views.country.bounds), chokwe: box(L.views.chokwe.bounds) };
  for (const p of HOT) PLACES[`hotspot-${p.rank}`] = box(p.cell.bounds.map((v, i) => v + [-1, -1, 1, 1][i] * 0.6 * (p.cell.bounds[2] - p.cell.bounds[0])));
  const imageUrl = (view, group) => { const l = layerOf(group, view); return DATA + (l.files ? l.files[String(state.rp)] : l.file); };
  const frameUrl = (group) => { const l = layerOf(group, "country"); return DATA + (l.frame_files ? l.frame_files[String(state.rp)] : l.frame_file); };
  // target opacity of every map layer, and the paint property that carries it
  const OPACITY = {};
  const KIND = {};
  const addImage = (id, url, coordinates, opacity, before) => {
    map.addSource(id, { type: "image", url, coordinates });
    map.addLayer({ id, type: "raster", source: id, layout: { visibility: "none" },
      paint: { "raster-resampling": "nearest", "raster-fade-duration": 0, "raster-opacity": 0 } }, before);
    OPACITY[id] = opacity; KIND[id] = "raster";
  };
  async function makeMap() {
    const link = document.createElement("link"); link.rel = "stylesheet"; link.href = LIB_CSS;
    const cssReady = new Promise((res) => { link.onload = res; link.onerror = res; setTimeout(res, 5000); });
    document.head.appendChild(link);
    let lib;
    try { lib = await import(LIB); } catch (e) { return false; }
    await cssReady;
    const maplibregl = lib.default || lib;
    map = new maplibregl.Map({ container: "map", style: STYLE, bounds: PLACES.country, fitBoundsOptions: { padding: pad() },
      scrollZoom: false, dragRotate: false, cooperativeGestures: true,
      attributionControl: { compact: true, customAttribution: `Flood depth: JRC / Copernicus EMS global river flood maps ${M.versions.jrc_maps} · Population: GHSL · Cropland: ESA WorldCover · Boundaries: OCHA COD-AB · Satellite outline: Copernicus EMS (© European Union)` } });
    map.addControl(new maplibregl.NavigationControl({ showCompass: false }), "top-right");
    const ok = await new Promise((res) => { map.on("load", () => res(true)); map.on("error", () => {}); setTimeout(() => res(map.loaded()), 15000); });
    if (!ok) return false;
    document.querySelector(".maplibregl-ctrl-attrib.maplibregl-compact-show")?.classList.remove("maplibregl-compact-show");
    fitZoom = map.cameraForBounds(PLACES.country, { padding: pad() }).zoom;
    const before = (map.getStyle().layers.find((l) => l.type === "symbol") || {}).id;
    // model depth and permanent water: country, the country less the Chókwè box (frame), Chókwè at 90 m
    for (const view of ["country", "frame", "chokwe"]) for (const group of ["depth", "water"]) {
      const l = layerOf(group, view === "frame" ? "country" : view);
      addImage(`${group}-${view}`, view === "frame" ? frameUrl(group) : imageUrl(view, group), l.coordinates, group === "depth" ? 0.9 : 0.85, before);
    }
    const pop = layer("population");
    addImage("population", DATA + pop.file, pop.coordinates, 0.9, before);
    const ext = layer("extent");
    addImage("extent", DATA + ext.files[String(state.rp)], ext.coordinates, ext.opacity, before);
    for (const id of ["rice-screen-country", "rice-screen-chokwe", "hotspot-chokwe", "observed-2026"]) {
      const l = layer(id); addImage(id, DATA + l.file, l.coordinates, id === "observed-2026" ? 1 : 0.95, before);
    }
    for (const p of HOT) {
      const l = layer(`hotspot-${p.rank}`);
      addImage(`hotspot-${p.rank}-frame`, DATA + l.frame_file, layerOf("depth", "country").coordinates, 0.9, before);
      addImage(`hotspot-${p.rank}`, DATA + l.file, l.coordinates, 0.95, before);
    }
    addImage("satellite", DATA + SAT.image.file, SAT.image.coordinates, 0.95, before);
    // provinces: shading (4b), outlines (always), the province picked
    const geo = await fetch(DATA + layerOf("provinces").file).then((r) => r.json());
    map.addSource("provinces", { type: "geojson", data: geo });
    const fill = ["match", ["get", "name"]];
    for (const r of PV.ranked) fill.push(r.name, css(PV.tokens[r.class]));
    fill.push("rgba(0,0,0,0)");
    map.addLayer({ id: "provinces-fill", type: "fill", source: "provinces", filter: ["==", ["get", "kind"], "outline"], layout: { visibility: "none" },
      paint: { "fill-color": fill, "fill-opacity": 0, "fill-outline-color": css("--surface") } }, before);
    OPACITY["provinces-fill"] = 0.85; KIND["provinces-fill"] = "fill";
    map.addLayer({ id: "provinces", type: "line", source: "provinces", filter: ["==", ["get", "kind"], "outline"],
      paint: { "line-color": css("--ink-2"), "line-width": 1, "line-opacity": 0.5 } }, before);
    map.addLayer({ id: "province-pick", type: "line", source: "provinces", filter: ["==", ["get", "name"], ""], layout: { visibility: "none" },
      paint: { "line-color": css("--ink"), "line-width": 3, "line-opacity": 0 } });
    OPACITY["province-pick"] = 1; KIND["province-pick"] = "line";
    // marks of about 20 km squares: circle area and square area grow with the value (design §3), scaled with zoom
    const scaled = (factor, prop, min) => ["interpolate", ["exponential", 2], ["zoom"],
      fitZoom - 4, ["max", min, ["*", factor / 16, ["sqrt", ["get", prop]]]],
      fitZoom + 8, ["max", min, ["*", factor * 256, ["sqrt", ["get", prop]]]]];
    map.addSource("people-cells", { type: "geojson", data: DATA + peopleAt(state.rp).file });
    map.addLayer({ id: "people-cells", type: "circle", source: "people-cells", layout: { visibility: "none" },
      paint: { "circle-radius": scaled(S.people.circle_factor, "people", S.people.min_radius_px), "circle-color": css(S.people.colour), "circle-opacity": 0,
        "circle-stroke-color": "#ffffff", "circle-stroke-width": 1.2, "circle-stroke-opacity": 0 } });
    OPACITY["people-cells"] = layer("people-cells").opacity; KIND["people-cells"] = "circle";
    {
      const n = 64, c = document.createElement("canvas"); c.width = c.height = n;
      const g = c.getContext("2d"); g.fillStyle = "#ffffff"; g.fillRect(0, 0, n, n); g.fillStyle = css(CROP.colour); g.fillRect(3, 3, n - 6, n - 6);
      map.addImage("crop-square", g.getImageData(0, 0, n, n));
      map.addSource("crop-cells", { type: "geojson", data: DATA + CROP.file });
      map.addLayer({ id: "crop-cells", type: "symbol", source: "crop-cells", layout: { visibility: "none", "icon-image": "crop-square",
        "icon-size": scaled(CROP.square_factor / n, "ha", 3 / n), "icon-allow-overlap": true, "icon-ignore-placement": true, "symbol-sort-key": ["-", ["get", "ha"]] },
        paint: { "icon-opacity": 0 } });
      OPACITY["crop-cells"] = layer("crop-cells").opacity; KIND["crop-cells"] = "icon";
    }
    const cov = layer("coverage-2026");
    map.addSource("coverage-2026", { type: "geojson", data: DATA + cov.file });
    map.addLayer({ id: "coverage-2026", type: "line", source: "coverage-2026", layout: { visibility: "none" },
      paint: { "line-color": css(cov.colour), "line-width": 1.5, "line-dasharray": [3, 2], "line-opacity": 0 } });
    OPACITY["coverage-2026"] = 1; KIND["coverage-2026"] = "line";
    const b = L.views.chokwe.bounds;
    map.addSource("chokwe-box", { type: "geojson", data: { type: "Feature", properties: {}, geometry: { type: "LineString",
      coordinates: [[b[0], b[1]], [b[2], b[1]], [b[2], b[3]], [b[0], b[3]], [b[0], b[1]]] } } });
    map.addLayer({ id: "chokwe-box", type: "line", source: "chokwe-box", layout: { visibility: "none" }, paint: { "line-color": css("--ink"), "line-width": 1.5, "line-dasharray": [3, 2], "line-opacity": 0 } });
    OPACITY["chokwe-box"] = 1; KIND["chokwe-box"] = "line";
    for (const id of Object.keys(OPACITY)) setTransition(id);
    stage = ScrollyMapLibre.create(map, { padding: pad, duration: FLY_MS });
    return true;
  }
  const PROPS = { raster: ["raster-opacity"], fill: ["fill-opacity"], line: ["line-opacity"], circle: ["circle-opacity", "circle-stroke-opacity"], icon: ["icon-opacity"] };
  function setTransition(id) {
    const duration = reducedMotion.matches ? 0 : FADE_MS;
    for (const p of PROPS[KIND[id]]) map.setPaintProperty(id, `${p}-transition`, { duration, delay: 0 });
  }

  // what each data-layer shows, and the chip that names it
  const where = () => (state.place === "country" ? "whole country" : state.place === "chokwe" ? L.views.chokwe.title : (hotOf(state.place.split("-")[1]) || {}).name);
  const SHOW = {
    observed: () => ["observed-2026", "coverage-2026"],
    population: () => ["population"],
    depth: () => ["depth-country", "water-country"],
    people: () => ["extent", "people-cells"],
    provinces: () => ["provinces-fill", ...(state.province ? ["province-pick"] : [])],
    hotspot: () => (state.place === "chokwe" ? ["depth-frame", "water-frame", "hotspot-chokwe", "chokwe-box"] : [`${state.place}-frame`, state.place]),
    crop: () => ["extent", "crop-cells"],
    screen: () => ["extent", "rice-screen-country"],
    "screen-chokwe": () => ["rice-screen-chokwe", "chokwe-box"],
    "screen-observed": () => ["rice-screen-chokwe", "observed-2026", "coverage-2026"],
    satellite: () => ["satellite", "water-chokwe", "chokwe-box"],
  };
  const CHIP = {
    observed: () => `<b>Observed water</b> · ${E26 ? esc(day(E26.date)) : "[P]"} · ${esc(where())}`,
    population: () => `<b>People per km²</b> · ${esc(where())} · about 1 km`,
    depth: () => `<b>Flood depth</b> · 1 in ${state.rp} years · ${esc(where())}`,
    people: () => `<b>People on flooded land</b> · 1 in ${state.rp} years · ${esc(where())}`,
    provinces: () => `<b>People on flooded land by province</b> · 1 in ${PV.period} years`,
    hotspot: () => `<b>${esc(where())}</b> · people and depth · 90 m inside, about 1 km outside`,
    crop: () => `<b>Cropland on flooded land</b> · 1 in ${CROP.period} years · ${esc(where())}`,
    screen: () => `<b>Rice screen</b> · 1 in ${CROP.period} years · ${esc(where())}`,
    "screen-chokwe": () => `<b>Rice screen</b> · ${esc(where())} · 90 m`,
    "screen-observed": () => `<b>Rice screen and observed water</b> · ${esc(where())}`,
    satellite: () => `<b>Model 1 in ${SAT.period} years vs ${esc(day(SAT.acquired))}</b> · ${esc(where())}`,
  };
  let shownRp = null;
  const fading = {};
  function paint() {
    const kind = state.layer || "depth";
    $("stage-chip").innerHTML = (CHIP[kind] || CHIP.depth)();
    state.visible = (SHOW[kind] || SHOW.depth)();
    if (!map || !map.getSource("depth-country")) return;
    if (shownRp !== state.rp) {
      for (const view of ["country", "chokwe"]) map.getSource(`depth-${view}`).updateImage({ url: imageUrl(view, "depth") });
      map.getSource("depth-frame").updateImage({ url: frameUrl("depth") });
      map.getSource("extent").updateImage({ url: DATA + layer("extent").files[String(state.rp)] });
      map.getSource("people-cells").setData(DATA + peopleAt(state.rp).file);
      shownRp = state.rp;
    }
    map.setFilter("province-pick", ["==", ["get", "name"], state.province || ""]);
    const on = new Set(state.visible);
    for (const id of Object.keys(OPACITY)) {
      if (!map.getLayer(id)) continue;
      const visible = map.getLayoutProperty(id, "visibility") === "visible";
      if (on.has(id)) {
        clearTimeout(fading[id]);
        if (!visible) map.setLayoutProperty(id, "visibility", "visible");
        for (const p of PROPS[KIND[id]]) map.setPaintProperty(id, p, OPACITY[id]);
      } else if (visible) {
        for (const p of PROPS[KIND[id]]) map.setPaintProperty(id, p, 0);
        clearTimeout(fading[id]);
        fading[id] = setTimeout(() => { if (!new Set(state.visible).has(id)) map.setLayoutProperty(id, "visibility", "none"); }, reducedMotion.matches ? 0 : FADE_MS + 20);
      }
    }
  }
  function moveTo(place, info) {
    if (!map || !PLACES[place]) return;
    const cam = map.cameraForBounds(PLACES[place], { padding: pad() });
    if (!cam) return;
    if (info.reduced) map.jumpTo(cam);
    else map.flyTo({ ...cam, duration: FLY_MS, essential: false });
  }
  function onStep(i, el, info) {
    state.rp = rpOf(el.dataset.rp || "default");
    state.layer = el.dataset.layer || null;
    const place = el.dataset.place || "country", moved = place !== state.place;
    state.place = place;
    bars(); paint();
    if (stage && (moved || i === 0)) moveTo(place, info);
    document.body.dataset.step = String(i);
  }

  // ---------- progress bar ----------
  const progressBar = $("progress-bar");
  const progress = () => { const h = document.documentElement.scrollHeight - innerHeight; progressBar.style.width = `${h > 0 ? (100 * scrollY) / h : 0}%`; };
  addEventListener("scroll", progress, { passive: true }); progress();

  bars(); provinceBars(); paint();
  const ok = await makeMap();
  if (!ok) $("stage-msg").textContent = "The map could not be loaded: the map library or the background map did not answer. The story's text and figures work without it.";
  reducedMotion.addEventListener?.("change", () => { if (map) for (const id of Object.keys(OPACITY)) setTransition(id); });
  scrolly = Scrolly.create({ root: document.querySelector(".scrolly"), onStep });
  paint();
  addEventListener("resize", () => { if (map) map.jumpTo(map.cameraForBounds(PLACES[state.place], { padding: pad() })); });
  window.__mozambiqueStory = { state, meta: M, layers: L, map: () => map, scrolly, hero: heroState, heroFrameMs: FRAME_MS, fadeMs: FADE_MS, flyMs: FLY_MS, places: PLACES };
  document.body.dataset.ready = "1";
})();
