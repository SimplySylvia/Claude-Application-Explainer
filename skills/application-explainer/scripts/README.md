# Scripts

Commands that the skills run. Each says how to use it at the top of its file.

| File | What it does |
|---|---|
| `scan_repo.py` | Takes a first look at a repo, for the scope card |
| `new_guide.py` | Creates a guide, or adds a topic to one |
| `new_hub.py` | Creates a hub, or connects a guide to one |
| `update_engine.py` | Brings a guide's or hub's `build/` up to this version |
| `progress.py` | Says where a guide stands, records what was checked, and prints the receipt |
| `ledger.py` | Writes `statements.json`: what every statement in a guide rests on |
| `check_statements.py` | Finds the statements whose lines moved or changed, and those closest to a question |
| `keep_current.py` | Runs after a commit: fixes line numbers that moved, marks what has to be read again, builds the guide |
| `update.py` | The update review: what is behind, drafts, before and after, and putting them in |
| `anchors.py` | Rewrites where statements and diagram boxes point. Used by the two above |
| `quotes.py` | Checks that quoted code matches the repo word for word |
| `qa_check.py` | Opens a built guide in headless Chrome and checks it: links, themes, phone width, print, no scripts |
| `changed_since.py` | Lists the sections that a change to the repo affects |
| `extract_text.py` | Writes a guide's text and possible glossary terms |
| `merge_glossary.py` | Merges drafted glossary rows into the glossary |
| `fetch_icons.py` | Adds a Lucide icon to a guide |
| `guide_files.py` | Shared by the scripts above: reads a guide's settings, parts and sections |
