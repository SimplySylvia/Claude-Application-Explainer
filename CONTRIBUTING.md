# Contributing to Engram

Read [PRD.md](PRD.md) for what is being built and in what order, and [CLAUDE.md](CLAUDE.md) for the rules.

You need Python 3.9+ and Google Chrome or Chromium. The engine and scripts use the standard library only.

## Repository layout

| Path | What |
|---|---|
| `.claude-plugin/plugin.json` | Plugin manifest |
| `.claude-plugin/marketplace.json` | Marketplace manifest (lists this repo as its only plugin) |
| `skills/application-explainer/` | The skill that makes a guide, and everything the others share: `SKILL.md`, build `engine/`, guide `hub/` engine, `starter/` template, `scripts/`, `references/` |
| `skills/update-guide/` | The skill that brings a guide up to date with the code: `SKILL.md` |
| `skills/docs-in-pr/` | The skill that says in a pull request what it changes in a guide: `SKILL.md` |
| `skills/ask-the-guide/` | The skill that answers questions from a guide: `SKILL.md` |
| `skills/topic-explainer/` | The topic skill: `SKILL.md`, `starter/` topic template, `references/` (reuses the engine and scripts above) |
| `agents/` | Subagents the skills fan out to: `repo-researcher`, `structure-reviewer`, `section-verifier`, `glossary-scout`, `glossary-drafter`, and for topics `tech-researcher` and `source-verifier` (web) |
| `docs/` | [`HOW-IT-WORKS.md`](docs/HOW-IT-WORKS.md) workflow and agents; [`WHAT-IT-GENERATES.md`](docs/WHAT-IT-GENERATES.md) what is in each guide; `demo/` live demo (a hub, the main guide, and a topic guide) and their sources; `images/` screenshots for the README and docs (served by GitHub Pages) |
| [`evals/`](evals/) | `claude plugin eval` suite: trigger, near-miss, and end-to-end cases on a small fixture app |
| `hooks/` | The panel beside the chat and the band above the prompt ([README](hooks/README.md)). `types/` has the shape of the status file they read |
| [`tests/`](tests/) | Unit tests, and `replay.py`, which tries the check after a commit on real repos |
| [`PRD.md`](PRD.md) · [`CLAUDE.md`](CLAUDE.md) · [`REVIEW.md`](REVIEW.md) | The build plan · rules for Claude Code in this repo · what a review looks for |
| `.github/` | CI workflow, issue templates, and the pull request template |
| [`CHANGELOG.md`](CHANGELOG.md) · [`LICENSE`](LICENSE) | Release notes · MIT license |

## How code is written

Claude Code picks these up from the `code-standard` skill in
[`.claude/skills/`](.claude/skills/code-standard/SKILL.md). Change the skill when you change this section.

**Folders.** Code is grouped by the job it does, and every folder of code has a `README.md` that names each file and says how
they work together. Add a file to its README in the same commit. [`skills/application-explainer/`](skills/application-explainer/)
is the place to start.

**Doc comments.** Every module, function and class has one, in the layout of
[NumPy's docstrings](https://numpydoc.readthedocs.io/en/latest/format.html): a one-line summary, then `Parameters`, `Returns` and
`Notes` where they apply. JavaScript and TypeScript use the same layout in a `/** */` comment. A summary is a full sentence that says
what a caller gets, and doesn't repeat the name.

`numpydoc lint` checks the Python, and `tests/test_code_docs.py` the rest: the parameters match the function, what it returns is
described, and every file is in its README. A test's name says what it checks, so a test needs no more than that.

## Unit tests

Fast checks on the engine and scripts (standard library only, about two minutes):

```bash
python3 -m unittest discover -s tests -t tests
python3 -m numpydoc lint $(git ls-files -co --exclude-standard "*.py" ":!:*starter*" ":!:docs/demo/source*")   # pip install numpydoc
```

The panel and band have their own tests, which run inside Claude Code: `claude plugin test .`.

CI runs all of these on every push and pull request, along with the demo build and QA. On pull requests, it also checks
that changes to `skills/` or `agents/` bump the version.

## Evals

The suite in `evals/` runs against a small fictional app that `evals/_fixture/make-app.sh` creates.

```bash
# Trigger and near-miss cases: does the skill fire when it should, and stay out of the way when it shouldn't?
claude plugin eval . --tag trigger nearmiss --scaffold

# End to end: builds a whole guide and runs QA (slow; grants the tools the build needs)
claude plugin eval . --tag e2e --scaffold --runs 1 --allow-tools Bash Write Edit

# Guardrails only: a planted secret is never copied, screenshots wait for a synthetic-data confirmation, and
# topic research never sends repo details to the web (that case needs web access)
claude plugin eval . --tag safety --scaffold --runs 1 --allow-tools Bash Write Edit WebFetch
```

Run the trigger and near-miss cases after any change to the skill's `description`, and the safety cases after any
change to its rules.

## Demo and screenshots

The live demo and the screenshots are built with the current engine from three sources in `docs/demo/`:
[`source/`](docs/demo/source/) (the Shopfront guide; its Express deep dive is the `express-*.html` sections, the
`express-flow` diagram, and the `TOPICS` entry and Topics part in `guide_config.py`),
[`source-postgresql/`](docs/demo/source-postgresql/) (the PostgreSQL topic guide), and
[`source-hub/`](docs/demo/source-hub/) (the hub). The build writes `shopfront-guide/`, `shopfront-postgresql-guide/`
and `shopfront-guides/` there, and `index.html` redirects to the hub. After changing the engine or the demo
source, regenerate everything and commit the results:

```bash
docs/demo/make-demo.sh                   # build, run QA, recapture docs/images/*.png
docs/demo/make-demo.sh --no-screenshots  # build and QA only
```

CI fails if anything under `docs/demo/` is out of date. The build pins the hub's dates with `SOURCE_DATE_EPOCH`, so
rebuilding without changes leaves the files untouched.

## Releasing

Bump `version` in `.claude-plugin/plugin.json` when you change the skill or agents, and move the `Unreleased`
notes in [`CHANGELOG.md`](CHANGELOG.md) under the new version. Users pick it up with `/plugin marketplace update`,
and the version badge above updates automatically.
