# scrolly: a small scroll-story engine

Framework-free, no dependencies, no build step. Copy this folder into a site unedited, and theme it with the
`--scrolly-*` variables in `scrolly.css`.

| File | What it does |
|---|---|
| `scrolly.js` | Finds the step crossing the middle of the screen and calls `onStep(index, element, {direction, reduced})`. |
| `scrolly.css` | Sticky stage, steps that scroll over it, cards. Variables: `--scrolly-top`, `--scrolly-card-w`, `--scrolly-card-bg`, `--scrolly-card-shadow`, `--scrolly-gutter`. |
| `maplibre-stage.js` | MapLibre adapter: a step's `bounds` (or `center` and `zoom`) and `visible` layers, applied with `apply(step, {reduced})`. |

```html
<link rel="stylesheet" href="scrolly.css">
<section class="scrolly">
  <div class="scrolly-stage"><div id="map"></div></div>
  <div class="scrolly-steps">
    <div class="scrolly-step"><div class="scrolly-card">…</div></div>
  </div>
</section>
<script src="scrolly.js"></script>
<script>Scrolly.create({ root: document.querySelector(".scrolly"), onStep: (i, el, info) => { /* set the stage */ } });</script>
```

`--scrolly-top` is the height of whatever stays **fixed** above the stage. A header that scrolls away counts as 0.

Method after [StanAlt/interactivedatastory](https://github.com/StanAlt/interactivedatastory) (MIT). Version 0.1.1:
first-step height fix (the stage now pins as soon as the first step is active).
