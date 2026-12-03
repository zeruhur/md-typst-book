# Book file reference

One YAML file per book. Paths are relative to the book file. Only `title`
and `source` are required.

```yaml
title: Field Guide                  # required
subtitle: A sampler for md-typst-book
series: Sampler                     # full title becomes "Sampler: Field Guide"
author: Jane Doe
year: 2026                          # default: the current year
lang: en                            # hyphenation and smart quotes

source:                             # required: one file or a list, joined in order
  - chapters/01-markdown.md
  - chapters/02-pages.md
reader: markdown                    # pandoc input format, e.g. markdown+hard_line_breaks
shift_headings: 0                   # pandoc --shift-heading-level-by; -1 when ## is the chapter level

theme: plain                        # default: plain
themes: [themes]                    # extra folders to look for themes in
fonts: [fonts]                      # extra font folders (added to the theme fonts)

trim: [6in, 9in]                    # width, height; pt, in, mm or cm
bleed: 0.125in                      # print edition only

credits: |                          # plain text, printed with the copyright line
  Cover illustration by ...
license: |                          # plain text, printed under the credits
  This work is licensed under ...

cover: cover.pdf                    # one page at the trim size, digital edition only

plates:
  - image: images/map.png
    before: The Northern Coast      # chapter title, as in the source
    fit: page                       # page (default) or foot

back_matter:
  - blank
  - sheets/character-sheet.pdf
  - notes.typ
  - component: also-by
    data: also-by.yml               # or the data inline, as a mapping

pad_to_even: true                   # print edition: blank page at the end if the count is odd

options:                            # theme settings, see the theme's theme.yml
  chapter_start: odd
  font_size: 11pt
```

## Keys

**`title`, `subtitle`, `series`, `author`, `year`, `lang`**: passed to the
theme. The full title (`series: title`, or the title alone) goes in the PDF
metadata; the `plain` theme also prints it in the footer of left pages.

**`source`**: Markdown files, joined in the order given. Image paths are
relative to the folder of the first file.

**`reader`**: the pandoc input format with its extensions. Default
`markdown`.

**`shift_headings`**: level 1 headings are chapters. When a source uses
`#` for the book title and `##` for chapters, `-1` drops the title (pandoc
turns it into metadata) and promotes every heading by one level.

**`theme`, `themes`**: the theme name and extra folders to look in. The
search order is the book file's `themes`, then `--themes` on the command
line, then `$MDTB_THEMES`, then the built-in themes. See
[themes.md](themes.md).

**`fonts`**: extra font folders. Fonts are also taken from each theme's
`fonts/` folder, from `$MDTB_FONTS` and from `--font-path`. Use the last
two for licensed fonts you keep out of a repository. System fonts are never
used.

**`trim`, `bleed`**: the trim size, and the bleed of the print edition.
The print page is `trim + bleed` wide (bleed on the outside edge only) and
`trim + 2 x bleed` high.

**`credits`, `license`**: plain text; line breaks are kept and Typst markup
characters are escaped.

**`cover`**: a one-page PDF at the trim size, put in front of the digital
edition. Bookmarks and links are shifted by one page.

**`plates`**: images placed before a chapter (a level 1 heading after
`shift_headings`). `fit: page` puts the image on a page of its own,
centred, as large as fits; `fit: foot` sets it at the foot of the page
before the chapter, as wide as the text column. No blank page is added to
put a plate on a given side.

**`back_matter`**: pages after the last chapter, in order.

| Item | Result |
| --- | --- |
| `blank` | a blank page |
| `file.pdf` | every page placed whole |
| `file.typ` | compiled on its own with the theme fonts, then placed whole |
| `file.svg` | an SVG with `width` and `height` in pt, placed on a page of its size |
| `{component: name, data: ...}` | the theme function `name`, called with the data (a YAML or JSON file, or a mapping) |

A path is looked up next to the book file first, then in the theme folders
(the chosen theme first), so a theme can ship its own back matter pages.
A placed page keeps its trim box: a PDF exported with bleed fills the bleed
of the print edition. When a placed page has ink closer to the spine than
KDP allows for the final page count, it is scaled down a little, anchored
on its outside edge.

**`pad_to_even`**: print edition only. Default `true`.

**`options`**: theme settings. They override the defaults in the theme's
`theme.yml`. A string that looks like a length (`0.5in`, `11pt`, `1.2em`)
reaches Typst as a length.
