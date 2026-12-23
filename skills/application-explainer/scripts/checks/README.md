# Checks

Scripts that say whether a guide is finished.

| File | What it does |
|---|---|
| `progress.py` | Says where a guide stands, records what was checked, and prints the receipt |
| `quotes.py` | Checks that quoted code matches the repo word for word |
| `qa_check.py` | Opens a built guide in headless Chrome and checks it: links, themes, phone width, print, no scripts |

`progress.py` keeps its record in the guide's `progress.json`. Its receipt needs the other two to pass.
