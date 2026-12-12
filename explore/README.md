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
  the artifact "Paper and marker" from these five files.
