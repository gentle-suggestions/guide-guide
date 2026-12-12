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
  fonts, the Open Gorton licence, and `board/p-dock-ink.png`).
- `letters.py` turns words into one SVG path a letter, to cut from paper.
  `BodoniModa.ttf` (SIL Open Font License, beside it) is the specimen's
  example face.
- `board_paper.py` turns a VMK board drawing (`../../kinds/board-drawing`)
  into paper: every part's outline in the render, worked out from the mesh
  and the render's camera, and the render's lines alone as ink to lay over
  them. `board/` holds what it wrote for the Dock Mini drawing; `--into
  index.html` puts the figure into the specimen. It runs with
  `~/.vmk-venv/bin/python` (numpy, Pillow).
