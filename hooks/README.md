# hooks

What the plugin adds to Claude Code: a panel that shows how a guide is doing, and a check after each commit. Neither holds anything up, and neither writes in the app's repo.

| File | What it does |
|---|---|
| `hooks.json` | Loads the panel, and runs `keep_current.py --hook` in the background after a git command and when a session starts |
| [`panel/`](panel/) | The panel beside the chat and the band above the prompt |

The check only touches guides that sit next to the repo and were finished on this computer: `progress.py receipt` sets `engram.check` in the guide's own git settings, which a copy or a clone doesn't carry. Building a guide runs its Python, so a guide someone sent you is left alone until you turn that on. The script is in [`scripts/`](../skills/application-explainer/scripts/), with the rest of what it uses.
