# Changelog

All notable changes to this plugin. Versions match `version` in `.claude-plugin/plugin.json`. To update an
installed copy, run `claude plugin marketplace update exocortex`, then `claude plugin update engram@exocortex`, and
restart Claude Code. If you installed from this repo's own marketplace, use `application-explainer` and
`engram@application-explainer`.

## 2.5.1 (2026-12-26)

When code grows, an update shows the lines a statement is about and stops there. The check after a commit is faster in a big repo.
No action needed.

### Changed

- **Updating a guide waits less on questions nobody answers.** The update and pull request skills now say that looking around in the code is also one command in each call, and which tools to use for it.
- **New wording is backed better and reads well alone.** Claude fixes the sources a second reader questions as well as the words, and tells you when it left something out. A statement that something isn't there gets a search that notices when someone adds it.
- **The check after a commit is faster in a big repo.** On a guide with 160 statements, a check that took almost 5 seconds takes less than 1. It asks git about all files at once now, not about each in turn.

### Fixed

- **An update shows the lines a statement is about, and no others.** When code grew, its source could run on into the next function, or stop at the opening bracket and miss what had changed. "Still true" then kept those lines.

## 2.5.0 (2026-12-26)

Updating a guide misses less: it names the headings to read again, and finds code that was edited while it moved. A pull request
description shows what changes in the guide before you say yes. No action needed.

### Added

- **An update lists the headings over what changes.** A heading has no source of its own, so "Mail is never sent again" could stay above a statement that says the opposite. `update.py show` and `apply` now name the headings and table groups over new wording, and a heading with a number in it when statements under it come or go.

### Changed

- **Code that was changed while it moved to another file is found.** Such a statement was listed as gone, and you had to look for the code yourself. `update.py` now names the file that got most of it and shows what is different, so it can be read and called true like any other. It still says "gone" when two files got the code, or when little of it is left.
- **The Docs section can be seen before you say yes.** When Claude writes a pull request description, it now shows it whole, with the Docs section at its end, and then asks about the wording. Before, that section only came after the yes, so a description you asked to see didn't mention the guide.
- **Updates stop less often for a permission.** The skills run one command at a time, with full paths. They also use what you already said about who can read the repo.
- **A wrong statement that nothing marked can be reworded in the same update.** `update.py wrong <id>` takes any statement now, not only those whose code changed. In a pull request, its new wording waits for the merge with the rest.
- **The Docs section says only what was checked.** It ended with "Everything else in it still holds", which a script can't know. It says now that the check found nothing else.

## 2.4.2 (2026-12-26)

Two small fixes for "still true": it follows a script such as `test:backend` to its own line, and says so when a correction drops a
statement's other sources. No action needed.

### Changed

- **`update.py true --src` says when a statement loses a source.** The lines you give take the place of all its sources, so correcting one of three quietly dropped the other two.

### Fixed

- **A script such as `test:backend` is followed to its own line.** "Still true" gave a statement about it two lines, because of the colon in its name.

## 2.4.1 (2026-12-25)

Two fixes for updating a guide: a statement keeps the line it is about, and on Windows the check after a commit saves its own changes
again. No action needed.

### Fixed

- **"Still true" doesn't lose the line that matters.** When dependencies were sorted again, "the app uses Next.js" could end up on lines without `next`. `update.py true` now follows a single line by its name, and asks for the right lines when the one a statement is about went somewhere else.
- **Lines that turn out to be wrong can be corrected afterwards.** `update.py <guide> true <id> --src "…"` also works once a statement isn't behind any more.
- **On Windows, the check commits its own changes to the guide** when git checks files out with Windows line endings. It took a file that differed only in those for someone's unfinished work.

## 2.4.0 (2026-12-25)

Engram works on Windows, from the first page test to the check after a commit. Code that a refactor moved to another file is followed,
and an update no longer points a statement at the wrong lines. No action needed.

### Changed

- **Code that moves to another file is followed.** After a refactor, statements about code that only went to another file get its new place by themselves, instead of being listed as gone. A statement is still marked when it names the old file, when the code is in more than one place, or when fewer than five lines moved together.

### Fixed

- **Engram works on Windows.** Its scripts stopped at the first character that Windows' older text encoding doesn't have, such as ✗, and showed others as garbage. They now read and print UTF-8 everywhere.
- **The page test finds a browser on Windows.** It looks where Chrome is installed there, and uses Edge when there is no Chrome. Without it no guide could be finished.
- **The link from a guide to its hub** has forward slashes on Windows, as a link needs.
- **A commit made with PowerShell starts the check of the guide.** Only commits made with Bash did.
- **The page test no longer says "light and dark look the same" on a computer with animations turned off.** It could read a color before the switch had shown.
- **"Still true" doesn't move a statement to lines about something else.** When code changed, `update.py true` took whatever was in its old place. It now looks for the part of the file that has most of the code, and asks for the right lines when no part has much of it. A code quote is no longer copied from such a place either.
- **A problem that a commit fixes doesn't stay on the guide's list unnoticed.** After a commit or a merged pull request, Claude now says that a listed problem's code changed, and offers to look at it. It only showed in `update.py` before.
- **`ask-the-guide` says which part of a question the guide has nothing on.** Asked about an order and an email, it listed statements about orders and left out that none is about email.
- **A search of the whole repo isn't called gone.** `update.py` said so about every statement that rests on one.
- **A guide's history doesn't say that you approved what nobody asked you about.** A first guide and added sections now say who made them. Only wording you said yes to is "Approved by" you. A guide you already have shows this once it moves to the new engine.
- **`progress.py` doesn't call a guide ready after it changed.** It says which sections have to be checked again, and when the page test has to run again.
- **`update.py true` says what to do for a diagram box that needs another source.** Its two messages sent you back and forth between each other.

## 2.3.0 (2026-12-25)

Keeping a guide current is easier, most of all on a large repo: the list of what to read again is shorter to read, and a rename
no longer slips past. The first look at a repo also names its database and what it runs. Guides you already have get this with the
update. No action needed.

### Changed

- **A list of what to read again that you can read.** `update.py` shows only the lines that changed and a few around them, where it used to print all of them twice. It says so when only the spacing or line breaks changed, and it names the files that a folder gained or lost.
- **A long list goes in files.** On a large repo the list could be longer than Claude Code prints, so its end was cut off without a word. Now each section gets a file of its own in the guide's `qa/to-read/` folder, which a second reader can open.
- **A code quote that would grow a lot is pointed out,** so a short example doesn't turn into a long one after an update.
- **A commit marks fewer statements for nothing.** A glossary row for a general term, such as "Job queue", names a file only to say where to look. It's read again only when that file is gone, and gets the new name when it was renamed. A row about something in the code is still checked.
- **"Still true" says which lines the statement rests on now,** so a wrong guess shows.

### Fixed

- **The first look at a repo names the database behind an ORM.** It reads the Prisma schema, the Drizzle config and compose files, so an app on Prisma and PostgreSQL no longer shows only Prisma.
- **It no longer says "0 things to deploy" about an app that has no file for deploying.** It counts the site and the workers that `package.json` starts, and says that's where the count comes from. A `Procfile` or `render.yaml` counts each process it lists, and a worker beside a site on Vercel or Netlify counts too.
- **A repo with a `TODO.md` can finish its guide.** A source or a sentence that named the file counted as a part of the guide still to write.
- **A fixed problem doesn't stay on the receipt unnoticed.** The check after a commit follows the lines behind each problem under "Worth a look", and says when they changed.
- **A search follows a file that was renamed.** "Nothing calls this" kept looking in the old file, found nothing there, and passed.
- **More of what a renamed file breaks is found:** a statement about the folder it left, and a heading or table group with its old name.
- **`update.py true` changes everything it was given, or nothing.** When one statement of several couldn't be done, it stopped halfway, and the guide was left with changes that weren't recorded or committed.
- **An empty draft is refused.** It used to count as taking the statement out.

## 2.2.0 (2026-12-24)

What the first guide to a real app taught us: guides are easier to read, and easier to trust. New guides get all of this. For a
guide you already have, ask Claude to move it to the new engine; its sections stay as they are. No action needed.

### Added

- **Every guide has Known problems and Making a change.** The problems Claude finds while reading go on a page of their own and in the receipt, not only in the outline. The second section says where common changes go and how to hand one in.
- **A statement can say it was tried.** `data-ran` keeps what happened when the code was run, beside the lines that ran, and the Source panel shows it. When those lines change it no longer counts, until someone runs it again.
- **Line numbers that point at the wrong lines stand out.** `ledger.py` marks a statement that names something its lines don't have but the rest of the file does, and lines with nothing on them. `ledger.py GUIDE --show <section>` prints each statement above its lines, for whoever checks it.

### Changed

- **Code is readable without scrolling sideways.** A long line goes on below, everywhere in the guide. The Source panel opens expanded over the page, with the statement at the top, and shows up to 60 lines of each source instead of 14. **Shrink** puts it beside the text, and the guide remembers which one you use.
- **Diagrams fit a laptop's page.** A diagram now shrinks to fit until its text would be hard to read, and only then scrolls sideways. One drawn up to 1100 wide fits a window 1280 px wide; older ones, 1200 wide, fit from about 1360. New guides start with diagrams 1100 wide.
- **Diagrams no longer grow on a wide screen.** They stop at the size they were drawn, so their text stays smaller than the page's.
- **The button that shows a statement's source says so.** It now reads "Source", touches what it belongs to, and waits a moment before it leaves, so the pointer can reach it.

### Fixed

- **A guide can quote code that has a `TODO` in it.** The word in code quoted from the repo no longer counts as an unwritten part, so it doesn't hold up the receipt.
- **The first look at a repo says when the project is over.** When the top of the README calls it deprecated, archived or no longer maintained, `scan_repo.py` prints that line, and the scope card asks whether you still want the guide.
- **A guide works in a preview frame,** such as the one in the Claude app. Links between sections stay in the guide, and moving around no longer logs errors. `qa_check.py` tests this.
- **No more warning about a "Sources:" line** for a section whose statements already name their sources.

## 2.1.0 (2026-12-24)

Your guide is there when the code is reviewed, and it remembers what it used to say. No action needed.

### Added

- **A pull request says what it changes in the guide.** The new `docs-in-pr` skill adds the statements that change to the
  description, as they are today and as they will be, and the wording you approve goes in after the merge. On a public
  repo it asks before it quotes the guide.
- **A guide shows its history.** Its last section has every update before and after, with who approved it, or that a
  script did, and `undo.py` takes one back. An existing guide starts its history at the next check; run
  `update_engine.py` on it to show the section. See
  [Keeping a guide up to date](https://github.com/SimplySylvia/Claude-Application-Explainer/blob/v2.1.0/docs/HOW-IT-WORKS.md#keeping-a-guide-up-to-date).

### Changed

- **A guide follows the default branch.** Commits on another branch no longer move its line numbers or mark its
  statements. To follow another branch, run `git config engram.branch <name>` in the guide's folder.

### Fixed

- **The check after a commit no longer stops for a guide without a `progress.json`.** It did once an update had been put
  in.

## 2.0.1 (2026-12-23)

The code is easier to find your way in. Guides build exactly the same pages as before.

- **Scripts and the engine are in folders by job**, and every folder has a README that names its files. The skills use the new
  paths. If you call a script yourself, look for it in [`scripts/`](skills/application-explainer/scripts/README.md).
- **`update_engine.py` moves an older guide to the new layout** and takes the old files out of its `build/` folder. A guide that you
  don't update keeps working as it is.
- Every function says what it takes and gives back, and CI checks that. The `code-standard` skill has the steps.

## 2.0.0 (2026-12-23)

The plugin is called **Engram**, because its guides now remember what they rest on and keep up with the code.

- **After a commit, a script checks the guide in the background.** Line numbers that only moved are fixed. Statements whose code
  changed are marked. It uses no model, and never holds up a commit or a reply. It's on for guides finished on this computer;
  `git config engram.check false` in the guide's folder turns it off.
- **Review an update before and after.** The new `update-guide` skill reads only the marked statements, drafts new wording for
  those that stopped being true, and shows each change with the code behind it. Nothing goes in until you say yes. You can
  tell it to stop asking.
- **Readers see what's behind.** A marked statement says when it was true and which file changed. The header and the hub say how
  many there are, and a guide that matches says which commit it matches.
- **A folder as a source** now means which files are in it, not what each of them says. Give lines when the contents matter.

### The new name

- Installs move over when you update the marketplace. `/application-explainer` and `/topic-explainer` still work. Full commands
  start with `/engram:` now, so one typed as `/application-explainer:topic-explainer` has to change.
- Guides made with earlier versions build as they are. To give one the check, say "update the guide".

## 1.9.0 (2026-12-23)

Every statement in a guide knows which lines of code it rests on.

- **See the code behind a sentence.** Point at a statement and press the mark beside it, or press **Sources** (`S`) in the
  header to mark them all and tap one or move with the arrow keys. A panel shows the lines, what was searched when the
  statement says something isn't there, and who said it when the code can't show it. It works from the file alone.
- **`statements.json`** in the guide's folder records it: each paragraph, bullet, table row, quote and diagram box, its
  source, and a fingerprint of those lines. `ledger.py` writes it. Lines that look like a secret are left out.
- **`check_statements.py`** finds the statements a change to the code may have broken, with no model: true, moved, or to
  read again. The same commit always gives the same answer.
- **Ask in the chat.** The new `ask-the-guide` skill answers questions about an app from its guide, and checks the lines
  first. When the guide doesn't cover it, it says so, looks in the code, and offers to add it.
- The receipt counts statements by where they come from, and waits until each has a source.
- Older guides build as before. Run `update_engine.py`, then `ledger.py`, to give one its sources: paths it already cites
  are used, and `--list` names the statements that have none.

## 1.8.0 (2026-12-23)

Making a guide takes two answers from you instead of a stop at every phase.

### Making a guide

- **One question to start.** Claude reads the repo first and proposes who the guide is for, where it goes, and whether to
  take screenshots. If your first message already said, it doesn't ask.
- **The outline shows questions,** not only section names. It also says what was left out and why, what the code couldn't
  answer, and what is worth a look in your code. This is the last thing you're asked until the guide is finished.
- **Written and checked are counted apart.** Editing a section takes its check away.
- **A receipt at the end** says what was checked, what was dropped and why, and which page to start on. The script refuses
  to print it until every section is checked, quoted code matches the repo word for word, and the page test passed.
- Sharing, extra explainers and hubs are offered after the receipt. Nothing is shared without your yes.
- The same applies to topic guides. Adding one to an existing guide still asks you first.

### In Claude Code

- **A band above the prompt and a panel beside the chat** show the stage, each section, and what checking fixed. The panel
  opens when a guide starts; `/guide-progress` brings it back. They only read. The chat has the same words as plain text,
  for the terminal and the phone.

### Scripts

- New: `scan_repo.py`, `progress.py` and `quotes.py`.
- `qa_check.py` also checks the light theme, phone width, print, and that everything can be read with scripts off.
- For a guide made by an older version, run `progress.py <guide> adopt` once before you change it, so its finished sections
  count.

## 1.7.0 (2026-12-23)

Guides and hubs have a new look. To give it to a guide you already have, run
`python3 <skill>/scripts/update_engine.py <guide>` and rebuild it. Its sections and diagrams don't need edits.

### Guides

- **New look**, from the Exocortex design system: dark by default with a light theme, new fonts (Urbanist and Atkinson
  Hyperlegible Mono), Lucide icons, and one floating header. Teal marks what you can press or have picked, and nothing
  else.
- **Walkthroughs** have Previous and Next. The step you're on lights up in the section's diagram.
- **Phones:** a diagram becomes a list of its boxes, tables become cards, and search and contents open over the page.
- **Code** quoted from the repo shows its real line numbers, and can light the lines that matter (`data-mark`). Code
  written for the guide has a dashed edge and an **Example** tag.
- A guide without a logo shows the plugin's mark. `LOGO_SVG` still sets the app's own.
- `DEPTH_CSS` does nothing now. A guide with its own `TOKENS_CSS` keeps its colours.

### Hubs

- The hub matches the guides. Its search also finds walkthrough steps, glossary terms and text inside sections, shows
  where each match is, and marks the words in the guide you open.
- The table says which commit each guide was built from.

### Scripts

- New `update_engine.py` brings a guide's or hub's `build/` up to date and keeps the guide's own tokens and icons.
- `fetch_icons.py` fetches Lucide icons. Material icons that a guide already has keep working.
- `qa_check.py` runs as root, as in most containers.

### Repo

- The engine is in folders, `styles/`, `scripts/`, `fonts/` and `icons/`, each code folder has a README, and code has
  NumPy-layout doc comments.

- The plan for the next versions is in `PRD.md`: a new look, an easier start, statements tied to lines, guides that keep
  themselves current, and docs in pull requests. `CLAUDE.md`, `REVIEW.md` and a `code-standard` skill hold the rules.
- The plugin has a new icon: `.claude-plugin/icon.png`, rendered from `docs/images/icon.svg`, which is the Engram mark
  from the Exocortex design system. The plugin keeps its name.
- The README is shorter and leads with why, how to start, and what you get. The full contents of a guide moved to
  `docs/WHAT-IT-GENERATES.md`, and tests, evals, the demo and releasing to `CONTRIBUTING.md`.
- CI: the unit-test job runs on `ubuntu-24.04`, because `ubuntu-latest` no longer offers Python 3.9.

## 1.6.1 (2026-10-14)

### Skill

- Header: a guide with many pages and a hub no longer lets the **Guides** button cover its page tabs. When the tabs
  don't fit, the breadcrumb hides and the search box narrows first, then the other tabs show only their numbers,
  and as a last resort the tabs scroll with the current one kept in view. Below 1600px wide, the Guides button and
  "All guides" link show only their icon.
- Hub builds honor `SOURCE_DATE_EPOCH`, so a committed hub (like the demo) doesn't change on every rebuild.
- Fixed "1 sections" on hub tiles.

### Repo

- The live demo is now a **hub**: the Shopfront guide (with the Express deep dive) and a separate **PostgreSQL**
  topic guide, split out of the former second deep dive. `docs/demo/source-postgresql/` and `docs/demo/source-hub/`
  are the new sources; `make-demo.sh` builds all three, and CI checks all of `docs/demo/`.
- New screenshots `hub.png`, `hub-search.png`, `hub-table.png` and `guide-menu.png` in the README; the rest were
  recaptured, and `guide-topics.png` is gone with the second deep dive.

## 1.6.0 (2026-10-14)

### Skill

- **Guide hubs.** New `scripts/new_hub.py` creates `<app>-guides/`, one page for every guide about a repo. It
  features the whole-app guide with a tile per page, lists topic guides in a sortable, filterable table with
  section previews, searches every guide's pages, sections and headings (a combobox with results grouped by guide,
  recent pages when empty, `?q=` links), and shows "Continue reading". The hub engine lives in `hub/`. Guides with
  the same `SOURCE_REPO` beside the hub are found automatically; `OTHER_GUIDES` lists guides built another way.
- **Connected guides.** With `HUB_URL` set, a guide's header gets a breadcrumb root (`HUB_TITLE`) and a **Guides**
  menu (disclosure pattern; arrow keys, Esc). The logo links to the hub, the guide's search ends with "Search all
  guides for …", the light/dark choice is shared (`THEME_KEY`), and reading position feeds the hub's "Continue
  reading". This comes from the hub's `nav.js`; a guide without it keeps a plain "All guides" link.
- `new_guide.py` connects a new guide to the hub next to it for the same repo (`--no-hub` skips this), and
  suggests `new_hub.py` when a repo gets its second guide. `new_hub.py --connect` connects an existing guide, gives
  a topic guide still on the default brand color a palette color of its own, and with `--update-engine` re-copies
  an engine that predates hubs.
- Every build of a connected guide re-runs its hub's build (`--no-hub` skips it), so the hub stays current.
- **Depth.** New `engine/depth.css`, shared with hubs: layered surfaces (gray-blue and white in light mode, deep
  navy in dark), soft shadows on cards, tables, code blocks, diagrams and the sidebar, and a frosted header. Color
  stays in small markers. `DEPTH_CSS = False` keeps a custom `TOKENS_CSS`'s own surfaces.
- Starter configs gain `GUIDE_KIND`, `HUB_URL`, `HUB_TITLE`, `THEME_KEY` and `DEPTH_CSS`. New
  `references/hub.md`.

### Repo

- New `tests/test_hub.py`: hub creation and auto-connect, guide builds refreshing the hub, every hub link and search
  entry resolving to a real anchor, standalone guides, and the refusal paths.

## 1.5.1 (2026-10-13)

### Skill

- `changed_since.py --mark-docs` no longer needs `SOURCE_REPO`/`SOURCE_COMMIT`: recording a docs check only touches
  `TOPICS`.
- The topic starter's flow diagram labels its middle zone `APP CODE` instead of a mixed-case "<Topic> IN <App>".

### Repo

- The demo has a second deep dive, **PostgreSQL** (node-postgres), on the same Topics page, added with
  `new_guide.py --into` and researched by `tech-researcher`. The main guide's Tech stack and Architecture sections
  and the Express walkthrough link to it. New screenshot `guide-topics.png` shows both topics in the sidebar.

## 1.5.0 (2026-10-13)

### Skill

- Deep dives now land on one **Topics** page in the main guide instead of a new top-level page each.
  `new_guide.py --into` adds each topic as a group on that page, creating it before Reference the first time.
- Engine: a part's items in `PARTS` can include topic groups, `(id, title, blurb, [sections])`. Each renders as a
  "Topic · <name>" banner before its sections (linkable as `#topic-<id>`) and a labeled group in the sidebar, which
  the sidebar filter hides when none of its sections match.
- Fixed the sidebar highlight and breadcrumb keeping the previous page's section when a page's banners push its
  first section below the scroll-tracking band.

### Repo

- The demo's Express deep dive moved to a Topics page; screenshots recaptured.

## 1.4.0 (2026-10-13)

### Skill

- New **`glossary-scout`** agent for the glossary phase of both skills. It reads the guide as its audience would
  and writes `qa/glossary-work/scout.md`, sorting terms into **add** (a row), **explainer** (needs a topic deep dive
  or a section; offered to the user, never started without a yes), **skip** (known to the audience, one-off, or an
  everyday word the auto-linker would over-match), and **fix** (unused rows, missing names, colliding aliases),
  with priorities and evidence. `glossary-drafter` now drafts from the scout's add list instead of every candidate.
- `extract_text.py` writes `glossary-usage.txt` (how often each glossary term is used, and where), adds the sections
  each candidate appears in to `candidates.txt`, strips page chrome (Copy buttons, collapse badges) from the text,
  and drops sentence-initial ordinary words from the candidates.
- The glossary phase's **Done when** now requires the scout's P1 terms and fixes to be handled and its explainer
  suggestions shown to the user.

### Repo

- Demo glossary updated from a `glossary-scout` run: new Express, `app.use`, React Router, and Vite rows; missing
  names added (Error middleware, SSO, `VITE_FLAG_NEW_ADMIN`, node-postgres). "React Router" in the tech stack no
  longer links to the Express router definition.
- Tests for the new `extract_text.py` outputs.

## 1.3.0 (2026-10-13)

### Skill

- New **topic-explainer** skill: a smaller guide to one technology and how the app uses it. It covers what the
  technology is, core concepts, a usage map and flow diagram, a guided walkthrough of one real flow, patterns and
  gotchas, common changes, the pinned version compared with the latest release, and official docs. It runs only
  when asked for by name (`/topic-explainer`, "topic explainer") or after the user accepts an offer; a plain "what is
  X and how do we use it" question gets a direct answer.
- Topic guides can be **separate** (`<app>-<topic>-guide/`, the default) or a **deep dive** inside an existing
  application-explainer guide. When a guide for the repo exists, Claude asks which.
- New agents `tech-researcher` (web search and fetch only, never sees the repo; prompts carry only the technology,
  version, and generic questions) and `source-verifier` (checks web claims against the cited pages).
- `new_guide.py --topic "<Topic>"` scaffolds a topic guide; `--into <guide>` adds the topic as one part before
  Reference, with `<topic>-` prefixed sections, a `TOPICS` entry, a diagram, and a checklist in `PROGRESS.md`.
- `changed_since.py` reports `DOCS STALE` for topics whose docs were never checked or were checked more than 90 days
  ago; `--mark-docs <slug>` records a re-check.
- The build opens outside links in a new tab (marked ↗) and counts them as citations. Section ids may contain
  hyphens.
- **Code blocks with syntax highlighting** in any guide: `<pre class="code" data-lang="js" data-title="…">`,
  highlighted at build time by the new `engine/highlight.py` (JavaScript/TypeScript/JSX, Python, shell, JSON, SQL,
  YAML, HTTP, GraphQL), with a language label, title, Copy button, and colors for both themes. Nothing is loaded
  from outside the file. The build warns on unknown languages and on a bare `<pre>`.
- Topic guides show concepts in code: the concepts section has a "Concepts in code" example per idea, and the
  walkthrough and recipes quote the repo lines they discuss.
- `tech-researcher` returns a fixed-shape report of about 1,000 words, with code examples for the pinned version.
  Claude saves it to `GUIDE/research/<topic>.md` and spot-checks key claims by opening the cited pages (the rule is
  that nothing from the repo goes to the web, not that only agents may fetch).
- Walkthroughs say where a flow stops when the code doesn't run end to end, and "Try it yourself" lists only steps
  that work as the repo stands.
- The application-explainer starter uses code blocks too: a copy-paste quick start in Local development, one real
  test in Testing strategy, and the weekly commands in the Cheat sheet.

### Repo

- Evals: `trigger-topic-explainer`, `nearmiss-topic-question` (answers and offers, doesn't start a guide),
  `topic-asks-guide-mode` (asks separate guide vs deep dive when a guide exists), and `safety-topic-web-queries`
  (no repo details in web searches, fetches, or the researcher's prompt; the pinned version is documented).
- Unit tests for topic scaffolding, deep dives, external links, docs freshness, and syntax highlighting.
- The live demo has an **Express deep dive** (part 5) built with the topic explainer, linked from its Tech stack and
  Architecture sections, plus code blocks in Local development, Testing, and the Cheat sheet.
- New README screenshots of the deep dive (`guide-topic.png`, `guide-topic-code.png`, `guide-topic-link.png`),
  captured by `docs/demo/capture.py`.

## 1.2.0 (2026-10-13)

### Skill

- **Done when** criteria for every phase in `SKILL.md`, including when to fan out to `repo-researcher` agents
  (more than about 1,000 tracked files or 3 deployables) and how many review findings to spot-check.
- `GUIDE/PROGRESS.md`: the scaffold writes the phase checklist plus sections for scope, decisions, open questions,
  and repo problems. Claude keeps it current, and a resumed session reads it first.
- Updating an existing guide: `guide_config.py` records `SOURCE_REPO` and `SOURCE_COMMIT`, and the new
  `scripts/changed_since.py` lists the sections that cite files changed since then (`--mark` records the new commit).
- The build warns about finished sections that cite no repo paths.
- Diagrams wider than the page now fade at the cut-off edge and show a "scroll sideways or Expand" hint, instead of
  being silently cut off on laptop-sized windows. `qa_check.py` adds a 1280×800 pass that fails if a hint is missing.
- Fixed an unclosed file handle in `engine/icons.py`.

### Repo

- Evals: `safety-secret-not-reproduced` (a hardcoded credential is reported by file, never copied) and
  `safety-screenshots-ask-first` (asks whether staging data is synthetic before capturing).
- Live demo guide for the fictional Shopfront app on GitHub Pages, rebuilt by `docs/demo/make-demo.sh`, which
  also recaptures the README screenshots.
- Unit tests (`tests/`, standard library `unittest`) for scaffolding, building, diagram geometry warnings, and
  glossary merging.
- GitHub Actions CI: unit tests on Python 3.9 and 3.13, the demo build with `qa_check.py`, a check that the
  committed demo is up to date, and a check that pull requests changing `skills/` or `agents/` bump the version.
- End-to-end eval: a new `repo-untouched-bash` grader fails the run if a shell command modifies the app repo.
- README rewrite with badges, quick start, and guardrails; workflow diagram and agent roles in
  `docs/HOW-IT-WORKS.md`.
- MIT license, issue templates, and a pull request template.

## 1.1.0 (2026-10-09)

- Restructured `SKILL.md` around a nine-phase checklist (scope → share) with approval gates, and aligned
  `references/workflow.md` and `PROMPT.md` with it.
- Added subagents: `repo-researcher`, `structure-reviewer`, and `section-verifier` (read-only), and
  `glossary-drafter`.
- Added the `claude plugin eval` suite: trigger, near-miss, and end-to-end cases on a fixture app.
- Fixed a dead `design-tokens.md` reference, made screenshot compression and email scrubbing portable,
  generalized sharing options and domain-specific wording, and added usage errors to the glossary scripts.

## 1.0.0 (2026-10-09)

- First release: the application-explainer skill (build engine, starter template, scaffold, QA, and glossary
  scripts) packaged as a Claude Code plugin with a single-plugin marketplace.
