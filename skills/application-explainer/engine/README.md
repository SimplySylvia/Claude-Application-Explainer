# Engine

What builds a guide. `new_guide.py` copies this folder into each guide as `build/`, so a guide keeps building without the
plugin. `update_engine.py` brings an older guide up to date.

| File | What it does |
|---|---|
| `build.py` | Reads the guide's settings, sections, diagrams and screenshots, and writes one HTML file |
| `layout.py` | The page around the sections: header, contents, pages, and sections that fold |
| `diagram.py` | Draws diagrams as SVG from boxes and wires, checks their geometry, and writes the downward version for phones |
| `statements.py` | Finds the statements in a section or diagram, and what each says it rests on |
| `sources.py` | Puts those sources into the page |
| `behind.py` | Marks what a later commit may have broken |
| `highlight.py` | Code blocks: colours, line numbers, lit lines and the Example tag |
| `tables.py` | Labels table cells for phones, and gives glossary terms their links |
| `gallery.py` | Screenshots: thumbnails in tables and the gallery |
| `icons.py` | Icons by short name, from `icons/` |
| `assets.py` | Reads styles, fonts, scripts and the logo into the page |
| `icons/` | Lucide outlines (ISC licence, in `icons/LICENSE.txt`), one `.svg` each |
| `fonts/` | Urbanist and Atkinson Hyperlegible Mono, under the Open Font License |
| `marks/` | The plugin's mark, shown when a guide has no logo |
| `styles/` | The page's CSS, by part of the page |
| `scripts/` | The page's JavaScript, one job each |
