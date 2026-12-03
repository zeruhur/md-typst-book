import pathlib
import shutil

import pytest
from pypdf import PdfReader

from md_typst_book.build import BuildError, Options, build, fix_pandoc_typst, theme_chain
from md_typst_book.cli import main
from md_typst_book.pdfutil import fonts_used
from md_typst_book.units import Content, Length, to_typst

ROOT = pathlib.Path(__file__).resolve().parents[1]
SAMPLE = ROOT / "examples" / "field-guide"


def size(pdf, n=0):
    box = PdfReader(pdf).pages[n].mediabox
    return round(float(box.width), 1), round(float(box.height), 1)


@pytest.fixture
def starter(tmp_path):
    assert main(["init", str(tmp_path / "book")]) == 0
    return tmp_path / "book" / "book.yml"


def test_starter_digital(starter):
    out = build(starter, Options())
    assert size(out) == (432.0, 648.0)
    assert all(f.startswith("LibertinusSerif") for f in fonts_used(out))


def test_starter_print(starter):
    out = build(starter, Options(print_edition=True))
    assert size(out) == (441.0, 666.0)          # 6.125 x 9.25 in
    assert len(PdfReader(out).pages) % 2 == 0


def test_trim_option(starter):
    text = starter.read_text().replace("trim: [6in, 9in]", "trim: [148mm, 210mm]")
    starter.write_text(text)
    out = build(starter, Options())
    assert size(out) == pytest.approx((419.5, 595.3), abs=0.2)


def test_sample_book(tmp_path):
    book = tmp_path / "field-guide"
    shutil.copytree(SAMPLE, book, ignore=shutil.ignore_patterns("build"))
    digital = build(book / "book.yml", Options())
    printed = build(book / "book.yml", Options(print_edition=True))
    fonts = fonts_used(digital)
    assert "BarlowCondensed-SemiBold" in fonts           # renamed family found
    assert not any(f.startswith("Libertinus") for f in fonts)
    # digital = cover + interior; print has no cover and an even page count
    assert len(PdfReader(digital).pages) >= len(PdfReader(printed).pages) - 1
    assert len(PdfReader(printed).pages) % 2 == 0


def test_missing_theme(starter):
    starter.write_text(starter.read_text().replace("theme: plain", "theme: nope"))
    with pytest.raises(BuildError, match="theme 'nope' not found"):
        build(starter, Options())


def test_theme_cycle(tmp_path):
    for a, b in (("a", "b"), ("b", "a")):
        (tmp_path / a).mkdir()
        (tmp_path / a / "theme.typ").write_text("")
        (tmp_path / a / "theme.yml").write_text(f"extends: {b}\n")
    with pytest.raises(BuildError, match="extends itself"):
        theme_chain("a", [tmp_path])


def test_semicolon_after_emphasis():
    assert fix_pandoc_typst("#emph[word]; next") == r"#emph[word]\; next"
    assert fix_pandoc_typst("#link(<x>)[a]; b") == r"#link(<x>)[a]\; b"


def test_to_typst():
    assert to_typst({"a": "0.5in", "b": "text", "c": [1, True, None]}) == \
        '("a": 0.5in, "b": "text", "c": (1, true, none, ))'
    assert Length.parse("6in").pt == 432
    assert Content("a #b\n-- c").typst() == "[a \\#b \\\n\\-\\- c]"


def test_kdp_check_reports_text_in_margin(starter, capsys):
    starter.write_text(starter.read_text() + "options:\n  margins: {outside: 0.1in, inside: 0.75in}\n")
    build(starter, Options(print_edition=True))
    assert "KDP margins: page" in capsys.readouterr().err
