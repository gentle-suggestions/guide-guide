# Board drawing

A circuit board's CAD as a hand-drawn line drawing: VMK'26 draws the board's 3D model in black ink on white paper,
with a pen that wobbles, and the wiggle app records the same view with the pen boiling as a short looping GIF. It is
a figure for any house page (a proposal's hero, a board with its parts named), not a page of its own.

The first ones are in the audio predictions proposal for the Dock Mini and the DSP G474, 11 December 2026:
https://claude.ai/artifact/JjMnUGCkQigEpTbX3qk4Qj. Its scripts are the worked example,
`lakespace/dock/design/2026-12-11-audio-predictions/drawings/` (`meshes.sh`, `join.py`, `render.sh`, `figs.py`).
Read `../../house/README.md` first.

## When to make one

When a page is about a board, or two boards and what joins them, and the reader should see the thing itself before
the numbers. One drawing that boils at the top of the page; stills below it for a board with its parts named. For
the layout itself (copper, layers), use KiCad's own plot.

## The pen

`pen.json`, the house pen: stroke 1.1 px, amplitude 0.75 px, 8.6 waves per 100 px, a redraw every 480 ms. Chris set
it on 11 December 2026 on the live tuning page (below), and set the amplitude to 0.75 px, from 1, later the
same day.

The numbers are CSS px as the drawing is shown on the page. VMK's pen is in the px of its own window, and a page
shrinks a recording to fit its column, so `draw.py` draws each recording with the pen divided by that scale. It
works the scale out from the width the figure is shown at (`--width`, default the 880 px column) and the drawing's
own width, and prints it as `shown`. A drawing shown at two widths (the column, and a phone's 358 px) is recorded
twice.

In VMK's live viewer the pen is already in CSS px: set the four numbers on the element as they are.

## Making one

`draw.py --help` is the reference. Run everything in one work folder; it reads and writes there.

1. **Mesh.** `draw.py mesh BOARD.kicad_pcb NAME` writes `NAME.obj` (z up, mm): KiCad's STEP of the board with its
   part models, `stepclean board`, then VMK's STEP converter. For a board that is fabbed, read it where it is and
   write only into the work folder. It also writes the board's layers in the same frame, `NAME.silk.obj`,
   `NAME.F.Cu.obj` and `NAME.B.Cu.obj` (`layers.py`; `--no-layers` makes none). A line drawing here does not
   draw them; the paper look does (`../../explore/paper/README.md`, Silk and copper).
2. **More than one board.** Write a small script that loads the meshes, moves each into place and writes one OBJ,
   keeping every part's `g` line (the example's `join.py`, which also draws the cables as tubes).
3. **Still.** `draw.py still NAME OUT` writes `OUT.png` and `OUT.stage.json`, the camera.
4. **Boil.** `draw.py boil NAME OUT-w` writes `OUT-w.gif`, 8 frames. For a phone: the same with `--width 358`.
5. **Cut and label.** In a short Python file, `from draw import Fig`:

   ```python
   f = Fig("hero", "hero.png", "hero.stage.json", 1760, "page/art", pads=(40, 40, 40, 100))
   f.still("hero.png", "boards.png")                      # for a reader who asked for reduced motion
   f.gif("hero-w.gif", "boards.gif")
   f.gif("hero-phone.gif", "boards-phone.gif", w=720)
   f.label((1420, 1482), ["USB-C", "5 V in"], anchor=(6.5, -37.0, 3.3), align="end")
   html = f.html("boards.gif", "Line drawing of ...", "Caption.", still="boards.png", phone="boards-phone.gif", cls="hero")
   ```

   `1760` is the picture's width, twice the CSS width it is shown at. A label sits at a pixel of the render; its
   anchor is a point of the mesh (a KiCad point x, y is `(x, -y, z)`), so the leader stays on the part when the
   camera changes. Give the same `--pads` to `draw.py` as to `Fig`. `Fig` prints the `shown` it measured: within a
   few hundredths of what `draw.py` printed, or the pads differ.
6. **The page.** Paste `figure.css` after the house style and put `html` in a `<div class="fig">`. The drawing is
   black on white; `figure.css` inverts it in the dark theme.
7. Look at it (Checks), then publish the page with the files in its `art` folder.

## A live drawing the reader can turn

VMK's web viewer runs in an artifact: `<vmk-scene>` with a `.vmk` scene, where WebAssembly and WebGL run. Use it
when turning the board is the point; a GIF is the default, and the still is what a browser without WebAssembly gets.

- `draw.py scene NAME OUT.vmk` saves the staged drawing as a bundle.
- The viewer is `vmk-scene.js`, `vmk_viewer.js` and `vmk_viewer.wasm`; a built copy is in `viewer/`. It is VMK's
  `scripts/build_web.sh` with `VMK_WEB_EMBED=1`: an artifact serves no `.data` file, so the fonts go inside the
  `.wasm`. It serves no `.vmk` either: the scene is text, so publish `scene.vmk` as `scene.vmk.txt`.
- On the element: `src="scene.vmk.txt" poster="still.png" pen-width="1.1" pen-amp="0.75" pen-freq="8.6" boil="0.48"`.
  One finger or a mouse drag turns the drawing about one point, the model's centre to start; a double tap or
  double click on a part moves that point there, and on empty ground back to the centre. Two fingers pan and zoom
  and leave the point where it is; so does a drag with the secondary button (a two-finger click on a trackpad),
  which pans. A small ring marks the point when it is set (`vmk-pivot`, which a page may
  cancel to draw its own mark). It draws at most 30 frames a second, and none while nothing moves and the pen
  holds still.
- Stop a plain wheel reaching the viewer, so the page scrolls over it (the listener at the end of `tune.tpl.html`).
- `draw.py tune OUTDIR SCENE.vmk POSTER.png --name "Board name"` builds the tuning page: the viewer
  with sliders for the four numbers and the line to copy. The one the pen was set on:
  https://claude.ai/artifact/6cibe8LDuD6e2oDAnjE4Qe. A new pen goes into `pen.json`.

## What it needs

| Thing | Where |
|---|---|
| KiCad's `kicad-cli`, `stepclean` | for `mesh` |
| A VMK build | `VMKBUILD`, default `~/.cache/vmk26/build`: `vmk26`, `wiggle`, `vmk_repl` (`.app` bundles on the Mac) |
| VMK's source | `VMK`, for `scripts/vmk_stepconv.py`; `~/.vmk-venv` runs it, with `cadquery-ocp` 7.9 and `trimesh` |
| A VMK web site folder | for `tune`: `viewer/` here, or `--site` / `VMKSITE` for another, built with `VMK_WEB_EMBED=1` |
| Pillow | for `Fig` |

`../../setup.sh` checks all of this on a machine and prints a table. In a cloud session (Ubuntu) it also installs
the packages, clones and builds VMK and draws a test board; there VMK draws on a virtual screen (`xvfb-run`), and
`draw.py` opens the window twice as large so the pictures are the size the Mac's are. `mesh` needs KiCad
(`KICAD_CLI`), the parts library's models (`GS_LIB`), stepclean, and OCP 7.9 and trimesh in `~/.vmk-venv` (VMK's converter does not run on OCP 8) wherever it
runs; on a Linux machine that has KiCad, `setup.sh` installs the last three and makes the example's mesh as a
test. `mesh` stops when a part's model file is not on the machine and names the parts; `--partial` goes on
without them. What a cloud session needs for KiCad and the library: `../../explore/paper/README.md`, "A mesh
from a KiCad file".

VMK's main has had the pen that wobbles along runs of edges and the viewer's pen, boil, pivot and frame cap
since 12 December 2026, so the default build draws with them. Since 17 December 2026 (60d284d) it draws a turning
board in about half the time, the first picture of a scene has its lines hidden, and an export ends its own run:
`still` and `boil` put `,quit` on `VMK_PNG_EXPORT` and `VMK_GIF_EXPORT`, and VMK quits when the file is written.
An older build ignores the word and runs out the scripted wait, as before.

`viewer/` is a built copy of the web viewer from main, made with `VMK_WEB_EMBED=1`; its `VERSION` names the
commit. To replace it: VMK's `VMK_WEB_EMBED=1 scripts/build_web.sh`, then copy `vmk-scene.js`, `vmk_viewer.js`
and `vmk_viewer.wasm` from `build-web/site` and write the new `VERSION`. VMK's shared web build on the Mac
(`~/.cache/vmk26/build-web`) dates from September and has none of it; the copy here was built in a folder of its
own, which leaves that one alone: from VMK's source, `emcmake cmake -S . -B ~/.cache/vmk26/guide-web
-DVMK_PLATFORM_WEB=ON -DCMAKE_BUILD_TYPE=Release -DVMK_WEB_EMBED=ON -DVMK_FAST=OFF`, then `cmake --build
~/.cache/vmk26/guide-web --target vmk_viewer`; `vmk-scene.js` is VMK's `web/vmk-scene.js`.

## Checks

- Every thin wall is there: connector shells, switch frames, pin headers. Look at a crop at full size.
- The loop has no jump: step through the GIF's frames.
- The page wide, at phone width, light and dark. Below 640 px the phone recording loads and the hero's labels are
  hidden.
- Each label's leader ends on its part.
- With reduced motion asked for, the still shows.

## Traps already hit

- **A mesh without its OBJ groups loses thin walls.** VMK welds vertices only inside one group. With the groups
  stripped it welds the whole model, finds it non-manifold and remeshes it on a coarse grid, which ate the 0.27 mm
  USB-C shells. `draw.py mesh` refuses a mesh with no groups; a join script keeps each part's `g` line.
- **VMK draws nothing on a sleeping display.** `draw.py` wakes it; a run on a locked Mac still fails.
- **Do not build VMK into `~/.cache/vmk26/build` for this.** It is shared. A branch is built with its own
  `VMK_BUILD_ROOT`, and `VMKBUILD` points `draw.py` at it.
- **The pen per mesh edge left short edges still.** A circle of 64 short edges did not boil. Fixed in VMK
  (`claude/pen-runs`): the pen follows runs of edges.
- **A recording shrunk by the page has a thin pen.** A column-width recording shown on a phone had a stroke under
  half a pixel. Record once per shown width.
- **A wheel over the live viewer pans the drawing out of the frame** while the reader is scrolling the page.
