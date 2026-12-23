# Engine

What builds a guide. `new_guide.py` copies this folder into each guide as `build/`, so a guide keeps building without the
plugin. `update_engine.py` brings an older guide up to date.

| File or folder | What it does |
|---|---|
| `build.py` | Reads the guide's settings, sections, diagrams and screenshots, and writes one HTML file |
| `diagram.py` | Draws diagrams as SVG from boxes and wires, checks their geometry, and writes the downward version for phones |
| [`page/`](page/) | The page around the sections, and the files that go into it |
| [`content/`](content/) | What sections hold: code blocks, tables, screenshots |
| [`evidence/`](evidence/) | Which code each statement rests on, and what is behind it |
| [`styles/`](styles/) | The page's CSS, by part of the page |
| [`scripts/`](scripts/) | The page's JavaScript, one job each |
| `icons/` | Lucide outlines (ISC licence, in `icons/LICENSE.txt`), one `.svg` each |
| `fonts/` | Urbanist and Atkinson Hyperlegible Mono, under the Open Font License |
| `marks/` | The plugin's mark, shown when a guide has no logo |

`build.py` and `diagram.py` stay at the top because guides use them by name: people run `build/build.py`, and each guide's
`diagrams.py` imports `diagram`.

A section goes through `content/` and `evidence/`, then `page/` puts it in its part, and `build.py` writes the file.
