# Start

Scripts for the beginning of a guide, and for its engine later.

| File | What it does |
|---|---|
| `scan_repo.py` | Takes a first look at a repo, for the scope card |
| `new_guide.py` | Creates a guide, or adds a topic to one |
| `new_hub.py` | Creates a hub, or connects a guide to one |
| `update_engine.py` | Brings a guide's or hub's `build/` up to this version, and keeps what the guide changed in it |
| `fetch_icons.py` | Adds a Lucide icon to a guide |

`new_guide.py` copies the engine and the starter files, then connects the guide through `new_hub.py` when there's a hub next to it.
