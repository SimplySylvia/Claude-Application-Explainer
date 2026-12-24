# Evidence

Which code each statement rests on.

| File | What it does |
|---|---|
| `statements.py` | Finds the statements in a section or diagram, and what each says it rests on |
| `sources.py` | Puts those sources into the page |
| `behind.py` | Marks what a later commit may have broken |

`statements.py` is also what the scripts in `upkeep/` read a guide with. The ledger, `statements.json`, is written there and only read here.
