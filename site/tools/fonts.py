#!/usr/bin/env python3
"""Makes the website's Latin web fonts: Inter (text) and Source Serif 4 (display), as small WOFF2 files.

Both are SIL Open Font License fonts and both cover every pinyin vowel (ā á ǎ à, ǖ ǘ ǚ ǜ), which
rules out most display serifs. Each is instanced to the axis range the site uses and subset to
Latin, punctuation and pinyin. Run it only when the fonts change; its output is committed.

    python3 -I site/tools/fonts.py "Inter[opsz,wght].ttf" "SourceSerif4[opsz,wght].ttf" "SourceSerif4-Italic[opsz,wght].ttf"

The Chinese brush font is made on every build by site/build.py, from data/SealKai-Subset.ttf, with
only the characters the pages use.
"""
import io
import pathlib
import sys

from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

OUT = pathlib.Path(__file__).resolve().parents[1] / "fonts"
PINYIN = "āáǎàēéěèīíǐìōóǒòūúǔùǖǘǚǜüĀÁǍÀĒÉĚÈĪÍǏÌŌÓǑÒŪÚǓÙǕǗǙǛÜ"
UNICODES = (list(range(0x20, 0x7F)) + list(range(0xA0, 0x100)) + [0x152, 0x153, 0x160, 0x161, 0x178, 0x17D, 0x17E] + [ord(c) for c in PINYIN]
            + [0x2010, 0x2011, 0x2012, 0x2013, 0x2014, 0x2018, 0x2019, 0x201C, 0x201D, 0x2022, 0x2026,
               0x2032, 0x2033, 0x2039, 0x203A, 0x20AC, 0x2122, 0x2190, 0x2192, 0x2197, 0x2212, 0x00D7,
               0x2009, 0x202F, 0x00A0, 0x2715, 0x2713, 0x25B6])


def make(src: str, axes: dict, name: str, features: list[str], unicodes=UNICODES) -> None:
    font = TTFont(src)
    font = instancer.instantiateVariableFont(font, axes)
    buf = io.BytesIO()
    font.save(buf)
    buf.seek(0)
    font = TTFont(buf)
    opts = subset.Options()
    opts.flavor = "woff2"
    opts.layout_features = features
    opts.name_IDs = ["*"]
    opts.notdef_outline = True
    sub = subset.Subsetter(opts)
    sub.populate(unicodes=unicodes)
    sub.subset(font)
    out = OUT / name
    font.flavor = "woff2"
    font.save(out)
    print(f"{out.name}: {out.stat().st_size / 1024:.1f} KB")


if __name__ == "__main__":
    inter, serif, italic = sys.argv[1:4]
    OUT.mkdir(exist_ok=True)
    base = ["kern", "liga", "calt", "ccmp", "locl", "mark", "mkmk", "tnum", "lnum", "case"]
    make(inter, {"opsz": 14, "wght": (400, 700)}, "inter.woff2", base + ["cv11", "ss03"])
    make(serif, {"opsz": 60, "wght": (500, 600)}, "source-serif.woff2", base + ["onum", "pnum"])
    # The italic sets only the ampersand in the wordmark.
    make(italic, {"opsz": 60, "wght": 400}, "source-serif-italic.woff2", base, [ord("&")])
