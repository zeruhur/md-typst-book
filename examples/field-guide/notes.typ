// A back matter page written in Typst: compiled on its own at the trim
// size, then placed whole. Here: a lined page for notes.
#set page(width: 6in, height: 9in, margin: (x: 0.75in, top: 0.9in, bottom: 1in))
#text(font: "Barlow Cnd", weight: 600, size: 18pt)[NOTES]
#v(6pt)
#for i in range(19) {
  block(above: 0pt, below: 0pt, height: 24pt, align(bottom, line(length: 100%, stroke: 0.4pt + luma(160))))
}
