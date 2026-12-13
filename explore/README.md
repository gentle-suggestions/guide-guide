# explore

A candidate look for guides, worked on beside the house style and not part
of it. Nothing under `house/` or `kinds/` reads this folder, and no guide is
built from it. A guide is still made with `house/` and its kind.

## paper/: paper and marker

Chris's brief, 11 December 2026: playful paper and marker. Wiggle Gorton
lettering on a ground that is barely not white, a subtle wiggle on
everything, and cut paper shapes for callouts, focus and graphs. Light only.

- `build_font.py` bakes `WiggleGorton-Regular.woff2` and `-Bold.woff2` from
  Open Gorton (MIT, licence beside it). The wiggle is three variable-font
  axes, so wiggled text is real text; `--wiggle` sets the amount.
- `paper.css` is the look: the tokens, the type, the boil and the drift.
- `paper.js` draws the paper (cut, folds, the one black layer that is shade
  and shadow, the pulp tile) and the marker strokes.
- `index.html` is the specimen, with dials for the numbers. Published as
  the artifact "Paper and marker" (index.html, paper.css, paper.js, the two
  fonts, the Open Gorton licence, and `board/p-dock.webp`).
- `letters.py` turns words into one SVG path a letter, to cut from paper.
  `BodoniModa.ttf` (SIL Open Font License, beside it) is the specimen's
  example face.
- `board_vmk.py` has VMK draw a board in a document's palette: each part
  gets a VMK material made from one palette colour, and VMK shades it,
  throws its shadows and inks it as it does any drawing. Its help is the
  reference. Three verbs, `still`, `boil` (the GIF) and `scene` (the bundle
  VMK's web viewer loads), all painted the same way: everything is the
  palette's white unless `--paint` says otherwise, and a part is named by
  its reference designator (`--board` gives the .kicad_pcb), its number or
  a point. `--paint J2=salmon --paint J3+J4=sky` picks three parts out.
  `paper.palette.json` is this look's palette (ground, ink, shadow
  strength, pulp amount, the colours). `--fig board --into index.html`
  cuts the still and puts the figure into the specimen; `board/p-dock.webp`
  is the Dock Mini. It runs with `~/.vmk-venv/bin/python` and uses
  `../../kinds/board-drawing/draw.py` for the stage and the camera.
  Pulp is in VMK's main since 2026-12-12: a material carries a pulp amount.
  The default build (`~/.cache/vmk26/build`, VMK's `scripts/build.sh`) has
  it. A web viewer with pulp is at
  `~/.cache/vmk26/wt/pulp-build/build-web/site`; the shared web build
  (`~/.cache/vmk26/build-web`) dates from September and has no pulp. An
  older build draws flat colour.
- `board_paper.py` was the first try, kept for its mesh reading and part
  grouping, which `board_vmk.py` uses: every part's outline in a render,
  cut from paper under the render's lines. It lost VMK's shadows and
  shading, so the specimen no longer uses it.
