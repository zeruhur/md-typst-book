// plain: a neutral book theme, and the reference for writing your own.
//
// It uses only the fonts embedded in Typst (Libertinus Serif, DejaVu Sans
// Mono), so it builds with no font files. Every setting is in `options`
// (defaults in theme.yml, overrides in the book file).
//
// What a theme must provide (the build calls these names):
//   book(meta, body)   the show rule for the whole book
// and may override, from /lib/mdtb.typ:
//   blank-page(), pdf-page(...), plate(path, fit:), blockquote(body),
//   horizontalrule
// plus any function named by a back matter `component` (here: also-by).

#import "/lib/mdtb.typ": *

#let _opt = state("plain-options", (:))

// Value of option `key`, with a default for themes that extend this one
// and do not repeat every option.
#let opt(o, key, default) = o.at(key, default: default)

#let horizontalrule = align(center, block(above: 1.4em, below: 1.4em,
  text(tracking: 0.6em)[\*\*\*]))

// Footer: the page number on the outside edge; the book title on left
// pages and the current chapter on right pages, on the inside.
#let _footer(o, full-title) = context {
  let p = here().page()
  let chs = query(heading.where(level: 1)).filter(h => h.location().page() <= p)
  let chapter = if chs.len() > 0 { chs.last().body } else { [] }
  set text(size: opt(o, "footer_size", 8.5pt), font: opt(o, "heading_font", "Libertinus Serif"))
  let num = counter(page).display()
  let label(body) = smallcaps(all: true, body)
  if calc.even(p) { [#num #h(1fr) #label(full-title)] } else { [#label(chapter) #h(1fr) #num] }
}

#let title-page(meta, o) = page(header: none, footer: none, {
  set align(center)
  set par(justify: false)
  let hf = opt(o, "heading_font", "Libertinus Serif")
  v(1fr)
  if meta.series != none {
    text(font: hf, size: 11pt, tracking: 0.08em, smallcaps(all: true, meta.series))
    v(10pt)
  }
  text(font: hf, size: opt(o, "title_size", 30pt), weight: 700, hyphenate: false, meta.title)
  if meta.subtitle != none {
    v(8pt)
    text(font: hf, size: 14pt, style: "italic", meta.subtitle)
  }
  v(2fr)
  if meta.author != none { text(font: hf, size: 13pt, meta.author) }
  v(0.5fr)
})

// Credits: the copyright line, the book file `credits` and `license`.
#let credits-block(meta) = {
  set text(size: 8pt)
  set par(justify: false, spacing: 0.8em)
  let holder = if meta.author != none { [ #meta.author] } else { [] }
  [#meta.full_title \ © #meta.year#holder]
  if meta.credits != none { parbreak(); meta.credits }
  if meta.license != none { parbreak(); meta.license }
}

#let contents-page(meta, o) = page(header: none, footer: none, {
  if opt(o, "contents", true) {
    block(below: 18pt, text(font: opt(o, "heading_font", "Libertinus Serif"), size: 16pt, weight: 700,
      opt(o, "contents_title", "Contents")))
    outline(title: none, depth: opt(o, "contents_depth", 1))
  }
  place(bottom + left, block(width: 80%, credits-block(meta)))
})

// Back matter component `also-by`: other titles, grouped or not.
//   data: { heading: "Also by ...", intro: "...",
//           groups: [ { group: "...", intro: "...", titles: [...] } ]
//           or titles: [ { name: "...", note: "...", blurb: "..." } ] }
#let also-by(data) = context {
  let o = _opt.get()
  let hf = opt(o, "heading_font", "Libertinus Serif")
  let entry(e) = block(breakable: false, above: 0pt, below: 10pt, {
    par(justify: false, {
      text(weight: 700, e.name)
      if e.at("note", default: none) != none { [ (#e.note)] }
    })
    if e.at("blurb", default: none) != none { par(e.blurb) }
  })
  page(footer: none, {
    block(below: 20pt, text(font: hf, size: 20pt, weight: 700, data.at("heading", default: "Also available")))
    if data.at("intro", default: none) != none { par(data.intro) }
    for g in data.at("groups", default: ()) {
      block(above: 16pt, below: 8pt, sticky: true,
        text(font: hf, size: 12pt, weight: 700, smallcaps(all: true, g.group)))
      if g.at("intro", default: none) != none { block(sticky: true, par(g.intro)) }
      for e in g.titles { entry(e) }
    }
    for e in data.at("titles", default: ()) { entry(e) }
  })
}

#let book(meta, body) = {
  setup(meta)
  let o = meta.options
  _opt.update(o)
  let (tw, th) = meta.trim
  let b = meta.bleed
  let m = opt(o, "margins", (:))
  let inside = m.at("inside", default: 0.75in)
  let outside = m.at("outside", default: 0.625in)
  let top = m.at("top", default: 0.75in)
  let bottom = m.at("bottom", default: 0.875in)
  let hf = opt(o, "heading_font", "Libertinus Serif")

  set document(title: meta.full_title, author: if meta.author != none { meta.author } else { () })
  set page(
    width: tw + b, height: th + 2 * b,
    margin: (inside: inside, outside: outside + b, top: top + b, bottom: bottom + b),
    // fixed, so the bleed does not move the footer
    footer-descent: bottom * 0.3,
    footer: if opt(o, "footer", true) { _footer(o, meta.full_title) },
  )
  set text(font: opt(o, "font", "Libertinus Serif"), size: opt(o, "font_size", 10.5pt),
    lang: meta.lang, hyphenate: true)
  set par(justify: opt(o, "justify", true), leading: opt(o, "leading", 0.62em),
    spacing: opt(o, "paragraph_spacing", 0.9em),
    first-line-indent: opt(o, "first_line_indent", 0pt))
  show raw: set text(font: opt(o, "mono_font", "DejaVu Sans Mono"), size: 0.85em)
  show raw.where(block: true): it => block(width: 100%, inset: 8pt, radius: 2pt,
    fill: luma(240), it)

  set list(marker: ([•], [–]), indent: 0.4em, body-indent: 0.6em)
  set enum(indent: 0.2em, body-indent: 0.6em)

  show quote.where(block: true): it => block(above: 1em, below: 1em, inset: (left: 1em, y: 2pt),
    stroke: (left: 1.5pt + luma(150)), text(style: "italic", it.body))

  // Tables: a rule above and below the header row, light rules between
  // rows; a row never splits across pages.
  set table(inset: 5pt, stroke: (x, y) => (
    top: if y == 0 { 0.8pt } else if y == 1 { 0.5pt } else { 0.3pt + luma(180) },
    bottom: 0.8pt,
  ))
  set table.cell(breakable: false)
  show table: set text(size: 0.9em)
  // pandoc wraps tables in align(center), which the cells would inherit
  show table: set align(start)
  show table.cell.where(y: 0): set text(weight: 700)
  show table: set par(justify: false)
  show figure.caption: set text(size: 0.9em, style: "italic")
  show image: it => fit-image(it, max-height: th - top - bottom - 1in)

  let chapter-to = if opt(o, "chapter_start", "next") == "odd" { "odd" } else { none }
  show heading.where(level: 1): it => {
    pagebreak(weak: true, to: chapter-to)
    v(opt(o, "chapter_drop", 1.2in))
    block(below: 0.4in, par(justify: false, text(font: hf, size: opt(o, "chapter_size", 22pt),
      weight: 700, hyphenate: false, it.body)))
  }
  show heading.where(level: 2): it => block(above: 1.6em, below: 0.7em, sticky: true,
    par(justify: false, text(font: hf, size: 1.3em, weight: 700, hyphenate: false, it.body)))
  show heading.where(level: 3): it => block(above: 1.3em, below: 0.6em, sticky: true,
    par(justify: false, text(font: hf, size: 1.1em, weight: 700, hyphenate: false, it.body)))
  show heading.where(level: 4): it => block(above: 1.1em, below: 0.5em, sticky: true,
    text(style: "italic", it.body))
  show outline.entry.where(level: 1): set text(weight: 700)

  if opt(o, "title_page", true) {
    title-page(meta, o)
    contents-page(meta, o)
  }
  body
}
