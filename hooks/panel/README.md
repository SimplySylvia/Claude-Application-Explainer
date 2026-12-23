# hooks/panel

The panel beside the chat (tabs Now, Pages and Checks) and the band above the prompt. Both show one status file. `progress.py`, `scan_repo.py`, `keep_current.py` and `update.py` write it, and print where it is; the panel finds that line in the result of a Bash call. The terminal and the phone get the same words in the chat, from the same scripts.

| File | What it does |
|---|---|
| `register.tsx` | Hooks into Claude Code: reads the status file, draws the band and the panel, adds `/guide-progress` |
| `model.ts` | Works out every line they show. No drawing or reading, so it is easy to test |

The status file's shape is in [`types/index.d.ts`](../../types/index.d.ts). The tests are in [`tests/panel`](../../tests/panel/), and run with `claude plugin test .`.
