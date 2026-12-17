// Methods (hail project): a reading page built from the same files the maps use.
// Curves are shipped as values by src/crc_lab/risk_layer.py (v1 and v0); the controls pick among them.
// Statewide facts (bands, the S-a check) come from report 13's data through curves.json; no number is typed.
import { esc, fmtUSD, fmtInt } from "../shared/util.js";
import { lineChart } from "./charts.js";

const GH = "https://github.com/shlyakh/crc-lab/blob/main/";
const json = (url) => fetch(url).then((r) => { if (!r.ok) throw new Error(`${url.split("/").pop()} ${r.status}`); return r.json(); });
const done = new Set();
const ph = '<span class="pill ph" title="Placeholder: no source for this value">placeholder</span>';
const P = '<span class="pill ph" title="Placeholder: no source for this curve or value">[P]</span>';
const pct = (v, d = 0) => `${(100 * v).toFixed(d)}%`;
// v1 glass classes (pv_hail_v1.json) and the stow direction cases of pv_hail_v1.Case
const GLASS = { glass_glass_2_0: "2.0 mm glass-glass (plants from 2021)", glass_backsheet_3_2: "3.2 mm glass, backsheet (older plants)", glass_glass_3_2_2_0: "3.2/2.0 mm glass-glass (thicker glass, measure M4)", glass_glass_4_0: "4.0 mm glass (measure M4, sensitivity)" };
const DIRECTION = { uniform: "at any angle to the wind", sheltered_side: "tracker turns the face to its sheltered side (measure M1)", away: "always fully away from the wind (M1 upper bound)" };
// the v1 inputs the Risk tab lists for a tracker plant, by their key in plants.json's v1 block
const V1_INPUTS = { stow_tilt_deg: "stow angle", time_needed_min: "time needed to stow", actuation: "share of trackers that reach stow", trigger: "the alert that triggers stow (NWS warning)", rule: "hail stow before wind stow", stone_drift_factor: "stones drift with the gust", direction: "direction of the stowed face to the wind", inelastic_at_75_deg: "extra energy of angled impacts at 75°", inelastic_shape: "that extra energy at other angles", module_cost_share: "modules' share of plant value" };

export async function showMethods(el, dataUrl) {
  if (done.has(el.id)) return;
  const root = dataUrl.replace(/data\/?$/, "");
  const [plants, curves, registry] = await Promise.all([json(`${dataUrl}assets/plants.json`), json(`${dataUrl}assets/curves.json`), json(`${root}layers.json`)]);
  const t = plants.totals, rule = plants.rule, d = curves.solar.defaults, v = plants.v1, C = curves.v1, sw = curves.statewide, sa = sw.s_a_check;
  const big = plants.plants.filter((p) => p.mw >= 20), sum = (f) => big.reduce((a, p) => a + (p[f] ?? 0), 0);
  const hail = registry.sources.filter((s) => s.origin === "crc-lab");
  const placeholders = Object.keys(V1_INPUTS).filter((k) => v[k]?.tag === "[P]");
  const bandsOf = (region) => sw.bands.filter((b) => b.region === region);
  const bandList = (bs) => bs.map((b) => esc(b.band)).join(", ");
  const regions = [...new Set(sw.bands.map((b) => b.region))];
  const screening = `<span class="pill" title="Loss on a regional radar event set: a screening value, not a site assessment.">${esc(v.label)}</span>`;
  const ps = v.p_stow;
  el.innerHTML = `<div class="doc-in">
    <h2>Methods</h2>
    <p class="lead">How the hail-loss figures on the Risk tab are produced, what they rest on, and where they are weak.</p>
    <div class="tiles">
      <div class="tile"><b>${t.plants}</b><span>Texas solar plants in the EIA list (${big.length} of 20 MW or more)</span></div>
      <div class="tile"><b>${fmtUSD(t.value)}</b><span>replacement value at benchmark cost</span></div>
      <div class="tile"><b>${fmtUSD(t.v1_usd)}</b><span>expected hail loss a year, v1 on the radar event sets (${esc(v.label)})</span></div>
      <div class="tile"><b>${fmtUSD(t.v0r_usd)}</b><span>v0 on the same radar events, the comparison (${fmtUSD(t.loss_usd)} with v0 from storm reports as reported)</span></div>
    </div>
    <p><b>These are screening numbers</b> ${screening}: hail from a regional radar event set, not a site assessment. The damage curve v1 rests on laboratory breakage tables and on ${placeholders.length} inputs that have no source and are placeholders: ${placeholders.map((k) => esc(V1_INPUTS[k])).join(", ")}. The plant panel on the Risk tab lists each with its value. Read the results as orders of magnitude and as a ranking, not as prices.</p>

    <h3>From radar hail to loss at a plant</h3>
    <div class="flow" id="m-flow-v1">
      <div class="box"><b>Radar hail</b>Hail swaths from weather radar (MESH, the radar's estimate of the largest hail), over the whole of Texas and a margin around it.</div>
      <div class="box"><b>Hail size</b>MESH is converted to the hail size people report, with a conversion fitted on pairs of radar and storm reports in the northern study area; the same conversion is used statewide (decision S-a).</div>
      <div class="box"><b>Event sets by band</b>Texas is cut into bands of longitude, ${regions.map((r) => `${esc(r)}: ${bandList(bandsOf(r))}`).join("; ")} ${P}. Within each band the observed swaths are moved around at random to make ${fmtInt(sw.synthetic_years)} synthetic years.</div>
      <div class="box"><b>Damage per event</b>The v1 solar curve turns the hail size at the plant into a share of plant value lost, with the plant's glass and mounting, the chance that trackers are stowed, and the wind.</div>
      <div class="box"><b>A year</b>A year's damage is added over its events and capped at the plant's value. The mean over the synthetic years is the expected loss per year; the loss of 1 year in 100 is read from the same years.</div>
    </div>
    <div class="flow-side"><b>Comparisons kept on the Risk tab.</b> <b>v0 on the same radar events:</b> the same event sets with the version-0 curve, so the two curves are compared like for like. <b>v0 from storm reports:</b> the first approach, from hail reports around each plant (described below). <b>Hail, wind and tornado together</b> ${P}: the plant panel also shows a composite, ${fmtUSD(t.comp_usd)} a year for all plants: hail v1 on the modules, thunderstorm wind on modules and racking, tornado on every exposed part, each part capped at its value. Wind and tornado curves are placeholders; wind is thunderstorm wind only, no hurricanes (decision S-c).</div>
    <p>Plant value is capacity × a national benchmark cost per kW (NREL ATB), not the plant's own cost or insured value. Plants under 20 MW (${t.plants - big.length} of ${t.plants}, mostly rooftop and parking arrays) are hidden on the Risk tab by default; the ${big.length} larger plants carry ${fmtUSD(sum("v1_usd"))} of the ${fmtUSD(t.v1_usd)} (v1).</p>

    <h3>Damage curve of a solar plant (v1)</h3>
    <p>The curve maps hail size to a share of plant value lost, for a tracker plant. It is drawn here from values computed with the curve's parameter file (${esc(C.curve_id)}, schema ${esc(C.schema)}, as of ${esc(C.as_of)}); the Risk tab uses the main case, marked below. What it adds to v0:</p>
    <ul>
      <li><b>Glass classes.</b> Breakage of module glass from the Kiwa PVEL hail stress test for 2.0 mm glass-glass and 3.2 mm glass-backsheet; two thicker classes are the 3.2 mm table moved by an energy factor (${Object.entries(C.glass).filter(([, g]) => g.energy_factor !== 1).map(([k, g]) => `${esc(GLASS[k] ?? k)}: × ${g.energy_factor}${g.tag === "[P]" ? ` ${P}` : `, ${esc(g.tag.replace("[S]", "sourced"))}`}`).join("; ")}). Each plant gets one of the first two by the year it came online.</li>
      <li><b>Tracker stow.</b> A stowed tracker (${C.stow_tilt_deg.value}° ${ph}) takes the stone at an angle and so less energy. The chance that it is stowed is a product: the alert is issued (${ps.alert}) × it comes early enough for the time needed to stow (${ps.lead}) × the tracker reaches stow (${ps.actuation}) = ${ps.p_stow.toFixed(3)}. Hail first: a tracker stowed for hail stays stowed in strong wind. Fixed-tilt plants sit at their own tilt.</li>
      <li><b>Wind.</b> Stones drift with the gust, so a face turned toward the wind is hit harder and one turned away less. The gust during hail comes from ${fmtInt(v.gust_given_hail.events)} radar hail events with a measured gust.</li>
      <li><b>Angled impacts.</b> An angled stone delivers more energy than the simple elastic rule says: × (1 + ${v.inelastic_at_75_deg.value}) at 75° (one lab sensor), the shape at other angles ${ph}.</li>
      <li><b>Value.</b> The curve tops out at the modules' share of plant value, ${C.module_cost_share.value} ${ph}.</li>
    </ul>
    <div class="ctl">
      <label>Glass <select id="m1-glass">${Object.keys(C.plant).map((k) => `<option value="${k}">${esc(GLASS[k] ?? k)}</option>`).join("")}</select></label>
      <label>Chance stowed <input id="m1-p" type="range" min="0" max="${C.stow_chances.length - 1}" step="1"> <output id="m1-p-o"></output></label>
      <label>Stowed face ${ph} <select id="m1-dir">${C.directions.map((k) => `<option value="${k}">${esc(DIRECTION[k] ?? k)}${k === C.main.direction ? " (main)" : ""}</option>`).join("")}</select></label>
      <button id="m1-reset" class="btn" style="margin-left:0">Main case</button>
    </div>
    <div id="m-solar-v1"></div>
    <p class="meta"><b>Solid:</b> v1 with the settings above. <b>Dashed:</b> v0 for the same glass at its defaults (stow ${d.stow_tilt_deg}°, chance stowed ${d.p_stow}), where v0 has that glass. <b>Thin lines:</b> v1 never stowed and always stowed, same glass and face. Stow angle ${C.stow_tilt_deg.value}° throughout.</p>

    <h4>v0 (comparison)</h4>
    <p>The version-0 curve, still used for the comparisons: module glass breakage from the Kiwa PVEL hail stress test, a stow adjustment (a tilted module takes less normal impact energy, no wind), and the modules' share of plant value. Move the sliders to see how the two stow placeholders move the curve.</p>
    <div class="ctl">
      <label>Glass <select id="m-glass"><option value="glass_glass_2.0">2.0 mm glass-glass (plants from 2021)</option><option value="glass_backsheet_3.2">3.2 mm glass, backsheet (older plants)</option></select></label>
      <label>Stow angle ${ph} <input id="m-tilt" type="range" min="0" max="${curves.solar.stow_tilts_deg.length - 1}" step="1"> <output id="m-tilt-o"></output></label>
      <label>Chance stowed ${ph} <input id="m-p" type="range" min="0" max="${curves.solar.stow_chances.length - 1}" step="1"> <output id="m-p-o"></output></label>
      <button id="m-reset" class="btn" style="margin-left:0">Defaults</button>
    </div>
    <div id="m-solar"></div>
    <p class="meta"><b>Measured on:</b> ${esc(curves.solar.meta.native_metric)}. <b>Source:</b> ${esc(curves.solar.meta.source)}. <b>Confidence:</b> ${esc(curves.solar.meta.confidence)}. Schema ${esc(curves.schema)}, as of ${esc(curves.as_of)}. The curve tops out at the module cost share, ${d.module_cost_share} ${ph}.</p>
    <p>Direction of error, both versions: the lab fires stones of the stated size at every module, while a report or a converted radar size gives the largest stone, so unstowed damage is likely too high. For stowed modules field evidence conflicts.</p>
    <h4>Buildings and cars</h4>
    <p>Version-0 curves; no buildings or cars are in the loss yet. Two building curves bracket the answer: Swiss insurance claims (low: averaged over every building in a radar cell) and a roof curve from engineering thresholds (high: assumes the hail fell on the roof). Note the different vertical scales.</p>
    <div class="grid3"><div id="m-bld-swiss"></div><div id="m-bld-roof"></div><div id="m-car"></div></div>
    <p class="meta"><b>Sources:</b> ${esc(curves.buildings.swiss.meta.source)}; ${esc(curves.buildings.roof.meta.source)}. Roof cost share ${curves.buildings.roof.defaults.roof_cost_share} and the roof curve's spread are placeholders. The Swiss curves were calibrated on radar hail size, not observed size, and are fed observed sizes here.</p>

    <h3>The comparison: v0 from storm reports</h3>
    <div class="flow" id="m-flow-v0">
      <div class="box"><b>Hail reports</b>Located reports with a size, ${esc(plants.periods.reports)}, Texas and its four neighbouring states (NOAA Storm Events).</div>
      <div class="box"><b>Report circle</b>Around the plant, grown until it holds ${rule.n_target} reports; never under ${rule.min_radius_km} km or over ${rule.max_radius_km} km; clipped to where reports can exist.</div>
      <div class="box"><b>Events at the plant</b>Each report stands for hail of its size over <span class="ph">${rule.footprint_km2} km²</span> ${ph}. The plant is a disc of its array area. Rate = reports ÷ circle area ÷ years.</div>
      <div class="box"><b>Damage per event</b>The v0 solar curve turns hail size into a share of plant value lost, with the plant's glass type and mounting; scaled by the share of the plant covered.</div>
      <div class="box"><b>A year</b>Events arrive at random. A year's damage shares are added and capped at full loss. Times plant value = expected loss per year.</div>
    </div>
    <div class="flow-side"><b>Bias-corrected variants.</b> Reports are sparse where few people live. A model gives every cell a reporting rate from population and roads. <b>Per cell:</b> the rate at step 3 is divided by the mean reporting rate of the cells in the plant's circle (${fmtUSD(t.loss_usd_c)} for all plants). <b>Per region:</b> the circle is dropped; the rate is the reports in the plant's model region ÷ (years × sum of reporting rate × cell area), and the region's report sizes are pooled (${fmtUSD(t.loss_usd_r)}). Hail sizes are not changed by either. Plants whose per-cell factor is above ${plants.factor_warning_above} are marked.</div>
    <p>With reports, expected damage does not depend on the plant's size (checked in the build for every plant): a larger plant is hit more often, but each hit covers a smaller share of it.</p>

    <h3>Hail records used</h3>
    <div style="overflow-x:auto"><table class="plain"><thead><tr><th>Record</th><th>What it is</th><th>Licence</th></tr></thead><tbody>
      ${hail.map((s) => `<tr><td>${esc(s.title)}</td><td>${esc(s.short || s.returns || "")}</td><td>${esc(s.licence || "")}</td></tr>`).join("")}
    </tbody></table></div>
    <p>The Hail evidence tab shows each of them on the map. Storm reports say where people saw hail; radar says where hail probably fell, and sees many more hail days than reports.</p>

    <h3>Known limits</h3>
    <ul>
      <li>Every v1 figure is ${esc(v.label)}: a band's event set gives every plant in it the band's hail climate, moved at random; it is not a site assessment.</li>
      <li>One conversion from radar to hail size for the whole state, fitted on northern pairs. A check (not a refit) on ${fmtInt(sa.south_pairs_with_report)} southern pairs of radar and a report found southern reports smaller: ${pct(sa.south_share_at_or_below_median)} of them lie at or below the conversion's median, against ${pct(sa.north_share_at_or_below_median)} in the north. The conversion's spread is the largest uncertainty in the loss.</li>
      <li>Band edges are placeholders ${P}, read from radar hail rates by degree of longitude; low rates in the far west may be radar coverage.</li>
      <li>${placeholders.length} inputs of the v1 curve are placeholders (listed above); the direction of the stowed face to the wind moves the loss most (the face selector above).</li>
      <li>Glass type is set by the year the plant came online; no source lists the modules. Thin-film plants follow the same rule for lack of a table.</li>
      <li>The composite's wind and tornado curves are placeholders ${P}; wind is thunderstorm wind only, so hurricane winds at coastal plants are left out (decision S-c).</li>
      <li>The comparison from storm reports follows where people live and drive; its bias correction is a first model, and a report's size is assumed over its whole footprint.</li>
    </ul>

    <h3>Read more</h3>
    <ul>
      <li><a href="${GH}docs/reports/13-statewide.md">Report 13: statewide hail v1, composite and measures</a> · <a href="${GH}docs/reports/10-hail-damage-v1.md">Report 10: hail damage v1</a></li>
      <li><a href="${GH}docs/reports/11-components.md">Report 11: a plant as components (the composite)</a> · <a href="${GH}docs/reports/12-measures.md">Report 12: resilience measures</a></li>
      <li><a href="${GH}src/crc_lab/impacts/pv_hail_v1.json">The v1 parameter file, with a tag and source on every value</a> · <a href="${GH}docs/requirements-hail-impact-v0.md">the v0 specification</a></li>
      <li><a href="${GH}docs/algorithms.md">Every calculation, with formulas and weaknesses</a> · <a href="${GH}docs/reports/8-radar-hail-north.md">Report 8: radar hail, conversion and bands</a></li>
      <li><a href="${GH}docs/reports/5-hail-impact.md">Phase 5 report: v0 and loss from reports</a> · <a href="${GH}docs/reports/5-reporting-bias.md">The reporting-bias model</a> · <a href="${GH}docs/data-sources.md">Data source catalog</a></li>
    </ul>
    <div id="m-video"></div>
  </div>`;

  const S = curves.solar, xs = curves.d_mm, $ = (id) => el.querySelector(`#${id}`);
  const marks = [{ x: 25.4, label: "1 in" }, { x: 50.8, label: "2 in" }, { x: 76.2, label: "3 in" }];
  const at50 = xs.indexOf(50);
  // v1: the selected curve solid, v0 (same glass, its defaults) dashed, never / always stowed thin
  const iMain = C.stow_chances.indexOf(C.main.p_stow), v0Key = `${d.stow_tilt_deg}|${d.p_stow}`;
  const reset1 = () => { $("m1-glass").value = C.main.glass_class; $("m1-p").value = iMain; $("m1-dir").value = C.main.direction; draw1(); };
  function draw1() {
    const glass = $("m1-glass").value, i = +$("m1-p").value, dir = $("m1-dir").value, p = C.stow_chances[i], set = C.plant[glass][dir];
    $("m1-p-o").textContent = `${p.toFixed(2)}${i === iMain ? " (main)" : ""}`;
    const v0glass = C.glass[glass].v0, series = [{ label: "v1, selected", ys: set[i], color: "var(--c3)", width: 2.5 }];
    if (v0glass) series.push({ label: "v0, same glass, its defaults", ys: S.plant[v0glass][v0Key], color: "var(--report)", width: 1.5, dash: "5 3" });
    series.push({ label: "v1 never stowed", ys: set[C.stow_chances.indexOf(0)], color: "var(--mute)", width: 1 }, { label: `v1 always stowed at ${C.stow_tilt_deg.value}°`, ys: set[C.stow_chances.indexOf(1)], color: "var(--mute)", width: 1, dash: "2 3" });
    const main = glass === C.main.glass_class && i === iMain && dir === C.main.direction;
    lineChart($("m-solar-v1"), { title: `Solar plant (v1): share of plant value lost${main ? ", main case" : ""}`, sub: `if hail of this size covers the plant · ${GLASS[glass] ?? glass} · stowed with chance ${p.toFixed(2)}, face ${DIRECTION[dir] ?? dir}${v0glass ? "" : " · v0 has no curve for this glass"}`, xs, width: 720, height: 260, series, marks });
    el.dataset.v1Key = `${glass}|${dir}|${i}`; el.dataset.v1At2in = String(set[i][at50]);
  }
  for (const id of ["m1-glass", "m1-p", "m1-dir"]) $(id).addEventListener("input", draw1);
  $("m1-reset").onclick = reset1; reset1();
  const reset = () => { $("m-glass").value = d.glass_class; $("m-tilt").value = S.stow_tilts_deg.indexOf(d.stow_tilt_deg); $("m-p").value = S.stow_chances.indexOf(d.p_stow); draw(); };
  const key = (tilt, p) => `${tilt}|${p}`;
  function draw() {
    const glass = $("m-glass").value, tilt = S.stow_tilts_deg[+$("m-tilt").value], p = S.stow_chances[+$("m-p").value];
    $("m-tilt-o").textContent = `${tilt}°`; $("m-p-o").textContent = p.toFixed(2);
    const set = S.plant[glass];
    lineChart($("m-solar"), { title: "Solar plant (v0): share of plant value lost", sub: `if hail of this size covers the plant · stow ${tilt}°, stowed with chance ${p}`, xs, width: 720, height: 260,
      series: [{ label: "Selected settings", ys: set[key(tilt, p)], color: "var(--c3)", width: 2.5 }, { label: "Never stowed", ys: set[key(tilt, 0)], color: "var(--report)", width: 1.5, dash: "5 3" }, { label: `Always stowed at ${tilt}°`, ys: set[key(tilt, 1)], color: "var(--mute)", width: 1.5, dash: "2 3" }],
      marks });
    el.dataset.solarKey = `${glass}|${key(tilt, p)}`; el.dataset.solarAt2in = String(set[key(tilt, p)][xs.indexOf(50)]);
  }
  for (const id of ["m-glass", "m-tilt", "m-p"]) $(id).addEventListener("input", draw);
  $("m-reset").onclick = reset; reset();
  const B = curves.buildings;
  lineChart($("m-bld-swiss"), { title: "Buildings: Swiss claims curve", sub: "share of building value · lower bound", xs, width: 330, height: 200, digits: 2, series: [{ label: "Damage ratio", ys: B.swiss.damage_ratio, color: "var(--c3)" }] });
  lineChart($("m-bld-roof"), { title: "Buildings: roof curve", sub: "share of building value · upper bound", xs, width: 330, height: 200, digits: 0, series: [{ label: "Laminated shingle", ys: B.roof.asphalt_laminated, color: "var(--c3)" }, { label: "3-tab shingle", ys: B.roof.asphalt_3tab, color: "var(--report)", dash: "5 3" }] });
  lineChart($("m-car"), { title: "Cars: Swiss fleet curve", sub: "share of insured value · general fleet, not open lots", xs, width: 330, height: 200, digits: 2, series: [{ label: "Damage ratio", ys: curves.cars.swiss.damage_ratio, color: "var(--c3)" }] });
  $("m-video").innerHTML = `<h3>The tour, recorded</h3><p>The same tour as the Tour button at the top right, about 35 seconds.</p><video controls preload="none" src="${root}demo.webm"></video>`;
  done.add(el.id); document.body.dataset.methods = "1";
}
