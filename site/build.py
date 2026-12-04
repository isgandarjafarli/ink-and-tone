#!/usr/bin/env python3
"""Builds the Ink & Tone website into the root of this repository, where GitHub Pages serves it.

    python3 -I site/build.py          # build
    python3 -I site/build.py --check  # build, then fail if any page links to a file that is missing

Sources:
    site/config.json        facts that change: launch date, prices, App Store link, support email
    site/templates/         the pages (Jinja2)
    site/css, site/js       the stylesheet and the one small script
    site/fonts              Inter and Source Serif 4, made by site/tools/fonts.py
    site/img                screenshots in Apple's device frames, made by site/tools/frame.py
    content/*.md            the privacy policy and the support page
    data/                   the app's open data; the brush font and the stroke-order demo come from here

Everything the pages need is served from this site: no fonts, scripts or images from anywhere
else, which the Content Security Policy enforces. The build writes only the files it owns (see
OUTPUTS) and never touches data/, content/ or site/.
"""
import datetime
import hashlib
import html
import io
import json
import pathlib
import re
import shutil
import struct
import sys
import unicodedata

import jinja2
import markdown
from fontTools import subset
from fontTools.ttLib import TTFont

SITE = pathlib.Path(__file__).resolve().parent
ROOT = SITE.parent
DATA = ROOT / "data"
ASSETS = ROOT / "assets"
OUTPUTS = ["index.html", "404.html", "privacy/index.html", "support/index.html", "press/index.html",
           "data/index.html", "data/README.md", "robots.txt", "sitemap.xml", "launch.ics", "favicon.svg",
           "apple-touch-icon.png", "og.png"]

CSP = ("default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self'; font-src 'self'; "
       "manifest-src 'self'; base-uri 'none'; form-action 'none'; upgrade-insecure-requests")

# The characters in the stroke-order demo: (character, meaning). Radicals and origins come from
# data/parts.json, readings from data/chars.json and strokes from data/strokes.pack.
DEMO_CHARS = [("好", "good"), ("明", "bright"), ("休", "to rest"), ("安", "peaceful; safe"), ("学", "to learn")]
# Words for the live widget in the hero and the tone question, from data/widget_words.tsv.
HERO_WORDS = ["朋友", "咖啡", "图书馆", "明天", "学习"]
QUIZ_WORDS = ["朋友", "喜欢", "图书馆", "咖啡", "老师", "中国", "谢谢", "明天"]
TONE_MARKS = {"a": "āáǎà", "e": "ēéěè", "i": "īíǐì", "o": "ōóǒò", "u": "ūúǔù", "ü": "ǖǘǚǜ"}

# The open data files, in the order the data page lists them.
DATA_FILES = [
    ("words.json", "Words, levels, frequency, parts of speech, topics and definitions",
     "CC BY-SA 4.0 as a whole (it holds CC-CEDICT definitions); the word lists inside keep their MIT notice"),
    ("dict.tsv", "The offline dictionary: every CC-CEDICT entry, ranked by how common it is", "CC BY-SA 4.0"),
    ("sentences.json", "Example sentences, with both Tatoeba ids and both authors", "CC BY 2.0 FR"),
    ("chars.json", "Character readings, meanings and radicals", "Unicode License v3"),
    ("parts.json", "Character parts, origins and the radical's strokes, from Make Me a Hanzi's dictionary",
     "GNU LGPL v3 or later"),
    ("widget_words.tsv", "The compact word list the widgets and the watch read",
     "CC BY-SA 4.0 as a whole; MIT notice kept; its sentences CC BY 2.0 FR"),
    ("strokes.pack", "Stroke outlines and medians, with a change notice inside", "Arphic Public License"),
    ("SealKai-Subset.ttf", "The Chinese brush font, a renamed subset of LXGW WenKai", "SIL Open Font License 1.1"),
    ("ThirdPartyNotices.txt", "Every source, every change and every licence text in full", ""),
    ("LGPL-3.0.txt", "The GNU Lesser General Public License, version 3, for parts.json", ""),
    ("GPL-3.0.txt", "The GNU General Public License, version 3, which the LGPL builds on", ""),
    ("ARPHICPL.TXT", "The Arphic Public License, unaltered, for strokes.pack", ""),
]


# ------------------------------------------------------------------ helpers

def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()[:10]


def tone_of(syllable: str) -> int:
    for ch in unicodedata.normalize("NFC", syllable):
        for marks in TONE_MARKS.values():
            if ch in marks:
                return marks.index(ch) + 1
    return 5


def syllables(pinyin: str) -> list[dict]:
    return [{"text": s, "tone": tone_of(s)} for s in pinyin.split()]


def retone(syllable: str, tone: int) -> str:
    """Puts a different tone mark on a syllable (tone 5 = no mark), following the usual rules:
    a or e takes the mark, then the o of ou, then the last vowel."""
    plain = "".join(next((k for k, v in TONE_MARKS.items() if c in v), c) for c in syllable)
    if tone == 5:
        return plain
    low = plain.lower()
    if "a" in low:
        i = low.index("a")
    elif "e" in low:
        i = low.index("e")
    elif "ou" in low:
        i = low.index("o")
    else:
        i = max(low.rfind(v) for v in "iouü")
    v = plain[i].lower()
    return plain[:i] + TONE_MARKS[v][tone - 1] + plain[i + 1:]


def size_text(n: int) -> str:
    if n >= 1_000_000:
        return f"{n / 1_000_000:.1f} MB"
    return f"{max(1, round(n / 1000))} KB"


# ------------------------------------------------------------------ data

def widget_words() -> dict:
    out = {}
    for line in (DATA / "widget_words.tsv").read_text(encoding="utf8").splitlines():
        f = line.split("\t")
        if len(f) >= 10 and f[1] not in out:
            out[f[1]] = {"s": f[1], "p": f[2], "m": f[3], "zh": f[7], "py": f[8], "en": f[9]}
    return out


def stroke_pack() -> dict:
    raw = (DATA / "strokes.pack").read_bytes()
    n = struct.unpack("<I", raw[:4])[0]
    index = json.loads(raw[4:4 + n])
    base = 4 + n

    def get(ch: str) -> dict:
        off, length = index[format(ord(ch), "x")]
        return json.loads(raw[base + off:base + off + length])
    return get


def demo_characters() -> list[dict]:
    parts = json.loads((DATA / "parts.json").read_text(encoding="utf8"))["chars"]
    chars = json.loads((DATA / "chars.json").read_text(encoding="utf8"))
    get = stroke_pack()
    out = []
    for ch, meaning in DEMO_CHARS:
        d, p, c = get(ch), parts.get(ch, {}), chars.get(ch, {})
        radical = set(p.get("rs", []))
        strokes = []
        for i, (outline, median) in enumerate(zip(d["s"], d["m"])):
            line = "M " + " L ".join(f"{x} {y}" for x, y in median)
            strokes.append({"outline": outline, "median": line, "radical": i in radical})
        hint = p.get("h", "")
        out.append({"ch": ch, "pinyin": c.get("p", ""), "tone": tone_of(c.get("p", "")), "meaning": meaning,
                    "parts": list(p.get("c", "")), "radical": p.get("rf") or c.get("r", ""),
                    "radical_name": c.get("rn", ""), "hint": hint, "count": len(strokes), "strokes": strokes})
    return out


def facts(cfg: dict) -> dict:
    """The numbers on the home page, counted from the data so they never drift."""
    raw = (DATA / "strokes.pack").read_bytes()
    n = struct.unpack("<I", raw[:4])[0]
    strokes = sum(1 for k in json.loads(raw[4:4 + n]) if k != "notice")
    dict_tsv = DATA / "dict.tsv"
    dictionary = (sum(1 for line in dict_tsv.open(encoding="utf8") if line.strip() and not line.startswith("#"))
                  if dict_tsv.exists() else int(cfg["dictionary_words"].replace(",", "")))
    return {"words": f"{len(json.loads((DATA / 'words.json').read_text(encoding='utf8'))['words']):,}",
            "sentences": f"{len(json.loads((DATA / 'sentences.json').read_text(encoding='utf8'))):,}",
            "characters": f"{strokes:,}", "dictionary": f"{dictionary:,}"}


def quiz_words(words: dict) -> list[dict]:
    """Each word with three wrong tone patterns, chosen so they differ from the right one."""
    out = []
    for s in QUIZ_WORDS:
        w = words[s]
        syl = w["p"].split()
        right = [tone_of(x) for x in syl]
        options, seen = [w["p"]], {tuple(right)}
        cyc = lambda t, k: ((t - 1 + k) % 4) + 1
        patterns = [[cyc(t, 1) for t in right], [cyc(right[0], 2)] + right[1:],
                    [cyc(t, 3) for t in right], right[:1] + [cyc(t, 1) for t in right[1:]],
                    [cyc(t, 2) for t in right]]
        for pat in map(tuple, patterns):
            if len(options) < 4 and pat not in seen:
                seen.add(pat)
                options.append(" ".join(retone(x, t) for x, t in zip(syl, pat)))
        out.append({"s": s, "m": re.sub(r"\s*\(.*?\)", "", w["m"].split(";")[0]), "answer": w["p"], "options": sorted(options, key=lambda o: digest((o + s).encode()))})
    return out


# ------------------------------------------------------------------ assets

def build_fonts(text: str) -> dict:
    out = {}
    for f in sorted((SITE / "fonts").glob("*.woff2")):
        data = f.read_bytes()
        name = f"{f.stem}.{digest(data)}.woff2"
        (ASSETS / "fonts" / name).write_bytes(data)
        out[f.name] = name
    # The brush font: only the characters the pages use.
    hanzi = sorted({c for c in text if "\u2e80" <= c <= "\u9fff" or "\uff00" <= c <= "\uffef"})
    font = TTFont(DATA / "SealKai-Subset.ttf", recalcTimestamp=False)
    opts = subset.Options()
    opts.flavor = "woff2"
    opts.layout_features = ["kern", "vert", "locl"]
    sub = subset.Subsetter(opts)
    sub.populate(text="".join(hanzi))
    sub.subset(font)
    buf = io.BytesIO()
    font.flavor = "woff2"
    font.save(buf)
    data = buf.getvalue()
    name = f"wenkai.{digest(data)}.woff2"
    (ASSETS / "fonts" / name).write_bytes(data)
    out["wenkai.woff2"] = name
    print(f"brush font: {len(hanzi)} characters, {len(data) / 1024:.1f} KB")
    return out


def build_css(fonts: dict) -> str:
    css = (SITE / "css" / "site.css").read_text(encoding="utf8")
    for src, dst in fonts.items():
        css = css.replace(f"../fonts/{src}", f"fonts/{dst}")
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    css = re.sub(r"\n\s*\n", "\n", css)
    data = css.encode()
    name = f"site.{digest(data)}.css"
    (ASSETS / name).write_bytes(data)
    return name


def build_js() -> str:
    data = (SITE / "js" / "site.js").read_bytes()
    name = f"site.{digest(data)}.js"
    (ASSETS / name).write_bytes(data)
    return name


def build_images() -> dict:
    (ASSETS / "img").mkdir(parents=True, exist_ok=True)
    for f in (SITE / "img").iterdir():
        if f.suffix in (".avif", ".webp", ".png", ".svg"):
            shutil.copy2(f, ASSETS / "img" / f.name)
    return json.loads((SITE / "img" / "manifest.json").read_text())


# ------------------------------------------------------------------ content

def front_matter(path: pathlib.Path) -> tuple[dict, str]:
    text = path.read_text(encoding="utf8")
    meta = {}
    if text.startswith("---\n"):
        head, text = text[4:].split("\n---\n", 1)
        for line in head.splitlines():
            k, v = line.split(":", 1)
            meta[k.strip()] = v.strip()
    return meta, text


def render_markdown(text: str, faq: bool = False) -> tuple[str, list]:
    md = markdown.Markdown(extensions=["tables", "md_in_html", "attr_list", "toc"],
                           extension_configs={"toc": {"permalink": False}})
    body = md.convert(text)
    body = body.replace("<table>", '<div class="table-scroll" role="region" tabindex="0"><table>').replace(
        "</table>", "</table></div>")
    body = re.sub(r"<th>", '<th scope="col">', body)
    toc = [(t["id"], t["name"]) for t in md.toc_tokens]
    if faq:
        # Every question (h3) and its answer becomes a disclosure.
        def fold(match):
            parts = re.split(r'(<h3 id="[^"]*">.*?</h3>)', match.group(0))
            out = parts[0]
            for i in range(1, len(parts), 2):
                q = re.sub(r"</?h3[^>]*>", "", parts[i])
                out += f'<details><summary><h3>{q}</h3></summary><div class="answer">{parts[i + 1].strip()}</div></details>'
            return out
        body = re.sub(r"(?s)(<h3 .*?)(?=<h2 |\Z)", fold, body)
    return body, toc


def external(html_text: str) -> str:
    """Links to other sites open normally but say so to screen readers, and never send a referrer."""
    return re.sub(r'<a href="(https?://[^"]+)"', r'<a href="\1" rel="noopener noreferrer"', html_text)


# ------------------------------------------------------------------ build

def main(check: bool = False) -> None:
    cfg = json.loads((SITE / "config.json").read_text(encoding="utf8"))
    words = widget_words()
    env = jinja2.Environment(loader=jinja2.FileSystemLoader(SITE / "templates"), autoescape=True,
                             trim_blocks=True, lstrip_blocks=True, undefined=jinja2.StrictUndefined)
    env.policies["json.dumps_kwargs"] = {"ensure_ascii": False, "sort_keys": True}
    env.filters["syllables"] = syllables
    env.filters["tone"] = tone_of

    for old in ASSETS.glob("**/*"):
        if old.is_file():
            old.unlink()
    (ASSETS / "fonts").mkdir(parents=True, exist_ok=True)
    images = build_images()
    js = build_js()

    data_files = []
    for name, what, licence in DATA_FILES:
        f = DATA / name
        if f.exists():
            data_files.append({"name": name, "what": what, "licence": licence, "size": size_text(f.stat().st_size)})
    scripts = sorted(p.name for p in (DATA / "scripts").glob("*") if p.is_file())
    write_data_readme(data_files, scripts, cfg)

    privacy_meta, privacy_md = front_matter(ROOT / "content" / "privacy.md")
    support_meta, support_md = front_matter(ROOT / "content" / "support.md")
    privacy_body, privacy_toc = render_markdown(privacy_md)
    support_body, support_toc = render_markdown(support_md, faq=True)

    common = {"cfg": cfg, "csp": CSP, "images": images, "year": cfg["year"], "facts": facts(cfg),
              "today": datetime.date.today().isoformat()}
    pages = {
        "index.html": ("home.html", {"root": "", "path": "", "words": [words[w] for w in HERO_WORDS],
                                     "quiz": quiz_words(words), "chars": demo_characters()}),
        "privacy/index.html": ("page.html", {"root": "../", "path": "privacy/", "meta": privacy_meta,
                                             "body": external(privacy_body), "toc": privacy_toc, "kind": "privacy"}),
        "support/index.html": ("page.html", {"root": "../", "path": "support/", "meta": support_meta,
                                             "body": external(support_body), "toc": support_toc, "kind": "support"}),
        "press/index.html": ("press.html", {"root": "../", "path": "press/"}),
        "data/index.html": ("data.html", {"root": "../", "path": "data/", "files": data_files, "scripts": scripts}),
        "404.html": ("404.html", {"root": "/ink-and-tone/" if "github.io/ink-and-tone" in cfg["site_url"] else "/",
                                  "path": "404.html"}),
    }

    # First pass with placeholder asset names, to learn which characters the pages use.
    first = {out: env.get_template(t).render(**common, **ctx, css="x", js=js) for out, (t, ctx) in pages.items()}
    text = "".join(first.values()) + (SITE / "js" / "site.js").read_text(encoding="utf8")
    fonts = build_fonts(text)
    css = build_css(fonts)
    preload = {"inter": fonts["inter.woff2"], "serif": fonts["source-serif.woff2"], "wenkai": fonts["wenkai.woff2"]}
    for out, (t, ctx) in pages.items():
        page = env.get_template(t).render(**common, **ctx, css=css, js=js, fonts=preload)
        dest = ROOT / out
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(page, encoding="utf8")

    # Small files.
    url = cfg["site_url"]
    (ROOT / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {url}sitemap.xml\n")
    today = datetime.date.today().isoformat()
    locs = ["", "support/", "privacy/", "data/", "press/"]
    (ROOT / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "".join(f"  <url><loc>{url}{p}</loc><lastmod>{today}</lastmod></url>\n" for p in locs) + "</urlset>\n")
    d = cfg["launch_iso"].replace("-", "")
    nxt = (datetime.date.fromisoformat(cfg["launch_iso"]) + datetime.timedelta(days=1)).isoformat().replace("-", "")
    (ROOT / "launch.ics").write_text(
        "BEGIN:VCALENDAR\r\nVERSION:2.0\r\nPRODID:-//Ink & Tone//Launch//EN\r\nCALSCALE:GREGORIAN\r\n"
        "BEGIN:VEVENT\r\n"
        f"UID:launch-{d}@inkandtone\r\nDTSTAMP:{today.replace('-', '')}T000000Z\r\n"
        f"DTSTART;VALUE=DATE:{d}\r\nDTEND;VALUE=DATE:{nxt}\r\n"
        "SUMMARY:Ink & Tone is out on the App Store\r\n"
        f"DESCRIPTION:Learn Chinese on your lock screen and Apple Watch. {url}\r\n"
        f"URL:{url}\r\nTRANSP:TRANSPARENT\r\nEND:VEVENT\r\nEND:VCALENDAR\r\n")
    shutil.copy2(SITE / "favicon.svg", ROOT / "favicon.svg")
    shutil.copy2(SITE / "img" / "apple-touch-icon.png", ROOT / "apple-touch-icon.png")
    if (SITE / "img" / "og.png").exists():
        shutil.copy2(SITE / "img" / "og.png", ROOT / "og.png")

    total = sum(f.stat().st_size for f in ASSETS.glob("**/*") if f.is_file())
    print(f"built {len(pages)} pages; assets {total / 1024:.0f} KB")
    if check:
        missing = check_links()
        if missing:
            sys.exit("missing:\n" + "\n".join(missing))
        print("every local link resolves")


def write_data_readme(files: list, scripts: list, cfg: dict) -> None:
    """data/README.md: what people see when they open the folder on GitHub."""
    rows = "\n".join(f"| [`{f['name']}`]({f['name']}) | {f['what']} | {f['licence'] or 'Licence text'} | {f['size']} |"
                     for f in files)
    script_links = ", ".join(f"[`{s}`](scripts/{s})" for s in scripts)
    (DATA / "README.md").write_text(f"""# Open data

The words, definitions, sentences, stroke data and font in Ink & Tone come from open projects. These are the files exactly as the app ships them, free to download, each under its own licence. The same list is on the [open data page]({cfg['site_url']}data/).

| File | What it holds | Licence | Size |
| --- | --- | --- | --- |
{rows}

[`ThirdPartyNotices.txt`](ThirdPartyNotices.txt) names every source, says what was changed and when, and holds the full licence texts. The scripts that built the files: {script_links}.

Found a wrong meaning, pinyin, tone or stroke? [Report it]({cfg['repo_url']}/issues/new/choose) and it will be fixed in the next update.

This file is made by `site/build.py`.
""", encoding="utf8")


def check_links() -> list[str]:
    missing = []
    for page in [ROOT / p for p in OUTPUTS if p.endswith(".html")]:
        text = page.read_text(encoding="utf8")
        for ref in re.findall(r'(?:href|src|srcset)="([^"]+)"', text):
            for part in ref.split(","):
                target = part.strip().split(" ")[0]
                if not target or re.match(r"^(https?:|mailto:|#|data:)", target):
                    continue
                target = target.split("#")[0].split("?")[0]
                if page.name == "404.html":
                    target = re.sub(r"^/ink-and-tone/|^/", "", target)
                    path = ROOT / target
                else:
                    path = (page.parent / target).resolve()
                if target.endswith("/") or path.is_dir():
                    path = path / "index.html"
                if not path.exists():
                    missing.append(f"{page.relative_to(ROOT)} → {target}")
    return sorted(set(missing))


if __name__ == "__main__":
    main(check="--check" in sys.argv)
