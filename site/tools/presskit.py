#!/usr/bin/env python3
"""Copies the press kit's full-size files into site/press: the app icon at 1024 px, light and
dark, and a handful of raw screenshots at the simulator's full resolution. The build publishes
them under assets/press and packs them into one ZIP.

    python3 -I site/tools/presskit.py <CI screenshots folder> <the app's AppIcon.appiconset folder>

The dark icon also goes to site/img/app-icon-dark.png, for the dark bands of the website.
"""
import pathlib
import sys

from PIL import Image

SITE = pathlib.Path(__file__).resolve().parents[1]
OUT = SITE / "press"

# published name: (source, label). Icons come from the icon folder, the rest from the screenshots.
FILES = {
    "ink-and-tone-icon.png":       ("icon:AppIcon.png", "App icon"),
    "ink-and-tone-icon-dark.png":  ("icon:AppIcon-Dark.png", "App icon, dark"),
    "lock-screen.png":             ("light-widgets-lock.png", "Lock screen with the Word and Sentence widgets"),
    "home-screen-widgets.png":     ("light-widgets-home.png", "Home screen widgets"),
    "study-session.png":           ("light-session-learn.png", "A study session"),
    "writing.png":                 ("light-session-writing-mid.png", "Writing from memory"),
    "reader.png":                  ("light-reader.png", "The reader"),
    "camera-lookup.png":           ("light-reader-photo.png", "Camera lookup"),
    "watch-face.png":              ("watch-face.png", "Apple Watch face"),
    "watch-review.png":            ("watch-review.png", "A review on Apple Watch"),
}


def main(shots: pathlib.Path, icons: pathlib.Path) -> None:
    OUT.mkdir(exist_ok=True)
    for old in OUT.glob("*.png"):
        if old.name not in FILES:
            old.unlink()
    for name, (src, _) in FILES.items():
        path = icons / src[5:] if src.startswith("icon:") else shots / src
        im = Image.open(path)
        im = im.convert("RGBA" if im.mode in ("RGBA", "LA", "P") else "RGB")
        im.save(OUT / name, optimize=True)
        print(name, im.size, f"{(OUT / name).stat().st_size / 1024:.0f} KB")
    dark = Image.open(icons / "AppIcon-Dark.png").convert("RGB").resize((240, 240), Image.LANCZOS)
    dark.save(SITE / "img" / "app-icon-dark.png", optimize=True)


if __name__ == "__main__":
    main(pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2]))
