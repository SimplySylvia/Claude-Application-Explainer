# Tests

`python3 -m unittest discover -s tests -t tests` runs all of them. They use only the standard library.

| File | What it checks |
|---|---|
| `test_history.py` | What the guide's history keeps, who it says approved it, and taking an update back |
| `test_pull_request.py` | What a branch would change in a guide, the Docs section, and the wording going in after a merge |
| `helpers.py` | Shared paths, where each script is, and a base class that gives a test a fresh copy of the fixture app |
| `replay.py` | Not a test: replays the commits of any repo against a guide made for it, and looks for a broken statement the check missed. `python3 tests/replay.py <repo> --commits 20` |
| `test_changed_since.py` | Which sections a change to the app's repo affects |
| `test_code_docs.py` | Every code folder has a README that names its files, README links lead somewhere, and JavaScript doc comments match their functions |
| `test_diagram.py` | Geometry warnings for diagrams |
| `test_evals.py` | Every eval's fixture runs |
| `test_glossary.py` | Glossary extraction and merging |
| `test_highlight.py` | Syntax highlighting |
| `test_hub.py` | Creating a hub and connecting guides to it |
| `test_keep_current.py` | What happens after a commit: what is fixed, what is marked, how new wording gets in, and a small replay |
| `test_look.py` | Diagrams on phones, labelled tables, examples, colours, and bringing an older guide up to date |
| `test_progress.py` | The first look at a repo, quotes against the repo, and what is written, checked and finished |
| `test_scaffold_build.py` | Scaffolding a guide, and building the starter and the demo |
| `test_statements.py` | What each statement rests on, and which statements a change to the code affects |
| `test_topic.py` | Topic guides and deep dives |
| `test_windows.py` | What Windows does differently: its text encoding, and where its browsers are |

The fixture app comes from `evals/_fixture/make-app.sh`.

[`assets/`](assets/) tests the release scripts in `assets/src/`, with bats: `bats tests/assets`. `helpers.bash` is what they share.

[`panel/`](panel/) tests the panel and band. Those run in Claude Code: `claude plugin test .`.
