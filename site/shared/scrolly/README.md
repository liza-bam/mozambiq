# scrolly: a small scroll-story engine

Framework-free, no dependencies, no build step. Written in crc-lab for the Mozambique story and kept free of
crc-lab code so it can be split out into its own repository later (decision of 15 Dec 2026).

| File | What it does |
|---|---|
| `scrolly.js` | Finds the step crossing the middle of the screen and calls `onStep(index, element, {direction, reduced})`. |
| `scrolly.css` | Sticky stage, steps that scroll over it, cards. Themed with `--scrolly-*` variables only. |
| `maplibre-stage.js` | Adapter: a step's `bounds`/`center`/`zoom` and `visible` layers applied to a MapLibre map. |

## Markup

```html
<link rel="stylesheet" href="scrolly.css">
<section class="scrolly">
  <div class="scrolly-stage"><div id="map"></div></div>
  <div class="scrolly-steps">
    <div class="scrolly-step"><div class="scrolly-card">…</div></div>
    <div class="scrolly-step"><div class="scrolly-card">…</div></div>
  </div>
</section>
<script src="scrolly.js"></script>
<script>
  Scrolly.create({ root: document.querySelector(".scrolly"), onStep: (i, el, info) => { /* change the stage */ } });
</script>
```

## Rules the engine assumes

- The stage reads the active step's data and nothing else, so scrolling up and down lands on the same picture.
- Cards let clicks through to the stage except on the card itself.
- On phones (below 760 px) the cards rise over the lower half of the stage: keep the subject in the top half.
- `prefers-reduced-motion` is passed to `onStep` as `reduced`; camera moves and fades should then be instant.

## Credit

The method (sticky stage plus steps, the -50% observer margin, pass-through cards, QA at 1440, 390 and 320 px)
follows [StanAlt/interactivedatastory](https://github.com/StanAlt/interactivedatastory) (MIT). No code or text
from its Acadia features is used.

Version 0.1.1: the first step has the normal step height, so the stage pins as soon as the first step is active
(0.1.0 gave it 90svh, which left an empty band above the stage). `--scrolly-top` is the height of whatever stays
**fixed** above the stage; a header that scrolls away counts as 0. Same files as the scrolly-data-story skill's
`assets/scrolly/` (`.claude/skills/scrolly-data-story/`).
