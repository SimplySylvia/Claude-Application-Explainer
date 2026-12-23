# Hub

What builds a guide hub: one page that links every guide for the same repo. `new_hub.py` copies these into the hub's
`build/`, with the engine's fonts, tokens, header styles and theme script beside them.

| File | What it does |
|---|---|
| `build.py` | Finds the guides, reads what search needs from them, and writes `index.html` and `nav.js` |
| `hub.css` | The hub's own parts: hero, results, the main guide, the table |
| `hub.js` | Search, "Continue reading", and sorting and filtering the table |
| `nav.src.js` | Becomes `nav.js`, which each connected guide loads for its Guides menu |
| `hub_config.py` | The settings a new hub starts from |
