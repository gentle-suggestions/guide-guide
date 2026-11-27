# Case explorer

One page for one enclosure and what goes in it, as a 3D model the reader turns. Every element (each sheet metal
part, each board, the hardware) can be shown, made a ghost, or hidden, so the reader can look through the lid at what
is under it. Under the model: the headline numbers, the hardware, what is still open, and the drawings.

The first one is the JMG4 case, built 27 November 2026. Its content file is `example/jmg4-case.content.json`.
Read `../../house/README.md` first: everything there applies here.

## When to make one

When a case has been built by qfold (or anything that leaves named meshes) and someone has to understand how it
goes together or decide about it: before a quote, at a hand-over, when a board moves inside it. A picture is enough
for a single flat panel.

## What the reader can do

Keep all of it.

- **Turn, zoom and move** the model with a finger or a mouse. Five view buttons put it back.
- **Show, Ghost or Hide each element**, one row per element. Ghost draws it as glass. Show all and Ghost all above.
  Ghost all leaves the picked element solid.
- **Pick an element** in the model or in the list: it is tinted, its row is underlined, and a panel says what it is,
  how it is held, and its overall size from the model.
- **Pull apart**: a slider lifts each element by the height it sits at, so the stack opens in order.
- **Open a drawing large**: every picture under the model opens full screen and scrolls.

## The page, top to bottom

| Section | What goes in it |
|---|---|
| Masthead | Three facts, then the title: the conclusion, with what is open on its second line. |
| Explorer | First, full width. |
| At a glance | Up to six numbers: outside size, material, how much hardware, how many cutouts, the checks. Each says where it came from (the model, the build's checks). |
| Hardware | A table straight from the build's hardware CSV: what the shop presses in, what is fitted by hand. |
| Where it stands | Most important first. What needs the reader is red (`"you": true`); the rest a grey one-word label. A change since the last version says what it was. |
| Drawings | The part drawings and marking files as pictures. |
| Footer | The build it was drawn from, and that this tool built it. |

## Building one

Needs `python3` with numpy. Nothing else.

1. Build the case (`workstation/case.py` for an instrument). It leaves `build/case/work/kernel_job.json`, which
   names each mesh qfold wrote and the bodies in it.
2. Copy `example/jmg4-case.content.json` beside the work and rewrite it. It is the only hand-written file.
3. `python3 guide-guide/kinds/case-explorer/build.py CONTENT.json OUT`. It prints each element's triangle count,
   warns for an element it found nothing for, and notes bodies no element takes.
4. Look at it (Checks).
5. Publish `OUT/explorer.html` with the Artifact tool, `root` set to `OUT`, `files` the list the build printed
   (`mesh-N.b64.txt` and `pic-N.png`).

## The content file

| Key | What it is |
|---|---|
| `design` | The folder the other paths are relative to. A relative path is relative to the content file. |
| `sources.job` | qfold's `work/kernel_job.json`. |
| `title`, `meta`, `headline`, `open`, `glance`, `standing`, `footer` | As in the circuit explorer. |
| `elements` | In the order of the list. Each: `name`; `match`, the beginnings of the body names it takes (the longest match wins, so `support_washer` can go to one element and `support` to another); `color`, the material's colour and the row's swatch; `note`, two or three sentences; `state` (`show`, `ghost` or `hide`) to start in; `metal` 0 to 1; `weld`, mm, to thin a heavy mesh; `near`, a point `[x, y]` in the model's frame, needed when one mesh holds several elements. |
| `island_gap` | mm. When qfold wrote several elements into one mesh (it groups by colour), the mesh is split wherever it stands this far apart, and each piece goes to the element whose `near` is closest. Default 2. |
| `weld` | mm. Points closer than this become one. Default 0.05. |
| `tables` | Each: `title`, optional `intro`, `columns`, and either `rows` or `csv` (a path; the columns are picked by their header), `heads` to rename them, `numeric` for right-aligned ones. |
| `pictures`, `pictures_title` | Each picture: `file` and `alt`. |
| `views` | Optional: pairs of a name and a direction to look from, in the page's frame (y up). |

## Checks before sending

Serve `OUT` over http (the page fetches its meshes) and look with a headless browser that has WebGL.

1. The model shows, the right way up, front toward the reader.
2. Ghost the lid: what is under it shows through. Hide it: it is gone and the pick falls on what is behind.
3. Pick the smallest element in the list; its tint is visible.
4. Pull apart at half: nothing flies off the stage.
5. Phone width: the list sits under the model and nothing runs off the right edge.
6. Dark and light.
7. Read Where it stands against the build's report, line by line.

## Traps already hit

- **The Artifact tool serves no binary type** but images and PDFs. The meshes go as base64 text, in files under
  16 MB, and the page joins them.
- **qfold writes one mesh per colour**, not per part. Three boards of one colour arrive as one mesh; `near` and
  `island_gap` take them apart. Two elements that touch cannot be taken apart this way: give them different
  colours in the build, or make them one element.
- **A board's mesh is heavy** (the JMG4 panel board is 766,000 triangles). `weld` 0.12 on that element brings it to
  303,000 with nothing lost at this scale.
- **Matching by the first prefix** sent the washers to the supports. The longest prefix wins now.

## What it does not do yet

- No section cut.
- No measuring between two picked points.
- Elements cannot be picked through a solid one: ghost or hide what is in front.
