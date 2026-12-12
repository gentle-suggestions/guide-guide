# House style

The one look and voice for pages people read: guides, client reports,
walkthroughs, status pages, findings.

- `house.css` is the stylesheet.
- `house.js` is the Light and Dark buttons. Every house page carries it.
- `sample.html` shows every element it styles. Open it in a browser and copy
  the structure.

This folder is the one home of the house style. It moved here from
`~/tools/docs/theme` on 27 November 2026; that folder now only points here.

## The look

- **Black on white, one red.** Red marks what needs a person: a decision
  that is theirs, something only they can do (`.decision`, `.chip.you`).
  Nothing else is red, including numbers, warnings and failures. If nothing
  on the page needs the reader, nothing on the page is red.
- **Section labels sit in the left rail** (`<section><h2>` then
  `<div class="col">`). On a phone they stack above their section.
- **The masthead is three facts and a title** (`.meta`, `.mast`). No
  numeral, no hero image.
- **Hairlines, not boxes.** A rule above a thing separates it. No cards, no
  shadows, no rounded panels, no filled backgrounds behind text.
- **Schibsted Grotesk** from Google Fonts, Helvetica behind it. Code, paths
  and commands in the mono face.
- **Light and dark both work, and every page has the buttons.** Every colour
  is a token on `:root`; the dark values are in the stylesheet. Never write
  a colour straight into an element. `house.js` puts Light and Dark at the
  top right of the page, above the masthead. A page opens in the reader's
  system setting; a press switches it and is remembered in that browser.
  A picture drawn in black on white that should turn with the page takes
  its colours from the tokens, or is an `<img>` the page inverts under
  `:root[data-theme="dark"]` and under the dark media query.
- **Any other colour has a job and a key.** A guide may add colour only
  where colour is the data, such as the copper layers of a board, and the
  key sits on the control that picks it. Charts are drawn in ink: one line,
  dots, hairline grid, a dashed grey line for a limit.

## The words

- **The title says the conclusion in one sentence.** Its grey second line
  says what is still open. A reader who stops at the title has the point
  and the caveat.
- **Lead with the answer**, then the reasons. One idea to a sentence.
- **Plain words.** A term the reader may not know is explained the first
  time it appears, in their words. No session shorthand, no internal names
  for things the reader never saw.
- **Every number carries how it was got and under what condition**:
  simulated or measured, at what temperature, with which model, on how many
  units. A number without that is not put on the page.
- **Say what is not done.** Not built, not measured, not checked, not
  accepted: each gets a line, in the same weight as the good news.
- **What changed says what it was**: "73.5 %; it was 43.5 % before R16".
- **The footer says where the page came from**: which files it was drawn
  from and what built it.

## Numbers and tables

- Numbers right-aligned in tables (`.num`), with the unit.
- A row of headline numbers uses the `.glance` tiles from the circuit
  explorer template: the value in bold, one grey line under it saying what
  it is and how it was got. Six at most.
- Do not set `font-variant-numeric: tabular-nums` on large bold figures:
  Schibsted's tabular figures space a decimal point out ("3 . 84").

## Putting it on a page

- An artifact cannot link a stylesheet. Paste the contents of `house.css`
  inside `<style>` after `<title>`, and the contents of `house.js` inside
  `<script>` straight after that. The script writes the buttons into the
  first `.page`; the page has no markup for them. A page that lives in a
  repo may link both files, as `sample.html` does.
- The `<title>` is a name of two to four words. The description of the page
  goes in the Artifact tool's `description`.
- The page works at phone width with a 16 px gutter and no sideways scroll.
- Scripts only from the CDNs the Artifact tool allows; prefer none. The
  circuit explorer is plain JavaScript and inline SVG.
- Text meant for Chris to keep is a rendered page or a spreadsheet, not a
  markdown file.

## Before sending any guide

1. Read the title alone. Does it say the conclusion and what is open?
2. Is every red thing something the reader must do or decide?
3. Does each number say simulated or measured, and its condition?
4. Screenshot it wide and at phone width, light and dark. Look at the
   pictures.
5. Use every control once, the Light and Dark buttons included.
