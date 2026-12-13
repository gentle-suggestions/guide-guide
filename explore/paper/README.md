# Paper and marker: making a page in this look

A second look for pages, beside the house style: marker lettering (Wiggle Gorton) on a ground that is barely not
white, cut paper for the few things a reader should pick up, and boards drawn by VMK in the page's own colours.
Light only. The specimen, with every element and dials for the numbers: `index.html`, published as "Paper and
marker", https://claude.ai/artifact/LyBc9vKFPpV7fZDBvhp8RE.

Use it when Chris asks for this look by name. Any other page is the house style (`../../house/`). What
`../../house/README.md` says about words, numbers, the title and the footer holds here too; what it says about
colour, themes and layout does not.

Everything a page needs is in this folder and runs on the Mac and in a cloud session.

## A page

1. Make a folder for the page and copy into it: `paper.css`, `paper.js`, `WiggleGorton-Regular.woff2`,
   `WiggleGorton-Bold.woff2`, `open-gorton-LICENSE.txt`, and `starter.html` as `index.html`.
2. Write the page in `index.html`. The starter has the layout (one column, sections with a ruled heading, a row
   of number tiles, a board, three notes, a footer line); change the words, the `<title>` too, and delete what
   the page does not need. Number tiles are for numbers the work's own files give: with none, drop the row. A
   sheet with no `--paper` is white, which is the plain choice; colour is for the one or two that matter most.
3. A board, if the page is about one: see Boards below. The figure goes between the `<!--BOARD:name-->` marks.
4. Look at it (Checks), then publish the folder's files as one artifact.

## The elements

All of it is plain HTML with classes; `paper.js` draws the paper and the marker lines when the page loads and
again when it is resized. The specimen's source is the worked example of each.

| What | How |
|---|---|
| Lettering | `h1`, `h2`, `h3`, `p`. `.soft` is grey, `.small` is small print. Capitals only: the face has no lower case. |
| A heading that moves | class `boil` (steps between three drawings) or `drift` (slides between them). One on a page, the title. |
| A ruled line | `<div class="rule"></div>`, a marker stroke across its box. |
| A sheet of paper | `<div class="paper">` round any content, which is printed on the sheet and bends with it. The content goes in child elements, not bare text. |
| Its colour | `style="--paper:var(--sky)"`: `--white` (the default), `--butter`, `--salmon`, `--sage`, `--sky`, `--kraft`. |
| A cut shape | `data-shape="circle"`, or `blob`, `star`, `burst`, `arrow`, `bubble`, with a width and height. |
| A paper button | `<button class="paper"><b>What it says</b></button>`; `Paper.reseed(button)` in its click handler cuts it again. |
| A drawn shape | Inside an `<svg>`, any `<path>`, `<circle>` or `<polyline>` with class `paper`: filled, or with `fill:none` a strip as wide as its stroke. |
| A graph | The data's shape cut from paper: `Paper.cut(group, {top, bottom})` for the area under a line, `Paper.path(svg, d, {width})` for a strip along it; axes are `Paper.mark()` strokes. The specimen's `chart()` is the example. |
| A board | `<svg class="board" data-labels="...">`, written by `board_vmk.py --fig` (below). |

The numbers of the look (wiggle, crumple, shadow, pulp and the rest) are custom properties at the top of
`paper.css`, as Chris set them on the specimen's dials. A page leaves them alone.

Paper is for emphasis. A page that is all paper has none: the specimen's sections are mostly lettering on the
ground, with paper for the numbers, the notes and the picked-out parts.

## Boards

VMK draws the board: its shading, its shadows, its pen, and the paper's pulp on each material. `board_vmk.py`
gives each part a VMK material made from one colour of a palette file. Everything is the palette's white unless
painted, so one part or a few are picked out and the rest stay plain. `board_vmk.py --help` is the reference.

Once on a machine: `../../setup.sh`. On a cloud session it installs what VMK needs and builds it; on the Mac it
installs and builds nothing. On both it draws a test board and prints a table that says what is missing.

Make a work folder beside the page's folder and copy the board's mesh into it as `NAME.obj`; `board_vmk.py`
reads and writes in the folder it is run in. Then, in the work folder:

```
PY=~/.vmk-venv/bin/python; P=<this folder>; PAGE=<the page's folder>
$PY $P/board_vmk.py still NAME board --palette $P/paper.palette.json --board BOARD.kicad_pcb \
    --paint J2=salmon --paint J3+J4=sky --label "USB-C=J2" --label "Out and sustain jacks=J3;J4" \
    --size 1000x700 --dist 0.9 --pads 40,40,40,70 --fig $PAGE/board --into $PAGE/index.html
```

These numbers suit a board shown as wide as the column. `--size` is half the picture VMK draws, in px; the
figure is then cut to the drawing plus `--pads` (left, top, right, bottom, in picture px; the 70 leaves room
for the labels under the board), so the file is smaller than twice `--size`. `--dist` is the camera's distance.
Running it again replaces the figure in the page.

- `--paint WHAT=COLOUR`: WHAT is reference designators joined by `+` (with `--board`), `board`, or `parts` (every
  part not named). COLOUR is a name from the palette file.
- `--fig PAGE/board --into PAGE/index.html` cuts the picture to the drawing, writes `PAGE/board/board.webp` and puts
  the figure between `<!--BOARD:board-->` and `<!--/BOARD:board-->` in the page. The name in the marks is OUT, the
  second word of the command.
- `--label TEXT=WHAT;WHAT` adds a label under the board with a marker line to each part it names. TEXT is
  everything before the first `=`. A label says what the board's own file says the part is.
- `boil` in place of `still` records `board.gif`, the same view with the pen boiling; `scene` saves only `board.vmk`,
  the painted scene, for the live viewer.
- The mesh comes from `../../kinds/board-drawing/draw.py mesh BOARD.kicad_pcb NAME`, which needs KiCad and
  stepclean. A machine without them (setup.sh's table says) uses a mesh made elsewhere. A fabbed board's files are
  read where they are; write only into the work folder.
- `example/` holds the Dock Mini's mesh and board file (copied 12 December 2026) to try all of this on. In its
  board file J2 is `USB-C`, J3 `OUT` and J4 `SUSTAIN` (two jacks on one footprint), J1 `DEBUG`, J5 `DSP_AUDIO`,
  J6 `DSP_LINK`, SW1 `BOOT`.

`paper.palette.json` is this look's palette: the same six colours as `paper.css`, the ground, the ink, the shadow
strength and the pulp amount. A document with its own colours gets its own palette file and the same values in
its page's `:root`.

A drawing the reader can turn: `../../kinds/board-drawing/README.md`, "A live drawing the reader can turn". The
built viewer is in `../../kinds/board-drawing/viewer/`; the scene is `board.vmk/scene.vmk`, published as
`scene.vmk.txt`.

## Publishing

One artifact: `index.html`, `paper.css`, `paper.js`, the two `.woff2` files, `open-gorton-LICENSE.txt`, and every
file under `board/`. Update a published page in place, at the same link.

## Checks

- The page at desktop width and at phone width (390 px). Light only: there is no dark theme. Headless Chrome
  lays a window out no narrower than 500 px, so for the phone put the page in a 390 px wide `<iframe>` on a
  scratch page and screenshot that, or use a browser's device mode.
- Every sheet of paper is drawn (a flat rectangle of colour means `paper.js` did not run or the content is bare
  text), and its words are readable where the sheet folds.
- Each board label's line ends on its part. Under 520 px the labels are left off: the text beside the board must
  still say which part is which.
- The lettering is Wiggle Gorton, not a fallback face: a fallback means the fonts were not published beside the page.
- With reduced motion asked for, nothing boils.

## Traps already hit

- **Lower case does not exist in the face.** It is drawn as capitals; do not rely on case to tell two things apart.
- **A sheet with a control in it is not bent.** Paper holding an input, a link or a button is drawn flat, because a
  copy of a control cannot be used.
- **`vmk_repl import` paints with the page's material.** `board_vmk.py` assigns each colour after its import; a
  hand-written script must do the same.
- **A still for a page is exported clear.** `board_vmk.py` writes the still on nothing, so the page's ground shows
  through and a shadow is see-through black. An opaque picture leaves a faint box on the page.
- **VMK draws nothing on a sleeping or locked Mac.** A cloud session has no such limit: it draws on a virtual screen.
