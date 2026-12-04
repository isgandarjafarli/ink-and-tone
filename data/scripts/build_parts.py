#!/usr/bin/env python3
"""Builds App/Resources/parts.json from Make Me a Hanzi's dictionary.txt
(https://github.com/skishore/makemeahanzi), which is under the GNU LGPL, version 3 or later.
parts.json stays under that licence. It is kept as its own file so that it can be read, replaced
and downloaded separately from the rest of the app (see the data page linked in Settings).

For each character in App/Resources/chars.json that dictionary.txt knows, parts.json keeps:
    c   the components: the leaves of the decomposition, in order, without the unknown "？"
    et  the etymology type: "i" ideographic, "g" pictographic, "s" pictophonetic
    h   the etymology hint, when there is one
    se  the semantic component, ph the phonetic component (pictophonetic characters only)
    rs  the indices of the strokes that belong to the radical, from "matches". Kept only when the
        radical is the one the app shows (from Unihan, in chars.json), or a written form of it
    rf  that written form, such as 氵 for 水, when it differs from the radical the app shows

    python3 -I scripts/data/build_parts.py dictionary.txt App/Resources/chars.json App/Resources/parts.json
"""
import json
import sys
from datetime import date

ARITY = {"⿰": 2, "⿱": 2, "⿲": 3, "⿳": 3, "⿴": 2, "⿵": 2, "⿶": 2, "⿷": 2, "⿸": 2, "⿹": 2, "⿺": 2, "⿻": 2}
ETYMOLOGY = {"ideographic": "i", "pictographic": "g", "pictophonetic": "s"}

# Unihan names the Kangxi radical; dictionary.txt often names the form written in the character.
# These pairs are the same radical. Any other mismatch is a different analysis, and then the
# radical strokes are left out so the colours never disagree with the radical the app names.
WRITTEN_FORMS = {
    "手": "扌", "水": "氵氺", "人": "亻", "艸": "艹", "辵": "辶", "肉": "⺼月", "心": "忄⺗", "阜": "阝",
    "邑": "阝", "竹": "⺮", "刀": "刂", "犬": "犭", "攴": "攵", "火": "灬", "玉": "王", "示": "礻",
    "衣": "衤", "网": "罒⺳", "八": "丷", "戶": "户", "乙": "乚", "卩": "㔾", "爪": "爫", "老": "耂",
    "襾": "覀", "冫": "⺀", "卜": "⺊", "小": "⺌", "聿": "肀", "无": "旡", "靑": "青", "毋": "母",
    "巛": "川",
}


def parse(ids: str):
    """Parses an ideographic description sequence into a tree: a leaf is a character, a node is
    (operator, [children])."""
    pos = 0

    def node():
        nonlocal pos
        ch = ids[pos]
        pos += 1
        if ch in ARITY:
            return (ch, [node() for _ in range(ARITY[ch])])
        return ch

    tree = node()
    if pos != len(ids):
        raise ValueError(ids)
    return tree


def leaves(tree) -> list:
    if isinstance(tree, str):
        return [tree]
    return [x for child in tree[1] for x in leaves(child)]


def at(tree, path):
    for i in path:
        if isinstance(tree, str) or i >= len(tree[1]):
            return None
        tree = tree[1][i]
    return tree


def radical_strokes(entry, tree) -> list:
    """Strokes whose matched component (or any component on the way to it) is the radical."""
    radical = entry.get("radical")
    matches = entry.get("matches") or []
    if not radical:
        return []
    if entry["character"] == radical:
        return list(range(len(matches)))
    out = []
    for i, path in enumerate(matches):
        if not path:
            continue
        for depth in range(1, len(path) + 1):
            sub = at(tree, path[:depth])
            if sub is None:
                break
            if sub == radical:
                out.append(i)
                break
    return out


def main(dictionary: str, chars_path: str, out_path: str) -> None:
    chars = json.load(open(chars_path, encoding="utf8"))
    wanted = set(chars)
    parts = {}
    for line in open(dictionary, encoding="utf8"):
        e = json.loads(line)
        ch = e["character"]
        if ch not in wanted:
            continue
        rec = {}
        try:
            tree = parse(e.get("decomposition") or "？")
        except (ValueError, IndexError):
            tree = "？"
        comps = [x for x in leaves(tree) if x != "？" and x != ch]
        if len(comps) > 1 or (len(comps) == 1 and comps[0] != ch):
            rec["c"] = "".join(comps)
        ety = e.get("etymology") or {}
        if ety.get("type") in ETYMOLOGY:
            rec["et"] = ETYMOLOGY[ety["type"]]
            if ety.get("hint"):
                rec["h"] = " ".join(ety["hint"].split())
            if ety.get("semantic"):
                rec["se"] = ety["semantic"]
            if ety.get("phonetic"):
                rec["ph"] = ety["phonetic"]
        rs = radical_strokes(e, tree)
        shown, written = chars[ch].get("r"), e.get("radical")
        same = written == shown or (shown and written and written in WRITTEN_FORMS.get(shown, ""))
        if rs and same and len(rs) < len(e.get("matches") or []):
            rec["rs"] = rs
            if written != shown:
                rec["rf"] = written
        if rec:
            parts[ch] = rec
    about = {
        "source": "Make Me a Hanzi dictionary.txt by Shaunak Kishore, https://github.com/skishore/makemeahanzi",
        "derivedFrom": "Unihan (Unicode, Inc.) and CJKlib (https://github.com/cburgmer/cjklib)",
        "license": "GNU Lesser General Public License, version 3 or (at your option) any later version",
        "changes": "Kept only the characters Ink & Tone uses; reduced each decomposition to its components; "
                   "turned the stroke matches into the list of radical strokes, kept where the radical agrees "
                   "with Unihan's; tidied spaces in hints. "
                   f"Built {date.today().isoformat()} by scripts/data/build_parts.py.",
        "replace": "You may modify this file and use your modified version with Ink & Tone: "
                   "in the app, Settings > About and data sources > Character parts file.",
    }
    with open(out_path, "w", encoding="utf8") as f:
        json.dump({"about": about, "chars": parts}, f, ensure_ascii=False, separators=(",", ":"), sort_keys=True)
    print(f"{len(parts)} of {len(wanted)} characters")


if __name__ == "__main__":
    main(*sys.argv[1:4])
