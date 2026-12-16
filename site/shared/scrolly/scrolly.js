// scrolly.js: a scroll-driven story engine with no dependencies.
//
// A story is a sticky STAGE (a map, a chart, anything) with STEPS (cards) that scroll over it. The step whose
// box crosses the middle of the viewport is active; the engine tells you which one, and you change the stage.
// The method follows StanAlt/interactivedatastory (MIT): sticky stage plus steps, IntersectionObserver with a
// -50% root margin, cards that let clicks through to the stage. This file is framework-free and knows nothing
// about the page that uses it. See README.md.
//
//   const s = Scrolly.create({
//     root: document.querySelector(".scrolly"),     // holds .scrolly-stage and .scrolly-steps
//     onStep: (index, el, info) => { ... },          // info = { direction: "down" | "up", reduced: bool }
//   });
//   s.goTo(3);   // scroll a step into view
//   s.destroy();
(function (global) {
  "use strict";
  function create(opts) {
    const root = opts.root;
    if (!root) throw new Error("Scrolly.create: root is required");
    const steps = Array.from(root.querySelectorAll(opts.stepSelector || ".scrolly-step"));
    const reducedQuery = global.matchMedia ? global.matchMedia("(prefers-reduced-motion: reduce)") : { matches: false };
    let active = -1, lastY = global.scrollY;

    steps.forEach((el, i) => { el.dataset.scrollyIndex = String(i); });

    function activate(i) {
      if (i === active || i < 0 || i >= steps.length) return;
      const direction = global.scrollY >= lastY ? "down" : "up";
      lastY = global.scrollY;
      if (active >= 0) steps[active].classList.remove("is-active");
      active = i;
      steps[i].classList.add("is-active");
      root.dataset.scrollyStep = String(i);
      if (opts.onStep) opts.onStep(i, steps[i], { direction, reduced: reducedQuery.matches });
    }

    const io = new IntersectionObserver((entries) => {
      for (const e of entries) if (e.isIntersecting) activate(Number(e.target.dataset.scrollyIndex));
    }, { rootMargin: opts.rootMargin || "-50% 0px -50% 0px", threshold: 0 });
    steps.forEach((el) => io.observe(el));

    // open on the step already in the middle of the screen (a reload half-way down, or a #link)
    function initial() {
      const mid = global.innerHeight / 2;
      let best = 0;
      steps.forEach((el, i) => { const r = el.getBoundingClientRect(); if (r.top <= mid) best = i; });
      activate(best);
    }
    if (steps.length) initial();

    return {
      steps,
      get active() { return active; },
      goTo(i) { const el = steps[i]; if (el) el.scrollIntoView({ behavior: reducedQuery.matches ? "auto" : "smooth", block: "center" }); },
      destroy() { io.disconnect(); },
    };
  }
  global.Scrolly = { create, version: "0.1.1" };
})(window);
