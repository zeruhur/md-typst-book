// mdtb.typ: helpers shared by every theme.
//
// The build copies this file to /lib/mdtb.typ in the build folder. A theme
// imports it with `#import "/lib/mdtb.typ": *` and may override any name.
// Paths that start with "/" are relative to the build folder: the build
// passes images and back matter as "/images/..." and "/backmatter/...".
//
// The book metadata (title, trim, bleed, options...) is in the state
// `meta`. A theme's book() calls `setup(meta)` first, so the helpers here
// see the trim size and the bleed of the edition being built.

#let meta = state("mdtb-meta", none)

#let setup(m) = meta.update(m)

// --- Compatibility with the pandoc Typst writer --------------------------
// Pandoc 3.1 writes #blockquote[...] and #horizontalrule, which exist only
// in its standalone template. Newer pandoc writes #quote(block: true).
// Themes style block quotes with `show quote.where(block: true)`.
#let blockquote(body) = quote(block: true, body)
#let horizontalrule = align(center, block(above: 1.2em, below: 1.2em, line(length: 25%, stroke: 0.5pt)))

// --- Print rules ---------------------------------------------------------
// KDP minimum inside (gutter) margin for the final page count. Outside,
// top and bottom: 0.375 in with bleed, 0.25 in without.
#let kdp-inside(pages) = if pages <= 150 { 0.375in } else if pages <= 300 { 0.5in } else if pages <= 500 { 0.625in } else if pages <= 700 { 0.75in } else { 0.875in }
// Safety added to the KDP minimum for pages placed whole (back matter).
#let kdp-safety = 0.0625in

// Origin of the trim box on the current page: the bleed is on the outside
// edge (right on odd pages, left on even pages), top and bottom.
#let trim-origin() = {
  let m = meta.get()
  let b = m.bleed
  (if calc.odd(here().page()) { 0pt } else { b }, b)
}

// --- Pages placed whole --------------------------------------------------
#let blank-page() = page(header: none, footer: none)[]

// A page taken from a PDF (back matter). `media` is the size of the source
// page and `trim` the offset of its trim box, both read by the build. A
// source exported with bleed fills the print bleed; without bleed it is
// cut off. `ink` is the distance of the page's ink from each trim edge of
// the source (left, top, right, bottom; negative when it bleeds): when the
// ink comes closer to the spine than KDP allows for this page count, the
// page is scaled down, anchored on the outside edge and on the edge it
// bleeds over, so its bleed still fills the bleed.
#let pdf-page(path, n, media: auto, trim: (0pt, 0pt), ink: none) = page(header: none, footer: none, margin: 0pt,
  context {
    let m = meta.get()
    let (tw, th) = m.trim
    let media = if media == auto { (tw, th) } else { media }
    let odd = calc.odd(here().page())
    let (x0, y0) = trim-origin()
    let s = 1.0
    let (ax, ay) = (0pt, 0pt)
    if ink != none {
      let (l, t, r, bt) = ink
      let inside = if odd { l } else { r }
      let need = kdp-inside(counter(page).final().first()) + kdp-safety
      if inside < need {
        s = (tw - need) / (tw - inside)
        ax = if odd { tw } else { 0pt }
        ay = if bt < 0pt { th } else if t < 0pt { 0pt } else { th / 2 }
      }
    }
    // a trim point (x, y) of the source lands at a + s * (x - a)
    place(top + left, dx: x0 + ax * (1 - s) - s * trim.at(0), dy: y0 + ay * (1 - s) - s * trim.at(1),
      image(path, page: n, width: s * media.at(0), height: s * media.at(1)))
  })

// Full-page plate before a chapter (book file `plates`). `fit: "page"`
// puts the image on a page of its own, centred in the trim, as large as
// fits the text area; `fit: "foot"` sets it at the foot of the current
// page, as wide as the text column.
#let plate(path, fit: "page") = {
  if fit == "foot" {
    v(1fr)
    block(breakable: false, above: 12pt, below: 0pt, width: 100%, align(center, image(path, width: 100%)))
  } else {
    pagebreak(weak: true)
    page(header: none, footer: none, margin: 0pt, context {
      let m = meta.get()
      let (tw, th) = m.trim
      let (x0, y0) = trim-origin()
      place(top + left, dx: x0, dy: y0, block(width: tw, height: th,
        align(center + horizon, block(width: tw * 0.78, height: th * 0.8,
          align(center + horizon, image(path, fit: "contain", width: 100%, height: 100%))))))
    })
  }
}

// An image scaled down (never up) to the width of its container and to
// `max-height`. Pandoc writes images without a size, so a 2000 px scan
// would run off the page. Use it in a theme:
//   show image: it => fit-image(it, max-height: 5in)
// An image with a width or height of its own (pdf-page, plate, or
// `![](x.png){width=50%}` in the source) is left as it is.
#let fit-image(it, max-height: none) = if it.width != auto or it.height != auto { it } else { layout(size => {
  let s = measure(it)
  let f = 1.0
  if s.width > 0pt and s.width > size.width { f = size.width / s.width }
  if max-height != none and s.height > 0pt and s.height * f > max-height { f = max-height / s.height }
  if f < 1.0 { scale(x: f * 100%, y: f * 100%, reflow: true, it) } else { it }
}) }
