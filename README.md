# md-typst-book

Build print-ready books from Markdown with [pandoc](https://pandoc.org) and
[Typst](https://typst.app). One book file (YAML) describes the book; one
command builds the digital PDF or the print PDF with bleed.

- Two editions from one source: **digital** (trim size, bookmarks, linked
  contents, optional front cover) and **print** (bleed on the outside edge,
  top and bottom, even page count, KDP margin check).
- **Themes** in plain Typst. A theme can extend another one and change only
  what it needs. The built-in `plain` theme needs no font files.
- **Back matter** from PDF, Typst or SVG files, and theme components fed
  with YAML data (an "Also available" page, for example).
- **Plates**: full-page or foot-of-page illustrations placed before a
  chapter from the book file, so the Markdown stays clean.
- No LaTeX, no Quarto. Fonts come from the theme folders only, never from
  the system, so a build is the same on every machine.

![Pipeline](examples/field-guide/images/pipeline.png)

## Install

Requirements: Python 3.10 or later and pandoc 3.1 or later.

```sh
pip install git+https://github.com/zeruhur/md-typst-book
# no pandoc on the system? this adds a bundled one:
pip install "md-typst-book[pandoc] @ git+https://github.com/zeruhur/md-typst-book"
```

The Typst compiler comes with the `typst` Python package.

## Quick start

```sh
md-typst-book init my-book
md-typst-book build my-book/book.yml            # -> my-book/build/book.pdf
md-typst-book build --print my-book/book.yml    # -> my-book/build/book-print.pdf
```

A book file:

```yaml
title: Field Guide
subtitle: A sampler for md-typst-book
author: Jane Doe
source: [chapters/01-markdown.md, chapters/02-pages.md]
theme: plain
trim: [6in, 9in]
credits: |
  Cover illustration by ...
```

Each level 1 heading (`#`) opens a chapter on a new page. If your sources
use `#` for the book title and `##` for chapters, set `shift_headings: -1`.

The sample in [`examples/field-guide`](examples/field-guide) uses most
features: two source files, a theme that extends `plain` with its own
fonts, a diagram, a plate, a front cover, a Typst notes page and an "Also
available" page.

```sh
md-typst-book build -v examples/field-guide/book.yml
```

## Markdown

Write ordinary pandoc Markdown. In addition:

| Markdown | Result |
| --- | --- |
| `{{< pagebreak >}}` or `\newpage` on its own line | page break |
| `::: {.keep}` ... `:::` | the enclosed content stays on one page |
| `![caption](path.png)` | figure, scaled down to the text area; path relative to the Markdown file |
| `![](path.png){width=50%}` | image at the size you give |
| `[text](#heading-id)` | internal link |

## Editions

| | Digital (default) | Print (`--print`) |
| --- | --- | --- |
| Page size | trim | trim + bleed on the outside edge, top and bottom |
| Front cover | `cover` from the book file, if any | none (the print cover is a separate file) |
| Page count | as built | padded to even (`pad_to_even`) |
| Checks | | KDP margins for the final page count |

The trim area is the same in both editions: a page of the digital edition
matches the trim area of the same print page.

## Documentation

- [Book file reference](docs/book-file.md)
- [Writing a theme](docs/themes.md)
- [Known pitfalls of pandoc and Typst](docs/pitfalls.md)

## Licence

Code: MIT, see [LICENSE](LICENSE). The fonts in `examples/` keep their own
licences (SIL Open Font License, text next to the files).
