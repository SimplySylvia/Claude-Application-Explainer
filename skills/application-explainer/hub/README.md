# Hub

What builds a guide hub: one page that links every guide for the same repo. `new_hub.py` copies these into the hub's
`build/`, with the engine's fonts, tokens, header styles and theme script beside them.

| File | What it does |
|---|---|
| `build.py` | Writes `index.html` and `nav.js`, with the files below |
| `find.py` | Finds the guides, and reads what the hub shows of each |
| `search.py` | Lists what search can find in them |
| `view.py` | Writes the page |
| `hub.css` | The hub's own parts: hero, results, the main guide, the table |
| `hub.js` | Search, "Continue reading", and sorting and filtering the table |
| `nav.src.js` | Becomes `nav.js`, which each connected guide loads for its Guides menu |
| `hub_config.py` | The settings a new hub starts from |
