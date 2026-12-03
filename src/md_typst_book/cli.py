"""Command line: md-typst-book build | themes | init."""
from __future__ import annotations

import argparse
import pathlib
import shutil
import sys

from . import __version__
from .build import BUILTIN_THEMES, BuildError, Options, build, list_themes, theme_dirs

STARTER = pathlib.Path(__file__).resolve().parent / "starter"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="md-typst-book",
                                 description="Markdown to print-ready books with pandoc and Typst.")
    ap.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = ap.add_subparsers(dest="command", required=True)

    b = sub.add_parser("build", help="build a book from its book file")
    b.add_argument("book", type=pathlib.Path, help="book file (YAML)")
    b.add_argument("--print", dest="print_edition", action="store_true",
                   help="print edition: bleed on the outside edge, top and bottom, even page "
                        "count, KDP margin check (default: digital edition)")
    b.add_argument("-o", "--out", type=pathlib.Path,
                   help="output PDF (default: build/<book>.pdf next to the book file)")
    b.add_argument("--themes", action="append", default=[], metavar="DIR",
                   help="extra theme folder (repeatable)")
    b.add_argument("--font-path", action="append", default=[], metavar="DIR",
                   help="extra font folder, e.g. licensed fonts kept off the repo (repeatable)")
    b.add_argument("--no-kdp-check", dest="check_kdp", action="store_false",
                   help="skip the KDP margin check of the print edition")
    b.add_argument("-v", "--verbose", action="store_true", help="report theme, fonts and pages")

    t = sub.add_parser("themes", help="list the themes a book can use")
    t.add_argument("book", type=pathlib.Path, nargs="?", help="book file (adds its `themes` folders)")
    t.add_argument("--themes", action="append", default=[], metavar="DIR")

    i = sub.add_parser("init", help="start a new book in a folder")
    i.add_argument("folder", type=pathlib.Path)

    args = ap.parse_args(argv)
    try:
        if args.command == "build":
            out = build(args.book, Options(print_edition=args.print_edition, out=args.out,
                                           themes=args.themes, font_paths=args.font_path,
                                           check_kdp=args.check_kdp, verbose=args.verbose))
            print(out)
        elif args.command == "themes":
            import yaml
            book = {}
            book_dir = pathlib.Path.cwd()
            if args.book:
                book = yaml.safe_load(args.book.read_text(encoding="utf-8")) or {}
                book_dir = args.book.resolve().parent
            for name, path, desc in list_themes(theme_dirs(book_dir, book, args.themes)):
                where = "built-in" if path.parent == BUILTIN_THEMES else str(path)
                print(f"{name:16} {desc}  [{where}]" if desc else f"{name:16} [{where}]")
        elif args.command == "init":
            dst = args.folder
            if dst.exists() and any(dst.iterdir()):
                raise BuildError(f"{dst} is not empty")
            shutil.copytree(STARTER, dst, dirs_exist_ok=True)
            print(f"New book in {dst}. Build it with: md-typst-book build {dst / 'book.yml'}")
    except BuildError as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    return 0
