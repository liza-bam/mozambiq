# Scrollytelling: stage, steps and honesty

Adapted from interactivedatastory `references/scrollytelling.md` (MIT), rewritten for a framework-free engine and
for stages that are maps or charts rather than dots per unit.

## 1. Choose the form

| The reader should see | Use |
|---|---|
| Where something happens, and how it changes with a parameter | Map stage; steps change the parameter and the camera |
| How a quantity changes across a few values | A chart on the stage, or a chart inside the card |
| One place in detail | A step that flies the map there and switches to a finer layer |
| A before and an after | Two steps on the same camera, one layer each |
| A comparison of model and observation | A step that swaps the model layer for an outcome layer (hits, misses, false alarms) |

Every step changes what the stage shows (layer, parameter, outline, quantity), not only the camera. A run of
steps over the same picture is a fault; the reader scrolls and learns nothing from the stage.

Use a scrolling stage only when position or continuity matters. A plain figure in the flow of the text is often
clearer.

## 2. Anatomy

```html
<section class="scrolly">
  <div class="scrolly-stage"><div id="map"></div></div>          <!-- position: sticky; height: 100svh - header -->
  <div class="scrolly-steps">                                     <!-- margin-top: -(100svh - header); pointer-events: none -->
    <div class="scrolly-step" data-view="country" data-rp="min">  <!-- min-height: 100svh -->
      <div class="scrolly-card">…</div>                            <!-- pointer-events: auto -->
    </div>
  </div>
</section>
```

- The step crossing the middle of the screen is active (IntersectionObserver, `rootMargin: -50% 0px -50% 0px`).
- The stage reads the active step's attributes and nothing else.
- The last step is 120svh, so the final state holds while the reader finishes the card.
- **The header offset.** `--scrolly-top` must equal the height of whatever stays fixed above the stage. If the
  site header scrolls away, it is 0, not the header height. Otherwise an empty band shows above the stage once the
  header has gone.
- A title card before the stage shows real data, not an empty panel.

## 3. Layout

- **Wide screens:** cards in a left column (`--scrolly-card-w`, default 440px). Frame the subject in the space to
  their right. For a map, pass `padding.left = gutter + card width + 32` to `fitBounds`, or the subject hides
  behind the card.
- **Phones (below 760px):** the stage stays pinned, and cards rise over its lower part. Frame the subject in the
  top half (`padding.bottom ≈ 50%` of the height).
- **Every card must fit:** under 75% of the screen height, top never above the screen. Split long cards over two
  steps. Move method detail into a `<details>`. `qa-scrolly.mjs` enforces this.
- Check 1440, 390 and 320px. 320px finds what 390px misses: long cards, headings that wrap to four lines,
  legends that collide.

## 4. Map stages

- Give the map `scrollZoom: false` and `cooperativeGestures: true`. The wheel scrolls the story, and on touch two
  fingers pan the map.
- Camera moves take about 1–1.5 s. Under reduced motion they are instant (`duration: 0`).
- Changing a parameter swaps image or tile sources. It does not rebuild layers. Keep layer ids stable.
- Where a fine layer covers only part of the view, show the coarse layer outside it, not a hard edge. A data edge
  that reads as a real boundary is a fault.
- A chip on the stage names the current state ("1 in 100 years · whole country · about 1 km").

## 5. Honesty rules

- Say what a cell, pixel or dot is and is not ("about 1 km, shows the deepest water in it").
- Mark placeholders and partial figures where they appear (`[P]`, "includes lakes and rivers until …"), not only
  in a method note.
- Name the baseline of every change and the denominator of every share.
- Label a model as a model. A modelled flood depth is not an observed flood.
- When two sources share one underlying dataset, their agreement is not independent confirmation.
- Put what could not be confirmed in the delivery summary and on the page's limits list.

## 6. QA traps

1. **Screenshots miss state bugs.** After each interaction, assert the property that carries the meaning: the
   right layer visible, a selected bar pressed, a status style not replaced by a selection style.
2. **Paint order.** In SVG and in map layer order, whatever must stay visible goes later.
3. **Sticky hover on touch.** Wrap `:hover` styles in `@media (hover: hover)`.
4. **Sandbox networks.** A CDN or tile host may be blocked in a test sandbox. Report the map as unseen. Do not
   pass it as verified.
