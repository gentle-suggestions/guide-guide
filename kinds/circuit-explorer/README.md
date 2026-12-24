# Circuit explorer

One page for one circuit board, where the reader can poke at the design
instead of reading about it. Click a part, a net or a block and it lights up
on the board, on the schematic and in the lists at once, and a panel says
what it is and why it is there. Under the explorer: the results, the parts
that set the behaviour, what is still open, and the 3D renders.

The first one is the Combined VCO explorer, built 27 November 2026. Its
content file is `example/combined-vco.content.json`. Read `../../house/README.md`
first: everything there applies here.

## When to make one

When a board has a schematic and routed copper and someone has to
understand it, review it or decide about it: before accepting a layout,
at a hand-over, when a client asks what they are getting. Before there is a
board, a report page is enough.

## What the reader can do

This is the part that makes it worth building. Keep all of it.

- **One selection, everywhere.** A part, a net or a block picked anywhere
  (board, schematic, block buttons, part list, net list, a link in the text)
  is highlighted in every other place at the same moment. Picking it again
  clears it.
- **The viewer is the page.** It runs the full width of the window and most
  of its height; the inspector and the lists sit under it. Drag moves, a
  pinch (trackpad or two fingers) or ctrl-scroll zooms about the pointer,
  two-finger scroll moves once zoomed in, double-click zooms in, Fit resets.
  No zoom buttons (Chris, 9 December 2026: more room for board and sheet,
  and the pinch and pan he uses everywhere else).
- **Board view.** What gets fabricated: tracks, pours, vias, pads, and the
  silkscreen as KiCad plots it (`kicad-cli pcb export svg` of F.SilkS and
  B.SilkS, set into the page). Nothing of the page's own is drawn over the
  board: no reference labels, no part outlines; a picked part gets a red
  box. One button per copper layer, plus All; top silk and top-side pads
  ride with Top, bottom ones with Bottom; silk and pours on or off. Every
  layer is seen from the top unless "from below" is ticked, which mirrors
  the board so the bottom reads as it will.
- **Schematic view.** Each sheet as KiCad draws it, with an invisible ring
  over each symbol to click. A design with sub-sheets gets one button per
  sheet, the top sheet first, and a part picked anywhere brings up the
  sheet it is on (added 3 December 2026, for four attempts' designs).
- **Blocks.** One button per block of the circuit file. Picking one rings
  its parts in both views and says in two or three sentences what the block
  does, how many parts it is and what it costs.
- **Inspector.** For a part: value, what it is for (the circuit file's own
  comment), part number, maker, JLC number, package, price, position, and
  each pin with its net as a link. For a net: what it is, how much trace on
  which layer, how many vias, and every pin as a link.
- **Lists.** Parts or nets, with a filter box that searches reference,
  value, note, block and part number.
- **Zoom and drag**, in both views.
- **Links from the prose.** The knobs section names parts as links that
  select them above.

## The page, top to bottom

| Section | What goes in it |
|---|---|
| Masthead | Three facts: the design and where it lives; the revision and its size in parts, millimetres and layers; the kind of page and the date. Then the title: the conclusion, with what is open on its second line. |
| Explorer | First, full width, before any prose. |
| At a glance | Up to six numbers a reader would ask for first: cost, the headline performance figure, range, supply current, yield, a board fact. Each says how it was got. |
| How it behaves | One paragraph saying where the numbers come from (simulation or bench, which models). Up to two small charts. Then a table: quantity, value, condition. |
| The knobs | The few parts that set the behaviour, each a link, with what it sets and the formula or reason in one line. |
| Where it stands | A list, most important first. What needs the reader is red (`"you": true`); the rest carries a grey one-word label: Clean, Signed, Stalled, Known fault. Rulings the reader already made that are built into the board go last. |
| Renders | Top view and an angled view. |
| Footer | The files it was drawn from, and that this tool built it. |

## Rules for the content

- Every figure in At a glance and How it behaves says simulated or measured.
  The title's second line says where the work stands and what it needs
  next. It never says "nothing is built" (house rule, Chris 24 December).
- A result says in its condition which of its inputs are datasheet figures
  and which the models leave out. The VCO example's triangle row does this:
  the spike rests on the op amp's datasheet output impedance, and "the
  comparator's edge shape and transistor storage time are not modelled".
  Check the datasheet before calling a model's number a guess: the first
  version of that row called a datasheet figure one.
- Where it stands holds only true statements about today, checked against
  the files on the day of the build: the rule check count, the netlist
  match, who signed what. Do not carry a line forward from the last build
  without checking it.
- Red is for the reader's own decisions and for what only a bench can
  settle. A known fault that nobody has to act on is grey.
- Block and net descriptions say what the thing does in the circuit, not
  what it is called. "The servo's sensed node, 0.73 µA", not "IREF net".
- Part notes come from the circuit file's comments. If a part's note is
  wrong on the page, fix the circuit file.

## Building one

Needs `python3` and KiCad's `kicad-cli`. Nothing else.

1. Copy `example/combined-vco.content.json` into the design, as
   `tools/explorer/content.json`, and rewrite it for that design. It is the
   only hand-written file; the keys are listed below.
2. Build into a scratch folder:

   ```bash
   python3 ~/Desktop/shieldy/utilities/guide-guide/kinds/circuit-explorer/build.py DESIGN/tools/explorer/content.json OUT
   ```

   It prints the counts it read (footprints, tracks, vias, layers, sheet
   symbols, nets, BOM lines). Compare them with what the design's own tools
   say. It warns when the content file names a block, net or part that the
   design does not have, and notes blocks and nets left undescribed.
3. Look at it (see Checks).
4. Publish `OUT/explorer.html` with the Artifact tool, with `root` set to
   `OUT` and `files` listing `sheet.svg`, each `sheet-N.svg` (one per
   sub-sheet; the build prints their names) and each `render-N.png`. The
   Artifact tool reads only the session's folder and its scratchpad, so
   copy those files there first if `OUT` is elsewhere. To update
   a published explorer, publish to its `url` with a `label` that says what
   changed.

The build writes nothing in the design folder and reads the board,
schematic, circuit file and BOM fresh each time, so a rebuild after a
design change needs only the words in the content file brought up to date.

Renders, if the design has none:

```bash
kicad-cli pcb render --side top -o render_top.png BOARD.kicad_pcb
```

```bash
kicad-cli pcb render --rotate '-45,0,45' --perspective -o render_iso.png BOARD.kicad_pcb
```

## The content file

All text is plain text; write °, µ, Ω, − and × as themselves. Text between
backticks is set as code. Paths under `sources` and `renders` are relative
to `design`.

| Key | What it is |
|---|---|
| `design` | The design folder. `~` is expanded; a relative path is relative to the content file. |
| `sources.pcb` | The board, `.kicad_pcb`. Required. |
| `sources.sch` | The schematic, `.kicad_sch`. Without it there is no schematic view. |
| `sources.circuit` | The house circuit file (`part`, `net`, `block` lines). Gives part notes, values and blocks. Without it, parts and nets are taken from the board and there are no blocks. |
| `sources.bom` | The delivery BOM CSV. Gives price and maker. |
| `title` | The page's name, two to four words. |
| `meta` | Three pairs: bold fact, grey line under it. |
| `headline`, `open` | The title's two lines: the conclusion, and what is still open. |
| `sheet_note` | Shown under the schematic, for example "Sheet rev E." |
| `sheet_box` | The part of the sheet to show: x, y, width, height in sheet millimetres. Left out, it is the symbols with a 25 mm margin. Set it when captions or notes get cut off. |
| `price_note` | Follows a part's price, for example "each at 100". |
| `filter_hint` | Example searches shown in the filter box, for `parts` and for `nets`. |
| `glance` | Up to six pairs: value, and the line under it. |
| `results.intro` | Where the numbers come from. |
| `results.columns`, `results.rows` | The table; three columns, the middle one right-aligned. |
| `charts` | Up to two. Each: `x`, `y`, `xrange`, `yrange`, `xticks`, `yticks`, `xlabel`, `xunit`, `ylabel`, optional `limits` (dashed lines), `caption`, and `label` for screen readers. |
| `knobs` | Each: `parts` (references, shown as links), `name`, `detail`. |
| `standing` | Each: `chip` (the label), `title`, `text`, and `"you": true` when it needs the reader. |
| `model` | A page of its own with a 3D model to turn, shown in a frame above the renders: `file` (an HTML page, copied to `OUT/model.html`), and optionally `section` (the rail label), `caption`, `alt`, `hash` (added to the frame's address, such as `#tune`) and `height` in pixels. Publish `model.html` in `files` beside the sheet and renders. |
| `renders` | Each: `file` and `alt`. |
| `footer` | Two strings: the design's name, and the provenance line. |
| `blocks` | For each block name: a title and two or three sentences. |
| `nets` | For each net name: one line. |

A section whose key is left out is left off the page.

## Checks before sending

The built-in browser cannot open a local file, so look with headless
Chrome. `OUT/preview.html` is the page wrapped for that:

```bash
"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --headless=new --screenshot=OUT/shot.png --window-size=1280,2600 --allow-file-access-from-files --virtual-time-budget=4000 --user-data-dir=OUT/chrome-profile file://OUT/preview.html
```

Headless Chrome cannot click. To see a selection, write a copy of
`preview.html` with a script before `</body>` that clicks for you, such as
`document.getElementById("v-sheet").click();document.querySelector("[data-block=IO]").click()`,
and screenshot that.

1. **Board view**: copper, pads and silkscreen are there, the silk sits on
   its parts, and the outline is the board's real edge. Bottom with "from
   below" ticked reads the right way round.
2. **Schematic view with a block selected**: the sheet shows, the rings sit
   on the right symbols, and no caption is cut off at the edge of the crop.
3. **A net selected on an inner layer**: its copper is drawn in ink and the
   inspector's lengths look right.
4. **Phone width.** Headless Chrome will not go narrower than about 500 px,
   so put `preview.html` in a 390 px wide iframe on a blank page and
   screenshot that. Nothing may run off the right edge.
5. **Dark and light.** The schematic stays on white paper in both.
6. **The counts** the build printed match the design's own tools.
7. **Read Where it stands against the files**, line by line.

## Traps already hit

- **An SVG element has no `hidden` property.** `svg.hidden = true` does
  nothing; the first explorer could not switch to the schematic because of
  it. Use `toggleAttribute('hidden', …)`.
- **The Artifact tool refuses a supporting SVG with a DOCTYPE.** KiCad
  writes one. `build.py` strips it.
- **The board's edge is on Edge.Cuts and may be a polygon.** A rectangle on
  a drawing layer is not the outline. `extract.py` reads Edge.Cuts: a
  polygon or rectangle as drawn, loose lines and arcs chained (an arc is
  drawn as two straight pieces).
- **Words typed into the page's script break it.** An apostrophe inside a
  quoted string stopped one version from loading. All words now live in the
  content file and reach the page as JSON; keep it that way.
- **A value in backtick-less quotes is not filled in.** `'${x}'` in the
  script is printed as written; only a backtick string fills it in. The
  schematic went blank from this once.
- **A selector that pads every `div` under a tile** also pads the divs
  inside it. Use the child selector.
- **A BOM's totals row** is not a part. Rows without a part number are
  skipped.
- **KiCad 10.99 writes a footprint's place as `(transform (translate x y) (rotate deg))`**, not `(at x y deg)`.
  `extract.py` reads both (the JMG4 panel board, 27 November).
- **A footprint's Value text made visible** by a part swap prints on the
  silkscreen and in the renders. Look at the render after a swap.

## What it does not do yet

- Parts on the bottom side are drawn as if on top.
- Pads are drawn as rectangles or rounded rectangles; odd pad shapes are
  approximated.
- A sub-sheet placed more than once is shown once, with the references of
  its first placing.
- The 3D renders are pictures. A model to turn comes only from a page the design already has (`model`: a Super G module's toon page, 29 November).
