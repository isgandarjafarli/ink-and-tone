#!/usr/bin/env python3
"""Makes the website's Latin web font, Onest, as one small variable WOFF2 file.

Onest is an SIL Open Font License font (https://github.com/simpals/onest) and, unlike most modern
sans serifs, it has every precomposed pinyin vowel (ā á ǎ à, ǐ ǒ ǔ, ǖ ǘ ǚ ǜ), so pinyin never falls
back to another font in Safari. It is instanced to the weights the site uses (400 to 700) and
subset to Latin, punctuation and pinyin. Run it only when the font changes; its output is committed.

    python3 -I site/tools/fonts.py "Onest[wght].ttf"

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
    onest = sys.argv[1]
    OUT.mkdir(exist_ok=True)
    make(onest, {"wght": (400, 700)}, "onest.woff2",
         ["kern", "liga", "calt", "ccmp", "locl", "mark", "mkmk", "tnum", "pnum", "case"])
