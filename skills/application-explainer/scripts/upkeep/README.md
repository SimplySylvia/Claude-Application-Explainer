# Upkeep

Scripts that keep a guide true as the code changes. No model is involved.

| File | What it does |
|---|---|
| `ledger.py` | Writes `statements.json`: what every statement in a guide rests on |
| `check_statements.py` | Finds the statements whose lines moved or changed, and those closest to a question |
| `keep_current.py` | Runs after a commit: fixes line numbers and files of code that moved, marks what has to be read again, builds the guide |
| `update.py` | The update review: what is behind, drafts, before and after, and putting them in |
| `history.py` | Keeps `history.json`: each update before and after, and who approved it |
| `undo.py` | Takes one update back |
| `branch.py` | Knows which branch a guide follows, and what another one would change |
| `pr_docs.py` | Writes the Docs section of a pull request, from a copy of the guide |
| `waiting.py` | Keeps wording approved in a pull request, and puts it in after the merge |
| `anchors.py` | Rewrites where statements and diagram boxes point |
| `loose_ends.py` | Follows what no statement covers: the problems on the receipt, headings over new wording, and file names in headings |
| `changed_since.py` | Lists the sections that a change to the repo affects, and changed files that no section cites |

Each builds on the one before: `ledger.py` records, `check_statements.py` compares, `keep_current.py` writes what is certain (through `anchors.py`), and `update.py` puts in what a person approved. Those two write down what they did through `history.py`.

A pull request goes the same way in a copy: `pr_docs.py` makes it, `update.py` reviews it, and `waiting.py` holds what was approved until `keep_current.py` finds the code on the guide's branch.
