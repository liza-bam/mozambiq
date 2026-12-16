// Mozambique river flood, map page. Reads data/layers.json (sources and layers) and data/meta.json (numbers, disclaimer,
// limitations), written by `python -m flood_lab.page_mozambique`; types no number. The page computes only the date text of
// each layer, the bar heights of the return-period chart and, for its smoke test, the count of coloured cells in one image
// (countWet). Images are MapLibre image sources whose rows the generator already spaced for Web Mercator; colours are the
// tokens the generator wrote into them.
//
// Fields from the 15 Dec 2026 redesign (docs/flood/work-items/mozambique-page-redesign.md) are read when the generator has
// written them and skipped otherwise: periods.<rp>.land_km2 (G1), reference_area (G2), crc (G3), exposure (G4),
// periods.<rp>.chokwe_land_km2 (G6), chokwe_events (G7). Without G1 the headline falls back to the total wet area and says
// that it includes permanent water.
"use strict";
(async () => {
  const LIB = "https://cdn.jsdelivr.net/npm/maplibre-gl@6.16.0/dist/maplibre-gl.mjs";
  const LIB_CSS = "https://cdn.jsdelivr.net/npm/maplibre-gl@6.16.0/dist/maplibre-gl.css";
  const STYLE = "https://tiles.openfreemap.org/styles/positron";

  const $ = (id) => document.getElementById(id);
  const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
  const int = (v) => Number(v).toLocaleString("en-GB");
  const css = (name) => getComputedStyle(document.documentElement).getPropertyValue(name).trim();
  const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
  // "d MMM yyyy" of an ISO date, read as UTC
  const day = (iso) => { const d = new Date(`${String(iso).slice(0, 10)}T00:00:00Z`); return `${d.getUTCDate()} ${MONTHS[d.getUTCMonth()]} ${d.getUTCFullYear()}`; };
  const list = (xs) => xs.length < 2 ? xs.join("") : `${xs.slice(0, -1).join(", ")} and ${xs[xs.length - 1]}`;
  const narrow = () => matchMedia("(max-width: 760px)").matches;

  let L, M;
  try {
    [L, M] = await Promise.all(["layers.json", "meta.json"].map((f) => fetch(`data/${f}`).then((r) => { if (!r.ok) throw new Error(f); return r.json(); })));
  } catch (e) {
    document.body.dataset.error = "data";
    $("lede").textContent = `The page's data did not load (${e.message}). Run python -m flood_lab.page_mozambique.`;
    return;
  }
  const sources = new Map(L.sources.map((s) => [s.id, s]));
  const state = { rp: L.default_period, view: "country", show: { depth: true, water: true, provinces: true } };
  const layerOf = (group, view = state.view) => L.layers.find((l) => l.group === group && (l.view == null || l.view === view));
  const per = (rp) => M.computed.periods[String(rp)];
  const hasLand = L.periods.every((rp) => per(rp).land_km2 != null);
  const chartValue = (rp) => (hasLand ? per(rp).land_km2 : per(rp).area_km2);
  const chokweTitle = L.views.chokwe.title;

  // ---------- fixed text ----------
  $("disclaimer").textContent = M.disclaimer;
  const jrc = sources.get("jrc-flood-maps");
  $("lede").textContent = `Modelled river flood depth from the ${jrc.short}, about 1 km across the whole country and 90 m around ${chokweTitle}. `
    + `Pick how rare a flood is; zoom in to see more detail.`;
  $("limits").innerHTML = M.limitations.map((l) => `<li>${esc(l)}</li>`).join("");
  $("computed-link").innerHTML = `<a href="${esc(M.how_computed)}" target="_blank" rel="noopener">How computed ↗</a> · `
    + `<a href="#how-made" id="to-how-made">How this map was made</a> · <a href="story/">Read the story</a>`;
  $("foot").innerHTML = `Built ${esc(M.built_at.slice(0, 10))} from the stage ${esc(M.record.id.toUpperCase())} check of ${esc(M.from_record.find((x) => x.name === "record_created_at").value.slice(0, 10))}. `
    + `<a href="${esc(M.how_computed)}" target="_blank" rel="noopener">How computed ↗</a> · <a href="../flood/tests/" >Test gallery</a> · `
    + `<a href="${esc(M.generator)}" target="_blank" rel="noopener">How the map images are made ↗</a>`;
  $("to-how-made").onclick = () => { $("how-made").open = true; };

  // "How this map was made" (G3 when present, a stand-in until then)
  {
    const sdk = M.versions["crc-sdk (M1)"];
    const body = [];
    if (M.crc) {
      body.push(`<p>Climate Risk Commons (crc-sdk ${esc(M.crc.sdk_version)}) reads these flood maps with one call:</p>`);
      body.push(`<pre><code>${esc(M.crc.call)}</code></pre>`);
      body.push(`<p>Checked on ${esc(day(M.crc.checked_on))}: all ${int(M.crc.matched_pixels)} pixels it returned match ${esc(M.crc.compared_with)}.</p>`);
    } else {
      body.push(`<p>The flood depths are read from the ${esc(jrc.short)} through Climate Risk Commons (crc-sdk ${esc(sdk)}), in one call, and checked pixel by pixel against an independent reader.</p>`);
      body.push(`<p><span class="p">[P]</span> The exact call and the check's figures appear here once the page generator writes them.</p>`);
    }
    body.push(`<p>Reading the whole country through Climate Risk Commons is slow, so the images, the areas and the chart are drawn from the same published files by that independent reader, and generated from them and the stage ${esc(M.record.id.toUpperCase())} record; no number is typed by hand. `
      + `<a href="${esc(M.how_computed)}" target="_blank" rel="noopener">How computed ↗</a> · <a href="${esc(M.generator)}" target="_blank" rel="noopener">The generator ↗</a></p>`);
    $("how-made-body").innerHTML = body.join("");
  }

  // ---------- panel ----------
  function headline() {
    const p = per(state.rp);
    const rpText = `in a flood that comes once in ${state.rp} years on average`;
    if (hasLand) {
      $("rp-figure").innerHTML = `<span class="big">${int(p.land_km2)} km²</span><span class="unit">of land under water</span>`
        + `<span class="sub">${rpText}. Counting permanent lakes and rivers too, the map gives a depth to ${int(p.area_km2)} km².</span>`;
    } else {
      $("rp-figure").innerHTML = `<span class="big">${int(p.area_km2)} km²</span><span class="unit">given a flood depth</span>`
        + `<span class="sub">${rpText}, of which ${int(p.area_in_permanent_water_km2)} km² is permanent lakes and rivers. <span class="p">[P]</span> land alone once the generator writes it.</span>`;
    }
    const R = M.reference_area;
    const ratio = p.reference_ratio ?? (state.rp === 100 && R ? R.ratio_100 : null);
    $("compare").hidden = !(R && ratio != null);
    if (R && ratio != null) $("compare").innerHTML = `About ${esc(ratio)} times the area of ${esc(R.name)} `
      + `(<a href="${esc(R.source_url)}" target="_blank" rel="noopener">${esc(R.source_title)} ↗</a>).`;
  }
  function chart() {
    const max = Math.max(...L.periods.map(chartValue));
    $("rp").innerHTML = L.periods.map((rp) => {
      const v = chartValue(rp), h = Math.max(2, Math.round((v / max) * 72));
      return `<button type="button" data-id="${rp}" aria-pressed="${state.rp === rp}" aria-label="Once in ${rp} years: ${int(v)} km²">`
        + `<span class="v">${int(v)}</span><span class="bar" style="height:${h}px"></span><span class="t">${rp}</span></button>`;
    }).join("");
    $("rp-axis").textContent = `${hasLand ? "Land under water" : "Area with a flood depth"}, km², for each return period in years. Bars start at zero.`;
    // "Read the chart values": the chart's numbers as a table, from meta.json; the chosen period is marked
    $("rp-table").innerHTML = `<table><thead><tr><th scope="col">Once in … years</th><th scope="col">${hasLand ? "Land under water, km²" : "Area with a flood depth, km²"}</th>`
      + `${hasLand ? `<th scope="col">With permanent water, km²</th>` : ""}</tr></thead><tbody>`
      + L.periods.map((rp) => `<tr${rp === state.rp ? ' class="on"' : ""}><th scope="row">${rp}</th><td>${int(chartValue(rp))}</td>${hasLand ? `<td>${int(per(rp).area_km2)}</td>` : ""}</tr>`).join("")
      + `</tbody></table>`;
  }
  $("rp").onclick = (e) => { const b = e.target.closest("button"); if (b) { state.rp = Number(b.dataset.id); render(); } };
  $("rp").onkeydown = (e) => {
    const i = L.periods.indexOf(state.rp), d = { ArrowRight: 1, ArrowUp: 1, ArrowLeft: -1, ArrowDown: -1 }[e.key];
    if (!d) return;
    const j = Math.min(L.periods.length - 1, Math.max(0, i + d));
    e.preventDefault(); state.rp = L.periods[j]; render(); $("rp").querySelector(`button[data-id="${state.rp}"]`).focus();
  };
  function place() {
    const ev = Array.isArray(M.chokwe_events) && M.chokwe_events.length ? `, which flooded in ${list(M.chokwe_events)}` : "";
    const S = M.satellite;
    const sat = S
      ? ` Against the satellite outline of ${esc(day(S.acquired))}, the flood that comes once in ${S.period} years matches best: it covers `
        + `${Math.round(100 * S.scores.hit_rate)}% of what the satellite saw flooded, and ${Math.round(100 * S.scores.false_alarm_ratio)}% of its own flood there was seen dry. `
        + `<a href="story/">See it in the story</a>.`
      : "";
    $("place").innerHTML = `${esc(chokweTitle)}, on the Limpopo${esc(ev)}.${sat} Later stages of this study model the floods here in detail.`;
    $("to-chokwe").textContent = state.view === "chokwe" ? "Back to the whole country" : `Zoom to ${chokweTitle} (90 m detail)`;
  }
  $("to-chokwe").onclick = () => go(state.view === "chokwe" ? "country" : "chokwe");
  function exposure() {
    const E = M.exposure || { status: "placeholder", stage: "M2", items: [
      { id: "people", label: "People" }, { id: "buildings", label: "Buildings" },
      { id: "cropland", label: "Cropland (ha)" }, { id: "infrastructure", label: "Infrastructure" }] };
    // an item the stage did not compute carries a note and shows a dash, not [P]
    $("exposure").innerHTML = E.items.map((it) => {
      const v = it.values ? it.values[String(state.rp)] : undefined;
      if (v == null && it.note) return `<li title="${esc(it.note)}"><span class="n na">–</span><span class="k">${esc(it.label)}: not computed</span></li>`;
      return `<li><span class="n${v == null ? " p" : ""}">${v == null ? "[P]" : int(v)}</span><span class="k">${esc(it.label)}</span></li>`;
    }).join("");
    // a one-line caption; the caveats and the notes of items not computed go into "Limits of these counts"
    const limits = [...(E.caveats || []), ...E.items.filter((it) => it.note).map((it) => it.note)];
    $("exposure-note").innerHTML = E.status === "placeholder"
      ? `Placeholders: these counts come with stage ${esc(E.stage)} of the study.`
      : `In water once in ${state.rp} years, from stage ${esc(E.stage)} of the study.`
        + (E.report ? ` Source: <a href="${esc(E.report)}" target="_blank" rel="noopener">how the counts were made ↗</a>` : "");
    $("exposure-caveats").innerHTML = limits.map((l) => `<li>${esc(l)}</li>`).join("");
    $("exposure-limits").hidden = E.status === "placeholder" || !limits.length;
  }
  function chip() {
    if (!map) { $("detail-chip").textContent = ""; return; }
    if (state.view === "chokwe") {
      const c = per(state.rp).chokwe_land_km2;
      // on phones the chip keeps to one line: the parts in .wide-only are dropped there
      $("detail-chip").innerHTML = `<b>Detail</b> · 90 m<span class="wide-only"> inside the dashed box, about 1 km outside</span>`
        + `${c != null ? ` · ${int(c)} km²<span class="wide-only"> of land under water</span>` : ""}<span class="wide-only"> · ${esc(chokweTitle)}</span>`;
    } else {
      $("detail-chip").innerHTML = `<b>Overview</b> · about 1 km cells<span class="wide-only"> · zoom into the dashed box for 90 m</span>`;
    }
  }

  // ---------- legend, layers, sources ----------
  function dates(s) {
    return `Data added ${day(s.added)}${s.updated !== s.added ? `, updated ${day(s.updated)}` : ""}.`;
  }
  function layerList() {
    $("layers").innerHTML = ["depth", "water", "provinces"].map((g) => {
      const l = layerOf(g);
      return `<li><label><input type="checkbox" data-group="${g}" ${state.show[g] ? "checked" : ""}> ${esc(l.title)}</label></li>`;
    }).join("");
  }
  $("layers").onchange = (e) => { const g = e.target.dataset.group; if (g) { state.show[g] = e.target.checked; render(); } };
  function sourceList() {
    $("sources").innerHTML = ["depth", "water", "provinces"].map((g) => {
      const l = layerOf(g), s = sources.get(l.source_id);
      return `<li><b>${esc(l.title)}</b>: ${esc(s.title)}, ${esc(s.provider)}. <span class="meta">${dates(s)} Licence: ${esc(s.licence)}.</span> `
        + `<span class="status" title="Not reviewed yet">${esc(s.status === "draft" ? "Draft" : s.status)}</span></li>`;
    }).join("");
  }
  function legend() {
    const rows = [];
    const d = layerOf("depth").legend;
    rows.push(`<b>${esc(d.title)}, 1 in ${state.rp} years</b>`);
    for (const c of d.classes) rows.push(`<div class="row"><i style="background:var(${c.token})"></i>${esc(c.label)}</div>`);
    const w = layerOf("water").legend;
    rows.push(`<div class="gap"></div>`);
    for (const c of w.classes) rows.push(`<div class="row"><i style="background:var(${c.token})"></i>${esc(w.title)}: ${esc(c.label)}</div>`);
    rows.push(`<div class="row"><i class="line"></i>Province outline</div>`);
    rows.push(`<p class="fig">${state.view === "country" ? "Each square is about 1 km and shows the deepest water in it." : "Inside the dashed box each square is one 90 m pixel of the published map; outside it, about 1 km squares showing the deepest water in each."}</p>`);
    $("legend").innerHTML = rows.join("");
  }

  // ---------- map ----------
  let lib = null, map = null, detailZoom = Infinity;
  const msg = (t) => ($("map-msg").textContent = t);
  const VIEWS = ["country", "chokwe"];
  const PANE_W = 392; // floating panel width plus its margins, kept clear when framing the map on wide screens
  const pad = () => (narrow() ? 16 : { top: 56, bottom: 24, left: PANE_W, right: 260 });
  const bbox = (v) => { const b = L.views[v].bounds; return [[b[0], b[1]], [b[2], b[3]]]; };
  function imageUrl(view, group) {
    const l = layerOf(group, view);
    return `data/${l.files ? l.files[String(state.rp)] : l.file}`;
  }
  function frameUrl(group) {
    const l = layerOf(group, "country");
    return `data/${l.frame_files ? l.frame_files[String(state.rp)] : l.frame_file}`;
  }
  async function makeMap() {
    const link = document.createElement("link"); link.rel = "stylesheet"; link.href = LIB_CSS;
    const cssReady = new Promise((res) => { link.onload = res; link.onerror = res; setTimeout(res, 5000); });
    document.head.appendChild(link);
    try { lib = await import(LIB); } catch (e) { return false; }
    await cssReady;
    const maplibregl = lib.default || lib;
    map = new maplibregl.Map({ container: "map", style: STYLE, bounds: bbox("country"), fitBoundsOptions: { padding: pad() },
      attributionControl: { compact: true, customAttribution: `Flood depth: JRC / Copernicus EMS global river flood maps ${M.versions.jrc_maps} · Boundaries: OCHA COD-AB` } });
    map.addControl(new maplibregl.NavigationControl({ showCompass: false }), "top-right");
    const ok = await new Promise((res) => { map.on("load", () => res(true)); map.on("error", () => {}); setTimeout(() => res(map.loaded()), 15000); });
    if (!ok) return false;
    // keep the attribution folded to its (i) button, as on a phone it would cover the map
    document.querySelector(".maplibregl-ctrl-attrib.maplibregl-compact-show")?.classList.remove("maplibregl-compact-show");
    const before = (map.getStyle().layers.find((l) => l.type === "symbol") || {}).id;
    for (const view of VIEWS) {
      // around the 90 m images: the country images with the Chókwè box cut out, drawn beneath them
      if (view === "chokwe") for (const group of ["depth", "water"]) {
        const l = layerOf(group, "country"), id = `${group}-frame`;
        if (!l.frame_files && !l.frame_file) continue;
        map.addSource(id, { type: "image", url: frameUrl(group), coordinates: l.coordinates });
        map.addLayer({ id, type: "raster", source: id, layout: { visibility: "none" },
          paint: { "raster-resampling": "nearest", "raster-fade-duration": 0, "raster-opacity": group === "depth" ? 0.9 : 0.85 } }, before);
      }
      for (const group of ["depth", "water"]) {
        const l = layerOf(group, view), id = `${group}-${view}`;
        map.addSource(id, { type: "image", url: imageUrl(view, group), coordinates: l.coordinates });
        map.addLayer({ id, type: "raster", source: id, layout: { visibility: "none" },
          paint: { "raster-resampling": "nearest", "raster-fade-duration": 0, "raster-opacity": group === "depth" ? 0.9 : 0.85 } }, before);
      }
    }
    const prov = layerOf("provinces");
    const geo = await fetch(`data/${prov.file}`).then((r) => r.json());
    map.addSource("provinces", { type: "geojson", data: geo });
    map.addLayer({ id: "provinces", type: "line", source: "provinces", filter: ["==", ["get", "kind"], "outline"],
      paint: { "line-color": css("--ink-2"), "line-width": 1, "line-opacity": 0.7 } }, before);
    map.addLayer({ id: "province-names", type: "symbol", source: "provinces", filter: ["==", ["get", "kind"], "label"],
      layout: { "text-field": ["get", "name"], "text-font": ["Noto Sans Regular"], "text-size": 12 },
      paint: { "text-color": css("--ink-2"), "text-halo-color": css("--surface"), "text-halo-width": 1.5 } });
    // the Chókwè and Guijá box: outline, an invisible fill to click, and its label
    const box = L.views.chokwe.bounds;
    const ring = [[box[0], box[1]], [box[2], box[1]], [box[2], box[3]], [box[0], box[3]], [box[0], box[1]]];
    map.addSource("chokwe-box", { type: "geojson", data: { type: "FeatureCollection", features: [
      { type: "Feature", properties: { kind: "area" }, geometry: { type: "Polygon", coordinates: [ring] } },
      { type: "Feature", properties: { kind: "label", name: `${chokweTitle} · 90 m detail` }, geometry: { type: "Point", coordinates: [(box[0] + box[2]) / 2, box[3]] } }] } });
    map.addLayer({ id: "chokwe-hit", type: "fill", source: "chokwe-box", filter: ["==", ["get", "kind"], "area"], paint: { "fill-color": css("--ink"), "fill-opacity": 0.04 } });
    map.addLayer({ id: "chokwe-box", type: "line", source: "chokwe-box", filter: ["==", ["get", "kind"], "area"],
      paint: { "line-color": css("--ink"), "line-width": 1.5, "line-dasharray": [3, 2] } });
    map.addLayer({ id: "chokwe-label", type: "symbol", source: "chokwe-box", filter: ["==", ["get", "kind"], "label"],
      layout: { "text-field": ["get", "name"], "text-font": ["Noto Sans Bold"], "text-size": 12, "text-anchor": "bottom", "text-offset": [0, -0.4] },
      paint: { "text-color": css("--ink"), "text-halo-color": css("--surface"), "text-halo-width": 2 } });
    map.on("click", "chokwe-hit", () => { if (state.view === "country") go("chokwe"); });
    map.on("mouseenter", "chokwe-hit", () => { if (state.view === "country") map.getCanvas().style.cursor = "pointer"; });
    map.on("mouseleave", "chokwe-hit", () => { map.getCanvas().style.cursor = ""; });
    // the 90 m layer takes over once the box is about half the screen or more
    const setDetailZoom = () => { const cam = map.cameraForBounds(bbox("chokwe"), { padding: pad() }); detailZoom = cam ? cam.zoom - 1 : Infinity; };
    setDetailZoom(); map.on("resize", setDetailZoom);
    map.on("moveend", () => { const v = viewFromCamera(); if (v !== state.view) { state.view = v; render(); } });
    return true;
  }
  function viewFromCamera() {
    const c = map.getCenter(), b = L.views.chokwe.bounds, m = 0.5;
    const near = c.lng > b[0] - m && c.lng < b[2] + m && c.lat > b[1] - m && c.lat < b[3] + m;
    return map.getZoom() >= detailZoom && near ? "chokwe" : "country";
  }
  function go(view) {
    state.view = view; render();
    if (map) map.fitBounds(bbox(view), { padding: pad(), duration: matchMedia("(prefers-reduced-motion: reduce)").matches ? 0 : 900 });
  }
  let shownRp = null;
  function paint() {
    if (!map || !map.getSource("depth-country")) return;
    if (shownRp !== state.rp) {
      for (const view of VIEWS) map.getSource(`depth-${view}`).updateImage({ url: imageUrl(view, "depth") });
      if (map.getSource("depth-frame")) map.getSource("depth-frame").updateImage({ url: frameUrl("depth") });
      shownRp = state.rp;
    }
    for (const view of VIEWS) {
      map.setLayoutProperty(`depth-${view}`, "visibility", state.show.depth && state.view === view ? "visible" : "none");
      map.setLayoutProperty(`water-${view}`, "visibility", state.show.water && state.view === view ? "visible" : "none");
    }
    for (const id of ["provinces", "province-names"]) map.setLayoutProperty(id, "visibility", state.show.provinces ? "visible" : "none");
    for (const group of ["depth", "water"]) {
      if (map.getLayer(`${group}-frame`)) map.setLayoutProperty(`${group}-frame`, "visibility", state.show[group] && state.view === "chokwe" ? "visible" : "none");
    }
    // the dashed box stays in the detail view, where it marks the edge of the 90 m images
    for (const id of ["chokwe-label", "chokwe-hit"]) map.setLayoutProperty(id, "visibility", state.view === "country" ? "visible" : "none");
    map.setLayoutProperty("chokwe-box", "visibility", "visible");
  }

  // ---------- the smoke test's count: coloured cells of one image, one output row per grid row ----------
  async function countWet(view = "country", rp = L.default_period) {
    const l = layerOf("depth", view), url = `data/${l.files[String(rp)]}`;
    const img = new Image();
    await new Promise((res, rej) => { img.onload = res; img.onerror = rej; img.src = url; });
    const c = document.createElement("canvas"); c.width = img.width; c.height = img.height;
    const ctx = c.getContext("2d", { willReadFrequently: true }); ctx.drawImage(img, 0, 0);
    const px = ctx.getImageData(0, 0, img.width, img.height).data;
    let n = 0, row = 0;
    for (const r of l.grid.row_repeats) {
      for (let x = 0, at = row * img.width * 4; x < img.width; x++, at += 4) if (px[at + 3] > 0) n++;
      row += Number(r);
    }
    return n;
  }

  function render() {
    headline();
    chart();
    place();
    exposure();
    layerList();
    sourceList();
    legend();
    chip();
    paint();
  }

  if (narrow()) $("maplegend").open = false;
  render();
  const ok = await makeMap();
  if (!ok) msg("The map could not be loaded: the map library or the background map did not answer. The figures and legend work without it.");
  render();
  window.__mozambique = { state, layers: L, meta: M, map: () => map, countWet, go };
  document.body.dataset.ready = "1";
})();
