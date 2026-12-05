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

# name: (kind, screen, widths, crop as fractions of the screenshot's height)
# Every product image on the site is one entry here; the templates ask for it by name.
IMAGES = {
    "hero-lock":     ("phone", "widgets-lock", (440, 820), None),
    "hero-watch":    ("watch", "watch-home", (200, 380), None),
    "lock-top":      ("crop", "widgets-lock", (480, 840), (0.068, 0.33)),
    "widget-large":  ("crop", "widgets-large", (420, 760), (0.075, 0.55)),
    "widget-home":   ("crop", "widgets-home", (420, 840), (0.075, 0.52)),
    "today":         ("phone", "today", (360, 720), None),
    "session":       ("phone", "session-learn", (360, 720), None),
    "writing":       ("phone", "session-writing-mid", (320, 680), None),
    "char":          ("phone", "char", (320, 600), None),
    "dict":          ("phone", "dict", (320, 680), None),
    "reader":        ("phone", "reader", (320, 680), None),
    "photo":         ("phone", "reader-photo", (320, 680), None),
    "watch-face":    ("watch", "watch-face", (280, 520), None),
    "watch-review":  ("watch", "watch-review", (280, 520), None),
    "watch-write":   ("watch", "watch-write", (280, 520), None),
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
        kind, screen, widths, crop = IMAGES[name]
        entry = {}
        for scheme in ("light", "dark"):
            file = shots / (f"{screen}.png" if kind == "watch" else f"{scheme}-{screen}.png")
            if not file.exists():
                continue
            if kind == "watch" and scheme == "dark":
                continue  # the watch is always dark
            shot = Image.open(file).convert("RGB")
            if kind == "phone":
                im = framed(shot, bezels, PHONE)
            elif kind == "watch":
                im = framed(shot, bezels, WATCH)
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
