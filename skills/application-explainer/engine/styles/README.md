# Styles

The build joins these into the page, in the order that `assets.py` lists. Only `tokens.css` has raw colours.

| File | What it styles |
|---|---|
| `tokens.css` | Nothing: colours, type, spacing, corners and shadows for the rest, dark first, then light |
| `aliases.css` | Nothing: older names for the tokens, which guides' own inline styles use |
| `bridge.css` | Nothing: points the tokens at the app's colours when a guide has its own `TOKENS_CSS` |
| `base.css` | What every page starts from: the ground, links, focus, buttons, tiles and step numbers |
| `bar.css` | The header, shared with the hub |
| `contents.css` | The contents panel |
| `page.css` | Part heads, sections that fold, and links to the next part |
| `content.css` | What sections are made of: cards, tables, pills, code, route trees |
| `diagram.css` | Diagrams, their phone version and the viewer |
| `walkthrough.css` | Numbered steps, and Previous and Next |
| `sources.css` | Statements with a source, and the panel that shows it |
| `history.css` | Guide history: the list of entries, and each one before and after |
| `behind.css` | What is behind the code: a statement, its section, and the pill in the header |
| `search.css` | Search in the header |
| `glossary.css` | Terms in the text and their cards |
| `gallery.css` | Screenshots and their viewer |
| `print.css` | Paper |
