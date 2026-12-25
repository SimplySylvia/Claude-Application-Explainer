# Workflow details, phase by phase

The phase numbers match the checklist in `SKILL.md`, which also gives each phase's **Done when** criteria. Each phase ends with a build (`python3 GUIDE/build/build.py`), an update to `GUIDE/PROGRESS.md`, a commit of the guide folder, and what `progress.py GUIDE` prints, pasted in the chat.

The user answers twice, at the scope and at the outline. Nothing after that waits for them, except the things `SKILL.md` always asks about.

`GUIDE/PROGRESS.md` is the guide's memory across sessions: the ticked checklist, the scope answers, decisions (outline approved, sections dropped, review findings rejected and why), open questions, and repo problems to report. A resumed session reads it first, then runs `progress.py GUIDE`. Next to it, `outline.json` holds what the outline said, and `progress.json` which sections were checked.

## 0 · Scope (one card)

Run `scan_repo.py <repo>` first, and look at the README. Then you can propose an answer to each of these, with its reason, in one card (`moments.md`, "Scope"). **Runs as** comes from the scripts in `package.json`, because no file for deploying says it: check it before you write that something is deployed.

- **App name and repo path.** The repo is read-only: never edit, commit to, or run mutating commands in it.
- **Who it's for.** New engineers unless the user said otherwise. It decides how deep the engineering parts go.
- **Where the guide lives.** Default: a sibling folder `<repo>-guide/`, its own git repo. Never inside the app repo; `new_guide.py` refuses that. The scan says when the folder is taken.
- **Screenshots.** Propose none unless they asked. "Yes, with screenshots" also needs a running environment (staging or local) that the user is signed into in Chrome, and their word that its data is made up. If it may hold real personal data, don't capture without explicit confirmation, and scrub anyway.

Skip the card when the first message already settles it. Someone who wrote "an onboarding guide for new engineers, in the default folder, no screenshots" has answered. Someone who only wrote "explain this codebase" hasn't.

## 1 · Scaffold

```bash
python3 SKILL_DIR/scripts/start/new_guide.py --repo /path/to/repo --app "Name" [--dest /path/to/name-guide]
```

It copies the engine to `GUIDE/build/`, the starter sections to `GUIDE/sections/`, fills in the app name, repo, branch, and commit (also recorded as `SOURCE_REPO` and `SOURCE_COMMIT` in `guide_config.py` for later updates), writes `PROGRESS.md`, and runs `git init`. Record the phase 0 answers under Scope in `PROGRESS.md`.

## 2 · Discover

Map the repo before writing anything:

- Read the README, docs, contributing guide, agent rules (`CLAUDE.md`, `AGENTS.md`, `.cursor/rules`, `.claude/rules`), and package manifests.
- Map the top-level layout and any monorepo or project config. Find the router, the API layer (REST, GraphQL, RPC), the models or schema, IaC, CI workflows, and test configs.
- List the user-facing surfaces (web, mobile, extensions, CLIs) and the deployable services.

If the repo has more than about 1,000 tracked files (`git -C <repo> ls-files | wc -l`) or more than 3 deployable apps or services, run `repo-researcher` agents in parallel, one per area (`agent-prompts.md` §1). They return findings with paths and write nothing. Smaller repos are faster to research yourself.

Pick the sections from `sections.md` that fit this app and drop the ones that don't apply. Write `PARTS` in `guide_config.py` in narrative order: Product → Engineering → Operations → Working process → Reference.

Then fill in `outline.json`. It's what the user approves, and it stays with the guide:

| Key | What goes in it |
|---|---|
| `questions` | For each part's id, the questions it answers, in a newcomer's words. A section name can hide a gap; a question can't |
| `left_out` | `{"what", "why"}` for each thing a reader might expect and won't find: "Data model", "There's no schema or migration in the repo" |
| `unanswered` | `{"question", "where"}` for what the code can't say, with the file that raised it. If the user doesn't answer, the guide says it isn't in the repo |
| `look` | `{"what", "where"}` for problems in their code. Say each once; don't fix it. It becomes the Known problems section. A suspected secret is a file and line, never its value. Write `where` as `path:lines; path:lines`: the check after a commit follows those lines, and adds `changed` when they aren't the same any more |

`progress.py GUIDE outline` prints all of it. Add the last question ("Write this outline?") and wait. If the biggest part could come later, say so as the second choice. After the yes, run `progress.py GUIDE writing`.

## 3 · Write

- Work section by section, or one general-purpose agent per section (`agent-prompts.md` §2), following `authoring.md`.
- Give each statement its source on its own tag, and cite paths in a Where/Code column or the `Sources:` line for readers. If you can't verify something, leave it out or mark it unverified.
- Prefer tables and short bullets. Each section should be scannable in about 2 minutes.
- Draw diagrams in `diagrams.py` and fix every geometry warning the build prints.
- Set collapse defaults in `guide_config.py`: overviews open; deep dives, long reference tables, and the glossary collapsed.

## 4 · Check

1. **Structure review** (`structure-reviewer`, §3): order, gaps, duplication, what a newcomer would miss.
2. **Per-section verification** (`section-verifier`, §4): run `ledger.py GUIDE --show <sections>` into a file and give it to the agent, so it reads each statement next to its lines. Each claim checked against the repo; wrong, stale, or missing items with evidence.

Spot-check the key flagged claims yourself before changing text. Report repo problems (stale docs, suspicious config, possible secrets) to the user instead of fixing them. Never quote secret values.

When a section's fixes are in, run `progress.py GUIDE checked <section>`. The check belongs to that exact text: if you edit the section again, for a glossary alias say, have it read again and record it again. `fixed "The API port is 4000, not 3000"` and `dropped "Orders are emailed" "the README says so, no code does it"` go on the panel and the receipt, so write them for the user.

## 5 · Screenshots (if the scope said yes)

Follow `screenshots.md`: capture each screen, map them in `shots.py`, add the `<!-- SCREEN GALLERY -->` placeholder to the site map, and mark the features table with `data-screens`. List what couldn't be captured in `NOT_CAPTURED`, and tell the user what would unblock each one (role, flag, or test data).

## 6 · Glossary

1. `python3 SKILL_DIR/scripts/glossary/extract_text.py GUIDE/<name>-guide.html GUIDE/qa/glossary-work/` writes the guide text, the current terms with how often each is used (`glossary-usage.txt`), and regex candidates.
2. Run one `glossary-scout` (`agent-prompts.md` §5). It reads the guide as the audience would and writes `scout.md`: terms to **ADD**, terms that need an **EXPLAINER**, terms to **SKIP**, and existing rows to **FIX**.
3. Review the report yourself before drafting:
   - Spot-check the P1 ADD terms in the guide text: is each one really unclear to this audience?
   - Apply the FIX items to `sections/glossary.html` (remove unused rows, add missing names, rename risky aliases), or log why not.
   - **EXPLAINER terms:** log them in `PROGRESS.md`, and don't stop for them. For kind **section** (an app concept), expand the section it belongs in if it's a paragraph or a table; otherwise keep it as an offer. For kind **topic** (a technology), offer a topic explainer after the receipt, as a deep dive in this guide or a separate guide, and don't start one unless they say yes (the topic-explainer skill takes it from there).
4. Run `glossary-drafter` agents, one per area that has ADD rows (§6). Each writes rows to its own draft file.
5. `python3 SKILL_DIR/scripts/glossary/merge_glossary.py GUIDE/sections/glossary.html GUIDE/qa/glossary-work/gl-*.html` and review the duplicates and names it prints.
6. Rename aliases that are everyday words or collide with other meanings (e.g. "PR" = pull request vs public relations). The first mention of every term in each section is auto-linked.
7. Re-run with `--write`, rebuild, then check the most-linked terms for false matches. Record the glossary as checked.

## 7 · Page test

Run `scripts/checks/qa_check.py` on the guide, and on `-no-screenshots` if it was built. It must print PASS, and the TODO count must be zero. The result is kept in `GUIDE/qa/qa.json` for the exact page it tested, so build first and test last.

## 8 · Receipt

`progress.py GUIDE receipt` prints the receipt, or the list of what's missing. Fix what it lists; never write a receipt by hand. Then finish as `moments.md` says: which page to start on, the receipt, the offers.

If the user wants to share it, share internally only (`sharing.md`), and record how (link, file ID, access level) in the guide README.

## Updating a guide later

Use the `update-guide` skill. The receipt turns the check after a commit on for this guide, by setting `engram.check` in its own git settings. A guide made before `SOURCE_COMMIT` existed needs `SOURCE_REPO` and `SOURCE_COMMIT` in `guide_config.py`, added by hand (the commit in the footer is where it was built from).
