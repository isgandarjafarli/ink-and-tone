#!/usr/bin/env python3
"""Builds the Ink & Tone website into the root of this repository, where GitHub Pages serves it.

    python3 -I site/build.py          # build
    python3 -I site/build.py --check  # build, then fail on a missing link, the size budget, numbers
                                      # that don't match the data, or anything GitHub Pages shouldn't publish

Sources:
    site/config.json        facts that change: launch date, prices, App Store link, support email,
                            the company name, and the optional services below
    site/templates/         the pages (Jinja2)
    site/css, site/js       the stylesheet and the one small script
    site/fonts              Onest, made by site/tools/fonts.py
    site/img                screenshots in Apple's device frames, made by site/tools/frame.py
    content/*.md            the privacy policy, the terms of use and the support page; each is also
                            a Jinja2 template, so it can say what the config turns on
    data/                   the app's open data; the brush font and the stroke-order demo come from here

Everything the pages need is served from this site: no fonts, scripts or images from anywhere
else, which the Content Security Policy enforces. These config keys may each add one outside
service, and the policy allows that service only while its key is set:

    forms_web3_key          a Web3Forms access key: the contact form on /support/ posts there, and
                            so does the launch list when there is no Kit form
    newsletter_kit_form     a Kit form id: the launch list posts there (in Kit, set the form to
                            redirect to <site>/thanks/ after someone subscribes)
    analytics_cf_token      a Cloudflare Web Analytics token: cookieless visit counts
    custom_domain           e.g. "inkandtone.app": writes CNAME and makes https://<domain>/ the
                            canonical address in links, Open Graph, the sitemap and robots.txt

`instagram_url` and `tiktok_url` are plain links: each adds its icon to the footer once it is set.

`company` is the legal name of the company behind the app. Once it is set, it replaces "Ink & Tone"
everywhere the site names who is responsible (the privacy policy, the terms, the copyright line).
`maker` is never printed on any page.
Nothing that cannot work is published: without forms_web3_key there is no contact form (and no
/support/thanks/), without a list service there is no signup (and no /thanks/), and the privacy
policy describes only what is live. The build says which key to set.

The build writes only the files it owns (see OUTPUTS) and never touches data/, content/ or site/.
"""
import datetime
import hashlib
import subprocess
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
import markupsafe
from fontTools import subset
from fontTools.ttLib import TTFont

SITE = pathlib.Path(__file__).resolve().parent
ROOT = SITE.parent
DATA = ROOT / "data"
ASSETS = ROOT / "assets"
OUTPUTS = ["index.html", "404.html", "privacy/index.html", "terms/index.html", "support/index.html",
           "support/thanks/index.html", "thanks/index.html", "press/index.html", "data/index.html",
           "data/README.md", "robots.txt", "sitemap.xml"]

# What GitHub Pages publishes from the root of the branch: the built site and the open data. Every
# other top-level name must be one Jekyll skips (it starts with _ or .) or one _config.yml excludes.
PUBLISHED = ["index.html", "404.html", "privacy", "terms", "support", "thanks", "press", "data", "assets",
             "robots.txt", "sitemap.xml", "CNAME"]
# Sources that must never be published, whatever else _config.yml lists.
UNPUBLISHED = ["README.md", "LICENSE.md", "SECURITY.md", "CHANGELOG.md", "site/", "content/", "tools/",
               "data/README.md"]

# What the home page may weigh before any product image loads: the stylesheet, the script and
# the fonts. --check fails above it.
BUDGET_KB = 160


def csp(cfg: dict) -> str:
    """The Content Security Policy. Nothing loads from anywhere else unless the config turns on
    one of the optional services, and then only that service's own address."""
    script, connect, form = ["'self'"], [], []
    if cfg.get("analytics_cf_token"):
        script.append("https://static.cloudflareinsights.com")
        connect.append("https://cloudflareinsights.com")
    if cfg.get("newsletter_kit_form"):
        form.append("https://app.kit.com")
    if cfg.get("forms_web3_key"):
        form.append("https://api.web3forms.com")
    form = form or ["'none'"]
    return ("default-src 'none'; script-src " + " ".join(script) + "; style-src 'self'; img-src 'self'; "
            "font-src 'self'; manifest-src 'self'; " + (f"connect-src {' '.join(connect)}; " if connect else "")
            + "base-uri 'none'; form-action " + " ".join(form) + "; upgrade-insecure-requests")


def base_url(cfg: dict) -> str:
    """The site's canonical address: the custom domain once there is one, else site_url."""
    domain = cfg.get("custom_domain", "").strip().strip("/")
    if domain:
        domain = re.sub(r"^https?://", "", domain)
        return f"https://{domain}/"
    return cfg["site_url"]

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

CHEVRON = ('<svg viewBox="0 0 20 20" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.8" '
           'stroke-linecap="round" stroke-linejoin="round"><path d="m6 8 4 4 4-4"/></svg>')


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()[:10]


def tone_of(syllable: str) -> int:
    for ch in unicodedata.normalize("NFC", syllable):
        for marks in TONE_MARKS.values():
            if ch in marks:
                return marks.index(ch) + 1
    return 5


def syllables(pinyin: str) -> list[dict]:
    """The syllables of a word, written together as pinyin is: an apostrophe goes before a
    syllable that starts with a, o or e, as in yílùpíng’ān."""
    out = []
    for i, s in enumerate(pinyin.split()):
        base = unicodedata.normalize("NFD", s)[:1].lower()
        out.append({"text": ("’" if i and base in "aoe" else "") + s, "tone": tone_of(s)})
    return out


def joined(pinyin: str) -> str:
    return "".join(s["text"] for s in syllables(pinyin))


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


HAN_RUN = re.compile(r"[\u2e80-\u2fdf\u3005-\u3007\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff]+")


def zh(text: str) -> markupsafe.Markup:
    """Escapes English text and marks every run of Chinese characters in it as Chinese, so screen
    readers switch voice and browsers pick Chinese glyphs."""
    return markupsafe.Markup(HAN_RUN.sub(lambda m: f'<span lang="zh-Hans">{m.group(0)}</span>', html.escape(text)))


def source_date(*paths: str) -> str:
    """The date of the last commit that touched these paths, so a rebuild with no changes writes
    the same sitemap and calendar file. Uncommitted changes count as today."""
    try:
        rel = [str(pathlib.Path(p)) for p in paths]
        dirty = subprocess.run(["git", "status", "--porcelain", "--", *rel], cwd=ROOT, capture_output=True,
                               text=True, check=True).stdout.strip()
        if dirty:
            return datetime.date.today().isoformat()
        out = subprocess.run(["git", "log", "-1", "--format=%cs", "--", *rel], cwd=ROOT, capture_output=True,
                             text=True, check=True).stdout.strip()
        return out or datetime.date.today().isoformat()
    except (OSError, subprocess.CalledProcessError):
        return datetime.date.today().isoformat()


def size_text(n: int) -> str:
    if n >= 1_000_000:
        return f"{n / 1_000_000:.1f} MB"
    return f"{max(1, round(n / 1000))} KB"


# ------------------------------------------------------------------ data

def widget_words() -> dict:
    """The compact list the widgets read: id, word, pinyin, meaning, levels, topic, rank, sentence,
    its pinyin and its translation."""
    out = {}
    for line in (DATA / "widget_words.tsv").read_text(encoding="utf8").splitlines():
        f = line.split("\t")
        if len(f) >= 10 and f[1] not in out:
            levels = dict(x.split(":") for x in f[4].split(",") if ":" in x)
            mark = html.escape(f[7]).replace(html.escape(f[1]), f"<b>{html.escape(f[1])}</b>", 1)
            out[f[1]] = {"s": f[1], "p": f[2], "m": re.sub(r"\s*\(.*?\)", "", f[3].split(";")[0]),
                         "zh": f[7], "zh_html": mark, "py": f[8], "en": f[9],
                         "level": levels.get("h26") or levels.get("h30") or levels.get("h20", "")}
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


def structured_data(cfg: dict, counts: dict, images: dict) -> dict:
    """schema.org data for search engines, inlined as JSON-LD on the home page."""
    url = base_url(cfg)
    euros = lambda s: s.replace("€", "").strip()
    app = {
        "@context": "https://schema.org", "@type": "MobileApplication", "name": cfg["name"],
        "description": (f"Learn the words of the HSK exam lists from your iPhone lock screen, home screen and "
                        f"Apple Watch: {counts['words']} words, tone colours, stroke-order handwriting for "
                        f"{counts['characters']} characters and an offline dictionary. No account, no tracking."),
        "operatingSystem": "iOS 17.0 or later; watchOS 10.0 or later",
        "applicationCategory": "EducationalApplication", "inLanguage": "en", "isAccessibleForFree": True,
        "url": url, "image": url + "assets/img/og.png",
        "screenshot": [f"{url}assets/img/{k}-light-{images[k]['light']['w'][-1]}.webp"
                       for k in ("hero-lock", "session", "char", "dict") if k in images],
        "author": {"@type": "Organization", "name": cfg["company"] or cfg["name"]},
        "offers": [{"@type": "Offer", "name": "Free", "price": "0", "priceCurrency": "EUR"},
                   {"@type": "Offer", "name": "Pro, yearly", "price": euros(cfg["price_year"]), "priceCurrency": "EUR"},
                   {"@type": "Offer", "name": "Pro, once", "price": euros(cfg["price_once"]), "priceCurrency": "EUR"}],
    }
    if cfg["app_store_url"]:
        app["downloadUrl"] = cfg["app_store_url"]
    return app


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


def publish_images(texts: list[str]) -> int:
    """Copies to assets/img only the images something links to: the pages (their Open Graph and
    structured data included) and the README, which shows a few of them. Returns their weight."""
    (ASSETS / "img").mkdir(parents=True, exist_ok=True)
    used = set(re.findall(r"assets/img/([\w.-]+)", "".join(texts)))
    size = 0
    for name in sorted(used):
        src = SITE / "img" / name
        if src.is_file():
            shutil.copy2(src, ASSETS / "img" / name)
            size += src.stat().st_size
    return size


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
    md = markdown.Markdown(extensions=["tables", "md_in_html", "attr_list", "toc", "smarty"],
                           extension_configs={"toc": {"permalink": False},
                                              "smarty": {"smart_dashes": False, "smart_ellipses": False}})
    body = md.convert(text)
    body = body.replace("<table>", '<div class="table-scroll" role="region" tabindex="0"><table>').replace(
        "</table>", "</table></div>")
    body = re.sub(r"<th>", '<th scope="col">', body)
    body = re.sub(r"(?s)<table>.*?</table>", label_cells, body)
    toc = [(t["id"], t["name"]) for t in md.toc_tokens]
    if faq:
        # Every question (h3) and its answer becomes a disclosure.
        def fold(match):
            parts = re.split(r'(<h3 id="[^"]*">.*?</h3>)', match.group(0))
            out = parts[0]
            for i in range(1, len(parts), 2):
                q = re.sub(r"</?h3[^>]*>", "", parts[i])
                out += (f'<details><summary><h3>{q}</h3>{CHEVRON}</summary>'
                        f'<div class="answer">{parts[i + 1].strip()}</div></details>')
            return out
        body = re.sub(r"(?s)(<h3 .*?)(?=<h2 |\Z)", fold, body)
    return body, toc


def label_cells(match: re.Match) -> str:
    """Gives each table cell its column's name, so narrow screens can show rows as cards."""
    table = match.group(0)
    heads = [re.sub(r"<[^>]+>", "", h).strip() for h in re.findall(r"(?s)<th[^>]*>(.*?)</th>", table)]

    def row(m):
        cells = iter(heads)
        return re.sub(r"<td(?=[ >])", lambda c: f'<td data-label="{html.escape(next(cells, ""))}"', m.group(0))
    return re.sub(r"(?s)<tr>.*?</tr>", row, table)


def press_kit() -> list[dict]:
    """Publishes site/press (made by tools/presskit.py) under assets/press, with one ZIP of it all."""
    import zipfile
    sys.path.insert(0, str(SITE / "tools"))
    from presskit import FILES
    out_dir = ASSETS / "press"
    out_dir.mkdir(parents=True, exist_ok=True)
    files = []
    zpath = out_dir / "ink-and-tone-press-kit.zip"
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_STORED) as z:
        for name, (_, label) in FILES.items():
            src = SITE / "press" / name
            if not src.exists():
                continue
            shutil.copy2(src, out_dir / name)
            info = zipfile.ZipInfo(f"ink-and-tone-press-kit/{name}", date_time=(2026, 12, 1, 0, 0, 0))
            info.external_attr = 0o644 << 16
            z.writestr(info, src.read_bytes())
            w, h = struct.unpack(">II", src.read_bytes()[16:24])
            files.append({"name": name, "label": label, "w": w, "h": h, "size": size_text(src.stat().st_size)})
    return files and [{"name": zpath.name, "label": "Everything below, in one ZIP", "size": size_text(zpath.stat().st_size)}] + files


def external(html_text: str) -> str:
    """Links to other sites open normally but say so to screen readers, and never send a referrer."""
    return re.sub(r'<a href="(https?://[^"]+)"', r'<a href="\1" rel="noopener noreferrer"', html_text)


# ------------------------------------------------------------------ build

def main(check: bool = False) -> None:
    cfg = json.loads((SITE / "config.json").read_text(encoding="utf8"))
    for key in ("company", "forms_web3_key", "newsletter_kit_form", "analytics_cf_token", "custom_domain",
                "instagram_url", "tiktok_url"):
        cfg.setdefault(key, "")
        cfg[key] = cfg[key].strip()
    base = base_url(cfg)
    warn_services(cfg)
    words = widget_words()
    env = jinja2.Environment(loader=jinja2.FileSystemLoader(SITE / "templates"), autoescape=True,
                             trim_blocks=True, lstrip_blocks=True, undefined=jinja2.StrictUndefined)
    env.policies["json.dumps_kwargs"] = {"ensure_ascii": False, "sort_keys": True}
    env.filters["syllables"] = syllables
    env.filters["tone"] = tone_of
    env.filters["zh"] = zh
    env.filters["joined"] = joined

    for old in ASSETS.glob("**/*"):
        if old.is_file():
            old.unlink()
    (ASSETS / "fonts").mkdir(parents=True, exist_ok=True)
    images = json.loads((SITE / "img" / "manifest.json").read_text())
    js = build_js()

    data_files = []
    for name, what, licence in DATA_FILES:
        f = DATA / name
        if f.exists():
            data_files.append({"name": name, "what": what, "licence": licence, "size": size_text(f.stat().st_size)})
    scripts = sorted(p.name for p in (DATA / "scripts").glob("*") if p.is_file())
    write_data_readme(data_files, scripts, cfg)

    counts = facts(cfg)
    # Who is responsible: the company once there is one, else the app's own name. `maker` is never printed.
    owner = cfg["company"] or cfg["name"]
    # How people join the launch list: Kit, else Web3Forms, else (empty) a calendar reminder.
    list_mode = "kit" if cfg["newsletter_kit_form"] else ("web3" if cfg["forms_web3_key"] else "")
    # How to reach us, as the legal pages say it: the form, the email, both, or (neither set) nothing,
    # in which case those sentences and the footer's contact links are left out.
    routes = []
    if cfg["forms_web3_key"]:
        routes.append("through the [contact form](../support/?topic=other#contact)")
    if cfg["support_email"]:
        routes.append(f"at [{cfg['support_email']}](mailto:{cfg['support_email']})")
    common = {"cfg": cfg, "csp": csp(cfg), "base": base, "images": images, "year": cfg["year"], "facts": counts,
              "badge": (SITE / "img" / "app-store-badge.svg").exists(), "owner": owner, "list_mode": list_mode,
              "show_form": bool(cfg["forms_web3_key"]), "has_contact": bool(routes),
              "contact_md": markupsafe.Markup(" or ".join(routes))}

    def content(name: str, faq: bool = False) -> tuple[dict, str, list]:
        meta, text = front_matter(ROOT / "content" / f"{name}.md")
        body, toc = render_markdown(env.from_string(text).render(**common), faq=faq)
        return meta, external(body), toc

    privacy_meta, privacy_body, privacy_toc = content("privacy")
    terms_meta, terms_body, terms_toc = content("terms")
    support_meta, support_body, support_toc = content("support", faq=True)
    pages = {
        "index.html": ("home.html", {"root": "", "path": "", "words": [words[w] for w in HERO_WORDS],
                                     "quiz": quiz_words(words), "chars": demo_characters(),
                                     "ld": structured_data(cfg, counts, images)}),
        "privacy/index.html": ("page.html", {"root": "../", "path": "privacy/", "meta": privacy_meta,
                                             "body": privacy_body, "toc": privacy_toc, "kind": "privacy"}),
        "terms/index.html": ("page.html", {"root": "../", "path": "terms/", "meta": terms_meta,
                                           "body": terms_body, "toc": terms_toc, "kind": "terms"}),
        "support/index.html": ("page.html", {"root": "../", "path": "support/", "meta": support_meta,
                                             "body": support_body, "toc": support_toc, "kind": "support"}),
        "press/index.html": ("press.html", {"root": "../", "path": "press/", "kit": press_kit()}),
        "data/index.html": ("data.html", {"root": "../", "path": "data/", "files": data_files, "scripts": scripts}),
        # GitHub Pages serves 404.html for any missing path, so its links start from the site's root.
        "404.html": ("404.html", {"root": re.sub(r"^https?://[^/]+", "", base), "path": "404.html"}),
    }
    # The pages a form opens after it sends: only while that form exists.
    if list_mode:
        pages["thanks/index.html"] = ("thanks.html", {"root": "../", "path": "thanks/", "kind": "list", "noindex": True})
    if cfg["forms_web3_key"]:
        pages["support/thanks/index.html"] = ("thanks.html", {"root": "../../", "path": "support/thanks/",
                                                              "kind": "contact", "noindex": True})

    # First pass with placeholder asset names, to learn which characters the pages use.
    first = {out: env.get_template(t).render(**common, **ctx, css="x", js=js) for out, (t, ctx) in pages.items()}
    text = "".join(first.values()) + (SITE / "js" / "site.js").read_text(encoding="utf8")
    fonts = build_fonts(text)
    css = build_css(fonts)
    preload = {"sans": fonts["onest.woff2"], "wenkai": fonts["wenkai.woff2"]}
    rendered = []
    for out, (t, ctx) in pages.items():
        page = env.get_template(t).render(**common, **ctx, css=css, js=js, fonts=preload)
        dest = ROOT / out
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(page, encoding="utf8")
        rendered.append(page)
    publish_images(rendered + [(ROOT / "README.md").read_text(encoding="utf8")])
    # A page this build owns but doesn't publish this time (a thanks page without its form) goes.
    for out in OUTPUTS:
        if out.endswith(".html") and out not in pages and (ROOT / out).exists():
            (ROOT / out).unlink()
            if not any((ROOT / out).parent.iterdir()):
                (ROOT / out).parent.rmdir()

    # Small files. Their dates come from git, so rebuilding without changes changes nothing.
    url = base
    (ROOT / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {url}sitemap.xml\n")
    sources = {"": ["site", "data"], "support/": ["content/support.md", "site/templates"],
               "privacy/": ["content/privacy.md", "site/templates"], "terms/": ["content/terms.md", "site/templates"],
               "data/": ["data", "site/templates/data.html"],
               "press/": ["site/templates/press.html", "site/img", "site/config.json"]}
    (ROOT / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "".join(f"  <url><loc>{url}{p}</loc><lastmod>{source_date(*src)}</lastmod></url>\n"
                  for p, src in sources.items()) + "</urlset>\n")
    d = cfg["launch_iso"].replace("-", "")
    nxt = (datetime.date.fromisoformat(cfg["launch_iso"]) + datetime.timedelta(days=1)).isoformat().replace("-", "")
    stamp = source_date("site/config.json").replace("-", "")
    (ASSETS / "launch.ics").write_text(
        "BEGIN:VCALENDAR\r\nVERSION:2.0\r\nPRODID:-//Ink & Tone//Launch//EN\r\nCALSCALE:GREGORIAN\r\n"
        "BEGIN:VEVENT\r\n"
        f"UID:launch-{d}@inkandtone\r\nDTSTAMP:{stamp}T000000Z\r\n"
        f"DTSTART;VALUE=DATE:{d}\r\nDTEND;VALUE=DATE:{nxt}\r\n"
        "SUMMARY:Ink & Tone is out on the App Store\r\n"
        f"DESCRIPTION:Learn Chinese on your lock screen and Apple Watch. {url}\r\n"
        f"URL:{url}\r\nTRANSP:TRANSPARENT\r\n"
        # An alert at 9:00 on the day, in the calendar's own time zone.
        "BEGIN:VALARM\r\nACTION:DISPLAY\r\nDESCRIPTION:Ink & Tone is out on the App Store today\r\n"
        "TRIGGER;RELATED=START:PT9H\r\nEND:VALARM\r\n"
        "END:VEVENT\r\nEND:VCALENDAR\r\n")
    shutil.copy2(SITE / "favicon.svg", ASSETS / "favicon.svg")

    # GitHub Pages reads the custom domain from a CNAME file at the root of the branch.
    cname = ROOT / "CNAME"
    if base != cfg["site_url"]:
        cname.write_text(base.removeprefix("https://").rstrip("/") + "\n")
    elif cname.exists():
        print(f"note: CNAME says {cname.read_text().strip()}, but custom_domain is empty; delete CNAME to stop using it")

    total = sum(f.stat().st_size for f in ASSETS.glob("**/*") if f.is_file())
    print(f"built {len(pages)} pages; assets {total / 1024:.0f} KB")
    if check:
        over = check_budget(css, js, fonts)
        if over:
            sys.exit(over)
        print(f"stylesheet, script and fonts are within {BUDGET_KB} KB")
        missing = check_links()
        if missing:
            sys.exit("missing:\n" + "\n".join(missing))
        print("every local link resolves")
        drift = check_numbers(counts)
        if drift:
            sys.exit("numbers that don't match the data:\n" + "\n".join(drift))
        print("README.md and CHANGELOG.md match the data")
        exposed = check_pages()
        if exposed:
            sys.exit("GitHub Pages would publish the wrong files:\n" + "\n".join(exposed))
        print("GitHub Pages publishes the built site and the open data only")


def warn_services(cfg: dict) -> None:
    """Says, by name, which config key turns on each form that is missing."""
    notes = []
    if not cfg["forms_web3_key"]:
        notes.append("forms_web3_key is empty: /support/ has no contact form. Set it to your Web3Forms access key.")
    if not cfg["newsletter_kit_form"] and not cfg["forms_web3_key"]:
        notes.append("newsletter_kit_form is empty: there is no launch-list signup, only the calendar button. "
                     "Set it to your Kit form id.")
    if not cfg["forms_web3_key"] and not cfg["support_email"]:
        notes.append("support_email is empty too, so the site has no way to contact you at all: the footer's "
                     "Contact us and Partnerships links and the legal pages' contact lines are left out. "
                     "Set forms_web3_key or support_email before launch.")
    if notes:
        bar = "!" * 78
        print(f"\n{bar}\n" + "\n".join(f"!! site/config.json: {n}" for n in notes) + f"\n{bar}\n")


def write_data_readme(files: list, scripts: list, cfg: dict) -> None:
    """data/README.md: what people see when they open the folder on GitHub."""
    rows = "\n".join(f"| [`{f['name']}`]({f['name']}) | {f['what']} | {f['licence'] or 'Licence text'} | {f['size']} |"
                     for f in files)
    script_links = ", ".join(f"[`{s}`](scripts/{s})" for s in scripts)
    if cfg["forms_web3_key"]:
        where = f"[Tell us]({base_url(cfg)}support/?topic=data#contact)"
    elif cfg["support_email"]:
        where = f"[Email us](mailto:{cfg['support_email']})"
    else:
        where = ""
    report = (f"Found a wrong meaning, pinyin, tone or stroke? {where} and we will fix it in the next update.\n\n"
              if where else "")
    (DATA / "README.md").write_text(f"""# Licences and data

The words, definitions, sentences, stroke data and font in Ink & Tone come from open projects. These are the files exactly as the app ships them, free to download, each under its own licence. The same list is on the [Licences page]({base_url(cfg)}data/).

| File | What it holds | Licence | Size |
| --- | --- | --- | --- |
{rows}

[`ThirdPartyNotices.txt`](ThirdPartyNotices.txt) names every source, says what was changed and when, and holds the full licence texts. The scripts that built the files: {script_links}. They were first run in the app's own source tree, so the notes at the top of `dict.tsv` and `parts.json` name them by their path there, `scripts/data/`; here they are in [`scripts/`](scripts/).

{report}
This file is made by `site/build.py`.
""", encoding="utf8")


def check_numbers(counts: dict) -> list[str]:
    """Every large number in the README and the changelog must be one the build counts from the data
    (or one of the few round numbers the copy uses), so the hand-written pages can't drift."""
    cfg = json.loads((SITE / "config.json").read_text(encoding="utf8"))
    allowed = set(counts.values()) | {"100,000", cfg["reader_pro"]}
    drift = []
    for name in ("README.md", "CHANGELOG.md"):
        for n in re.findall(r"\b\d{1,3}(?:,\d{3})+\b", (ROOT / name).read_text(encoding="utf8")):
            if n not in allowed:
                drift.append(f"{name}: {n} (the data says {', '.join(sorted(counts.values()))})")
    return drift


def check_budget(css: str, js: str, fonts: dict) -> str:
    files = [ASSETS / css, ASSETS / js] + [ASSETS / "fonts" / f for f in fonts.values()]
    kb = sum(f.stat().st_size for f in files) / 1024
    if kb > BUDGET_KB:
        return f"the stylesheet, script and fonts weigh {kb:.0f} KB, over the {BUDGET_KB} KB budget"
    return ""


def check_pages() -> list[str]:
    """GitHub Pages runs Jekyll on the branch. This makes sure Jekyll publishes the built site and the
    open data, unchanged, and none of the sources: no .nojekyll (which would publish everything),
    _config.yml excluding every source, nothing published whose name Jekyll skips, no Markdown, and
    nothing Jekyll would read as a template."""
    import fnmatch
    problems = []
    if (ROOT / ".nojekyll").exists():
        problems.append(".nojekyll exists, so GitHub Pages would publish the whole repository, sources too")
    conf = ROOT / "_config.yml"
    if not conf.exists():
        return problems + ["_config.yml is missing, so GitHub Pages would publish the sources"]
    excluded = re.findall(r"(?m)^\s+-\s+['\"]?([^'\"\s#]+)['\"]?\s*$",
                          conf.read_text(encoding="utf8").split("exclude:", 1)[-1].split("\n\n")[0])
    problems += [f"_config.yml doesn't exclude {x}" for x in UNPUBLISHED if x not in excluded]

    def hidden(rel: str) -> str:
        # Jekyll's own test: a pattern excludes every path that matches it or starts with it.
        return next((x for x in excluded if fnmatch.fnmatch(rel, x) or rel.startswith(x)
                     or (x.endswith("/") and rel == x[:-1])), "")
    for entry in sorted(ROOT.iterdir()):
        if entry.name.startswith((".", "_")) or entry.name in PUBLISHED or hidden(entry.name):
            continue
        problems.append(f"{entry.name} is neither built nor excluded in _config.yml, so GitHub Pages would publish it")
    for top in PUBLISHED:
        start = ROOT / top
        for f in ([start] if start.is_file() else sorted(start.rglob("*")) if start.is_dir() else []):
            rel = f.relative_to(ROOT).as_posix()
            if not f.is_file() or f.name == ".DS_Store":
                continue
            if hidden(rel):
                if rel not in UNPUBLISHED:
                    problems.append(f"{rel} is part of the site, but _config.yml excludes it ({hidden(rel)})")
                continue
            if any(part.startswith(("_", ".")) for part in f.relative_to(ROOT).parts):
                problems.append(f"{rel}: Jekyll never publishes a name that starts with _ or .")
            if f.suffix.lower() in (".md", ".markdown"):
                problems.append(f"{rel}: Jekyll would turn this Markdown into a page; exclude it in _config.yml")
            with f.open("rb") as fh:
                if fh.read(3) == b"---":
                    problems.append(f"{rel} starts with ---, so Jekyll would run it as a template")
            if f.suffix == ".html" and re.search(r"\{\{|\{%", f.read_text(encoding="utf8")):
                problems.append(f"{rel} contains {{{{ or {{%, which Jekyll would read as Liquid")
    return problems


def check_links() -> list[str]:
    missing = []
    for page in [ROOT / p for p in OUTPUTS if p.endswith(".html") and (ROOT / p).exists()]:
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
