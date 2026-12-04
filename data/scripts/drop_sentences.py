#!/usr/bin/env python3
"""Removes crude and sexual example sentences, so the app suits every age and no lock screen shows
profanity. Run after credit_sentences.py; then rebuild widget_words.tsv with build_widget_words.py.

Sentences are matched on either side: swearing, sexual content and crude jokes. Words such as
性感 ("sexy") or 自杀 ("suicide") keep their own plain examples; only crude uses are removed.
Each word's example list is renumbered to match the shorter sentences.json.

    python3 -I scripts/data/drop_sentences.py App/Resources
"""
import json, os, re, sys

EN = re.compile(r"\b(fuck\w*|shit\w*|bastards?|piss\w*|erotic|sex life|sexually transmitted|like sex|dislikes sex)\b", re.I)
ZH = re.compile(r"他妈的|什么他妈|操你|屌|婊|傻逼|王八蛋|狗屎|色情|性交|性生活|性爱")


def main(folder: str) -> None:
    wp, sp = os.path.join(folder, "words.json"), os.path.join(folder, "sentences.json")
    words = json.load(open(wp, encoding="utf8"))
    sents = json.load(open(sp, encoding="utf8"))
    drop = {i for i, s in enumerate(sents) if EN.search(s["en"]) or ZH.search(s["zh"])}
    remap, kept = {}, []
    for i, s in enumerate(sents):
        if i not in drop:
            remap[i] = len(kept)
            kept.append(s)
    emptied = []
    for w in words["words"]:
        if "ex" in w:
            ex = [remap[i] for i in w["ex"] if i in remap]
            if ex:
                w["ex"] = ex
            else:
                del w["ex"]
                emptied.append(w["s"])
    json.dump(words, open(wp, "w", encoding="utf8"), ensure_ascii=False, separators=(",", ":"))
    json.dump(kept, open(sp, "w", encoding="utf8"), ensure_ascii=False, separators=(",", ":"))
    for i in sorted(drop):
        print("dropped:", sents[i]["en"])
    print(f"{len(drop)} sentences dropped; words left without an example: {' '.join(emptied) or 'none'}")


if __name__ == "__main__":
    main(sys.argv[1])
