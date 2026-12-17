// story-text.js: the story's words (story-text.html), filled from the data files, for both renderings: the interactive
// story (index.html + story.js) and the illustrated article (illustrated/). Types no number: every figure comes from
// ../data/meta.json and ../data/layers.json (python -m flood_lab.page_mozambique); outside context only from
// sources.json, entries checked "S" (docs/research/mozambique-story-context-checked.md).
//
//   const T = await MozStoryText.load("./");      // base: the story folder, relative to the page
//   T.part("hero"), T.part("after"), T.part("end") // <section data-part> elements, cloned
//   T.steps()                                      // the .scrolly-step elements, cloned
//   T.fill(root)                                   // fill everything under root (after inserting the parts)
"use strict";
(function (global) {
  const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
  const int = (v) => Number(v).toLocaleString("en-GB");
  const pct = (x) => `${Math.round(100 * x)}%`;
  const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
  const day = (iso) => { const d = new Date(`${String(iso).slice(0, 10)}T00:00:00Z`); return `${d.getUTCDate()} ${MONTHS[d.getUTCMonth()]} ${d.getUTCFullYear()}`; };
  const when = (s) => { const p = String(s).split("-"); return p.length === 3 ? day(s) : p.length === 2 ? `${MONTHS[Number(p[1]) - 1]} ${p[0]}` : p[0]; };
  const list = (xs) => xs.length < 2 ? xs.join("") : `${xs.slice(0, -1).join(", ")} and ${xs[xs.length - 1]}`;
  const upper = (s) => s.charAt(0).toUpperCase() + s.slice(1);
  const sw = (token, cls = "") => `<span class="sw ${cls}" style="--sw:var(${esc(token)})"></span>`;
  const P = `<span class="p" title="Placeholder: the generator has not written this number yet">[P]</span>`;
  const util = { esc, int, pct, day, list, upper, sw, P };

  // every value the words refer to (data-v, data-h, data-href, data-if), from the data files only
  function values(M, L) {
    const S = M.story, sources = new Map(L.sources.map((s) => [s.id, s]));
    const src = (id) => { const s = sources.get(id); return `${s.title}, ${s.provider}`; };
    const jrc = sources.get("jrc-flood-maps");
    const EV = S.events, SHOWN = EV.filter((e) => e.state === "shown"), E26 = SHOWN[SHOWN.length - 1];
    const later = EV.filter((e) => e.state !== "shown").map((e) => String(e.year));
    const PV = S.provinces, CROP = S.cropland, R = S.rice_screen, RC = R.check, SAT = M.satellite;
    const d = S.people.by_period[String(L.default_period)];
    const swOf = (id) => { const x = SAT.image.legend.find((l) => l.id === id); return x ? sw(x.token, "inline") : ""; };
    const hot = { count: String(S.hotspots.places.length), period: String(S.hotspots.parameters.period), rule: S.hotspots.rule,
      key: `<span class="minikey">${S.hotspots.legend.people.map((c) => sw(c.token)).join("")} people per km² on flooded land · `
        + `${S.hotspots.legend.depth.map((c) => sw(c.token)).join("")} depth · ${sw(S.hotspots.legend.water.token)} permanent water</span>` };
    for (const p of S.hotspots.places) hot[p.rank] = { name: p.name, district: p.district, rank: String(p.rank), people: int(p.people), cropland: int(p.cropland_ha) };
    return {
      events: { count_words: S.events_summary.count_words, first_year: String(S.events_summary.first_year), later: list(later) },
      e26: E26 ? { day: day(E26.date), km2: int(E26.observed_km2), sensors: E26.sensors.join(", "), share: pct(E26.share_of_box), source: E26.source, product_url: E26.product_url } : null,
      depth: { classes: String(L.layers.find((l) => l.group === "depth" && (l.view == null || l.view === "country")).legend.classes.length) },
      jrc: { short: jrc.short, provider: jrc.provider, caveat0: jrc.caveats[0], caveat1: jrc.caveats[1] },
      src: { jrc: src("jrc-flood-maps"), ghsl: src("ghsl-pop"), cod: src("cod-ab-moz") },
      links: { how: M.how_computed, counts: M.exposure.report, generator: M.generator },
      people: { min: int(S.people.min_people), dropped: int(d.dropped), dropped_cells: int(d.dropped_cells) },
      crop: { period: String(CROP.period), min_ha: int(CROP.min_ha), dropped_ha: int(CROP.dropped_ha), dropped_cells: int(CROP.dropped_cells) },
      exposure: { stage: M.exposure.stage },
      variant: S.variant,
      provinces: { count_words: upper(PV.top.count_words), words: PV.top.words, period: String(PV.period), names: list(PV.top.names),
        people: int(PV.top.people), national: int(PV.national), note: PV.note, variant: PV.variant },
      hot,
      chokwe: { name: S.hotspots.chokwe.name, why: S.hotspots.chokwe.why, people: int(S.hotspots.chokwe.people), cropland: int(S.hotspots.chokwe.cropland_ha) },
      rice: { depth_m: String(R.depth_m), total_ha: int(R.total_ha), share: pct(R.share_of_cropland_in_water), what: R.what },
      rc: RC ? { fao_rice_ha: int(RC.fao_rice_ha), screen_ha: int(RC.screen_ha), share_fao_flagged: upper(pct(RC.share_of_fao_rice_flagged)),
        share_screen_on_fao: pct(RC.share_of_screen_on_fao_rice), against: RC.against, scheme: RC.scheme, scheme_km2: int(RC.scheme_km2),
        share_fao_on_crop: pct(RC.share_of_fao_rice_on_cropland), source_url: RC.source_url } : null,
      sat: { period: String(SAT.period), csi: SAT.scores.csi.toFixed(2), day: day(SAT.acquired), product_url: SAT.product_url, service: SAT.service,
        product: SAT.product, report: SAT.report, sw_miss: swOf("miss"), sw_false_alarm: swOf("false_alarm") },
      crc: { call: M.crc.call, sdk: M.crc.sdk_version },
    };
  }
  const at = (V, path) => path.split(".").reduce((o, k) => (o == null ? undefined : o[k]), V);
  const present = (v) => v != null && v !== "" && v !== false;

  async function load(base = "./") {
    const story = new URL(base, location.href), data = new URL("../data/", story);
    const get = (u) => fetch(u).then((r) => { if (!r.ok) throw new Error(u.pathname.split("/").pop()); return u.pathname.endsWith(".html") ? r.text() : r.json(); });
    const textUrl = new URL("story-text.html", story);
    const [L, M, ledger, html] = await Promise.all([get(new URL("layers.json", data)), get(new URL("meta.json", data)), get(new URL("sources.json", story)), get(textUrl)]);
    const doc = new DOMParser().parseFromString(`<!doctype html><body>${html}</body>`, "text/html");
    // links in the words are written relative to the story folder; make them work from any page
    for (const a of doc.querySelectorAll("a[href]")) { const h = a.getAttribute("href"); if (!/^(https?:|#|mailto:)/.test(h)) a.setAttribute("href", new URL(h, textUrl).href); }
    const V = values(M, L);
    return {
      L, M, V, ledger, data: data.href, util,
      part: (name) => document.importNode(doc.querySelector(`[data-part="${name}"]`), true),
      steps: () => [...doc.querySelectorAll(".scrolly-step")].map((s) => document.importNode(s, true)),
      fill: (root) => fill(root, { L, M, V, ledger, story }),
    };
  }

  function fill(root, { L, M, V, ledger, story }) {
    const S = M.story, $ = (id) => root.querySelector(`#${id}`);
    const per = (rp) => M.computed.periods[String(rp)];
    const RP = { min: L.periods[0], default: L.default_period, max: L.periods[L.periods.length - 1], sat: M.satellite.period };
    const rpOf = (which) => RP[which] ?? Number(which);
    const peopleAt = (rp) => S.people.by_period[String(rp)];
    const sources = new Map(L.sources.map((s) => [s.id, s]));
    const layer = (id) => L.layers.find((l) => l.id === id);
    const layerOf = (group, view) => L.layers.find((l) => l.group === group && (l.view == null || l.view === view));
    const CROP = S.cropland, PV = S.provinces, SAT = M.satellite;
    const EV = S.events, SHOWN = EV.filter((e) => e.state === "shown"), E26 = SHOWN[SHOWN.length - 1];

    // conditions first, so nothing is filled that is then removed
    for (const el of root.querySelectorAll("[data-if]")) if (!present(at(V, el.dataset.if))) el.remove();
    for (const el of root.querySelectorAll("[data-if-not]")) if (present(at(V, el.dataset.ifNot))) el.remove();
    for (const el of root.querySelectorAll("[data-n]")) {
      const [kind, which] = el.dataset.n.split(":");
      const rp = rpOf(which);
      el.textContent = kind === "rp" ? String(rp) : kind === "land" ? int(per(rp).land_km2) : kind === "people" ? int(peopleAt(rp).total)
        : kind === "population" ? int(S.population.total) : kind === "crop" ? int(CROP.total_ha) : kind === "cellkm" ? String(S.people.cell_km) : "";
    }
    for (const el of root.querySelectorAll("[data-v]")) { const v = at(V, el.dataset.v); if (present(v)) el.textContent = v; else el.innerHTML = P; }
    for (const el of root.querySelectorAll("[data-h]")) { const v = at(V, el.dataset.h); el.innerHTML = present(v) ? v : P; }
    for (const el of root.querySelectorAll("[data-href]")) { const v = at(V, el.dataset.href); if (present(v)) el.setAttribute("href", v); }
    const disclaimer = $("disclaimer"); if (disclaimer) disclaimer.textContent = M.disclaimer;

    // keys: legends live in the card, never over the map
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

    // event chips (beat 1) and tabs (beat 7): the shown flood pressed, the others named with their state
    const shown = E26 ? E26.id : null;
    if ($("event-chips")) $("event-chips").innerHTML = [...EV].reverse().map((e) => {
      const label = `${e.month} ${e.year}` + (e.state === "in_preparation" ? " · outline in preparation" : e.state === "not_found" ? " · no satellite outline found" : "");
      return `<button type="button" class="chip ${e.state}" data-event="${esc(e.id)}" aria-pressed="${shown === e.id}"${e.state === "shown" ? "" : " disabled"}>${esc(label)}</button>`;
    }).join("");
    if ($("event-tabs")) $("event-tabs").innerHTML = [...EV].reverse().map((e) => `<button type="button" role="tab" class="chip ${e.state}" aria-selected="${shown === e.id}"${e.scored ? "" : " disabled"}>${esc(`${e.month} ${e.year}`)}${e.scored ? "" : " · in preparation"}</button>`).join("");

    // tables, tiles and lists
    if ($("bars-table")) $("bars-table").innerHTML = `<table><thead><tr><th scope="col">Once in … years</th><th scope="col">People on flooded land</th></tr></thead><tbody>`
      + L.periods.map((rp) => `<tr><th scope="row">${rp}</th><td>${int(peopleAt(rp).total)}</td></tr>`).join("") + `</tbody></table>`;
    if ($("province-table")) $("province-table").innerHTML = `<table><thead><tr><th scope="col">Province</th><th scope="col">People on flooded land</th></tr></thead><tbody>`
      + PV.ranked.map((r) => `<tr><th scope="row">${esc(r.name)}</th><td>${int(r.people)}</td></tr>`).join("")
      + `<tr><th scope="row">Mozambique</th><td>${int(PV.national)}</td></tr></tbody></table>`;
    const tiles = (rows) => rows.map(([n, k]) => `<li><span class="n">${esc(n)}</span><span class="k">${esc(k)}</span></li>`).join("");
    {
      const s = SAT.scores, iv = SAT.intervals;
      if ($("sat-tiles")) $("sat-tiles").innerHTML = tiles([
        [s.csi.toFixed(2), `agreement (critical success index; 95% range ${iv.csi.low.toFixed(2)}–${iv.csi.high.toFixed(2)})`],
        [SAT.terrain_fill.csi.toFixed(2), "agreement of a terrain-only guess, for comparison"],
        [pct(s.hit_rate), "of the satellite's flood is on the map"],
        [pct(s.false_alarm_ratio), "of the map's flood was seen dry"],
      ]);
    }
    if ($("limits")) $("limits").innerHTML = M.limitations.map((l) => `<li>${esc(l)}</li>`).join("");
    if ($("exposure-caveats")) $("exposure-caveats").insertAdjacentHTML("afterbegin", (M.exposure.caveats || []).map((l) => `<li>${esc(l)}</li>`).join(""));
    if ($("crc-tiles")) $("crc-tiles").innerHTML = tiles([["1", "call to crc-sdk"], [M.versions["crc-sdk (M1)"], "crc-sdk version"], [int(M.crc.matched_pixels), "pixels matched"], [day(M.crc.checked_on), "checked on"]]);
    if ($("sources")) $("sources").innerHTML = [...new Set(L.layers.map((l) => l.source_id))].map((id) => {
      const s = sources.get(id);
      return `<li>${esc(s.title)}, ${esc(s.provider)}. <span class="meta">Data added ${day(s.added)}. Licence: ${esc(s.licence)}.</span> `
        + `<span class="status">${esc(s.status === "draft" ? "Draft" : s.status)}</span></li>`;
    }).join("");
    if ($("foot")) $("foot").innerHTML = `Built ${esc(M.built_at.slice(0, 10))} from the stage records of this study. `
      + `<a href="${esc(new URL("../", story).href)}">Flood map</a> · <a href="${esc(M.how_computed)}" target="_blank" rel="noopener">How computed ↗</a>`;

    // outside context: each sentence names its ledger entries; the list at the end has one line per document
    const byId = new Map(ledger.map((e) => [e.id, e]));
    const used = [];
    for (const el of root.querySelectorAll("[data-src]")) {
      const ids = el.dataset.src.split(/\s+/).filter(Boolean), es = ids.map((i) => byId.get(i));
      for (const i of ids) if (!used.includes(i)) used.push(i);
      if (es.some((e) => !e || e.checked !== "S")) { el.classList.add("src-unchecked"); continue; }
      el.classList.add("ctx-src");
      el.title = "Source: " + [...new Set(es.map((e) => `${e.publisher}, ${when(e.published)}`))].join("; ") + ` (${ids.join(", ")})`;
    }
    const docs = new Map();
    for (const i of used) { const e = byId.get(i); if (!e || e.checked !== "S") continue; if (!docs.has(e.url)) docs.set(e.url, { e, ids: [] }); docs.get(e.url).ids.push(i); }
    if ($("context-sources")) $("context-sources").innerHTML = [...docs.values()].map(({ e, ids }) =>
      `<li data-ids="${esc(ids.join(" "))}"><a href="${esc(e.url)}" target="_blank" rel="noopener">${esc(e.title)} ↗</a>, ${esc(e.publisher)}, ${esc(when(e.published))}. `
      + `<span class="meta">Entries ${esc(ids.join(", "))}; read ${esc(day(e.read_on))}.</span></li>`).join("");
    return { used };
  }

  global.MozStoryText = { load, values, fill, util };
})(window);
