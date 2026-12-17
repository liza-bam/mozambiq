// Mozambique river flood story, illustrated: renders the shared words (../story-text.html, via ../story-text.js) as a
// plain article, with the stills and clips listed in media/media.json (capture-stills.mjs). No scroll engine, no map
// library: everything works with the images alone. Interactive-only parts of the cards ("Try this", place buttons,
// clickable bars) are left out; their values are in the tables.
"use strict";
(async () => {
  const $ = (id) => document.getElementById(id);
  const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
  const reduced = matchMedia("(prefers-reduced-motion: reduce)").matches;
  let T, media;
  try {
    [T, media] = await Promise.all([MozStoryText.load("../"), fetch("media/media.json").then((r) => (r.ok ? r.json() : { steps: [], clips: [] }))]);
  } catch (e) {
    document.body.dataset.error = "data";
    $("hero-text").insertAdjacentHTML("afterbegin", `<p class="hero-note">The story's data did not load (${esc(e.message)}).</p>`);
    return;
  }
  const clipFor = (step) => media.clips.find((c) => c.step === step);
  // a clip: muted, looping, inline; paused under reduced motion; a button pauses and plays it
  const video = (c) => `<div class="clip"><video muted loop playsinline preload="metadata" ${reduced ? "" : "autoplay"} poster="media/${esc(c.poster)}" aria-label="${esc(c.alt)}">`
    + `<source src="media/${esc(c.file)}" type="video/mp4"></video>`
    + `<button type="button" class="clip-toggle" aria-pressed="${reduced}">${reduced ? "Play" : "Pause"}</button></div>`;
  const figure = (i) => {
    const s = media.steps.find((x) => x.index === i), c = clipFor(i);
    if (!s && !c) return "";
    const inner = c ? video(c) : `<img src="media/${esc(s.still)}" alt="Map: ${esc(s.alt)}" width="${media.viewport[0]}" height="${media.viewport[1]}" loading="lazy">`;
    return `<figure class="still">${inner}${c ? `<figcaption class="fine">Map, ${esc(c.seconds)} s loop: ${esc(c.alt)}.</figcaption>` : ""}</figure>`;
  };

  // title card
  $("hero-text").prepend(...T.part("hero").childNodes);
  const heroClip = media.clips.find((c) => c.name === "hero-periods");
  $("hero-map").innerHTML = heroClip ? video(heroClip) : `<img src="${esc(T.data)}${esc(T.M.story_hero_files[String(T.L.default_period)])}" alt="Mozambique with the once-in-${T.L.default_period}-years river flood drawn in light blue">`;

  // the steps, in order, each with its picture
  const article = $("article");
  let kicker = "";
  T.steps().forEach((step, i) => {
    const sec = document.createElement("section");
    sec.className = "beat";
    if (step.id) sec.id = step.id;
    sec.dataset.step = String(i);
    sec.append(...step.querySelector(".scrolly-card").childNodes);
    for (const el of sec.querySelectorAll(".try, .places, #bars, #province-bars")) el.remove();
    const k = sec.querySelector(".kicker");
    if (k) { if (k.textContent === kicker) k.remove(); else kicker = k.textContent; }
    const before = sec.querySelector("ul.key, .chips, ul.tiles, details.caption, details.values, details.context");
    const fig = document.createRange().createContextualFragment(figure(i));
    if (before) before.before(fig); else sec.append(fig);
    article.append(sec);
  });
  $("beat-8").append(...T.part("after").childNodes);
  for (const el of $("beat-8").querySelectorAll(".try")) el.remove();
  $("end").prepend(...T.part("end").childNodes);
  T.fill(document);
  for (const d of document.querySelectorAll("details.caption, details.context, details.values")) d.open = true;
  for (const b of document.querySelectorAll(".clip-toggle")) {
    b.onclick = () => { const v = b.previousElementSibling; if (v.paused) { v.play(); b.textContent = "Pause"; b.setAttribute("aria-pressed", "false"); } else { v.pause(); b.textContent = "Play"; b.setAttribute("aria-pressed", "true"); } };
  }
  document.body.dataset.ready = "1";
})();
