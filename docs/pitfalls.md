# Known pitfalls of pandoc and Typst

Problems already met and how md-typst-book deals with them. Read this
before writing a theme or a filter.

## Handled by the build

- **Semicolon after emphasis.** Pandoc writes `*word*;` as
  `#emph[word];`, and Typst reads the `;` as the end of the expression, so
  it vanishes from the page. The build escapes a `;` after the inline calls
  pandoc writes (`emph`, `strong`, `link`, `footnote` and others).
- **`#blockquote` and `#horizontalrule`.** Pandoc 3.1 writes them, but they
  exist only in its standalone template; newer pandoc writes
  `#quote(block: true)`. `mdtb.typ` defines both names. Style quotes with
  `show quote.where(block: true)`.
- **Resumed numbered lists.** A list that resumes after a page break gets
  `#set enum(numbering: "1.", start: N)`, which replaces the theme's
  numbering style. The build keeps only `start`.
- **Images outside the build folder.** Typst cannot read files outside the
  folder it compiles in. `images.lua` rewrites image paths and the build
  copies the files in.
- **Large images.** Pandoc writes images without a size, so a 2000 px scan
  runs off the page. `fit-image()` scales an image down to the column and to
  a maximum height; an image with its own width or height is left alone.
- **Tables centred by pandoc.** Pandoc 3.1 wraps tables in `align(center)`,
  which the cells inherit. The `plain` theme sets `show table: set align(start)`.
- **"Condensed" in a family name.** See [themes.md](themes.md#fonts).
- **System fonts.** Builds never use them, so a missing font shows up as a
  fallback (Libertinus Serif) in the font list instead of silently matching
  something installed. Check with `md-typst-book build -v`.

## Keep in mind

- **Page break inside a numbered list.** `{{< pagebreak >}}` between two
  items needs a blank line before it, or pandoc folds it into the item.
- **Full-page content inside `::: {.keep}`.** Typst does not allow page
  breaks inside a container: never wrap more than a page.
- **Split table rows.** Typst splits a tall row at a page break and leaves
  an empty remainder under a repeated header. Set
  `set table.cell(breakable: false)` in `book()` (the `plain` theme does).
- **`measure()` and set rules.** `measure()` uses the styles of its context,
  not a `set text` written just before it in the same block. Name the font
  in what you measure.
- **Emphasis inside italic.** Emphasis inside italic text turns upright: a
  block quote set in italic shows `> *a whole paragraph*` upright.
- **Parameters named `left` or `right`.** In a Typst function they hide the
  alignment of the same name, and `align(left + bottom)` inside it fails
  with "cannot add content and alignment". Name them `lead` and `tail`.
- **Emoji.** No emoji font is available unless a theme ships one, so an
  emoji prints as nothing or a box.
- **Pandoc 3.1 Lua lists.** `pandoc.List:slice` does not exist in 3.1.3
  (Ubuntu 24.04): copy items in a loop in your filters.
- **Blockquotes inside list items.** A filter that looks only at top-level
  blocks misses quotes nested in lists. Walk the whole document.
- **Even pages and placed sheets.** A back matter page whose art bleeds over
  one edge must fall on the side where that edge is outside. Check the page
  side after adding or removing pages.
- **KDP check is not a proof.** `--print` reports ink closer to the trim
  than KDP allows, but it does not see overlaps. Look at the pages.
