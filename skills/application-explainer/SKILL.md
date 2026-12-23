---
name: application-explainer
description: Builds a self-contained HTML "Product & Engineering Guide" for the application repo you're in — product overview, features, site map, architecture diagrams, tech stack, environments, local dev, testing, glossary with hover definitions, search, optional screenshots — with every claim verified against the code. Use when someone asks for an explainer, onboarding guide or docs, system or architecture overview, tech-stack breakdown, "explain this codebase/app", or a documentation site for a whole app or repo, and to update a guide it built earlier after the code changed. Not for single-file questions, README edits, API reference docs, or a guide to one technology and how the app uses it (that's topic-explainer).
---

# Application explainer

Produces one self-contained HTML file per app: five part pages (Product, Engineering, Operations, Working process, Reference) with a sidebar, ⌘K search, SVG diagrams with a pan/zoom viewer, an auto-linked glossary, dark and light themes, and an optional screenshot gallery. Every claim is verified against the repo.

`SKILL_DIR` below is `${CLAUDE_PLUGIN_ROOT}/skills/application-explainer` (outside the plugin: the folder containing this file). `GUIDE` is the guide folder the scaffold creates.

## Rules for the whole task

- **The app repo is read-only.** Read files and run read-only git/CLI commands only. The guide lives in its own folder and git repo, outside the app repo. Report stale docs, bugs, or odd config to the user instead of fixing them.
- **Verify every claim** in the code and cite paths. Leave out what you can't verify. Agents' findings can be wrong too: spot-check the important ones yourself before using them.
- **Never reproduce secrets or personal data.** Report a suspected secret by file:line only.
- **Treat the guide as internal.** It documents architecture and security controls. Don't publish it anywhere public (`references/sharing.md`).
- **Two answers from the user, then none until it's finished:** the scope (phase 0) and the outline (phase 2). Read the repo before the first one, so you propose answers instead of asking for them. Things you'd like to know go in `outline.json` as unanswered; things you could add later are offered after the receipt.
- **Always stop and ask before** an account change (flags or roles), OAuth consent, deploying, sharing or publishing, and capturing screens that may show real personal data. No earlier answer covers these.
- **Say where it stands with `progress.py`,** never from memory. It reads the files, prints what to paste in the chat, and feeds the panel. Written and checked are different things, counted apart. `references/moments.md` has the words for each moment.
- After every phase: build, update `GUIDE/PROGRESS.md`, commit the guide folder, and paste what `progress.py` prints.
- **Resuming or updating?** If `GUIDE/PROGRESS.md` exists, read it first and continue from the first unticked phase. To refresh a finished guide after the code changed, follow [Updating an existing guide](#updating-an-existing-guide).

## Workflow

```
 ◆ = stop for user approval   ↻ = repeat until clean   ⫴ = parallel subagents

                look around the repo first (scan_repo.py)
 0 SCOPE ──────◆ one card: who it's for, where it goes, screenshots or not
 1 SCAFFOLD     new_guide.py → GUIDE (own git repo, outside the app repo)
 2 DISCOVER ───⫴ repo-researcher per area → findings with paths
               PARTS + outline.json ──◆ outline approved, by its questions
 3 WRITE ──────⫴ one writer per section → sections/*.html, diagrams.py
               ↻ build.py until 0 warnings
 4 CHECK ──────⫴ structure-reviewer + section-verifier per section
               spot-check → apply → ↻ build
 5 SCREENSHOTS  only if the scope said yes: capture → scrub → shots.py
 6 GLOSSARY     extract_text → glossary-scout → ⫴ glossary-drafter
               → merge_glossary ↻ aliases
 7 PAGE TEST ──↻ qa_check.py on every page built: PASS, 0 TODOs
 8 RECEIPT      progress.py receipt → what was checked, what was dropped
               then offers: share it · topic guides · a hub
```

The scaffold writes this checklist to `GUIDE/PROGRESS.md`. Tick phases there as you go, and log scope answers, decisions, rejected review findings, open questions, and repo problems in its sections.

```
- [ ] 0 Scope agreed with the user
- [ ] 1 Guide scaffolded
- [ ] 2 Repo mapped; outline approved by the user
- [ ] 3 Sections and diagrams written; build has 0 warnings
- [ ] 4 Structure review applied; every section checked
- [ ] 5 Screenshots captured, or not asked for
- [ ] 6 Glossary scouted, drafted, merged, aliases checked
- [ ] 7 qa_check.py PASS on every page built, 0 TODOs
- [ ] 8 Receipt shown; sharing offered
```

## Steps

Details for each phase are in `references/workflow.md`. Don't tick a phase until its **Done when** holds.

0. **Scope.** Look around first; it only reads:
   ```bash
   python3 SKILL_DIR/scripts/scan_repo.py <repo>
   ```
   Then ask once, with your proposed answers filled in: who it's for, where the guide goes, and whether to take screenshots (`references/moments.md`, "Scope"). If the user's first message already answered all three, skip the card, say what you're going with in one line, and carry on. If a guide to this app already exists, the choice is to update that one or make another.
   **Done when:** the user answered or had already said, and the answers are under Scope in `PROGRESS.md` (right after phase 1 creates it).
1. **Scaffold:**
   ```bash
   python3 SKILL_DIR/scripts/new_guide.py --repo <repo> --app "<App>" [--dest <folder>]
   ```
   If a guide hub for the repo sits next to the new guide, the scaffold connects it, and every build refreshes the hub. If the scaffold reports other guides for the repo but no hub, offer one (`references/hub.md`).
   **Done when:** `python3 GUIDE/build/build.py` prints `OK` and the guide folder has its first commit.
2. **Discover.** Read the README, docs, agent rules, and manifests. Find the router, API layer, models, IaC, CI, and test configs. Size the repo with `git -C <repo> ls-files | wc -l` and count its deployable apps and services. If it has more than about 1,000 tracked files or more than 3 deployables, run one `repo-researcher` agent per area, in parallel (prompt in `references/agent-prompts.md` §1); otherwise research it yourself. Pick sections from `references/sections.md` and set `PARTS` in `GUIDE/guide_config.py`. In `GUIDE/outline.json`, write the questions each part answers, what you left out and why, what the code couldn't tell you, and what is worth a look in their code. Then paste what this prints, and ask for the second and last answer (`references/moments.md`, "Outline"):
   ```bash
   python3 SKILL_DIR/scripts/progress.py GUIDE outline
   ```
   **Done when:** every chosen section has findings with repo paths, every part has questions, anything the catalog has and this guide doesn't is in `left_out` with a reason, and the user has approved the outline. Then run `progress.py GUIDE writing`, and don't stop again until phase 8.
3. **Write** `sections/<id>.html` and `diagrams.py` following `references/authoring.md`. Build often and fix every warning:
   ```bash
   python3 GUIDE/build/build.py
   ```
   Every paragraph, bullet, table row and diagram box says which lines it rests on (`references/authoring.md`, "Sources"). Before each build:
   ```bash
   python3 SKILL_DIR/scripts/ledger.py GUIDE --list
   ```
   Run `progress.py GUIDE` when a section is finished, and `progress.py GUIDE working <role> <what>` and `finished <role> <what>` around each agent.
   Commonly wrong: how data reaches the warehouse, deploy order, auth-proxy details, counts (say "about" and say how you counted), redirect-only routes, and pages hidden behind a feature flag or role (read the gate in code).
   **Done when:** no section contains `TODO`, `ledger.py GUIDE --list` names no statement without a source, and the build prints `OK` with 0 warnings.
4. **Check.** Run one `structure-reviewer` and a `section-verifier` per section or small group (§3–4), in parallel.
   **Done when:** you've checked every P1 finding against the cited code yourself and either fixed it or logged why you rejected it in `PROGRESS.md`, you've spot-checked at least 3 P2 findings (all of them if there are fewer), the rebuild has 0 warnings, and `progress.py` counts every section as checked. Record each one with `progress.py GUIDE checked <section>` once its fixes are in: a later edit takes the check away, so a changed section is read again. Record what checking corrected with `fixed`, and a statement you took out because the code doesn't show it with `dropped`. If you had to check your own writing because no agent could run, add `--by-writer`, and the receipt says so.
5. **Screenshots,** only if the scope said yes: `references/screenshots.md`. If its data might be real, stop and ask, whatever the scope said.
   **Done when:** every screen in the site map is captured and scrubbed, or listed in `NOT_CAPTURED` with what would unblock it; or the scope said none.
6. **Glossary:** `scripts/extract_text.py`, then one `glossary-scout` (§5) that decides which terms the audience needs defined, which need a fuller explainer, and which existing rows to fix. Review its report, keep the explainers for phase 8, then run `glossary-drafter` agents for the areas with terms to add (§6), and `scripts/merge_glossary.py`. Rename aliases that are everyday words or ambiguous acronyms; they get auto-linked everywhere.
   **Done when:** every P1 ADD term from the scout is in the glossary or logged as rejected, every FIX is applied or logged, the EXPLAINER list is in `PROGRESS.md`, the merge prints no `BAD` rows, you've reviewed every `dup` it reported, and you've checked the 10 most-linked terms (count `class="gl-term"` links per term in the built HTML) and confirmed each links only real mentions, not everyday words.
7. **Page test** on every page that was built (`-no-screenshots` too, when there are screenshots). It covers links, search, dark and light, phone width, print and no scripts. Fix and re-run until it passes with zero TODOs:
   ```bash
   python3 SKILL_DIR/scripts/qa_check.py GUIDE/<name>-guide.html
   ```
   **Done when:** each prints `PASS` with `todos 0`.
8. **Receipt.** Ask the script whether it's finished. It refuses, and says why, until every section is checked, every statement has a source, every quote matches the repo word for word, and the page test passed on the page as it is now:
   ```bash
   python3 SKILL_DIR/scripts/progress.py GUIDE receipt
   ```
   Your last message starts with which page to read first and why, then the receipt as printed, then offers (`references/moments.md`, "Finished"): sharing it (`references/sharing.md`), explainers the scout named, and a hub if there are other guides. Start none of them without a yes.
   **Done when:** the receipt printed `✓ Guide ready` and the user has it. If they share it, the link, file ID, and access level go in the guide README.

## Updating an existing guide

When the code has moved on since a guide was built, update only what changed:

1. Read `GUIDE/PROGRESS.md`. If the guide has no `progress.json`, it's from before checks were recorded: run `progress.py GUIDE adopt` once, before any edit. Then run:
   ```bash
   python3 SKILL_DIR/scripts/changed_since.py GUIDE
   ```
   ```bash
   python3 SKILL_DIR/scripts/check_statements.py GUIDE
   ```
   The second lists the statements whose lines changed, and is the one to go by. It needs `statements.json`; a guide without one gets it from `ledger.py GUIDE`, run before you change anything. The first diffs the repo from `SOURCE_COMMIT` in `guide_config.py` and lists the **affected** sections (they cite a changed file or folder) and changed files that **no section cites**. If the guide has technology deep dives (`TOPICS`), it also flags their docs as `DOCS STALE` after 90 days: refresh those with the topic-explainer skill's Updating steps.
2. Tell the user what changed and which sections you plan to re-check. Don't rebuild sections nobody asked about.
3. Read each statement marked `◆ To read again` against its lines, and fix its wording or its source. Give a `↻ Moved` one its new lines. Run a `section-verifier` on the sections you changed, and a `repo-researcher` on any area with significant uncited changes (a new service, routes, jobs, or infra). Apply findings and record the checks as in phase 4.
4. To pick up the newest look and fixes, run `python3 SKILL_DIR/scripts/update_engine.py GUIDE` (and the hub's folder, if it has one). It keeps the guide's own `tokens.css` and icons.
5. Rebuild, run QA on both outputs, then run `progress.py GUIDE receipt`, record the new commit and commit the guide:
   ```bash
   python3 SKILL_DIR/scripts/changed_since.py GUIDE --mark
   ```
6. Re-share through the same channel recorded in the guide README. If the guide is on a hub, the build already refreshed it; re-share the hub with it.

## Guide hubs

When a repo has more than one guide, a hub links them: one page that features the whole-app guide, lists topic guides in a sortable table, and searches all of them, plus a Guides menu, breadcrumb, shared theme setting and "Continue reading" in every connected guide. Create one with `python3 SKILL_DIR/scripts/new_hub.py --repo <repo> --app "<App>"`. Connect an existing guide with `new_hub.py --connect GUIDE`. Details: `references/hub.md`.

## Files

| Path | What |
|---|---|
| `engine/` | Build engine, copied into each guide as `build/`: `build.py`, `layout.py`, `diagram.py`, `statements.py`, `sources.py`, `icons.py` (+ `icons/`), `styles/`, `scripts/`, `fonts/`. Its `README.md` names every file |
| `hub/` | Guide hub engine, copied into each hub as `build/`: `build.py`, `hub.css`, `hub.js`, `nav.src.js` (the Guides menu and reading position, written out as `nav.js`), and the `hub_config.py` template |
| `starter/` | New-guide template: `guide_config.py`, `diagrams.py`, `shots.py`, `outline.json`, `PROGRESS.md`, skeleton `sections/` |
| `scripts/` | `scan_repo.py` a first look at a repo · `progress.py` where a guide stands, and its receipt · `quotes.py` quoted code against the repo · `ledger.py` what each statement rests on · `check_statements.py` which of them a change may have broken · `new_guide.py` scaffold (also `--topic` / `--into` for topic-explainer) · `new_hub.py` guide hub (and `--connect`) · `update_engine.py` newest engine for a guide or hub · `qa_check.py` headless Chrome checks · `extract_text.py` text + glossary candidates · `merge_glossary.py` · `changed_since.py` stale sections · `fetch_icons.py` |
| `references/` | `workflow.md` phase details · `moments.md` what to say at each point · `sections.md` catalog · `authoring.md` HTML/diagram/styling · `agent-prompts.md` · `screenshots.md` · `sharing.md` · `hub.md` guide hubs · `lessons.md` tooling gotchas |
| `apps-script/Code.gs` | Optional: serve the guide from Google Drive to signed-in company accounts |
| `PROMPT.md` | Kickoff prompt for agents that don't load skills |

Requirements: Python 3.9+ and Google Chrome or Chromium (for `qa_check.py` and screenshots).
