#!/usr/bin/env python3
"""Turns the app's simulator screenshots into the website's images.

Phones and watches go into Apple's official product bezels from Apple Design Resources
(developer.apple.com/design/resources), straight on, with no tilt, shadow or reflection, as
Apple's marketing guidelines ask. Close-ups are frameless crops of the raw screenshot, so every
Chinese word in them can be read. Each image is written as AVIF and WebP at two widths, for light
and dark mode where the app's CI captured both, and site/img/manifest.json records their sizes
for the templates.

    python3 -I site/tools/frame.py <CI screenshots folder> <Apple bezels folder> [image names]

With image names, only those images are made again.

The screenshots come from the app repository's CI (scripts/screenshots.sh): light-<screen>.png,
dark-<screen>.png and watch-<screen>.png. The bezels are not redistributed here; download them
from Apple. Only this script's output is committed.
"""
import json
import pathlib
import sys

from PIL import Image, ImageDraw, ImageFilter

OUT = pathlib.Path(__file__).resolve().parents[1] / "img"
PHONE = ("Bezel-iPhone-17/PNG/iPhone 17 Pro/iPhone 17 Pro - Silver - Portrait.png", (72, 69), (1206, 2622))
WATCH = ("Bezel-Apple-Watch-Series-11-2025/PNG/Sport Band/Apple Watch S11 - 46mm - Aluminum Jet Black + Sport Band Black.png",
         (72, 192), (416, 496))

# name: (kind, screen, widths, crop, hide)
#   crop: (top, bottom) as fractions of the height; for "crop" of the raw screenshot, for "phone"
#         of the framed phone, so the device can rise from the bottom edge of a section.
#   hide: an optional box (left, top, right, bottom) in screenshot pixels to paint over with the
#         background around it. The watch clocks are hidden this way, so watches shown side by
#         side never disagree about the time.
#   "widgets" takes the part of the screenshot that crop names, cuts the widgets out tight and
#   sets them on a flat colour instead of the wallpaper: the last field gives that colour for light
#   and dark, the same as the panel the picture sits on (.widgets-stage in site.css).
# Every product image on the site is one entry here; the templates ask for it by name.
WATCH_CLOCK = (294, 32, 390, 70)
IMAGES = {
    "hero-top":      ("phone", "widgets-lock", (640, 1280), (0, 0.47)),
    "hero-lock":     ("phone", "widgets-lock", (440, 820), None),
    "hero-watch":    ("watch", "watch-home", (200, 380), None, WATCH_CLOCK),
    "lock-top":      ("crop", "widgets-lock", (480, 840), (0.068, 0.33)),
    "widget-large":  ("crop", "widgets-large", (420, 760), (0.075, 0.55)),
    "widget-home":   ("widgets", "widgets-home", (400, 800), (0.075, 0.52),
                      {"light": (0xE9, 0xE9, 0xEC), "dark": (0x2C, 0x2C, 0x2F)}),
    "today":         ("phone", "today", (360, 720), None),
    "session":       ("phone", "session-learn", (300, 600), None),
    "listening":     ("phone", "session-listening", (300, 600), None),
    "tone-question": ("phone", "session-tones", (300, 600), None),
    "writing":       ("phone", "session-writing-mid", (300, 600), None),
    "char":          ("phone", "char", (320, 600), None),
    "dict":          ("phone", "word", (320, 680), None),
    "reader":        ("phone", "reader", (320, 680), None),
    "photo":         ("phone", "reader-photo", (320, 680), None),
    "watch-face":    ("watch", "watch-face", (280, 560), None, WATCH_CLOCK),
    "watch-review":  ("watch", "watch-review", (280, 560), None, WATCH_CLOCK),
    "watch-write":   ("watch", "watch-write", (280, 560), None, (160, 32, 256, 70)),
    "og-lock":       ("phone", "widgets-lock", (520,), None),
}


def framed(shot: Image.Image, bezel_dir: pathlib.Path, spec) -> Image.Image:
    path, origin, size = spec
    bezel = Image.open(bezel_dir / path).convert("RGBA")
    if shot.size != size:
        shot = shot.resize(size, Image.LANCZOS)
    # The screen's shape is the transparent opening inside the bezel, rounded corners included:
    # flood-fill it from the middle, so no corner of the screenshot shows outside the device.
    alpha = bezel.getchannel("A").point(lambda a: 255 if a < 128 else 0)
    ImageDraw.floodfill(alpha, (origin[0] + size[0] // 2, origin[1] + size[1] // 2), 128)
    screen = alpha.point(lambda a: 255 if a == 128 else 0).filter(ImageFilter.MaxFilter(5))
    layer = Image.new("RGBA", bezel.size, (0, 0, 0, 0))
    layer.paste(shot.convert("RGBA"), origin)
    canvas = Image.new("RGBA", bezel.size, (0, 0, 0, 0))
    canvas.paste(layer, (0, 0), screen)
    return Image.alpha_composite(canvas, bezel)


def hide(shot: Image.Image, box) -> Image.Image:
    """Paints over a box, row by row, with a blend of the pixels just left and right of it."""
    l, t, r, b = box
    px = shot.load()
    for y in range(t, b):
        a, z = px[l - 2, y], px[r + 2, y]
        for x in range(l, r):
            k = (x - l) / (r - l)
            px[x, y] = tuple(round(a[i] + (z[i] - a[i]) * k) for i in range(3))
    return shot


def widget_shapes(light: Image.Image):
    """Finds the widgets on a light home screen: how much of each pixel is widget (1 inside, a
    fraction on the anti-aliased edges), the band just inside their edges, and their bounding box.
    The wallpaper is a vertical gradient, read row by row from the screen's side margins; the
    widgets are the shapes the wallpaper doesn't reach. Light and dark share the same layout, so
    the light screenshot, where the widgets stand out most, gives the shapes for both."""
    w, h = light.size
    px = light.load()
    wall = []
    for y in range(h):
        side = [px[x, y] for x in (*range(6, 26), *range(w - 26, w - 6))]
        wall.append(tuple(sum(c[i] for c in side) / len(side) for i in range(3)))
    # The widgets' own colour: the commonest colour well away from the wallpaper.
    counts = {}
    for y in range(0, h, 3):
        for x in range(0, w, 3):
            p = px[x, y]
            if sum(abs(p[i] - wall[y][i]) for i in range(3)) > 40:
                counts[p] = counts.get(p, 0) + 1
    face = max(counts, key=counts.get)
    cover = Image.new("F", (w, h))
    cp = cover.load()
    flag = Image.new("L", (w, h), 0)
    fp = flag.load()
    for y in range(h):
        d = [face[i] - wall[y][i] for i in range(3)]
        n = sum(v * v for v in d) or 1
        for x in range(w):
            p = px[x, y]
            a = max(0.0, min(1.0, sum((p[i] - wall[y][i]) * d[i] for i in range(3)) / n))
            cp[x, y] = a
            fp[x, y] = 255 if a >= 0.5 else 0
    # Whatever the wallpaper reaches from the corners is outside; everything else is widget,
    # text and buttons included.
    for seed in ((0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)):
        if fp[seed] == 0:
            ImageDraw.floodfill(flag, seed, 128, thresh=0)
    outside = flag.point(lambda v: 255 if v == 128 else 0)
    band = outside.filter(ImageFilter.MaxFilter(9))
    inside = outside.point(lambda v: 0 if v else 255)
    return cover, outside, band, inside.getbbox()


def on_flat(shot: Image.Image, shapes, colour) -> Image.Image:
    """Repaints the wallpaper around the widgets in one flat colour, keeping their soft edges."""
    cover, outside, band, box = shapes
    px, cp, op, bp = shot.load(), cover.load(), outside.load(), band.load()
    counts = {}
    w, h = shot.size
    for y in range(box[1], box[3], 3):
        for x in range(box[0], box[2], 3):
            if bp[x, y] and not op[x, y]:
                counts[px[x, y]] = counts.get(px[x, y], 0) + 1
    face = max(counts, key=counts.get)
    out = shot.copy()
    qp = out.load()
    for y in range(h):
        for x in range(w):
            if op[x, y] or bp[x, y]:
                a = cp[x, y]
                qp[x, y] = tuple(round(face[i] * a + colour[i] * (1 - a)) for i in range(3))
    return out.crop(box)


def save(im: Image.Image, name: str, scheme: str, widths) -> dict:
    out = {"w": [], "ratio": im.height / im.width}
    for w in widths:
        h = round(im.height * w / im.width)
        small = im.resize((w, h), Image.LANCZOS)
        small.save(OUT / f"{name}-{scheme}-{w}.avif", quality=58, speed=4)
        small.save(OUT / f"{name}-{scheme}-{w}.webp", quality=84, method=6)
        out["w"].append(w)
    return out


def main(shots: pathlib.Path, bezels: pathlib.Path, only: list[str]) -> None:
    OUT.mkdir(exist_ok=True)
    names = only or list(IMAGES)
    for old in OUT.glob("*.*"):
        if old.suffix in (".avif", ".webp") and any(old.name.startswith(n + "-") for n in names):
            old.unlink()
    path = OUT / "manifest.json"
    manifest = json.loads(path.read_text()) if only and path.exists() else {}
    for name in names:
        kind, screen, widths, crop, *box = IMAGES[name]
        entry = {}
        shapes, flat = None, None
        if kind == "widgets":
            flat = box.pop()
            band = lambda im: im.crop((0, round(im.height * crop[0]), im.width, round(im.height * crop[1])))
            shapes = widget_shapes(band(Image.open(shots / f"light-{screen}.png").convert("RGB")))
        for scheme in ("light", "dark"):
            file = shots / (f"{screen}.png" if kind == "watch" else f"{scheme}-{screen}.png")
            if not file.exists():
                continue
            if kind == "watch" and scheme == "dark":
                continue  # the watch is always dark
            shot = Image.open(file).convert("RGB")
            if box:
                shot = hide(shot, box[0])
            if kind == "phone":
                im = framed(shot, bezels, PHONE)
                if crop:
                    im = im.crop((0, round(im.height * crop[0]), im.width, round(im.height * crop[1])))
            elif kind == "watch":
                im = framed(shot, bezels, WATCH)
            elif kind == "widgets":
                im = on_flat(band(shot), shapes, flat[scheme])
            else:
                top, bottom = crop
                im = shot.crop((0, round(shot.height * top), shot.width, round(shot.height * bottom)))
            entry[scheme] = save(im, name, scheme, widths)
        if not entry:
            sys.exit(f"missing screenshot for {name}: {screen}")
        manifest[name] = entry
        print(name, ", ".join(entry))
    manifest = {k: manifest[k] for k in IMAGES if k in manifest}
    path.write_text(json.dumps(manifest, indent=1) + "\n")


if __name__ == "__main__":
    main(pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2]), sys.argv[3:])
