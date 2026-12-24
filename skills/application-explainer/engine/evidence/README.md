# Evidence

Which code each statement rests on.

| File | What it does |
|---|---|
| `statements.py` | Finds the statements in a section or diagram, and what each says it rests on |
| `sources.py` | Puts those sources into the page |
| `behind.py` | Marks what a later commit may have broken |
| `history.py` | Writes the Guide history section: each update before and after, and who approved it |

`statements.py` is also what the scripts in `upkeep/` read a guide with. The ledger, `statements.json`, and the history, `history.json`, are written there and only read here.
