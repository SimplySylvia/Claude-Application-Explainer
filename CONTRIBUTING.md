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
| [`assets/src/`](assets/src/) | The scripts that make a release and check its notes |
| `changelog.d/` | Release notes waiting for the next release, one file per change |
| [`tests/`](tests/) | Unit tests, and `replay.py`, which tries the check after a commit on real repos |
| [`PRD.md`](PRD.md) · [`CLAUDE.md`](CLAUDE.md) · [`REVIEW.md`](REVIEW.md) | The build plan · rules for Claude Code in this repo · what a review looks for |
| `.github/` | CI workflow, issue templates, and the pull request template |
| [`CHANGELOG.md`](CHANGELOG.md) · [`LICENSE`](LICENSE) | Release notes · MIT license |

## Commits and pull requests

You are the author of everything you send: no `Co-Authored-By` for a tool, no "Generated with" line, and no link to a Claude
chat, session or project. A pull request follows [the template](.github/pull_request_template.md), in about 250 words that
show. Claude Code picks both rules up from the `pull-request` skill in
[`.claude/skills/`](.claude/skills/pull-request/SKILL.md), and `.claude/settings.json` turns its credit lines off. Change
the skill when you change this section.

Before you open one, go through what applies:

- The unit tests pass: `python3 -m unittest discover -s tests -t tests`.
- `skills/`, `agents/` or `hooks/` changed: there is a changelog fragment, `changelog.d/<slug>.md`.
- A skill's `description` changed: the trigger and near-miss evals ran
  (`claude plugin eval . --tag trigger nearmiss --scaffold`).
- The engine or the demo source changed: `docs/demo/make-demo.sh` ran, and `docs/demo/` and `docs/images/` are committed.
- Nothing holds guide content, secrets or personal data from a real app.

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

The release scripts are bash, and have [bats](https://github.com/bats-core/bats-core) tests: `bats tests/assets`. They
also need `jq`.

CI runs all of these on every push and pull request, along with the demo build and QA. On pull requests, it also checks
that a change under `skills/`, `agents/` or `hooks/` has a changelog fragment.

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

The end-to-end and safety cases run commands, so they need Claude Code's sandbox: macOS, Linux or WSL2, not Windows itself.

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

**A change under `skills/`, `agents/` or `hooks/` gets a changelog fragment,** and CI checks that it has one. It adds
its release notes in a file of its own, `changelog.d/<slug>.md`. `<slug>` is the task's slug; for a change made
outside a task, pick a short name for the change (`check-without-progress.md`). The `changelog.d/` folder is always there:
a release keeps it and its `README.md`, which is not a fragment.

**A fragment's format.** Notes under any of three headings, in the wording of
[`CHANGELOG.md`](CHANGELOG.md):

```markdown
### Added

- **A release script.** `assets/src/release.sh <version>` gathers the changelog fragments into `CHANGELOG.md`.

### Changed

- **Changelog notes in a file per change.** A task writes its notes to `changelog.d/<slug>.md`.

### Fixed

- **The check after a commit no longer stops for a guide without a `progress.json`.** It did once an update had been put in.
```

Leave out a heading you have no note for. The release script refuses a fragment it can't place, so: only
`### Added`, `### Changed` and `### Fixed`; no text above the first heading; each heading once, with at least one
note under it; and no other line that starts with `#` (indent a code example inside a note).

**A task never edits `CHANGELOG.md` or `version` in `.claude-plugin/plugin.json`.** Two unmerged tasks that both
did would conflict on the same lines. The one exception is a release's own diff.

**Commit the fragments before you release.** The release deletes them, and git can bring back only a file that
was committed.

**To release,** on a branch from `main`, run

```bash
assets/src/release.sh <version>      # for example: assets/src/release.sh 2.2.0
```

- **It writes** a new `## <version> (<today's date>)` section into `CHANGELOG.md`, above the last release: the
  fragments' notes under `### Added`, `### Changed` and `### Fixed`, fragments in the order of their file names.
  It sets the version line of `.claude-plugin/plugin.json` to `<version>` and changes nothing else in that file.
- **It deletes** the fragments and keeps `changelog.d/` and its `README.md`. Its output lists each fragment it
  gathered.
- **It refuses,** and changes nothing, when:
  - there is no fragment;
  - `<version>` is not `X.Y.Z` (no `v` in front), or is not higher than the current version;
  - `CHANGELOG.md` already has a `## <version>` section;
  - a fragment has no heading at all, text above its first heading, a heading other than the three, a heading
    twice, or a heading with no note under it (the message names the file, and the line where there is one);
  - `CHANGELOG.md` or `.claude-plugin/plugin.json` is missing, or `plugin.json` has no single version line, or a
    version there that is not `X.Y.Z`.
- **It does not commit, tag or push.** The section it writes is a draft: add the summary and fit each entry to
  [Writing release notes](#writing-release-notes), run `assets/src/release-notes.sh check`, then commit. Leave the
  tag to the Release workflow (below).

**To undo a release you have not committed yet,** run this in the repo root:

```bash
git checkout HEAD -- CHANGELOG.md .claude-plugin/plugin.json changelog.d
```

If nothing in `changelog.d/` was ever committed, leave `changelog.d` out of that command: git has none to bring
back. The script's output ends with the same command.

`assets/src/release.sh --help` says the same. Users pick a release up with `claude plugin update engram@exocortex` once
their marketplace refreshes (`engram@application-explainer` when they installed from this repo's own marketplace), and that reads the
version on `main`, so a bump that lands on `main` ships.

**Open the release as a pull request.** Merging it is what releases it.

You don't tag or publish by hand. When CI passes on a push to `main`, the Release workflow
(`.github/workflows/release.yml`) publishes the GitHub release for that version: titled `Engram X.Y.Z`, with the
version's CHANGELOG section as its notes, tagged `vX.Y.Z` on the commit CI tested, and marked latest. A version that
already has a release is skipped, so ordinary pushes publish nothing.

CI's `release notes` step runs `assets/src/release-notes.sh check`, so a bump whose section is missing, undated, empty,
or breaks a rule below fails before it ships. To preview the release as it will be published:

```bash
assets/src/release-notes.sh notes "$(assets/src/release-notes.sh version)" --repo SimplySylvia/Claude-Application-Explainer
```

### Writing release notes

A version's CHANGELOG section is its release note, so write it for the person deciding whether to update, not for
whoever built the change. The rules follow [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
[Common Changelog](https://common-changelog.org/), the release-notes part of
[GitHub's docs style guide](https://docs.github.com/en/contributing/style-guide-and-content-model/style-guide), and
[Kubernetes' release-notes guide](https://www.kubernetes.dev/docs/guide/release-notes/).

```markdown
## 2.2.0 (2027-01-15)

One or two sentences on what this release brings. No action needed.

### Action needed
### Added
### Changed
### Deprecated
### Removed
### Fixed
### Security
```

- **Summary first.** One or two sentences, at most 300 characters. End it with "No action needed." unless there's
  an Action needed group.
- **Action needed** holds the steps an update asks of you, such as running `update_engine.py` on a guide. The entry for the
  change behind each step starts `**Breaking:**`, first in its group.
- **Groups** come in the order above, each once. Leave out the empty ones.
- **One entry, one change.** A bold lead-in that states what you now get, then at most two sentences: 800
  characters in all. Link the docs for the rest.
- **What the user sees, not how it was built.** Leave out module moves, tests, CI, and pixel values. A fix says
  what no longer happens ("Tab no longer cuts off…"), never "Fixed a bug".
- **Present tense, "you", and backticks** for commands, flags, files, and settings.
- **Point to where it's explained.** End an entry with a link to the part of the README or `docs/` on the change, when there is one.
  When the change is one you can see, also embed its image there under the entry: copy its `<img>` or
  `<picture>` block, alt text and all, and swap each `images/…` path for its URL at the tag (below).
- **Absolute links, pinned to the tag**: `https://github.com/SimplySylvia/Claude-Application-Explainer/blob/vX.Y.Z/README.md#section`
  for a page, `…/raw/vX.Y.Z/docs/images/…` for an image. Relative links break on the release page. The workflow adds the
  Full diff link, from the last version that has a tag.

Wrap lines in the CHANGELOG as usual: `notes` joins them for the release, since GitHub shows every newline as a
line break. `check` enforces the summary and its length, the group names and order, no empty group, the bold
lead-ins, entry length (an image block doesn't count), "Fixed a bug", absolute links and image sources, alt text on
every image, and the action signal. A link pinned to the release's own tag must name a file in that commit, and its
`#section` a heading in that file. Whether a change is user-visible or breaking is your call.
