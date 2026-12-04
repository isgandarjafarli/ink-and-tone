#!/usr/bin/env python3
"""Curates the meanings and parts of speech in words.json for learners. Runs after clean_meanings.py
and before build_widget_words.py.

What it changes, and why:
- Parts of speech: the source tags "vn", "an" and "ad" (a verb or adjective that can also act as a
  noun or adverb) came out as "verb, noun" next to "verb". Each word now lists plain parts of speech
  once, so 喜欢 reads "verb", not "verb · verb, noun".
- Meanings that build_words.py cut short with "…" are restored from CC-CEDICT, then shortened at a
  natural break (a semicolon, comma or bracket) instead of mid-phrase.
- Rare senses no longer sit next to the main one. A sense marked colloquial, dialect, literary,
  archaic, slang or Buddhist is dropped when it is not the first sense, so 猫 is "cat", not also
  "(coll.) modem". Crude senses are always dropped.
- When the first sense is a long usage note and a short everyday sense follows, the short one goes
  first, so 老 starts with "old (of people)".
- The reading is chosen again where it was wrong. complete-hsk-vocabulary lists every CC-CEDICT
  entry for a word, and build_words.py took the first one that wasn't a surname, so 便宜 came out
  as biànyí "convenient" instead of piányi "cheap". See repick() for the rules.
- Pinyin written without spaces or with a stray tone number ("yǒukòngr5") gets one syllable per
  character again, so tone colours line up with the characters.
- hand_meanings.json and hand_pos.json hold a hand review of every HSK 1 and 2 word: meanings and
  parts of speech written for beginners where CC-CEDICT's order or wording misleads. They win.

    python3 -I scripts/data/curate_words.py App/Resources/words.json DATA/hsk.json DATA/cedict_1_0_ts_utf-8_mdbg.txt
"""
import json
import os
import re
import sys
import unicodedata

from pypinyin import pinyin as py_pinyin, Style

PATH, HSK, CEDICT = sys.argv[1], sys.argv[2], sys.argv[3]

POS_FIX = {'verb, noun': 'verb', 'adjective, noun': 'adjective', 'adjective, adverb': 'adjective'}

TAG = re.compile(r'^\(([^)]+)\)\s*')
RARE = {'coll.', 'dialect', 'literary', 'archaic', 'classical', 'slang', 'Internet slang', 'old', 'Buddhism',
        'euphemism', 'derog.', 'vulgar', 'Cantonese', 'Taiwan', 'Tw'}
CRUDE = re.compile(r'\b(boobs?|boobies|tits?|penis|vagina|cunt|fuck\w*|dick|cock|pussy|testicles?|scrotum|whore|'
                   r'bastard|erotic|porn\w*|sexual intercourse|prostitut\w*|masturbat\w*|genitals?)\b', re.I)
# A first sense that starts like this is a usage note, so a short everyday sense after it goes first.
NOTE = ('prefix ', 'suffix ', 'used ', '(used ', 'lit. ')

HERE = os.path.dirname(os.path.abspath(__file__))
HAND_REVIEW = json.load(open(os.path.join(HERE, 'hand_meanings.json'), encoding='utf8'))
HAND_POS = json.load(open(os.path.join(HERE, 'hand_pos.json'), encoding='utf8'))

# Hand-written meanings for words outside the HSK 1-2 review. Each entry replaces the whole list.
HAND = {
    '奶奶': ["grandma (father's mother)", 'mistress of the house (respectful)'],
    '卡': ['card', 'truck (short for 卡车)', 'calorie'],
}


def tags_of(m):
    """The bracketed labels a sense starts with: "(computing) (coll.) slow" -> {"computing", "coll."}."""
    out = set()
    while True:
        t = TAG.match(m)
        if not t:
            return out
        out.add(t.group(1))
        m = m[t.end():]


def is_rare(m):
    return bool(tags_of(m) & RARE)


def natural_cut(s, limit=80):
    """Shortens a long sense at a clause break before the limit that is outside brackets, preferring
    a semicolon, then a comma, then an opening bracket, without an ellipsis. A sense with no such
    break stays whole."""
    if len(s) <= limit:
        return s
    breaks, depth = {';': None, ',': None, '(': None}, 0
    for i, c in enumerate(s[:limit]):
        if c == '(':
            if depth == 0 and i >= 25:
                breaks['('] = i
            depth += 1
        elif c == ')':
            depth = max(0, depth - 1)
        elif c in ';,' and depth == 0 and i >= 25:
            breaks[c] = i
    i = breaks[';'] or breaks[','] or breaks['(']
    return s[:i].rstrip(' ,;') if i else s


def source_senses():
    """Every untruncated meaning the word had in complete-hsk-vocabulary and CC-CEDICT."""
    out = {}
    for w in json.load(open(HSK, encoding='utf8')):
        for fm in w['forms']:
            out.setdefault(w['simplified'], []).extend(fm['meanings'])
    for line in open(CEDICT, encoding='utf8'):
        if line.startswith('#'):
            continue
        m = re.match(r'(\S+) (\S+) \[([^\]]+)\] /(.*)/\s*$', line)
        if m:
            out.setdefault(m.group(2), []).extend(m.group(4).split('/'))
    return out


def tidy(s):
    s = re.sub(r'\s*\[[^\]]*\]', '', s)
    s = re.sub(r'([㐀-鿿]+)\|([㐀-鿿]+)', r'\2', s)
    s = re.sub(r'\(Tw\)\s*', '', s)
    return re.sub(r'\s+', ' ', s).strip(' ;,')


def restore(word, m, senses):
    """Finds the CC-CEDICT sense that a truncated meaning was cut from."""
    stem = m[:-1].rstrip()
    for s in senses.get(word, []):
        t = tidy(s)
        if t.startswith(stem) and len(t) > len(stem):
            return natural_cut(t)
    return natural_cut(stem)


DROP = ('variant of', 'old variant of', 'surname ', 'used in ', 'see ', 'abbr. for', 'japanese variant',
        'erhua variant', 'archaic variant', 'cl:', '(tw)', 'taiwan pr.', 'also pr.', 'also written')
OLD = ('(archaic)', '(classical)', '(literary)', '(old)', '(onom.)', '(dialect)')


def clean_senses(ms, limit=3):
    """The same tidy-up build_words.py applies, without its 70-character cut."""
    out = []
    for m in ms:
        s = m.strip()
        if not s or s.lower().startswith(DROP):
            continue
        s = tidy(s)
        if s and s.lower() not in (o.lower() for o in out):
            out.append(s)
        if len(out) >= limit:
            break
    return out


def bare(syl):
    """A syllable without its tone mark: 'pián' -> 'pian'."""
    return ''.join(c for c in unicodedata.normalize('NFD', syl.lower()) if not unicodedata.combining(c)).replace('ü', 'v')


def is_neutral(syl):
    return bare(syl) == syl.lower().replace('ü', 'v')


def form_score(word, fm, expected):
    """Higher is better: agreement with pypinyin's reading, and no variant, surname or archaic entry.
    A neutral-tone syllable agrees with any tone on the same syllable, since pypinyin rarely writes
    neutral tones."""
    p = fm['transcriptions']['pinyin']
    first = (fm['meanings'] or [''])[0].lower()
    score = 0
    if p[:1].isupper():
        score -= 50
    if first.startswith(DROP) or 'variant of' in first:
        score -= 40
    if first.startswith(OLD):
        score -= 20
    syl = p.split()
    if len(syl) == len(expected):
        for got, want in zip(syl, expected):
            if got.lower() == want:
                score += 3
            elif bare(got) == bare(want):
                score += 2 if is_neutral(got) or is_neutral(want) else -2
            else:
                score -= 6
    return score


def overlap(a, b):
    words = lambda ms: {t for m in ms for t in re.findall(r'[a-z]+', m.lower()) if len(t) > 2}
    return len(words(a) & words(b))


# Words whose first reading is already the everyday one, where pypinyin disagrees.
KEEP_READING = {'大都', '背着'}


def repick(w, raw):
    """Chooses the source entry again and returns True if the word's reading changed.

    Words in the hand review take the entry whose meanings match the reviewed meanings, so their
    pinyin agrees with them (告诉 gàosu "to tell", not gàosù "to press charges"). Other words change
    only when the current entry is clearly wrong: a variant, surname or archaic entry, or a reading
    pypinyin's phrase dictionary contradicts (便宜 biànyí -> piányi, 结果 jiēguǒ -> jiéguǒ)."""
    src = raw.get(w['s'])
    if not src or len(src['forms']) < 2 or w['s'] in KEEP_READING:
        return False
    forms = src['forms']
    if w['s'] in HAND_REVIEW:
        hand = HAND_REVIEW[w['s']]
        best = max(forms, key=lambda fm: (overlap(clean_senses(fm['meanings'], 6), hand[:1]),
                                          not fm['transcriptions']['pinyin'][:1].isupper(),
                                          overlap(clean_senses(fm['meanings'], 6), hand)))
        if overlap(clean_senses(best['meanings'], 6), HAND_REVIEW[w['s']]) == 0:
            return False
    else:
        expected = [x[0] for x in py_pinyin(w['s'], style=Style.TONE)]
        if w['s'] == '长':
            expected = ['cháng']
        current = next((fm for fm in forms if fm['transcriptions']['pinyin'] == w['p']), forms[0])
        best = max(forms, key=lambda fm: form_score(w['s'], fm, expected))
        if form_score(w['s'], best, expected) - form_score(w['s'], current, expected) < 4:
            return False
        ms = clean_senses(best['meanings'])
        if not ms:
            return False
        w['m'] = ms
    if best['transcriptions']['pinyin'] == w['p']:
        return False
    w['p'] = best['transcriptions']['pinyin']
    trad = best.get('traditional')
    if trad and trad != w['s']:
        w['t'] = trad
    else:
        w.pop('t', None)
    return True


def fix_spacing(w):
    """One space-separated syllable per character, with 儿 as a neutral "r"."""
    p = w['p']
    chars = list(w['s'])
    if len(p.split()) == len(chars) and not re.search(r'\d', p):
        return False
    per = [x[0] for x in py_pinyin(w['s'], style=Style.TONE)]
    joined = re.sub(r'\d', '', p).replace(' ', '')
    if chars[-1] == '儿':
        per[-1] = 'r'
    if ''.join(per).lower() == joined.lower():
        w['p'] = ' '.join(per)
        return True
    # Keep the source's tones where pypinyin disagrees only on tone: split by syllable lengths.
    out, i = [], 0
    for syl in per:
        n = len(bare(syl))
        out.append(joined[i:i + n])
        i += n
    if i == len(joined) and all(out):
        w['p'] = ' '.join(out)
        return True
    return False


def curate(w, senses):
    if 'pos' in w:
        pos = []
        for p in w['pos']:
            p = POS_FIX.get(p, p)
            if p not in pos:
                pos.append(p)
        w['pos'] = pos[:2]

    if w['s'] in HAND_POS:
        w['pos'] = HAND_POS[w['s']]
    if w['s'] in HAND_REVIEW or w['s'] in HAND:
        w['m'] = HAND_REVIEW.get(w['s']) or HAND[w['s']]
        return

    ms = [restore(w['s'], m, senses) if m.endswith('…') else m for m in w['m']]
    ms = [m for m in ms if not CRUDE.search(m)] or ms[:1]
    ms = [m for i, m in enumerate(ms) if i == 0 or not is_rare(m)]
    if ms[0].startswith(NOTE):
        short = next((m for m in ms[1:] if len(m) <= 40 and not tags_of(m)), None)
        if short:
            ms.remove(short)
            ms.insert(0, short)
    out = []
    for m in ms:
        if m.lower() not in (o.lower() for o in out):
            out.append(m)
    w['m'] = out


def main():
    d = json.load(open(PATH, encoding='utf8'))
    senses = source_senses()
    before = {w['id']: (list(w['m']), list(w.get('pos', []))) for w in d['words']}
    raw = {x['simplified']: x for x in json.load(open(HSK, encoding='utf8'))}
    picked = sum(repick(w, raw) for w in d['words'])
    spaced = sum(fix_spacing(w) for w in d['words'])
    for w in d['words']:
        curate(w, senses)
    print('chose a different reading for', picked, 'words; respaced', spaced)
    changed = sum(1 for w in d['words'] if (w['m'], w.get('pos', [])) != before[w['id']])
    left = sum(1 for w in d['words'] for m in w['m'] if m.endswith('…'))
    json.dump(d, open(PATH, 'w', encoding='utf8'), ensure_ascii=False, separators=(',', ':'))
    print('curated', changed, 'words;', left, 'meanings still end with …')


if __name__ == '__main__':
    main()
