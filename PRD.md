# Engram: requirements and build plan

Version 1.1 · 23 December 2026

## Overview

This plugin was called Application Explainer when the plan was written, and Engram from Phase 3 on. It
reads a repo and writes a guide to it as one HTML file, with every claim checked against the
code. It already does that (1.6.1). This plan takes it four steps further: the Exocortex look, an easier start,
statements that know which lines they rest on, and a guide that notices when the code has moved on. From the version
that does the last of those, the plugin is called **Engram**.

**Where to look.** The [mockup boards](https://claude.ai/artifact/8HM41D4RkMNakNZjesN6rA) show what each step should
look like; Sylvia approved them, and the phases below, on 23 December 2026. The
[Exocortex design system](https://claude.ai/artifact/Ft8DyczDQaPvmu9kB6TkTa) sets colour, type, borders and marks.
Where a board and this document disagree on look, the board wins. On behaviour, data and order, this document wins.

### The problem

A guide is right on the day it's built. After that, somebody has to remember to update it, and today's check goes by
whole files. On the demo app, one real commit to one file flagged 8 of 18 sections. Going by lines, 5 line references
had only moved, 5 statements needed reading, and 2 of those had become false. The two false ones cited no lines at
all: of 196 statements, 89 named a file and 20 named lines.

### Goals

- Every guide and hub has the Exocortex look, and still opens from disk as one file with no network.
- Two answers are enough to get a finished guide.
- Every statement is tied to lines of code, to a search that found nothing, or to the person who said it.
- A script, not a model, decides which statements a commit touches. The same commit always gives the same result.
- New wording goes in only after the person has seen it before and after. A script fixes what a script can prove.
- A pull request says which statements it changes, or says nothing about docs.

### Not in this plan

Notes from teammates inside a guide, links to a Whorl map, hosting, accounts, and a CI job that comments on pull
requests Claude didn't open.

### Rules that hold in every phase

- **The app's repo is read-only.** The plugin never writes a file in it, never adds a git hook to it and never fixes
  the bugs it notices. A guide lives in its own folder and its own git repo.
- **No secrets or personal data** in a guide, a ledger, a log or a pull request.
- **A guide is internal.** The plugin asks before it quotes one anywhere more public than the guide itself.
- **One file, no network.** Fonts, icons, scripts and marks are inlined. With scripts off, all of the text can be read.
- **Standard library only.** Python 3.9 and 3.13 both work. No build step and no package to install.
- **Old guides keep building.** A guide made with an earlier version builds with the new engine without edits to its
  sections or diagrams.

## The build plan

One pull request for this plan, then one per phase, with a commit for each step. A phase starts once the one before it
meets its gate; where a gate waits on Sylvia, the next phase is stacked on top and stays unmerged.

### Phase 0 · New look

Boards: The guide 1–6, The hub 1–3, Parts 1.

| Step | What | Done when |
| --- | --- | --- |
| 1 | This plan, with `CLAUDE.md`, `REVIEW.md` and the code standard | Merged |
| 2 | Tokens, fonts and ground: the design system's values, dark by default, with a light theme | No raw colour outside `engine/styles/tokens.css`; a guide with its own `TOKENS_CSS` still builds |
| 3 | Page parts: header, contents, part heads, sections, tables, code, search, glossary, and walkthroughs with Previous and Next | Walkthrough steps light up in the text and the diagram together |
| 4 | Diagrams and viewers | Old diagram sources build with no new warnings; on a phone a diagram reads downwards |
| 5 | The hub, its search, and phone layouts | Search covers sections, headings, steps, terms and text in every guide |
| 6 | The demo, rebuilt and recaptured | `docs/demo/make-demo.sh` is clean |

**Gate:** the demo passes `qa_check.py`, and Sylvia approves it against the boards.

### Phase 1 · Easier to start

Boards: In Claude Code 1–4 and 6.

| Step | What | Done when |
| --- | --- | --- |
| 7 | One scope card. The repo is read first and the answers are proposed | One question before writing starts; skipped if the first message answered it |
| 8 | The outline, by the questions each part answers, with what's left out and what the code couldn't say | One approval, then no more stops until the guide is finished |
| 9 | Panel and band: written and checked are counted apart, agents at work, a receipt at the end | They read one status file that scripts write |
| 10 | The same moments as plain text, for a terminal and a phone | Every state has a mark and a word |

**Gate:** a finished guide after two answers.

### Phase 2 · Statements that know their lines

Boards: Stays true 1, In Claude Code 4–6, Parts 1.

| Step | What | Done when |
| --- | --- | --- |
| 11 | The ledger, `statements.json` | Every paragraph, bullet, table row, code quote and diagram box is in it |
| 12 | The check script, with no model | Same commit, same bytes out |
| 13 | Source view: point at a statement to see its lines | Works from the file alone, by mouse, keyboard and touch |
| 14 | Answers in the chat, from the guide | A statement whose lines changed is read again before it's used |

**Gate:** the same commit gives the same result every time, and every quote matches the repo byte for byte.

### Phase 3 · Keeps itself current, and becomes Engram 2.0

Boards: Stays true 2–4, Parts 1.

| Step | What | Done when |
| --- | --- | --- |
| 15 | After a commit, the check runs in the background | It never blocks a commit or a reply |
| 16 | Update review: before and after, with the code behind each change | Moved line numbers go in by themselves; wording waits for a yes |
| 17 | Marks a reader can see, in the guide and on the hub | Only the affected statements are marked |
| 18 | The plugin is renamed Engram | The old commands still work, and old guides still build |

**Gate:** replay real commits from three repos. No statement that broke is missed.

### Phase 4 · Beside the code

Boards: Stays true 5 and 6.

| Step | What | Done when |
| --- | --- | --- |
| 19 | A Docs section in the pull request description | It lists the right statements, or there is no Docs heading |
| 20 | A guide history page | Every entry names who approved it, or says a script did |

**Gate:** the right statements, or no Docs heading at all.

## How it works

### Look

- **Teal is for doing.** Anything you can press or have picked is teal. The plugin's own blue is only on the logo
  tile, the open part's number, the part tag, the rule under a part's title and the main guide's marker.
- **Facts are solid, readings are dashed.** Code quoted from the repo has a solid edge and line numbers. An example
  that isn't from the repo is dashed and says Example. Claude's own reading is dashed and violet.
- **One primary button on a page.**
- **Never cut off a file name.** Wrap it.
- **Before and after are two separate halves,** each with its own heading.
- Colour is never the only sign: a kind has an icon and a name, a state has a mark and a word.
- An app's own look still works: `BRAND_COLOR` replaces the blue, `TOKENS_CSS` replaces the tokens.

### The ledger

`statements.json` sits in the guide's folder and is written by a script. A **statement** is one paragraph, bullet,
table row, code quote or diagram box. Each has:

- an id made from its section and its wording, so it stays the same wherever the statement moves in that section;
- what it **rests on**: files with line ranges and a hash of those lines, and, for "nothing does this", the pattern
  that was searched for, where, and how many matches there were;
- its **source**: the code, a page on the web, a person (with the name they gave), a general term in the glossary, none
  because it says nothing about the app, or `unsourced`;
- if someone **ran** it, what happened and when. It needs the lines that ran, and comes off when they change.

Sections carry the links in the markup (`data-src`, `data-absent`, `data-said`, `data-ran`), so the text and what it rests on are
edited together and reviewed together. Statements written before this are read as well as they can be from the paths
they cite, and the ones with no source are listed instead of guessed.

### The check

The check compares the repo now with what the ledger recorded. Each link comes out as one of:

- **unchanged**: the same lines in the same place;
- **moved**: the same lines somewhere else in the file, or in another file that got them as part of a block. The script fixes the place;
- **changed**: the lines are different or gone. The statement has to be read again;
- **found**: a search that used to find nothing finds something. The statement has to be read again.

Its output has no times, no absolute paths and a fixed order.

### Updating

Claude reads only the statements the check picked out, and says for each whether it's still true, needs its quote
refreshed, or is now wrong, with new wording. A second agent reads each draft against the code. The person sees each
change before and after. "Stop asking for ones like this" is offered, never first and never recommended.

### The history and pull requests

`history.json` in the guide's folder keeps every update: each new wording before and after, the places a script moved, and who said
yes. The script's work just before an update belongs to that update. A guide follows one branch. On another branch nothing in it
changes, and Claude is told how many statements the branch would leave behind.

For a pull request the same review runs in a copy of the guide. What was approved waits in `waiting.json`, and goes in when every
line it rests on is on the guide's branch, word for word, however the pull request was merged.

### In the chat

Everything the panel shows also exists as plain text, which is written first. Problems Claude notices in the app's
code are mentioned once, with a file and line, and not fixed.

## Decisions

| Date | Decision |
| --- | --- |
| 23 Dec 2026 | Sylvia approved the boards and asked for all of the phases |
| 23 Dec 2026 | The plugin is called Engram from the version that keeps guides up to date. Until then it keeps its name |
| 23 Dec 2026 | The rename keeps the skill names `application-explainer` and `topic-explainer`, because people type them. Only the plugin's name changes (Claude's pick) |
| 23 Dec 2026 | The check after a commit is on for guides finished on this computer, because building a guide runs its Python (Claude's pick) |
| 24 Dec 2026 | Wording approved in a pull request waits in a file in the guide's folder, not on a branch of its repo as board 5 says, so nobody has to merge it and two pull requests don't conflict (Claude's pick) |
| 24 Dec 2026 | A guide follows the repo's default branch (Claude's pick) |
| 23 Dec 2026 | One pull request per phase, one commit per step (Claude's pick) |
