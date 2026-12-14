// Station layers (GeoJSON points: CO-OPS water levels, GHCNh airport stations), moved from site/app.js.
import { $, state, api, esc, GeoJsonLayer, layersOfSource, fetchJSON, fmt, ramp, rgbCss, kv, openDetail, latLon } from "./core.js";
import { drawCurve } from "./charts.js";

export async function loadGeo(l) {
  const key = `geo:${l.id}`;
  if (!state.files.has(key)) state.files.set(key, await fetchJSON(l.file));
  return state.files.get(key);
}
// a feature that is not a point (a region outline) names its own centre for the ring, the list and the panel
const at = (f) => (f.geometry.type === "Point" ? f.geometry.coordinates : (f.properties || {}).centre);
const keyOf = (l, f) => `${l.id}:${(f.properties || {}).label || at(f).join(",")}`;
// a feature may carry its own colour (stations and plants coloured by region); outlines are filled lightly
const own = (f, alpha) => { const c = (f.properties || {}).color; return c ? [c[0], c[1], c[2], f.geometry.type === "Point" ? 230 : alpha] : null; };
// a diamond marker in the feature's colour with a dark edge (style.marker "diamond"; plants on the Gust regions layer)
const diamonds = new Map();
function diamond(c) {
  const key = c.join(",");
  if (!diamonds.has(key)) diamonds.set(key, { id: `d${key}`, width: 32, height: 32, mask: false, url: `data:image/svg+xml;charset=utf-8,${encodeURIComponent(`<svg xmlns="http://www.w3.org/2000/svg" width="32" height="32"><path d="M16 2 L30 16 L16 30 L2 16 Z" fill="rgb(${key})" stroke="#141414" stroke-width="2.5"/></svg>`)}` });
  return diamonds.get(key);
}
// fit the map to a feature's own bounds (an outline) or to the bounds it names (its region), else keep the zoom
export function fitTo(f, keepZoom = true) {
  const b = f.geometry.type === "Point" ? (f.properties || {}).fit : (f.properties || {}).bounds;
  if (b) state.map.fitBounds([[b[0], b[1]], [b[2], b[3]]], { padding: 48, duration: 0 });
  else if (!keepZoom) state.map.jumpTo({ center: at(f), zoom: Math.max(state.map.getZoom(), 7) });
}
export function geoLayer(l, data) {
  const s = l.style || {};
  if (s.marker === "diamond") return new GeoJsonLayer({
    id: `geo:${l.id}`, data, pickable: true, autoHighlight: true, highlightColor: [11, 11, 11, 60],
    pointType: "icon", getIcon: (f) => diamond((f.properties || {}).color || [42, 120, 214]), iconSizeUnits: "pixels", getIconSize: (s.radius || 5) * 2.6,
    onClick: (info) => { showFeature(l, info.object); return true; },
  });
  return new GeoJsonLayer({
    id: `geo:${l.id}`, data, pickable: true, autoHighlight: true, highlightColor: [11, 11, 11, 60],
    pointType: "circle", pointRadiusUnits: "pixels", getPointRadius: s.radius || 5,
    getFillColor: (f) => own(f, 40) || s.fill || [42, 120, 214, 200], getLineColor: (f) => (f.geometry.type === "Point" ? null : own(f, 255)) || s.line || [255, 255, 255, 220],
    lineWidthUnits: "pixels", getLineWidth: s.width || 1, lineWidthMinPixels: s.width || 1,
    stroked: true, filled: true,
    onClick: (info) => { if (info.object.geometry.type !== "Point") fitTo(info.object); showFeature(l, info.object); return true; },
  });
}
// The value a station is read by on hover and in the legend: its level at 1 in 100 years when shipped, else at the rarest level shipped.
function headline(feature) {
  const c = (feature.properties || {}).curve; if (!c || !Array.isArray(c.return_periods) || !Array.isArray(c.values)) return null;
  let i = c.return_periods.indexOf(100); if (i < 0) i = c.return_periods.length - 1;
  return c.values[i] === null || c.values[i] === undefined ? null : { rp: c.return_periods[i], value: c.values[i], unit: c.unit || "" };
}
export function geoHover(l, feature) {
  const p = feature.properties || {}; const h = headline(feature);
  return `<b>${esc(p.label || l.title)}</b>${h ? `<br>${fmt(h.value)} ${esc(h.unit)} <span>· 1 in ${h.rp} years</span>` : p.hover ? `<br>${esc(p.hover)}` : ""}<br><span>${esc(l.title)}</span>`;
}
export function geoLegend(l, data) {
  const s = l.style || {};
  if (s.legend === "none") return null;
  if (s.legend === "areas") return { // outlines named by their own colour (Study area: focus box and D1)
    title: l.title, unit: `${data.features.length} ${s.noun || "areas"}`,
    rows: data.features.map((f) => ({ swatches: [{ color: rgbCss(f.properties.color), shape: "box" }], label: f.properties.label, n: f.properties.plants_inside })),
    foot: `Number: solar plants inside. ${data.features.map((f) => `${f.properties.label}: ${f.properties.extent}, ${f.properties.area_km2} km²`).join("; ")}. Click an outline for what it is used for. ${l.source}.`,
  };
  if (s.legend === "regions") { // one compact block: a key row for the three markers, then the regions in two columns, one swatch each
    const vals = data.features.map(headline).filter(Boolean).map((h) => h.value);
    return {
      title: l.title, unit: `m/s${s.records ? ` · station records ${s.records}` : ""}`, wide: true,
      keys: [{ swatches: [{ color: "#bbb", shape: "box" }], label: "region outline" }, { swatches: [{ color: "#888", shape: "dot" }], label: "station (circle)" }, { swatches: [{ color: "#888", shape: "diamond" }], label: "plant (diamond)" }],
      grid: data.features.map((f) => { const h = headline(f); const d = String(f.properties.divisions || "").split(", "); return { swatches: [{ color: rgbCss(f.properties.color), shape: "box" }], label: `${f.properties.region} ${d[0].replace(/^([A-Z]{2})-\d+ /, "$1 ")}${d.length > 1 ? `\u00a0+${d.length - 1}` : ""}`, n: h ? fmt(h.value) : null }; }),
      foot: `Number: the region's pooled 1-in-${headline(data.features[0]) ? headline(data.features[0]).rp : 50}-year gust (GEV), ${vals.length ? `${fmt(Math.min(...vals))} to ${fmt(Math.max(...vals))} m/s` : ""}. Label: the region's first climate division, +n more. Click for the panel.`,
    };
  }
  if (s.legend === "classes") return { // colour classes written by the generator into the file's legend member (Tornado crossing)
    title: l.title, unit: data.legend.unit,
    rows: data.legend.classes.map((c) => ({ color: rgbCss(c.color), label: c.label, n: c.n })),
    foot: data.legend.foot,
  };
  const hs = data.features.map(headline).filter(Boolean); const section = { title: l.title, unit: `${data.features.length} ${s.noun || "stations"}`, rows: [{ color: rgbCss(s.fill || [42, 120, 214]), label: "station; click for its levels", n: data.features.length }] };
  if (hs.length) {
    const vals = hs.map((h) => h.value); const rps = [...new Set(hs.map((h) => h.rp))];
    section.unit = hs[0].unit;
    // the record behind the levels, where the file states it per station (CO-OPS trend period)
    const years = data.features.flatMap((f) => String((f.properties || {}).trend_period || "").match(/\d{4}/g) || []).map(Number);
    if (years.length) section.unit += ` · station records ${Math.min(...years)}–${Math.max(...years)}`;
    section.foot = `1-in-${rps.length === 1 ? rps[0] : "100"}-year level across ${hs.length} ${s.noun || "stations"}: ${fmt(Math.min(...vals))} to ${fmt(Math.max(...vals))} ${hs[0].unit}. ${l.source}.`;
  } else section.foot = `${l.source}.`;
  return section;
}
export function buildStationsList() {
  const own = layersOfSource(state.source).filter((l) => l.kind === "points"); const list = $("stations-list"); const top = list.scrollTop; list.innerHTML = "";
  let count = 0;
  for (const l of own) {
    const data = state.files.get(`geo:${l.id}`); if (!data) continue;
    for (const f of data.features) {
      count++;
      const li = document.createElement("li"); const p = f.properties || {}; const h = headline(f);
      li.className = state.pick && state.pick.key === keyOf(l, f) ? "sel" : "";
      li.innerHTML = `<span>${esc(p.label || l.title)}</span><span class="mute num">${h ? `${fmt(h.value)}` : esc(p.short || "")}</span>`;
      li.onclick = () => { fitTo(f, false); showFeature(l, f); };
      list.append(li);
    }
  }
  list.scrollTop = top;
  const any = own.map((l) => state.files.get(`geo:${l.id}`)).filter(Boolean).flatMap((d) => d.features).map(headline).find(Boolean);
  const counts = own.map((l) => [l, state.files.get(`geo:${l.id}`)]).filter(([, d]) => d).map(([l, d]) => `${d.features.length} ${(l.style || {}).noun || "stations"}`).join(" · ");
  const pick = own.map((l) => (l.style || {}).pick).find(Boolean);
  $("stations-status").textContent = `${counts || `${count} stations`}${any ? `; the number is the 1-in-${any.rp}-year level, ${any.unit}` : ""}. ${pick || "Pick one for its levels or curve."}`;
}
export function showFeature(l, feature) {
  const p = feature.properties || {}; state.selected = null;
  state.pick = { kind: "point", position: at(feature), key: keyOf(l, feature) };
  openDetail(p.label ? `${p.label}` : l.title, l.title);
  const skip = new Set(["curve", "label", "color", "centre", "bounds", "fit"]); const h = headline(feature);
  const head = h ? [[`1 in ${h.rp} years`, `<span class="big">${fmt(h.value)}</span> <small>${esc(h.unit)}</small>`]] : [];
  const where = [[feature.geometry.type === "Point" ? "Location" : "Centre", latLon(at(feature)[1], at(feature)[0])]];
  if (Array.isArray(l.panel_groups)) { // grouping is declared on the layer in layers.json
    const cell = (v, f) => (f === "percent" ? `${(100 * v).toFixed(v < 0.01 ? 3 : 2)}%` : f === "percent0" ? `${(100 * v).toFixed(0)}%` : typeof v === "boolean" ? (v ? "yes" : "no") : String(v));
    const rows = [...head, ...where, "Source", ["Layer", esc(l.title)], ["From", esc(l.source)]];
    for (const g of l.panel_groups) {
      const own = g.fields.filter(([k]) => p[k] !== null && p[k] !== undefined && typeof p[k] !== "object").map(([k, label, f]) => [label || k.replaceAll("_", " "), esc(cell(p[k], f))]);
      if (own.length) rows.push(g.title, ...own);
    }
    $("detail-meta").innerHTML = kv(rows, true); $("detail-meta").dataset.groups = l.panel_groups.length;
  } else {
    const meta = [...head, ...where];
    for (const [k, v] of Object.entries(p)) if (!skip.has(k) && v !== null && typeof v !== "object") meta.push([k.replaceAll("_", " "), esc(String(v))]);
    meta.push(["Source", esc(l.source)]);
    $("detail-meta").innerHTML = kv(meta, true); delete $("detail-meta").dataset.groups;
  }
  $("detail-params").innerHTML = ""; $("detail-foot").textContent = l.caveat || "";
  const c = p.curve;
  if (c && Array.isArray(c.return_periods) && Array.isArray(c.values)) {
    $("detail-table").innerHTML = `<tr><th>Return period</th><th class="num">${esc(c.unit || "")}</th></tr>` + c.return_periods.map((t, i) => `<tr><td>1 in ${t} years</td><td class="num">${fmt(c.values[i])}</td></tr>`).join("");
    drawCurve(c.return_periods, c.values, c.unit || "", ramp(l.style && l.style.hue !== undefined ? l.style : { hue: 250, chroma: 0.14 }));
    if (c.note) $("detail-params").innerHTML = kv([["Curve", c.note]]);
  } else { $("detail-table").innerHTML = ""; $("chart").innerHTML = ""; }
  if (state.source === l.source_id) buildStationsList();
  api.drawFrame();
}
