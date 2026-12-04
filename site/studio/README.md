# Studio renders of the product page

The pictures on the product page come from two places:

- **The keyboard is always rendered from the design files.** `studio.js` loads the same model as the
  page's 3D viewer (`site/web/model.js`, built from `layout.json`, the committed boards and the case
  STLs) and renders it with more light than the live viewer can afford: a room of soft boxes for the
  metal to reflect, a key light that moves across its own soft box, depth of field, and the mean of 64
  jittered samples per picture.
- **Only the rooms, the desk and the pictures of materials and light are generated** with xAI's Grok Imagine. The
  prompts are in [`grok/prompts.json`](grok/prompts.json) and describe no keyboard. The images they gave
  are committed in `grok/`, because Grok never gives the same image twice.

## Make them

```sh
just site-renders                 # every shot and asset (builds the site first)
just site-renders hero-wide       # only the shots or assets named
just site-imagine                 # Grok images that are missing (grok CLI, logged in, paid)
just site-imagine swarf           # make that Grok image again, then run just site-renders
```

`render.py` serves the built site with `studio.html` at its root, drives headless Chromium through
Playwright and asks `studio.js` for each shot in three passes: the model on black, how much of each pixel
it covers, and its shadow on the floor. It composites them over the shot's backdrop with NumPy, adds a
fixed grain against banding and writes `site/web/renders/<shot>-<width>.avif` at each width the page
loads, one WebP at the smallest width for browsers without AVIF, and `og.jpg` for link previews. The
Grok images the page shows on their own (the textures, the light, the swarf) go to `site/web/assets/`
the same way.

The shots are the table `SHOTS` in `render.py`: camera, lights, finish, pose and backdrop. The output is
committed and no CI job makes it, so re-render after a change that shows: the keycaps, the case, the
finishes, the LEDs. `tests/integration/test_site_pictures.py` checks that every picture the page names is
committed and that every committed one is used.

| Shot | On the page |
|---|---|
| `hero-wide`, `hero-tall` | the hero, wide screens and phones |
| `hl-aluminium`, `hl-light`, `hl-display`, `hl-knob`, `hl-tent` | the close-ups |
| `finish-black` … `finish-orange` | the finish picker |
| `desk-top` | "One half for each hand" |
