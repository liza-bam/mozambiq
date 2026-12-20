# Mozambique flood story: design

Everything about the design of the Mozambique river flood story is in this folder. The story itself is in
`site/mozambique/story/`.

## What is where

- Two design systems, picked by the switch in the page's header ("Classic map", "Crazy map"; `?theme=classic` or `?theme=crazy`):
  - `design-system-crazy/`: Crazy map, black with electric blue, loud data colours, larger type. Its `tokens.json` lists
    only what differs from Classic map; everything else is Classic map's.
- `design-system/`: Classic map, the design system and brand book. Every design change is made here first, then in the page.
  - `README.md`: the rules (colour, type, the cover, the map, the panel, moving through the story, the three screens,
    words, icons, the link preview).
  - `tokens.json`: every colour, size, gap, type style and time, with what each is for.
  - `components/<name>/`: one folder per part of the page (Cover, StoryPanel, MapKey, Tabs, ChapterSlideshow, Home,
    Buttons, Bars, MapNames, PeriodPicker), each with a `README.md` and a `preview.html`.
  - `screens/`: pictures of the story as built, at 1440, 820 and 390 px.
  - `winners.md`: the award-winning map stories the design learns from.
  - `design-system.json`: the file the Claude design-system viewer reads.
  - Viewer: https://claude.ai/artifact/27qLJXNUCTpys98JhyxDZu (private to the owner).
- `ux-research/`: the UX research canvas (who reads the story, three profiles, three journeys, the outcomes).
  - `Main.dc.html`, `Profile-1..3.dc.html`, `Journey-1..3.dc.html`, `Outcomes.dc.html`: the boards.
  - `canvas.json`: how the boards lie on the canvas. `pics/`: the pictures on them.
  - Viewer: https://claude.ai/artifact/TGoaJ3pcq4Ead98B5PoeEB (private to the owner).

## The story and its maps

- `site/mozambique/story/`: the interactive story. `index.html` the page, `story-text.html` the words, `story.js`
  the map and the steps, `story.css` the tokens of `design-system/tokens.json` and the layout. `preview.png` is the
  picture a link to the story shows.
- `site/mozambique/story/illustrated/`: the same words as an article with still pictures of the map.
- `site/mozambique/`: the older free flood map, where the reader turns the layers on and off.
- `site/mozambique/data/`: the map images and figures, from `python -m flood_lab.page_mozambique`.
- Live: https://liza-bam.github.io/mozambiq/ opens the story.

## Checks

- `node tools/smoke-mozambique-story.mjs <out dir> <url of the story>`: the story at every screen size.
- Screens are looked at above 1024, 601 to 1024 and under 600 px before a change is called done.
