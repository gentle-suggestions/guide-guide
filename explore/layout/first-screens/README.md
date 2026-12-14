# First screens

One proposal opened three ways, to compare what a reader meets first. Published as "First screens",
https://claude.ai/artifact/DvdbRtJe5bqkHTBm7bka6v.

The content is the audio predictions proposal of 12 December 2026 (dock repo,
`design/2026-12-11-audio-predictions/proposal`): its words, its six numbers, its two drawings. Nothing is added.

- `bet.html`: the six predicted numbers, each beside an empty box for the measurement; the drawing second.
- `thing.html`: the drawing of the two boards with three sentences on it. Wide: each sentence in an empty corner
  of the picture, led to its part. Narrow: numbered rings on the picture and the sentences under it by number.
- `plan.html`: three panels, predict, measure, compare.
- `fs.css`, `fs.js`: what the three share. The first screen is as tall as the window less 92 px, so the detail's
  heading shows at its foot; the detail is the proposal's own sections as closed tabs, each saying what is in it.
  `page.html#sim` opens one tab (why, sim, meas, pred, bench, after).
- `index.html`: the sheet. A phone picture and a laptop picture of each, and of the proposal as it is; a button
  opens each of the three live in a frame over the sheet.
- `shots/`: the pictures, 390 x 760 and 1280 x 800, by headless Chrome (the phone ones through a 390 px frame).

To publish: copy in `paper.css`, `paper.js`, `pina.css`, the two fonts and the licence from `../../paper`, and
`art/boards.webp` and `art/pd.webp` from the proposal's `art/`. Those copies are not in git.
