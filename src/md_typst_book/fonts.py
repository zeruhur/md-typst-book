"""Font folders: copied to the build cache, with fixes for names Typst
misreads."""
from __future__ import annotations

import pathlib
import shutil
import sys

from fontTools.ttLib import TTFont

FONT_SUFFIXES = (".ttf", ".otf", ".ttc", ".otc")

# Typst reads width and weight words in a family name as a width or a
# weight and then does not find the family ("Barlow Condensed" fell back to
# the default font). In the build cache these words are shortened; the
# original files are not changed. A theme names the family as renamed.
FAMILY_RENAMES = (("Condensed", "Cnd"), ("Expanded", "Exp"))


def prepare_fonts(src: pathlib.Path, dst: pathlib.Path, renames: dict | None = None) -> None:
    """Copy the fonts in `src` to `dst`. `renames` maps a file name (case
    insensitive) to a new family name, for fonts whose styles share one
    family name Typst cannot tell apart (theme.yml `font_families`)."""
    dst.mkdir(parents=True, exist_ok=True)
    renames = {k.lower(): v for k, v in (renames or {}).items()}
    for f in sorted(src.iterdir()):
        if not f.is_file() or f.suffix.lower() not in FONT_SUFFIXES:
            continue
        family = renames.get(f.name.lower())
        words = [(a, b) for a, b in FAMILY_RENAMES if a in f.stem]
        if f.suffix.lower() in (".ttc", ".otc"):
            shutil.copy2(f, dst / f.name)
            continue
        t = TTFont(f)
        if "fvar" in t:
            print(f"warning: {f.name} is a variable font; Typst may pick the wrong instance. "
                  "Use static font files.", file=sys.stderr)
        if not (family or words):
            shutil.copy2(f, dst / f.name)
            continue
        for rec in t["name"].names:
            if rec.nameID in (1, 16):
                rec.string = family or _rename(rec.toUnicode(), words)
            elif family and rec.nameID in (2, 17):
                rec.string = "Regular"
        t.save(dst / f.name)


def _rename(name: str, words) -> str:
    for a, b in words:
        name = name.replace(a, b)
    return name
