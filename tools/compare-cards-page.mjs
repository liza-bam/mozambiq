// Side-by-side page of two layouts of a scroll story, from two qa-scrolly.mjs output folders (one PNG per step and size).
//   node tools/compare-cards-page.mjs <out dir> <left dir> <left label> <right dir> <right label> [sizes, e.g. 1440,390]
// Writes <out dir>/index.html with relative links to the screenshots; nothing is copied. Used by
// `just mozambique-compare-cards` for the ?cards=overlay experiment; the page is a decision aid, not published.
import { readdirSync, writeFileSync } from "node:fs";
import path from "node:path";
const [OUT, A, LA, B, LB, SIZES = "1440,390"] = process.argv.slice(2);
if (!B) { console.error("usage: node tools/compare-cards-page.mjs <out> <left dir> <left label> <right dir> <right label> [sizes]"); process.exit(2); }
const rel = (d, f) => path.relative(OUT, path.join(d, f));
const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
let body = "";
for (const w of SIZES.split(",")) {
  const steps = readdirSync(A).filter((f) => f.startsWith(`${w}-stage0-step`)).map((f) => Number(f.match(/step(\d+)/)[1])).sort((x, y) => x - y);
  body += `<h2>${w} px wide</h2>`;
  for (const i of steps) {
    const f = `${w}-stage0-step${i}.png`;
    body += `<section class="row w${w}"><h3>Step ${i}</h3><figure><figcaption>${esc(LA)}</figcaption><a href="${esc(rel(A, f))}"><img loading="lazy" src="${esc(rel(A, f))}" alt="${esc(LA)}, step ${i}, ${w} px"></a></figure>`
      + `<figure><figcaption>${esc(LB)}</figcaption><a href="${esc(rel(B, f))}"><img loading="lazy" src="${esc(rel(B, f))}" alt="${esc(LB)}, step ${i}, ${w} px"></a></figure></section>`;
  }
}
writeFileSync(path.join(OUT, "index.html"), `<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Story cards: ${esc(LA)} and ${esc(LB)}</title><style>
body{font:15px/1.5 system-ui,sans-serif;margin:24px;color:#0b0b0b;background:#f9f9f7} h1{font-size:22px;margin:0 0 6px} h2{margin:32px 0 8px;font-size:18px}
h3{grid-column:1/-1;margin:16px 0 0;font-size:14px;color:#52514e} .row{display:grid;grid-template-columns:1fr 1fr;gap:12px;align-items:start}
.row.w390{grid-template-columns:repeat(2,minmax(0,390px))} figure{margin:0} figcaption{font-size:13px;color:#52514e;margin-bottom:4px}
img{width:100%;height:auto;border:1px solid #ddd;border-radius:6px;display:block}</style></head><body>
<h1>Story cards: ${esc(LA)} (left) and ${esc(LB)} (right)</h1><p>One screenshot per scroll step, from qa-scrolly.mjs. Click a picture for full size.</p>${body}</body></html>
`);
console.log(`wrote ${path.join(OUT, "index.html")}`);
