// maplibre-stage.js: a MapLibre GL map as the stage of a scrolly.js story. No dependencies beyond a map the page
// has already made. A step is plain data:
//
//   { bounds: [[w, s], [e, n]],        // frame this box (or center + zoom)
//     center: [lng, lat], zoom: 7,
//     visible: { "layer-id": true },   // layout visibility per layer; layers not named are left alone
//     duration: 1200 }                 // ms of camera movement; 0 when the reader prefers reduced motion
//
//   const stage = ScrollyMapLibre.create(map, { padding: () => ({ top: 40, bottom: 40, left: 520, right: 40 }) });
//   stage.apply(step, { reduced });
(function (global) {
  "use strict";
  function create(map, opts = {}) {
    const pad = () => (typeof opts.padding === "function" ? opts.padding() : opts.padding ?? 40);
    function apply(step, info = {}) {
      if (!map || !step) return;
      const duration = info.reduced ? 0 : step.duration ?? opts.duration ?? 1200;
      if (step.bounds) map.fitBounds(step.bounds, { padding: pad(), duration, essential: false });
      else if (step.center) map.flyTo({ center: step.center, zoom: step.zoom ?? map.getZoom(), duration, essential: false });
      if (step.visible) {
        for (const [id, on] of Object.entries(step.visible)) {
          if (map.getLayer(id)) map.setLayoutProperty(id, "visibility", on ? "visible" : "none");
        }
      }
    }
    return { apply, map };
  }
  global.ScrollyMapLibre = { create };
})(window);
