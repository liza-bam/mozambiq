// Mozambique river flood, map page. Reads data/layers.json (sources and layers) and data/meta.json (numbers, disclaimer,
// limitations), written by `python -m flood_lab.page_mozambique`; types no number. The page computes only the date text of
// each layer and, for its smoke test, the count of coloured cells in one image (countWet). Images are MapLibre image
// sources whose rows the generator already spaced for Web Mercator; colours are the tokens the generator wrote into them.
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
  const day = (iso) => { const d = new Date(`${iso}T00:00:00Z`); return `${d.getUTCDate()} ${MONTHS[d.getUTCMonth()]} ${d.getUTCFullYear()}`; };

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

  // ---------- text ----------
  $("disclaimer").textContent = M.disclaimer;
  const jrc = sources.get("jrc-flood-maps");
  $("lede").textContent = `Modelled river flood depth from the ${jrc.short} (version ${M.versions.jrc_maps}, built on GloFAS v${M.versions.glofas}), `
    + `about 1 km across the whole country and 90 m around Chókwè and Guijá. Pick how rare a flood is, then zoom in or open the Chókwè and Guijá view.`;
  $("limits").innerHTML = M.limitations.map((l) => `<li>${esc(l)}</li>`).join("");
  $("foot").innerHTML = `Built ${esc(M.built_at.slice(0, 10))} from the stage ${esc(M.record.id.toUpperCase())} check of ${esc(M.from_record.find((x) => x.name === "record_created_at").value.slice(0, 10))}. `
    + `<a href="${esc(M.how_computed)}" target="_blank" rel="noopener">How computed ↗</a> · <a href="../flood/tests/" >Test gallery</a> · `
    + `<a href="${esc(M.generator)}" target="_blank" rel="noopener">How the map images are made ↗</a>`;

  // ---------- controls ----------
  function seg(el, items, get, set) {
    el.innerHTML = items.map(([id, name]) => `<button type="button" data-id="${id}" aria-pressed="${String(get()) === String(id)}">${esc(name)}</button>`).join("");
    el.onclick = (e) => { const b = e.target.closest("button"); if (b) set(b.dataset.id); };
  }
  function controls() {
    seg($("rp"), L.periods.map((p) => [p, `${p} years`]), () => state.rp, (v) => { state.rp = Number(v); render(); });
    seg($("view"), Object.entries(L.views).map(([id, v]) => [id, v.title]), () => state.view, (v) => { state.view = v; render(); fly(); });
    const p = per(state.rp);
    $("rp-figure").innerHTML = `At a flood that comes once in ${state.rp} years on average, the map gives a depth to <b>${int(p.area_km2)} km²</b> inside the country, `
      + `${int(p.area_in_permanent_water_km2)} km² of it permanent water. <a href="${esc(M.how_computed)}" target="_blank" rel="noopener">How computed ↗</a>`;
  }
  function dates(s) {
    return `Data added ${day(s.added)}${s.updated !== s.added ? `, updated ${day(s.updated)}` : ""}.`;
  }
  function layerList() {
    $("layers").innerHTML = ["depth", "water", "provinces"].map((g) => {
      const l = layerOf(g), s = sources.get(l.source_id);
      return `<li><label><input type="checkbox" data-group="${g}" ${state.show[g] ? "checked" : ""}> ${esc(l.title)}</label>
        <p class="meta">${dates(s)}</p>
        <p class="meta">${esc(s.short)}: ${esc(s.licence)}. <span class="status" title="Not reviewed yet">${esc(s.status === "draft" ? "Draft" : s.status)}</span></p></li>`;
    }).join("");
  }
  $("layers").onchange = (e) => { const g = e.target.dataset.group; if (g) { state.show[g] = e.target.checked; render(); } };
  function legend() {
    const rows = [];
    const d = layerOf("depth").legend;
    rows.push(`<b>${esc(d.title)}, 1 in ${state.rp} years</b>`);
    for (const c of d.classes) rows.push(`<div class="row"><i style="background:var(${c.token})"></i>${esc(c.label)}</div>`);
    const w = layerOf("water").legend;
    rows.push(`<div class="gap"></div>`);
    for (const c of w.classes) rows.push(`<div class="row"><i style="background:var(${c.token})"></i>${esc(w.title)}: ${esc(c.label)}</div>`);
    rows.push(`<div class="row"><i class="line"></i>Province outline</div>`);
    if (state.view === "country") rows.push(`<p class="fig">Each square is about 1 km and shows the deepest water in it. ${esc(d.source_note)}</p>`);
    else rows.push(`<p class="fig">Each square is one 90 m pixel of the published map. ${esc(d.source_note)}</p>`);
    $("legend").innerHTML = rows.join("");
  }

  // ---------- map ----------
  let lib = null, map = null;
  const msg = (t) => ($("map-msg").textContent = t);
  const VIEWS = ["country", "chokwe"];
  function imageUrl(view, group) {
    const l = layerOf(group, view);
    return `data/${l.files ? l.files[String(state.rp)] : l.file}`;
  }
  async function makeMap() {
    const link = document.createElement("link"); link.rel = "stylesheet"; link.href = LIB_CSS;
    const cssReady = new Promise((res) => { link.onload = res; link.onerror = res; setTimeout(res, 5000); });
    document.head.appendChild(link);
    try { lib = await import(LIB); } catch (e) { return false; }
    await cssReady;
    const maplibregl = lib.default || lib;
    const b = L.views.country.bounds;
    map = new maplibregl.Map({ container: "map", style: STYLE, bounds: [[b[0], b[1]], [b[2], b[3]]], fitBoundsOptions: { padding: 16 },
      attributionControl: { compact: true, customAttribution: `Flood depth: JRC / Copernicus EMS global river flood maps ${M.versions.jrc_maps} · Boundaries: OCHA COD-AB` } });
    map.addControl(new maplibregl.NavigationControl({ showCompass: false }), "top-right");
    const ok = await new Promise((res) => { map.on("load", () => res(true)); map.on("error", () => {}); setTimeout(() => res(map.loaded()), 15000); });
    if (!ok) return false;
    // keep the attribution folded to its (i) button, as on a phone it would cover the map
    document.querySelector(".maplibregl-ctrl-attrib.maplibregl-compact-show")?.classList.remove("maplibregl-compact-show");
    const before = (map.getStyle().layers.find((l) => l.type === "symbol") || {}).id;
    for (const view of VIEWS) {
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
    const box = L.views.chokwe.bounds;
    map.addSource("chokwe-box", { type: "geojson", data: { type: "Feature", properties: {}, geometry: { type: "LineString",
      coordinates: [[box[0], box[1]], [box[2], box[1]], [box[2], box[3]], [box[0], box[3]], [box[0], box[1]]] } } });
    map.addLayer({ id: "chokwe-box", type: "line", source: "chokwe-box", paint: { "line-color": css("--ink"), "line-width": 1.2, "line-dasharray": [3, 2] } });
    return true;
  }
  let shownRp = null;
  function paint() {
    if (!map || !map.getSource("depth-country")) return;
    if (shownRp !== state.rp) {
      for (const view of VIEWS) map.getSource(`depth-${view}`).updateImage({ url: imageUrl(view, "depth") });
      shownRp = state.rp;
    }
    for (const view of VIEWS) {
      map.setLayoutProperty(`depth-${view}`, "visibility", state.show.depth && state.view === view ? "visible" : "none");
      map.setLayoutProperty(`water-${view}`, "visibility", state.show.water && state.view === view ? "visible" : "none");
    }
    for (const id of ["provinces", "province-names"]) map.setLayoutProperty(id, "visibility", state.show.provinces ? "visible" : "none");
    map.setLayoutProperty("chokwe-box", "visibility", state.view === "country" ? "visible" : "none");
  }
  function fly() {
    if (!map) return;
    const b = L.views[state.view].bounds;
    map.fitBounds([[b[0], b[1]], [b[2], b[3]]], { padding: 16, duration: 600 });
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
    controls();
    layerList();
    legend();
    paint();
  }

  render();
  const ok = await makeMap();
  if (!ok) msg("The map could not be loaded: the map library or the background map did not answer. The figures and legend work without it.");
  render();
  window.__mozambique = { state, layers: L, meta: M, map: () => map, countWet };
  document.body.dataset.ready = "1";
})();
