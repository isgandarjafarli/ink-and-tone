# Open data

The words, definitions, sentences, stroke data and font in Ink & Tone come from open projects. These are the files exactly as the app ships them, free to download, each under its own licence. The same list is on the [open data page](https://isgandarjafarli.github.io/ink-and-tone/data/).

| File | What it holds | Licence | Size |
| --- | --- | --- | --- |
| [`words.json`](words.json) | Words, levels, frequency, parts of speech, topics and definitions | CC BY-SA 4.0 as a whole (it holds CC-CEDICT definitions); the word lists inside keep their MIT notice | 1.9 MB |
| [`dict.tsv`](dict.tsv) | The offline dictionary: every CC-CEDICT entry, ranked by how common it is | CC BY-SA 4.0 | 7.7 MB |
| [`sentences.json`](sentences.json) | Example sentences, with both Tatoeba ids and both authors | CC BY 2.0 FR | 5.2 MB |
| [`chars.json`](chars.json) | Character readings, meanings and radicals | Unicode License v3 | 265 KB |
| [`parts.json`](parts.json) | Character parts, origins and the radical's strokes, from Make Me a Hanzi's dictionary | GNU LGPL v3 or later | 251 KB |
| [`widget_words.tsv`](widget_words.tsv) | The compact word list the widgets and the watch read | CC BY-SA 4.0 as a whole; MIT notice kept; its sentences CC BY 2.0 FR | 1.7 MB |
| [`strokes.pack`](strokes.pack) | Stroke outlines and medians, with a change notice inside | Arphic Public License | 8.1 MB |
| [`SealKai-Subset.ttf`](SealKai-Subset.ttf) | The Chinese brush font, a renamed subset of LXGW WenKai | SIL Open Font License 1.1 | 2.3 MB |
| [`ThirdPartyNotices.txt`](ThirdPartyNotices.txt) | Every source, every change and every licence text in full | Licence text | 68 KB |
| [`LGPL-3.0.txt`](LGPL-3.0.txt) | The GNU Lesser General Public License, version 3, for parts.json | Licence text | 8 KB |
| [`GPL-3.0.txt`](GPL-3.0.txt) | The GNU General Public License, version 3, which the LGPL builds on | Licence text | 35 KB |
| [`ARPHICPL.TXT`](ARPHICPL.TXT) | The Arphic Public License, unaltered, for strokes.pack | Licence text | 7 KB |

[`ThirdPartyNotices.txt`](ThirdPartyNotices.txt) names every source, says what was changed and when, and holds the full licence texts. The scripts that built the files: [`build_chars.py`](scripts/build_chars.py), [`build_dict.py`](scripts/build_dict.py), [`build_parts.py`](scripts/build_parts.py), [`build_strokes.py`](scripts/build_strokes.py), [`build_widget_words.py`](scripts/build_widget_words.py), [`build_words.py`](scripts/build_words.py), [`clean_meanings.py`](scripts/clean_meanings.py), [`credit_sentences.py`](scripts/credit_sentences.py), [`curate_words.py`](scripts/curate_words.py), [`drop_sentences.py`](scripts/drop_sentences.py), [`hand_meanings.json`](scripts/hand_meanings.json), [`hand_pos.json`](scripts/hand_pos.json), [`rename_font.py`](scripts/rename_font.py). They were first run in the app's own source tree, so the notes at the top of `dict.tsv` and `parts.json` name them by their path there, `scripts/data/`; here they are in [`scripts/`](scripts/).

Found a wrong meaning, pinyin, tone or stroke? [Report it](https://github.com/isgandarjafarli/ink-and-tone/issues/new/choose) and it will be fixed in the next update.

This file is made by `site/build.py`.
