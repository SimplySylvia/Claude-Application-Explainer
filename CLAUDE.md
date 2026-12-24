# Engram

Claude Code plugin: reads a repo, writes a guide to it as one HTML file, and keeps it true as the code changes. It was called
Application Explainer until 2.0; the skills `application-explainer` and `topic-explainer` keep their names, because people
type them.

Read `PRD.md` before any change. Look: the [boards](https://claude.ai/artifact/8HM41D4RkMNakNZjesN6rA) and the
[Exocortex design system](https://claude.ai/artifact/Ft8DyczDQaPvmu9kB6TkTa).

## Rules

- The app's repo is read-only: no writes, no git hooks in it, no fixes.
- A guide is one HTML file with no network. All of its text can be read with scripts off.
- Python standard library only, on 3.9 and 3.13. JavaScript is plain ES5-style scripts, inlined by the build.
- Raw colours live in `engine/styles/tokens.css` and nowhere else.
- Scripts own facts, models own words. A script decides what changed; Claude says what it means.
- Same commit, same bytes: no times, absolute paths or unsorted sets in `statements.json` or the check's output.
- An old guide builds with the new engine without edits to its sections or diagrams.
- Before you add, move or change code, use the `code-standard` skill (`.claude/skills/code-standard/`).
- Doc comments follow NumPy's docstring layout, in Python and JavaScript, and every code folder has a README that names each file
  (CONTRIBUTING.md, "How code is written").
- A change to what the plugin does also changes the docs that describe it: `README.md`, `docs/`, the skill's
  `references/`, and `PRD.md` when a decision changes.
- Moved line numbers go in by themselves. New wording never goes in before someone said yes, or said to stop asking.
- The check after a commit runs in the background, always exits 0, and only builds guides that were finished on this computer.
- Before you commit, or open or edit a pull request, use the `pull-request` skill (`.claude/skills/pull-request/`). The user is the
  author of everything that goes to GitHub: no Claude author, no credit line, and no link to a Claude session or project.
- One pull request per phase, one commit per step.

## Checks

```bash
python3 -m unittest discover -s tests -t tests     # about two minutes
python3 -m numpydoc lint $(git ls-files -co --exclude-standard "*.py" ":!:*starter*" ":!:docs/demo/source*")
docs/demo/make-demo.sh --no-screenshots            # then commit docs/demo/ if it changed
python3 tests/replay.py <repo> --commits 20         # after a change to the check: nothing may be missed
bats tests/assets                                  # after a change in assets/src/
assets/src/release-notes.sh check                  # this version's release notes
claude plugin validate .                           # the warning about the root CLAUDE.md is expected
```

A change under `skills/`, `agents/` or `hooks/` needs a changelog fragment, `changelog.d/<slug>.md`; CI checks it. Only a
release edits `CHANGELOG.md` or `version` in `.claude-plugin/plugin.json` (CONTRIBUTING.md, "Releasing").

Reviews follow `REVIEW.md`.
