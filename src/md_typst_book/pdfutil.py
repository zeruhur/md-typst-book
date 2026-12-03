"""PDF work after and around the Typst compile: ink measurement, KDP
margin check, front cover, even page count."""
from __future__ import annotations

import logging
import pathlib

import pypdfium2 as pdfium
from pypdf import PdfReader, PdfWriter

# Grey below INK_LEVEL (0 black, 255 white) counts as ink.
INK_LEVEL = 200


def ink_box(pdf: pathlib.Path, n: int, dpi: int = 72):
    """Ink bounding box of page n (1-based) in pt from the top left of the
    media box, as (x0, y0, x1, y1), or None for a blank page."""
    doc = pdfium.PdfDocument(str(pdf))
    try:
        bitmap = doc[n - 1].render(scale=dpi / 72, grayscale=True)
        w, h, stride = bitmap.width, bitmap.height, bitmap.stride
        px = bytes(bitmap.buffer)
    finally:
        doc.close()
    rows = [y for y in range(h) if min(px[y * stride:y * stride + w]) < INK_LEVEL]
    if not rows:
        return None
    cols = [x for x in range(w) if min(px[x + y * stride] for y in range(rows[0], rows[-1] + 1)) < INK_LEVEL]
    k = 72 / dpi
    return (cols[0] * k, rows[0] * k, (cols[-1] + 1) * k, (rows[-1] + 1) * k)


def kdp_inside(pages: int) -> float:
    """KDP minimum inside margin in inches for the final page count."""
    for limit, margin in ((150, 0.375), (300, 0.5), (500, 0.625), (700, 0.75)):
        if pages <= limit:
            return margin
    return 0.875


def check_kdp_margins(pdf: pathlib.Path, trim_w: float, trim_h: float, bleed: float) -> list[str]:
    """Pages whose ink is closer to the trim than KDP allows (all values in
    inches). Ink past the trim (bleed) is deliberate and passes; the inside
    edge has no bleed. Page 1 is a right-hand page."""
    pages = len(PdfReader(pdf).pages)
    gutter = kdp_inside(pages)
    edge = 0.375 if bleed else 0.25
    problems = []
    for n in range(1, pages + 1):
        box = ink_box(pdf, n)
        if not box:
            continue
        x0, y0, x1, y1 = (v / 72 for v in box)
        off = 0 if n % 2 else bleed            # trim origin, bleed outside
        left, right = x0 - off, trim_w - (x1 - off)
        top, bottom = y0 - bleed, trim_h - (y1 - bleed)
        inside, outside = (left, right) if n % 2 else (right, left)
        bad = []
        if inside < gutter:
            bad.append(f"inside {inside:.3f} in (KDP {gutter} in)")
        # Art that runs into the outside bleed is checked at the gutter only.
        edges = () if outside < 0 else (("outside", outside), ("top", top), ("bottom", bottom))
        for name, d in edges:
            if 0 <= d < edge or (d < 0 and not bleed):
                bad.append(f"{name} {d:.3f} in (KDP {edge} in)")
        if bad:
            problems.append(f"page {n}: " + ", ".join(bad))
    return problems


def add_cover(cover: pathlib.Path, pdf: pathlib.Path) -> None:
    """Put a one-page cover in front of the interior, keeping bookmarks and
    links (pypdf shifts them by one page)."""
    logging.getLogger("pypdf").setLevel(logging.ERROR)   # "Annotation sizes differ"
    writer = PdfWriter()
    writer.append(str(cover))
    writer.append(str(pdf), import_outline=True)
    writer.add_metadata(PdfReader(pdf).metadata or {})
    with open(pdf, "wb") as f:
        writer.write(f)


def pad_to_even(pdf: pathlib.Path) -> bool:
    """Add a blank page when the page count is odd. True when one was added."""
    r = PdfReader(pdf)
    if len(r.pages) % 2 == 0:
        return False
    w = PdfWriter(clone_from=r)
    last = r.pages[-1]
    w.add_blank_page(width=float(last.mediabox.width), height=float(last.mediabox.height))
    w.write(pdf)
    return True


def fonts_used(pdf: pathlib.Path) -> list[str]:
    """Names of the fonts embedded in the PDF, without the subset prefix."""
    names = set()
    for page in PdfReader(pdf).pages:
        res = page.get("/Resources") or {}
        fonts = res.get("/Font") or {}
        for f in fonts.values():
            name = str(f.get_object().get("/BaseFont", ""))
            names.add(name.lstrip("/").split("+")[-1].removesuffix("-Identity-H"))
    return sorted(n for n in names if n)
