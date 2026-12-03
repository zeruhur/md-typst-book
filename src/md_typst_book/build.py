"""Build a book: Markdown -> pandoc -> Typst -> PDF, in two editions.

Steps:
  1. read the book file (YAML) and resolve the theme and the themes it
     extends
  2. copy the fonts of every theme, plus extra font folders, to the cache
  3. pandoc converts the Markdown into Typst markup: filters/pagebreak.lua,
     filters/images.lua, then each theme's filter.lua (the chosen theme
     first, then the themes it extends)
  4. a main file applies the theme's book() show rule and adds plates and
     back matter
  5. Typst compiles with the theme fonts and Typst's embedded fonts only,
     never system fonts, so a missing font shows up in the font report
  6. after the compile: front cover (digital), even page count and KDP
     margin check (print)
"""
from __future__ import annotations

import datetime
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
from dataclasses import dataclass, field

import typst
import yaml
from pypdf import PdfReader, PdfWriter
from pypdf.generic import RectangleObject

from . import pdfutil
from .fonts import prepare_fonts
from .units import Content, Length, to_typst

PKG = pathlib.Path(__file__).resolve().parent
BUILTIN_THEMES = PKG / "themes"
MIN_PANDOC = (3, 1)


class BuildError(Exception):
    pass


def log(msg: str) -> None:
    print(msg, file=sys.stderr)


# ---------------------------------------------------------------------------
# Themes
# ---------------------------------------------------------------------------
@dataclass
class Theme:
    name: str
    path: pathlib.Path
    config: dict = field(default_factory=dict)

    @property
    def extends(self) -> str | None:
        return self.config.get("extends")


def theme_dirs(book_dir: pathlib.Path, book: dict, extra: list[str]) -> list[pathlib.Path]:
    """Folders searched for themes, first match wins: the book file's
    `themes`, then --themes, then $MDTB_THEMES, then the built-in themes."""
    dirs = [book_dir / d for d in _as_list(book.get("themes"))]
    dirs += [pathlib.Path(d) for d in extra]
    dirs += [pathlib.Path(d) for d in os.environ.get("MDTB_THEMES", "").split(os.pathsep) if d]
    dirs.append(BUILTIN_THEMES)
    return dirs


def find_theme(name: str, dirs: list[pathlib.Path]) -> Theme:
    for d in dirs:
        p = d / name
        if (p / "theme.typ").is_file():
            cfg_file = p / "theme.yml"
            cfg = yaml.safe_load(cfg_file.read_text(encoding="utf-8")) if cfg_file.is_file() else {}
            return Theme(name, p, cfg or {})
    searched = ", ".join(str(d) for d in dirs)
    raise BuildError(f"theme {name!r} not found (a folder {name}/ with theme.typ in: {searched})")


def theme_chain(name: str, dirs: list[pathlib.Path]) -> list[Theme]:
    """The theme and the themes it extends, base first."""
    chain: list[Theme] = []
    while name:
        if any(t.name == name for t in chain):
            raise BuildError(f"theme {name!r} extends itself (through {' -> '.join(t.name for t in chain)})")
        t = find_theme(name, dirs)
        chain.insert(0, t)
        name = t.extends
    return chain


def list_themes(dirs: list[pathlib.Path]) -> list[tuple[str, pathlib.Path, str]]:
    seen, out = set(), []
    for d in dirs:
        if not d.is_dir():
            continue
        for p in sorted(d.iterdir()):
            if (p / "theme.typ").is_file() and p.name not in seen:
                seen.add(p.name)
                cfg = yaml.safe_load((p / "theme.yml").read_text(encoding="utf-8")) if (p / "theme.yml").is_file() else {}
                out.append((p.name, p, (cfg or {}).get("description", "")))
    return out


# ---------------------------------------------------------------------------
# Book file
# ---------------------------------------------------------------------------
def _as_list(v) -> list:
    if v is None:
        return []
    return v if isinstance(v, list) else [v]


def load_book(path: pathlib.Path) -> dict:
    try:
        book = yaml.safe_load(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise BuildError(f"book file {path} not found") from None
    if not isinstance(book, dict):
        raise BuildError(f"{path}: the book file must be a YAML mapping")
    for key in ("title", "source"):
        if not book.get(key):
            raise BuildError(f"{path}: `{key}` is required")
    known = {"title", "subtitle", "series", "author", "year", "lang", "source", "reader",
             "shift_headings", "theme", "themes", "fonts", "trim", "bleed", "credits",
             "license", "cover", "back_matter", "plates", "pad_to_even", "options"}
    for key in book:
        if key not in known:
            log(f"warning: {path.name}: unknown key `{key}` (theme settings go under `options`)")
    return book


def full_title(book: dict) -> str:
    title, series = book["title"], book.get("series")
    return title if not series or series == title else f"{series}: {title}"


# ---------------------------------------------------------------------------
# Pandoc
# ---------------------------------------------------------------------------
def pandoc_cmd() -> str:
    cmd = os.environ.get("MDTB_PANDOC") or shutil.which("pandoc")
    if not cmd:
        try:
            import pypandoc  # optional: pip install md-typst-book[pandoc]
            cmd = pypandoc.get_pandoc_path()
        except Exception:
            cmd = None
    if not cmd:
        raise BuildError("pandoc not found: install pandoc >= 3.1, or pip install 'md-typst-book[pandoc]'")
    out = subprocess.run([cmd, "--version"], capture_output=True, text=True).stdout
    m = re.search(r"pandoc\S*\s+(\d+)\.(\d+)", out)
    if m and (int(m.group(1)), int(m.group(2))) < MIN_PANDOC:
        raise BuildError(f"pandoc {m.group(1)}.{m.group(2)} is too old: md-typst-book needs >= 3.1")
    return cmd


# Inline calls pandoc writes as #name[...]: a ";" right after one ends the
# Typst expression and vanishes from the page ("*word*;" lost its ";").
INLINE_CALL = re.compile(
    r"(#(?:emph|strong|strike|underline|smallcaps|super|sub|footnote|highlight"
    r"|link(?:\([^()]*\))?)\[(?:[^\[\]]|\[[^\[\]]*\])*\]);")


def fix_pandoc_typst(text: str) -> str:
    text = INLINE_CALL.sub(r"\1\\;", text)
    # A numbered list that resumes after a break gets
    # `#set enum(numbering: "1.", start: N)`, which would replace the
    # theme's numbering style; keep only the start.
    return re.sub(r'#set enum\(numbering: "1\.", start: (\d+)\)', r"#set enum(start: \1)", text)


def insert_plates(text: str, plates: list, book_dir: pathlib.Path, work: pathlib.Path) -> str:
    """Book file `plates`: an image placed before the chapter (level 1
    heading) it names, on a page of its own or at the foot of the page."""
    lines = text.split("\n")
    for pl in plates:
        img = (book_dir / pl["image"]).resolve()
        if not img.is_file():
            raise BuildError(f"plate: {img} not found")
        fit = pl.get("fit", "page")
        if fit not in ("page", "foot"):
            raise BuildError(f"plate {pl['image']}: fit must be page or foot, not {fit!r}")
        (work / "images").mkdir(exist_ok=True)
        shutil.copy2(img, work / "images" / img.name)
        want = str(pl["before"]).strip()
        at = next((i for i, ln in enumerate(lines)
                   if ln.startswith("= ") and ln[2:].replace("\\", "").strip() == want), None)
        if at is None:
            raise BuildError(f"plate {pl['image']}: no chapter {want!r} (a level 1 heading after shift_headings)")
        lines.insert(at, f'#plate("/images/{img.name}", fit: "{fit}")')
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Back matter
# ---------------------------------------------------------------------------
def back_matter(items: list, book_dir: pathlib.Path, chain: list[Theme], work: pathlib.Path,
                font_paths: list[str], trim: tuple[float, float]) -> str:
    """Book file `back_matter` -> Typst calls after the body.

    An item is:
      blank                      a blank page
      path/to/file.pdf           every page of the PDF, placed whole
      path/to/file.typ | .svg    compiled with the theme fonts, then placed
      {component: name, data: file.yml or a mapping}
                                 the theme function `name`, called with the data
    A path is relative to the book file, then to the theme folders (the
    chosen theme first).
    """
    out = []
    bm = work / "backmatter"
    bm.mkdir(exist_ok=True)
    tw, th = trim
    for i, item in enumerate(items):
        if item == "blank":
            out.append("#blank-page()")
            continue
        if isinstance(item, dict):
            name = item.get("component")
            if not name:
                raise BuildError(f"back_matter item {i + 1}: a mapping needs `component`")
            data = item.get("data", {})
            if isinstance(data, str):
                src = book_dir / data
                if not src.is_file():
                    raise BuildError(f"back_matter {name}: data file {src} not found")
                data = (json.loads if src.suffix == ".json" else yaml.safe_load)(src.read_text(encoding="utf-8"))
            dst = bm / f"{i:02d}-{name}.json"
            dst.write_text(json.dumps(data, ensure_ascii=False, default=str), encoding="utf-8")
            out.append(f'#{name}(json("/backmatter/{dst.name}"))')
            continue
        candidates = [book_dir / item] + [t.path / item for t in reversed(chain)]
        pdf = next((c for c in candidates if c.is_file()), None)
        if pdf is None:
            raise BuildError(f"back_matter: {item} not found")
        if pdf.suffix == ".svg":
            # An SVG drawn at its own size (width and height in pt). One
            # larger than the trim (drawn with bleed) gets its trim box in
            # the middle.
            m = re.search(r'<svg[^>]*\swidth="([\d.]+)pt"[^>]*\sheight="([\d.]+)pt"',
                          pdf.read_text(encoding="utf-8"))
            if not m:
                raise BuildError(f"back_matter: {item}: the svg needs width and height in pt")
            w, h = float(m.group(1)), float(m.group(2))
            shutil.copy2(pdf, bm / pdf.name)
            wrapper = bm / f"{i:02d}-{pdf.stem}-svg.typ"
            wrapper.write_text(f'#set page(width: {w}pt, height: {h}pt, margin: 0pt)\n'
                               f'#image("{pdf.name}", width: 100%, height: 100%)\n', encoding="utf-8")
            built = bm / f"{i:02d}-{pdf.stem}.pdf"
            compile_typst(wrapper, built, work, font_paths)
            writer = PdfWriter(clone_from=str(built))
            dx, dy = max(0.0, (w - tw) / 2), max(0.0, (h - th) / 2)
            for pg in writer.pages:
                pg.trimbox = RectangleObject([dx, dy, w - dx, h - dy])
            with open(built, "wb") as f:
                writer.write(f)
            pdf = built
        elif pdf.suffix == ".typ":
            built = bm / f"{i:02d}-{pdf.stem}.pdf"
            # compiled where it lives, so its own relative paths work
            compile_typst(pdf, built, pdf.parent, font_paths)
            pdf = built
        elif pdf.suffix == ".pdf":
            dst = bm / f"{i:02d}-{pdf.name}"
            shutil.copy2(pdf, dst)
            pdf = dst
        else:
            raise BuildError(f"back_matter: {item}: use a .pdf, .typ or .svg file")
        for n, pg in enumerate(PdfReader(pdf).pages, start=1):
            media, trimbox = pg.mediabox, pg.trimbox
            tx, ty = float(trimbox.left - media.left), float(media.top - trimbox.top)
            tw_, th_ = float(trimbox.width), float(trimbox.height)
            box = pdfutil.ink_box(pdf, n, dpi=150)
            ink = ("none" if not box else
                   f"({box[0] - tx:.2f}pt, {box[1] - ty:.2f}pt, "
                   f"{tx + tw_ - box[2]:.2f}pt, {ty + th_ - box[3]:.2f}pt)")
            out.append(f'#pdf-page("/backmatter/{pdf.name}", {n}, '
                       f"media: ({float(media.width)}pt, {float(media.height)}pt), "
                       f"trim: ({tx}pt, {ty}pt), ink: {ink})")
    return "".join(line + "\n" for line in out)


# ---------------------------------------------------------------------------
# Typst
# ---------------------------------------------------------------------------
def compile_typst(src: pathlib.Path, out: pathlib.Path, root: pathlib.Path, font_paths: list[str]) -> None:
    try:
        _, warnings = typst.compile_with_warnings(str(src), output=str(out), root=str(root),
                                                  font_paths=font_paths, ignore_system_fonts=True)
    except typst.TypstError as e:
        raise BuildError(f"typst: {src.name}: {e}") from None
    for w in warnings or []:
        log(f"typst warning: {getattr(w, 'message', w)}")


# ---------------------------------------------------------------------------
# Build
# ---------------------------------------------------------------------------
@dataclass
class Options:
    print_edition: bool = False
    out: pathlib.Path | None = None
    themes: list[str] = field(default_factory=list)
    font_paths: list[str] = field(default_factory=list)
    check_kdp: bool = True
    verbose: bool = False


def build(book_file: pathlib.Path, opt: Options) -> pathlib.Path:
    book_file = book_file.resolve()
    book_dir = book_file.parent
    book = load_book(book_file)
    slug = book_file.stem
    build_dir = book_dir / "build"
    work = build_dir / ".work" / (slug + ("-print" if opt.print_edition else ""))
    if work.exists():
        shutil.rmtree(work)
    work.mkdir(parents=True)

    # 1. theme
    dirs = theme_dirs(book_dir, book, opt.themes)
    chain = theme_chain(book.get("theme", "plain"), dirs)
    theme = chain[-1]
    if opt.verbose:
        log("theme: " + " -> ".join(f"{t.name} ({t.path})" for t in chain))

    # 2. fonts: each theme's fonts/ (base first), then the book file's
    # `fonts`, $MDTB_FONTS and --font-path (licensed fonts kept off a repo)
    fonts = work / "fonts"
    for t in chain:
        if (t.path / "fonts").is_dir():
            prepare_fonts(t.path / "fonts", fonts, t.config.get("font_families"))
    extra = [str(book_dir / d) for d in _as_list(book.get("fonts"))]
    extra += [d for d in os.environ.get("MDTB_FONTS", "").split(os.pathsep) if d]
    extra += opt.font_paths
    for d in extra:
        if not pathlib.Path(d).is_dir():
            log(f"warning: font folder {d} not found")
    font_paths = ([str(fonts)] if fonts.is_dir() else []) + extra

    # 3. Markdown -> Typst
    sources = [book_dir / s for s in _as_list(book["source"])]
    for s in sources:
        if not s.is_file():
            raise BuildError(f"source {s} not found")
    manifest = work / "images.txt"
    body = work / "body.typ"
    filters = [PKG / "filters" / "pagebreak.lua", PKG / "filters" / "images.lua"]
    filters += [t.path / "filter.lua" for t in reversed(chain) if (t.path / "filter.lua").is_file()]
    cmd = [pandoc_cmd(), *map(str, sources), "-f", book.get("reader", "markdown"), "-t", "typst",
           "-M", f"image-manifest={manifest}", "-o", str(body)]
    if book.get("shift_headings"):
        cmd.append(f"--shift-heading-level-by={int(book['shift_headings'])}")
    for f in filters:
        cmd += ["--lua-filter", str(f)]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode:
        raise BuildError("pandoc failed:\n" + res.stderr.strip())
    if res.stderr.strip() and opt.verbose:
        log(res.stderr.strip())
    if manifest.is_file():
        (work / "images").mkdir(exist_ok=True)
        for p in filter(None, manifest.read_text(encoding="utf-8").splitlines()):
            img = pathlib.Path(p).resolve()
            if not img.is_file():
                raise BuildError(f"image {img} not found")
            shutil.copy2(img, work / "images" / img.name)

    # Library and themes in the build folder: /lib/mdtb.typ, /themes/<name>/
    (work / "lib").mkdir()
    shutil.copy2(PKG / "lib" / "mdtb.typ", work / "lib" / "mdtb.typ")
    for t in chain:
        shutil.copytree(t.path, work / "themes" / t.name, ignore=shutil.ignore_patterns("fonts", "__pycache__"))
    imports = f'#import "/lib/mdtb.typ": *\n#import "/themes/{theme.name}/theme.typ": *\n'

    text = fix_pandoc_typst(body.read_text(encoding="utf-8"))
    text = insert_plates(text, book.get("plates", []) or [], book_dir, work)
    body.write_text(imports + text, encoding="utf-8")

    # 4. main file
    trim = [Length.parse(v, "trim") for v in book.get("trim", ["6in", "9in"])]
    if len(trim) != 2:
        raise BuildError("trim: give width and height, e.g. [6in, 9in]")
    bleed = Length.parse(book.get("bleed", "0.125in"), "bleed") if opt.print_edition else Length(0, "pt")
    # theme.yml defaults, base first, then the book file's `options`
    options: dict = {}
    for t in chain:
        options.update(t.config.get("options", {}) or {})
    options.update(book.get("options", {}) or {})
    meta = {
        "title": book["title"],
        "subtitle": book.get("subtitle"),
        "series": book.get("series"),
        "full_title": full_title(book),
        "author": book.get("author"),
        "year": book.get("year", datetime.date.today().year),
        "lang": book.get("lang", "en"),
        "credits": Content(book["credits"]) if book.get("credits") else None,
        "license": Content(book["license"]) if book.get("license") else None,
        "trim": trim,
        "bleed": bleed,
        "edition": "print" if opt.print_edition else "digital",
        "options": options,
    }
    main = work / "main.typ"
    main.write_text(
        imports
        + f"#show: book.with({to_typst(meta)})\n"
        + '#include "body.typ"\n'
        + back_matter(book.get("back_matter", []) or [], book_dir, chain, work, font_paths,
                      (trim[0].pt, trim[1].pt)),
        encoding="utf-8",
    )

    # 5. compile
    build_dir.mkdir(exist_ok=True)
    out = opt.out or build_dir / (f"{slug}-print.pdf" if opt.print_edition else f"{slug}.pdf")
    out = pathlib.Path(out).resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    compile_typst(main, out, work, font_paths)

    # 6. after the compile
    if opt.print_edition:
        if book.get("pad_to_even", True) and pdfutil.pad_to_even(out):
            log("blank page added at the end (even page count)")
        if opt.check_kdp:
            for problem in pdfutil.check_kdp_margins(out, trim[0].inches, trim[1].inches, bleed.inches):
                log(f"KDP margins: {problem}")
    elif book.get("cover"):
        cover = book_dir / book["cover"]
        if not cover.is_file():
            raise BuildError(f"cover {cover} not found")
        pdfutil.add_cover(cover, out)
    if opt.verbose:
        log("fonts: " + ", ".join(pdfutil.fonts_used(out)))
        log(f"pages: {len(PdfReader(out).pages)}")
    return out
