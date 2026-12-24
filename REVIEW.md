# Reviewing a change

Say exactly how many findings there are, then list them. Each one needs a `file:line` and how it goes wrong. If there
are none, say so.

- `[IMPORTANT]`: a bug, a broken rule from `CLAUDE.md`, or something the plan says that this doesn't do. Blocks.
- `[NIT]`: worth changing, doesn't block. Two at most.
- `[PRE-EXISTING]`: wrong before this change. Doesn't block.

## What goes wrong here

**Guides**
- A page that needs the network, or text that only appears once a script has run.
- An old guide that no longer builds, or whose diagrams give new geometry warnings.
- A colour, font or shadow set outside `engine/styles/tokens.css`.
- A control that can't be reached by keyboard, has no visible focus, or is under 44 px tall on a phone.
- A file name that's cut off.

**Ledger and check**
- Output that isn't the same twice: times, absolute paths, or a set or dict in no fixed order.
- A statement with no source that's reported as if it had one.
- A range that says "moved" when the lines appear more than once in the file, so the match could be the wrong one.
- A line number changed by a model instead of the script, or wording changed by the script.

**Hooks**
- Anything that can block a commit or a reply, prints when it has nothing to say, or fails loudly when a tool is missing.
- Anything written into the app's repo, including a git hook.

**Skills and agents**
- A step that asks the person something the repo could have answered.
- A claim that something was checked, with no script or agent that checked it.
- A secret, personal data, or a private guide's text sent somewhere public.

**Docs and release**
- A change under `skills/`, `agents/` or `hooks/` without a changelog fragment, `changelog.d/<slug>.md`.
- `CHANGELOG.md` or `version` in `plugin.json` edited by anything but a release, made by `assets/src/release.sh`.

## Skip

`docs/demo/*-guide/` and `docs/demo/*-guides/` are built from `docs/demo/source*/`. Review the source.
