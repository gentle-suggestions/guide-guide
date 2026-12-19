# guide-guide

How we build guides: pages a person opens to understand a piece of work and
decide what happens next. One house style, paper and marker (`explore/paper/`),
and under it one section per kind
of guide, each with the rules for that kind and the tool that builds it.

A guide is for Chris or a client to read and use. It is a rendered page,
published with the Artifact tool or opened in a browser, never a markdown
file. The markdown in this repo is for the agents who build the guides.

## What is here

| Folder | What it holds |
|---|---|
| `explore/paper/` | The house style, since 19 December 2026: paper and marker. Marker lettering, cut paper, the guava palette, and boards drawn by VMK in the page's colours with parts picked out. Light only. Read `explore/paper/README.md` before making any guide. |
| `house/` | The look before it, black on white with Light and Dark buttons: no new page uses it. Its rules for words, numbers, the title and the footer still hold for every guide; read those in `house/README.md`. The kinds' templates still carry its stylesheet until each is moved to paper. |
| `kinds/circuit-explorer/` | The first kind: an interactive page for one circuit board. Click a part, a net or a block and it lights up on the board, on the schematic and in the lists; under that sit the results, the knobs, what is open, and the renders. `README.md` there is the guide to building one; `build.py` builds it. |
| `kinds/case-explorer/` | An enclosure and what is in it as a 3D model the reader turns: each sheet metal part, board and piece of hardware can be shown, ghosted or hidden, pulled apart and picked. Under it the numbers, the hardware table, what is open and the drawings. `build.py` builds it from qfold's meshes. |
| `kinds/board-drawing/` | Not a page but a figure for any page: a board's CAD as a hand-drawn line drawing by VMK'26, a still or a short loop with the pen boiling, cut to the page and labelled from the board's own coordinates. Holds the house pen (`pen.json`), a built copy of VMK's web viewer (`viewer/`) and how to put it in an artifact. |
| `share/` | Any finished page as files to send where a link will not do: `guide-share PAGE` writes the page as one HTML file, a one-page PDF with no page breaks, the whole page as a PNG and the first screen as a PNG card for a chat message. `guide-share --help` is its manual. |
| `setup.sh` | What a machine needs for VMK to draw a board, on the Mac or in a cloud session: it checks, on Linux installs and builds, and draws a test board. Where there is KiCad it also checks (on Linux, installs) what makes a board's mesh from its KiCad file, and makes one as a test. `setup.sh --check` prints the table only. |

## Making a guide

1. Read `explore/paper/README.md`, and the words and numbers rules in
   `house/README.md`.
2. Find the kind under `kinds/` and read its README. Build with its tool,
   not by hand: the tool is where the lessons are kept.
3. Look at the page before anyone else does: wide, phone width, light and
   dark, and one of each interaction. Each kind's README lists its checks.
4. Publish it and send the link. Update a published guide in place, at the
   same link, with a version label that says what changed.
5. For a chat channel or an email, where the reader will not open a link:
   `guide-share PAGE`, then paste the card and attach the PDF.

## Adding a kind

A new kind earns a folder when a guide of that shape has been built once,
shown to Chris, and he wants it again. Then:

- `kinds/NAME/README.md`: what the guide is for and when to make one, what
  the reader can do with it, the order of the page, the rules for its words
  and numbers, how to build it, the checks before sending, and the traps
  already hit.
- The generator beside it, with everything about one piece of work in one
  hand-written content file and everything else read from the work's own
  files. A page that is typed out by hand goes stale the first time the
  work changes.
- One real example of the content file.
- A row in the table above.

A rule that holds for every kind goes in `house/README.md`, not in a kind.

## Changing the style

`house/house.css` changes first, then `house/sample.html` if an element was
added, then the templates under `kinds/` that carry a pasted copy of it.
`house/house.js`, the Light and Dark buttons, is read by each kind's
`build.py` at build time, so a change to it needs no template edit.
Pages already published are left alone unless someone asks.
