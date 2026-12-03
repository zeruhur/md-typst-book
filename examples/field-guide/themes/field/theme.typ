// field: an example theme built on plain. It takes everything from plain
// and changes two things inside the body: chapter titles get a coloured
// rule, and level 2 headings use the accent colour.
#import "/themes/plain/theme.typ": *
#import "/themes/plain/theme.typ" as plain

#let book(meta, body) = {
  let o = meta.options
  let accent = rgb(o.at("accent", default: "#000000"))
  let hf = o.at("heading_font", default: "Libertinus Serif")
  plain.book(meta, {
    // Show rules set here apply inside plain's book() and win over its own.
    show heading.where(level: 1): it => {
      pagebreak(weak: true, to: if o.at("chapter_start", default: "next") == "odd" { "odd" })
      v(o.at("chapter_drop", default: 1.2in))
      text(font: hf, size: o.at("chapter_size", default: 22pt), weight: 600, upper(it.body))
      block(above: 8pt, below: 0.4in, line(length: 30%, stroke: 2pt + accent))
    }
    show heading.where(level: 2): set text(fill: accent)
    body
  })
}
