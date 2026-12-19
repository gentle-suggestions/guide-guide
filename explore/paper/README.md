# Paper and marker: making a page in this look

The house style for guides and every other page, since 19 December 2026 (Chris: "paper style has superseded
house style 100%"): marker lettering (Wiggle Gorton) on a ground that is barely not
white, cut paper for the few things a reader should pick up, and boards drawn by VMK in the page's own colours.
Light only. The specimen, with every element and dials for the numbers: `index.html`, published as "Paper and
marker", https://claude.ai/artifact/LyBc9vKFPpV7fZDBvhp8RE.

Every new page wears it, in the guava palette (below). The black on white look in `../../house/` is the one
before it and no new page uses it. What
`../../house/README.md` says about words, numbers, the title and the footer holds here too; what it says about
colour, themes and layout does not.

The starter's arrangement, one column in reading order, is being reworked: `../layout/README.md` says what has
been tried and what is in and out.

A page needs only this folder. A board picture also needs `../../setup.sh`, `../../kinds/board-drawing/draw.py`
and VMK (the private repository shieldyguy/VMK-26). All of it runs on the Mac and in a cloud session.

## A page

1. Make a folder for the page and copy into it: `paper.css`, `paper.js`, `WiggleGorton-Regular.woff2`,
   `WiggleGorton-Bold.woff2`, `open-gorton-LICENSE.txt`, and `starter.html` as `index.html`.
2. Write the page in `index.html`. The starter has the layout (one column, sections with a ruled heading, a row
   of number tiles, a board, three notes, a footer line); change the words and delete what the page does not
   need. The `<title>` is a name of two to four words; the heading is the thing's name, the point is one large
   sentence under it, and a grey line under that says what is still open. Number tiles are for numbers the work's own files give: with none, drop the row. A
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
| A copper button | `<button class="paper" data-layer="board/OUT.F.Cu.vmk.txt"><b>Front copper</b></button>` lays that layer over a live board and takes it off again (Boards, Silk and copper). |
| A pick | `<button class="paper" data-pick="3"><b>Codec</b></button>` paints one group of a live board's parts in `--pick` (salmon without one) and a second press puts them back; one is on at a time. A group is the parts painted with one palette name, and its number is the order the names were first painted in, from 2 (1 is the board): give each group a name of its own in the palette, all the white's colour. The worked example is the Dock H503 explorer, `lakespace/dock/design/2026-12-06-dock-h503/explorer` (`build.sh`, `palette.json`). |

The numbers of the look (wiggle, crumple, shadow, pulp and the rest) are custom properties at the top of
`paper.css`, as Chris set them on the specimen's dials. A page leaves them alone.

Tracking is two of those numbers, in ems: `--track` for the regular weight and `--track-bold` for the bold.
The bold one reaches headings, `b`, `strong`, `th`, a paper button and a board's labels; a page's own bold class
takes it with `letter-spacing:calc(var(--track-bold)*1em)`. The fonts are kerned (`build_font.py --kern`), so a
page sets no kerning of its own.

Paper is for emphasis. A page that is all paper has none: the specimen's sections are mostly lettering on the
ground, with paper for the numbers, the notes and the picked-out parts.

## Boards

VMK draws the board: its shading, its shadows, its pen, and the paper's pulp on each material. `board_vmk.py`
gives each part a VMK material made from one colour of a palette file. Everything is the palette's white unless
painted, so one part or a few are picked out and the rest stay plain. `board_vmk.py --help` is the reference.

Once on a machine: `../../setup.sh`. On a cloud session it installs what VMK needs and builds it, about two
minutes; on the Mac it installs and builds nothing. On both it draws a test board and prints a table that says
what is missing. In a cloud session the first run cannot clone VMK-26, which is private, and its table says
so: add shieldyguy/VMK-26 to the session (the add_repo tool, read access), clone it where that tool says, and run
`setup.sh` again.

Make a work folder beside the page's folder; `board_vmk.py` and `draw.py` read and write in the folder they are
run in. The board's mesh goes in it as `NAME.obj`: copied from where one is, or made from the board's KiCad file
(next). Then, in the work folder:

```
PY=~/.vmk-venv/bin/python; P=<this folder>; PAGE=<the page's folder>
$PY $P/board_vmk.py still NAME board --palette $P/paper.palette.json --board BOARD.kicad_pcb \
    --paint J2=salmon --paint J3+J4=sky --label "USB-C=J2" --label "Sustain=J4" --label "Out=J3" \
    --size 1000x700 --dist 0.9 --pads 40,40,40,70 --fig $PAGE/board --into $PAGE/index.html
```

For the example board that is, word for word, after `cp $P/example/dock-mini*.obj .` (the mesh and its layers; or
after making them from the board file): NAME is `dock-mini` and
BOARD.kicad_pcb is `$P/example/dock-mini.kicad_pcb`. A still takes about 8 seconds on the Mac (45 in a cloud
session, measured before VMK's exports ended their own runs), and prints nothing while VMK draws.

These numbers suit a board shown as wide as the column. `--size` is half the picture VMK draws, in px; the
figure is then cut to the drawing plus `--pads` (left, top, right, bottom, in picture px; the 70 leaves room
for the labels under the board), so the file is smaller than twice `--size`. `--dist` is the camera's distance.
Running it again replaces the figure in the page.

- `--paint WHAT=COLOUR`: WHAT is reference designators joined by `+` (with `--board`), `board`, or `parts` (every
  part not named), or a layer: `silk`, `F.Cu`, `B.Cu`, `copper` (next section). COLOUR is a name from the
  palette file.
- `--fig PAGE/board --into PAGE/index.html` cuts the picture to the drawing, writes `PAGE/board/board.webp` and puts
  the figure between `<!--BOARD:board-->` and `<!--/BOARD:board-->` in the page. The name in the marks is OUT, the
  second word of the command.
- `--label TEXT=WHAT` adds a label under the board with a marker line to its part (`WHAT;WHAT` leads one label
  to several). TEXT is everything before the first `=`. A label says what the board's own file says the part
  is, and two parts that differ get a label each.
- A board that boils: the same line with `boil` in place of `still` and its own OUT, say `board-w`. It records
  the view with the pen redrawn 8 ways, and `--fig` cuts it as it cuts a still: `$PAGE/board/board-w.gif`, a
  redraw every 480 ms (or the palette's `ms`), on the palette's ground, put between `<!--BOARD:board-w-->` marks. About 9 seconds on the
  Mac (two and a half minutes in a cloud session, measured before VMK's exports ended their own runs). It plays for a reader who asked for reduced motion too; a page
  that must honour that uses the still.
- `scene` in place of `still` saves only `OUT.vmk`, the painted scene, for the live viewer.
- `--wobble AMP,FREQ` sets how a shadow's edge wobbles (mm of the mesh, waves per 100 mm). Leave it out for a
  board. A big scene drawn small, furniture or a room, wants `--wobble 0.12,16`: see Traps.
- The pen is sized for a figure shown as wide as an 880 px column, which suits the starter's 860. A figure shown
  narrower passes `--width PX`, the CSS width it is shown at.
- A page shrinks a picture to a phone's column and its pen with it: the column's recording on a phone has half
  the pen. Record the figure again as `OUT-phone` with `--width 358` and put both in the page,
  `<div class="wide-only">` round the first figure and `<div class="phone-only">` round the second; `paper.css`
  shows one above 640 px and the other at 640 px and below. A live board's poster the same:
  `still NAME live-phone ... --width 358`, and `data-poster-phone="board/live-phone.webp"` on the `<vmk-scene>`.
  The live board's own pen is in CSS px at every width, so a phone recording is what matches it on a phone.
- The work folder also gets `OUT.png` (the whole picture, before the cut), `NAME.flat.obj`, `NAME.stage.vmk/`,
  one `OUT.<colour>.obj` per colour and one `OUT.<layer>.flat.obj` per layer, `OUT.vmk/`, `OUT.stage.json`,
  `OUT.parts.json` (every part, its reference designators and its colour, and each layer's colour), `OUT.in`
  and logs; from `scene`, `OUT.<layer>.vmk/` and `OUT.<layer>.stage.vmk/` per copper layer; from `draw.py mesh`,
  `NAME.step`, `NAME.cleaned.step`, `NAME.silk.step` and `NAME.cu.step`. None of them is published. Neither is `PAGE/board/OUT.fig.html`, the figure's markup, which `--into` has already
  put in the page.
- `example/` holds the Dock Mini's mesh, its layers' meshes (made 16 December 2026) and its board file (copied
  12 December 2026) to try all of this on. In its
  board file J2 is `USB-C`, J3 `OUT` and J4 `SUSTAIN` (two jacks on one footprint), J1 `DEBUG`, J5 `DSP_AUDIO`,
  J6 `DSP_LINK`, SW1 `BOOT`.

### Silk and copper

A board's layers are meshes beside `NAME.obj`: `NAME.silk.obj`, `NAME.F.Cu.obj` and `NAME.B.Cu.obj`, which
`draw.py mesh` makes with the mesh (`example/` has the Dock Mini's). A layer is drawn with no outline: flat
colour, shaded and shadowed like the rest.

- **Silk** is drawn whenever `NAME.silk.obj` is in the work folder, in a still, a boil and a scene. Its colour
  is the palette's furthest from the board's; `--paint silk=COLOUR` picks one, and `--no-silk` leaves it out.
  On the paper palette's white board every colour is pale: paint the board (`--paint board=kraft --paint
  silk=white`) or use a palette with a strong colour.
- **Copper** is the board's own colour a little lighter, as copper shows under a real board's mask (a fifth of
  the way to white; on a board too pale for that to show, a little darker). `--paint copper=COLOUR`, or `F.Cu`
  and `B.Cu` one at a time, gives it a palette colour instead, to pick a layer out. A still or a boil draws the
  copper with `--copper`, or a layer that is painted.
- **Copper on a board the reader can turn** is a button a layer. `scene` with `--fig`:

  ```
  $PY $P/board_vmk.py scene NAME live --palette ... --board BOARD.kicad_pcb --paint ... --fig $PAGE/board
  ```

  writes `$PAGE/board/live.vmk.txt` (the board, its parts and its silk) and `live.F.Cu.vmk.txt` and
  `live.B.Cu.vmk.txt`, each copper layer as a scene of its own in the board's frame, in the copper's colour as
  above. In the page:

  ```html
  <vmk-scene id="model" transparent src="board/live.vmk.txt" poster="board/live.webp"
    pen-width="1.1" pen-amp="0.75" pen-freq="8.6" alt="..."></vmk-scene>
  <p class="layers">
    <button class="paper" data-layer="board/live.F.Cu.vmk.txt"><b>Front copper</b></button>
    <button class="paper" data-layer="board/live.B.Cu.vmk.txt"><b>Back copper</b></button>
  </p>
  ```

  `paper.js` does the rest: a press fetches the layer, adds it to the board's scene and has the viewer open the
  sum, with the view where the reader left it; the button's lettering is grey while it is off, and on it is
  ink on the layer's colour. A button with `aria-pressed="true"` starts on. The board is the `<vmk-scene>` in the button's `<section>`, or the one
  whose id `data-scene` names. A layer is fetched on its first press: 2 MB for each of the example's. The
  poster is a still of the same view and options (`still NAME live ...`, then `live.png` as a `.webp`), and the
  element's `--vmk-aspect` is `--size`'s (`1000/700`).
- The back copper is under the board: the reader turns the board over to see it.
- Inner copper layers are not made or drawn.

### A mesh from a KiCad file

In the work folder: `$PY $P/../../kinds/board-drawing/draw.py mesh BOARD.kicad_pcb NAME` writes `NAME.obj`, in
about 40 seconds, and the board's layers beside it (`NAME.silk.obj`, `NAME.F.Cu.obj`, `NAME.B.Cu.obj`;
`--no-layers` makes none). The board file is only read, where it is. The mesh has one OBJ group per solid body, so the
example's 27 placed parts are 105 groups. `mesh` stops and names the parts when a part's model file is not in
the machine's parts library (`GS_LIB`); `--partial` makes the mesh without them.

It needs KiCad, the parts library that holds the board's part models, stepclean and the STEP converter's
libraries. `setup.sh`'s `mesh tools` row says whether the machine has them and what is missing.

- The Mac has all of it.
- A cloud session needs the environment named Open Electronics and six repositories of shieldyguy selected when
  the session starts: guide-guide, tools, VMK-26, stepclean, parts (6 GB) and kicad. The environment's setup
  script then installs KiCad and the library and runs `setup.sh`, three and a half minutes. `setup.sh --check` shows whether the session started ready; the table from the start
  is at the end of `/var/log/gs-setup.log`.
- A cloud session on Open Electronics started without them: add each with add_repo (read) and clone VMK-26,
  stepclean, tools and parts where that tool says (kicad is added, not cloned). Then
  `bash <tools>/cloud/bootstrap.sh --only repos fork env` installs KiCad and the library, 20 seconds, and
  `setup.sh` installs stepclean and the converter's libraries, about a minute more, and makes the example's
  mesh from its board file as a test.
- A machine without KiCad draws a mesh made elsewhere.

`paper.palette.json` is this look's palette: the same six colours as `paper.css`, the ground, the ink, the shadow
strength and the pulp amount. A document with its own colours gets its own palette file and the same values in
its page's `:root`.

Piña is a second palette, an option and not the default: `pina.css`, linked after `paper.css`, and
`pina.palette.json` for `--palette`. A light grey ground, a slate ink, grey paper, and teal and yellow as the two
accents (`--grey`, `--teal`, `--yellow`; a board is painted `board=grey`, its parts stay `light`).

Highlighter is a third palette, also an option: `highlighter.css`, linked after `paper.css`, and
`highlighter.palette.json`. A cool white ground and a navy ink, blue enough to see in the lettering, the rules
and a drawing's outlines. Orange is the one mark, yellow the second, for what is there but is not the subject,
and grey is for wood, furniture and quiet paper (`--orange`, `--yellow`, `--grey`). Its shadow is 0.18, its
pulp 0.6, and it boils a little slower than the house pen: 510 ms a drawing (`"ms"` in the palette file for a
board's GIF, `--boil:1.53s` in the CSS for the lettering). Chris dialled it on 13 and 14 December 2026, with the page below.

Guava is a fourth palette, also an option, and the one Claude's guides wear: `guava.css`, linked after
`paper.css`, and `guava.palette.json`. A warm off-white ground and a deep green ink, green enough to see in the
lettering. Pink is the one mark, mint the second, and grey is quiet paper (`--pink`, `--mint`, `--grey`); the
same three are also named by role (`--pick`, `--also`, `--quiet`) for a page that names what a sheet is for.

Choosing a palette's colours by eye: `dials.py` builds a page with VMK's viewer drawing a scene live, a colour
picker for the ground, the ink, the small print and each colour of the palette, and sliders for the shadow and
the pulp. The drawing and the page take each change as it is made, and the page shows the palette file and the
`:root` block for the values on the dials, each with a copy button. Paint a scene or two with the palette
first (`still` writes the bundle and the poster the page starts from), then, in the work folder:

```
$PY $P/dials.py dials --palette $P/highlighter.palette.json --css $P/highlighter.css \
    "Board=board.vmk" "Bench=bench.vmk"
```

Each `NAME=OUT.vmk` is a scene under a button called NAME; `OUT.png` beside it is its poster, or name one after
a comma. Publish every file in `dials/` as one private artifact, or serve the folder and open it. A material
follows a dial when its lit colour is one of the palette's, so the scenes must have been painted with the
palette given. `dials.py --help` is the reference. It needs no VMK build, only the built viewer.

Something that is not a board, a bench, a device, a room: `solids.py` builds it from closed boxes, cylinders,
rings, balls, prisms and hoses and writes the mesh VMK imports, one group a solid. Solids that touch are one
part, so a small gap sets two things apart, and a part is painted by a point inside it
(`--paint X,Y,Z=orange`). Something big is written scaled down (`write(path, scale=1/22)`): the boil's knob
stands 60 units from the model's middle, so a drawn model is narrower than about 96 units. Draw it with
`--wobble 0.12,16`. `example/bench.py` is a worked example, Chris's electronics bench with twelve devices on
it; it prints the words to paint each scene with, and its header has the command.

A drawing the reader can turn: `../../kinds/board-drawing/README.md`, "A live drawing the reader can turn". The
built viewer is in `../../kinds/board-drawing/viewer/`; the scene is `OUT.vmk/scene.vmk`, published as
`scene.vmk.txt`.
A double tap on a live board moves the point it turns round, and paper.js marks that point with a small paper
circle (`--pivot` across, 14 px; `--pivot-paper` its colour, one of the palette's: salmon, and teal in Piña),
cut again each time. The viewer in `viewer/` fires `vmk-pivot`, which paper.js answers; a page's own older
copy of the viewer does not.

## Publishing

One artifact: `index.html`, `paper.css`, `paper.js`, the two `.woff2` files, `open-gorton-LICENSE.txt`, and every
file under `board/`. Update a published page in place, at the same link.

For a reader who cannot open the artifact, one file to attach to a message: `python3 single.py PAGE OUT.html`
folds the page's stylesheets, script, fonts and pictures into a single html file that opens from disk with no
network. A boil carries its still for reduced motion. A page with a live `<vmk-scene>` cannot be folded; it
says so.

## Checks

- The page at desktop width and at phone width (390 px). Light only: there is no dark theme. Playwright
  with a 390 px viewport does it. Chrome's own `--headless --screenshot` lays a window out no narrower than
  500 px: there, put the page in a 390 px wide `<iframe>` on a scratch page and screenshot that.
- Every sheet of paper is drawn (a flat rectangle of colour means `paper.js` did not run or the content is bare
  text), and its words are readable where the sheet folds.
- A board's silk reads against the board's colour, in a crop at full size.
- At phone width a board's picture has the pen of the live board on the same page: the phone recording is the
  one shown.
- Each copper button puts its layer on and takes it off, and the view does not move when it does.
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
- **A big scene drawn small swings its shadows.** The stage's shadow wobble is sized for a board. A bench or a
  room, scaled down to fit the stage, gets waves as long as its furniture, so from one drawing of a boil to the
  next whole shadow edges move and the light seems to dance. `--wobble 0.12,16` is a smaller, tighter tremor
  that reads as the pen's.
- **A column's recording on a phone looked like a different pen from the live board under it.** Measured at
  375 px: the live board's stroke 2 device px, the column's recording shrunk to 1, a `--width 358` recording 2.
- **A paper button's lettering is copied once a facet.** The copies carry the button's attributes, so a
  script that looks buttons up leaves out `.paper-copy`: 25 "pressed" buttons laid one layer on 25 times.
- **VMK draws nothing on a sleeping or locked Mac.** A cloud session has no such limit: it draws on a virtual screen.
