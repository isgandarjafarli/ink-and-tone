#!/usr/bin/env python3
"""Builds App/Resources/dict.tsv, the full offline dictionary, from CC-CEDICT
(https://cc-cedict.org, by MDBG and the CC-CEDICT contributors, CC BY-SA 4.0). dict.tsv stays
under CC BY-SA 4.0.

One line per entry: simplified, traditional (empty when it is the same), pinyin with tone marks,
and the meanings joined by " / ". Changes: entries whose every meaning only points to another
entry ("variant of", "see") are left out, as are swear words and entries already in words.json
with the same reading (the app shows its own, fuller page for those); pinyin numbers become
tone marks; cross-references such as "CL:個|个[ge4]" become "measure word: 个 (gè)".

    python3 -I scripts/data/build_dict.py cedict_1_0_ts_utf-8_mdbg.txt App/Resources/words.json App/Resources/dict.tsv
"""
import json
import re
import sys
from datetime import date

TONE_MARKS = {"a": "āáǎà", "e": "ēéěè", "i": "īíǐì", "o": "ōóǒò", "u": "ūúǔù", "ü": "ǖǘǚǜ"}
LINE = re.compile(r"^(\S+) (\S+) \[([^\]]*)\] /(.*)/$")
POINTER = re.compile(r"^(old |archaic |Japanese |)variant of |^see |^see also ")
# Swear words and insults are left out, so the app suits every age; plain anatomical and medical
# words stay, as in any dictionary.
CRUDE = re.compile(r"\(vulgar\)|\b(fuck\w*|motherfuck\w*|cunts?|assholes?|bitch\w*|dickheads?|sluts?|whores?)\b", re.I)
# The same in Chinese: slang built on these characters goes, and so does any meaning that points to it.
CRUDE_HAN = re.compile(r"[屄屌肏]|鸡巴|雞巴")


def mark(syl: str) -> str:
    syl = syl.replace("u:", "ü").replace("U:", "Ü")
    m = re.match(r"^([a-zA-ZüÜ]+)([1-5])$", syl)
    if not m:
        return syl
    base, tone = m.group(1), int(m.group(2))
    if tone == 5:
        return base
    low = base.lower()
    if "a" in low:
        i = low.index("a")
    elif "e" in low:
        i = low.index("e")
    elif "ou" in low:
        i = low.index("o")
    else:
        vowels = [k for k, ch in enumerate(low) if ch in "aeiouü"]
        if not vowels:
            return base
        i = vowels[-1]
    ch = TONE_MARKS[low[i]][tone - 1]
    return base[:i] + (ch.upper() if base[i].isupper() else ch) + base[i + 1:]


HAN = "\u3400-\u9fff\uf900-\ufaff\U00020000-\U0002ffff\u3007"
# "個|个[ge4]" (traditional|simplified[pinyin]), "本[ben3]" or a bare "[bai2 bai2]".
REF = re.compile(rf"(?:[{HAN}]+\|)?([{HAN}]*)\[([^\]]+)\]")


def tidy(meaning: str) -> str:
    """Writes CC-CEDICT's cross-references the way the app shows words: "CL:個|个[ge4]" becomes
    "measure word: 个 (gè)"."""
    if meaning.startswith("CL:"):
        meaning = "measure word: " + re.sub(r",\s*", ", ", meaning[3:])
    meaning = meaning.replace("(CL:", "(measure word: ")

    def ref(m: re.Match) -> str:
        han, py = m.groups()
        p = " ".join(mark(s) for s in py.split())
        return f"{han} ({p})" if han else f"({p})"

    return REF.sub(ref, meaning)


def main(cedict: str, words_path: str, out_path: str) -> None:
    hsk = {(w["s"], w["p"].lower().replace(" ", "")) for w in json.load(open(words_path, encoding="utf8"))["words"]}
    rows, skipped_pointer, skipped_hsk, skipped_crude = [], 0, 0, 0
    for line in open(cedict, encoding="utf8"):
        if line.startswith("#"):
            continue
        m = LINE.match(line.strip())
        if not m:
            continue
        trad, simp, py, defs = m.groups()
        meanings = [d.strip() for d in defs.split("/") if d.strip()]
        if not meanings or all(POINTER.match(d) for d in meanings):
            skipped_pointer += 1
            continue
        meanings = [d for d in meanings if not CRUDE_HAN.search(d)]
        if not meanings or CRUDE_HAN.search(simp) or any(CRUDE.search(d) for d in meanings):
            skipped_crude += 1
            continue
        pinyin = " ".join(mark(s) for s in py.split())
        if (simp, pinyin.lower().replace(" ", "")) in hsk:
            skipped_hsk += 1
            continue
        clean = lambda s: s.replace("\t", " ")
        rows.append("\t".join([simp, "" if trad == simp else trad, pinyin, " / ".join(clean(tidy(d)) for d in meanings)]))
    header = (f"# From CC-CEDICT by MDBG and the CC-CEDICT contributors (https://cc-cedict.org), "
              f"CC BY-SA 4.0 (https://creativecommons.org/licenses/by-sa/4.0/). This file is under the same licence. "
              f"Changes: pointer-only entries, swear words and entries the app's HSK list already has were left out; "
              f"pinyin uses tone marks, and cross-references and measure words are written out. "
              f"Built {date.today().isoformat()} by scripts/data/build_dict.py.")
    with open(out_path, "w", encoding="utf8") as f:
        f.write(header + "\n" + "\n".join(rows) + "\n")
    print(f"{len(rows)} entries; {skipped_pointer} pointer-only, {skipped_crude} crude and {skipped_hsk} HSK duplicates left out")


if __name__ == "__main__":
    main(*sys.argv[1:4])
