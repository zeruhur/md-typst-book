# Markdown

This book is built from two Markdown files by md-typst-book, with a theme
that extends the built-in `plain` theme. Every level 1 heading opens a
chapter; level 2 and 3 headings are sections.

## Text

Plain paragraphs, *emphasis*, **strong text** and `inline code`. A
semicolon right after emphasis stays on the page: *like this*; good.
Footnotes go to the foot of the page.[^foot] Cross-references work: see
[Pages and plates](#pages-and-plates).

> A block quote. Themes style it with a `show quote` rule.

---

## Lists

- Bullet lists
- with a second item
  - and a nested one

1. Numbered lists
2. keep the theme's numbering
3. even when they resume after a page break

## Tables

| Edition | Page size | Use |
|---------|-----------|-----|
| Digital | trim size (6 x 9 in here) | PDF stores, screen |
| Print | trim plus 0.125 in bleed outside, top and bottom | print on demand |

## Images

An image alone in its paragraph is scaled down to the text column, never
up. Its path is relative to the Markdown file.

![The build pipeline](../images/pipeline.png)

## Code

```yaml
title: Field Guide
theme: field
source: [chapters/01-markdown.md, chapters/02-pages.md]
```

[^foot]: A footnote.
