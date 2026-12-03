# Writing a theme

A theme is a folder:

```
my-theme/
  theme.typ      required: the book() show rule and any components
  theme.yml      optional: description, extends, font_families, default options
  filter.lua     optional: a pandoc Lua filter for Markdown conventions of your own
  fonts/         optional: .ttf / .otf files (static, not variable)
  ...            anything else theme.typ uses (logos, back matter pages)
```

Put it in a folder listed in the book file's `themes`, or pass
`--themes DIR`. `md-typst-book themes book.yml` lists what a book can use.

## The build folder

The build copies every theme of the chain to `/themes/<name>/` in the build
folder and the shared library to `/lib/mdtb.typ`. Paths that start with `/`
are relative to the build folder, so a theme imports the library and other
themes like this:

```typst
#import "/lib/mdtb.typ": *
#import "/themes/plain/theme.typ" as plain
```

Inside a theme, relative paths (`image("logo.png")`) resolve against the
theme's own folder.

## What theme.typ provides

The build writes two files and compiles `main.typ`:

```typst
// main.typ
#import "/lib/mdtb.typ": *
#import "/themes/<theme>/theme.typ": *
#show: book.with((title: "...", trim: (6in, 9in), bleed: 0pt, options: (...), ...))
#include "body.typ"          // the Markdown, converted by pandoc
#pdf-page("/backmatter/...", 1, ...)   // back matter, one call per page
#also-by(json("/backmatter/01-also-by.json"))
```

So a theme defines:

| Name | Needed | Purpose |
| --- | --- | --- |
| `book(meta, body)` | always | page setup, text styles, title pages, then `body` |
| `blank-page()`, `pdf-page(...)`, `plate(path, fit:)` | from `mdtb.typ` | override to change how they look |
| `blockquote`, `horizontalrule` | from `mdtb.typ` | names pandoc 3.1 writes; override to restyle |
| any component name | when a book uses it | back matter `component` items |

`book()` should call `setup(meta)` first: the helpers in `mdtb.typ` read the
trim size and the bleed from it.

### meta

| Key | Type | Notes |
| --- | --- | --- |
| `title`, `full_title` | string | `full_title` is `series: title` when there is a series |
| `subtitle`, `series`, `author` | string or none | |
| `year` | integer | |
| `lang` | string | |
| `credits`, `license` | content or none | from the book file |
| `trim` | (length, length) | |
| `bleed` | length | `0pt` in the digital edition |
| `edition` | `"digital"` or `"print"` | |
| `options` | dictionary | theme.yml defaults (base theme first), then the book file |

### Page geometry with bleed

The print page is larger than the trim: the bleed is on the outside edge
(right on odd pages, left on even pages), top and bottom. Grow the page and
the outside, top and bottom margins by the bleed, and the text area stays
where it is in both editions:

```typst
set page(
  width: tw + b, height: th + 2 * b,
  margin: (inside: 0.75in, outside: 0.625in + b, top: 0.75in + b, bottom: 0.875in + b),
)
```

`trim-origin()` (in `context`) gives the top left corner of the trim box on
the current page, for anything placed absolutely.

## Extending a theme

`theme.yml`:

```yaml
description: Barlow and a coloured rule under chapter titles
extends: plain
options:            # merged over plain's defaults
  font: Barlow
  heading_font: Barlow Cnd
```

`theme.typ`: import the base, then wrap its `book()`. Show rules written
inside the body you pass to the base apply after the base's own rules and
win over them:

```typst
#import "/themes/plain/theme.typ": *
#import "/themes/plain/theme.typ" as plain

#let book(meta, body) = plain.book(meta, {
  show heading.where(level: 2): set text(fill: rgb("#2f5d50"))
  body
})
```

The theme's fonts are added to the base theme's fonts. Filters run in the
order child first, then base, so a child filter can rewrite Markdown before
the base filter sees it. See `examples/field-guide/themes/field`.

## Fonts

Only static font files: with a variable font Typst may pick the wrong
instance (the build warns). Typst also reads width and weight words in a
family name as a width or a weight, and then does not find the family:
in the build cache the build shortens "Condensed" to "Cnd" and "Expanded"
to "Exp" ("Barlow Condensed" becomes "Barlow Cnd"); name the family that
way in the theme.

When several styles of a font share one family name and Typst cannot tell
them apart (a dice font with three styles called "Heavy", "Dark" and
"Light", for example), give each file a family of its own in `theme.yml`:

```yaml
font_families:
  DICE-HEAVY.otf: Dice Rows
  DICE-DARK.otf: Dice Cols
```

Typst's embedded fonts (Libertinus Serif, New Computer Modern, DejaVu Sans
Mono) are always available.

## Filters

`filter.lua` is a normal pandoc Lua filter, run after the built-in
`pagebreak.lua` and `images.lua`. Emit Typst with
`pandoc.RawBlock('typst', '#my-component(...)')` and define the component
in `theme.typ`. Use it for conventions of your own, such as a table with a
special first column becoming a dice table.
