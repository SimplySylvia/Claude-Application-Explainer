# What it generates

What's in each kind of guide, and what the files are. To install and start one, see the [README](../README.md); for
how Claude builds it, see [How it works](HOW-IT-WORKS.md).

[The guide](#the-guide) · [Topic guides](#topic-guides) · [Guide hubs](#guide-hubs) · [Files](#files)

The screenshots are from the [live demo](https://simplysylvia.github.io/Claude-Application-Explainer/demo/), a small
fictional app called Shopfront. A real app produces more sections and longer tables.

## The guide

**The HTML guide** inlines all of its CSS, JS, icons, fonts, and images, so it opens straight from disk. It has:

- **Five part pages** shown as header tabs, each with a sidebar:
  - **Product:** overview, features (grouped by area, with route, code location, and rollout flag), site map and route tree,
    known problems
  - **Engineering:** architecture diagram, tech stack by layer with versions
  - **Operations:** environments, URLs, and how a change reaches production (including rollback)
  - **Working process:** local dev setup and daily loop, testing strategy, making a change
  - **Reference:** cheat sheet of commands, glossary
- **Optional sections** chosen to fit the app, such as request lifecycle, auth, data model, async jobs, data
  pipeline, observability, security, and AI features. See the full catalog in
  [`references/sections.md`](../skills/application-explainer/references/sections.md).
- **SVG diagrams** with a pan/zoom viewer. On a phone, each becomes a list of its boxes.
- **Walkthroughs** you step through with Previous and Next. The current step lights up in the diagram.
- **Code blocks** with syntax highlighting and a Copy button. Quotes from the repo show their real line numbers, and code
  written for the guide is tagged **Example**.
- **A glossary** of domain, vendor, and internal terms, chosen by a scout agent that reads the guide as its audience
  would and flags terms that need a fuller explainer. Mentions of a term link to it and show its definition on hover.
- **⌘K search** across all pages.
- **Dark and light themes.** Dark until the reader picks.
- **An optional screenshot gallery**, captured only from an environment with synthetic data that you've approved.
- **A footer** recording the source repo, branch, commit, and build date.

Before Claude hands the guide over, `qa_check.py` must pass on both HTML files with zero TODOs.

<table>
  <tr>
    <td width="50%"><img src="images/guide-glossary.png" alt="Product overview with a glossary hover card"></td>
    <td width="50%"><img src="images/guide-search.png" alt="Search results for &quot;order&quot;"></td>
  </tr>
  <tr>
    <td><b>Glossary hover cards:</b> underlined terms show their definition and repo path.</td>
    <td><b>⌘K search</b> across every page; each result shows the page and section it's in.</td>
  </tr>
</table>

## Topic guides

A separate topic guide lives in `<app>-<topic>-guide/` with the same layout (no screenshots), plus
`research/<topic>.md`, the web research report Claude worked from. It has three pages:

- **The concept:** what the technology is and how it compares, then its core concepts in a table linked to the
  versioned docs, followed by a short highlighted code example for each.
- **In \<app\>:** a usage map with a flow diagram; a guided walkthrough of one real flow, quoting the repo lines at
  each step; patterns and gotchas; common changes with example code and tests.
- **Reference:** the version the repo pins vs. the latest release (including security fixes in between), official
  docs with the date each was checked, and a glossary.

As a **deep dive**, the same sections go on the existing guide's **Topics** page as one topic group (the page is
created before Reference the first time, and later deep dives join it), with ids prefixed by the topic
(`express-walkthrough`) and its terms merged into the guide's glossary. Link to it from the rest of the guide, for
example from the tech stack row for that technology. `guide_config.py` records each topic and when its docs were
last checked, and updates flag docs older than 90 days.

<table>
  <tr>
    <td width="50%"><img src="images/guide-topic.png" alt="Express deep dive: what Express is, with the deep dive as a header tab and in the sidebar"></td>
    <td width="50%"><img src="images/guide-topic-code.png" alt="Concepts in code: highlighted Express examples with Copy buttons"></td>
  </tr>
  <tr>
    <td><b>Deep dives live on one Topics page</b> of the main guide, each under its own topic banner and sidebar
    group, cited to the official Express 4 docs (↗) and the repo.</td>
    <td><b>Concepts in code:</b> a highlighted, copyable example for each idea, adapted from the docs for the version
    the app pins.</td>
  </tr>
  <tr>
    <td colspan="2"><img src="images/guide-walkthrough.png" alt="Guided walkthrough: numbered steps with Previous and Next, and the current step lit in the diagram"></td>
  </tr>
  <tr>
    <td colspan="2"><b>Guided walkthroughs</b> follow one real flow through the code. Previous and Next move between
    steps, and the diagram shows where you are.</td>
  </tr>
  <tr>
    <td width="50%"><img src="images/guide-topic-link.png" alt="Tech stack table: the Express row links to the Express deep dive"></td>
    <td width="50%"><img src="images/guide-menu.png" alt="The PostgreSQL topic guide with its Guides menu open, listing the Shopfront Guide and marking the current guide"></td>
  </tr>
  <tr>
    <td><b>Linked from the main guide:</b> the Tech stack rows (and the Architecture summary) point readers to the
    Express deep dive and the separate PostgreSQL guide, which links back.</td>
    <td><b>A separate topic guide</b> (PostgreSQL) on the same hub: its color, a breadcrumb root, and a
    <b>Guides</b> menu that lists every guide for the app.</td>
  </tr>
</table>

## Guide hubs

Once a repo has two or more guides, ask Claude to link them (or run `new_hub.py`). A **hub** page, `<app>-guides/`,
features the Product & Engineering Guide and lists topic guides in a sortable table with section previews. It
searches the text of every guide, and keeps a "Continue reading" list. Every connected guide gets a
breadcrumb back to the hub, a **Guides** menu, a "Search all guides" link in its own search, and the hub's
light/dark setting. New guides join the hub when they're scaffolded, and every guide build refreshes it, so the hub
stays current as you add and update guides. See
[`references/hub.md`](../skills/application-explainer/references/hub.md).

<table>
  <tr>
    <td width="50%"><img src="images/hub.png" alt="Hub page: headline, search, Continue reading cards, and the main guide with a tile per page"></td>
    <td width="50%"><img src="images/hub-search.png" alt="Hub search for &quot;pool&quot;: results grouped by guide, with the word marked"></td>
  </tr>
  <tr>
    <td><b>One front door:</b> the main guide with a tile per page, and "Continue reading" where you
    left off in each guide.</td>
    <td><b>Search every guide</b> at once, down to the words inside sections, grouped by guide.</td>
  </tr>
  <tr>
    <td colspan="2"><img src="images/hub-table.png" alt="Topic guides table with the PostgreSQL row's sections previewed"></td>
  </tr>
  <tr>
    <td colspan="2"><b>Topic guides stay a short table</b> as the list grows: filter it, sort by name, size, or age, and
    preview a guide's sections before opening it.</td>
  </tr>
</table>

## Files

Claude writes to a **guide folder** outside the app repo (default: a sibling `<app>-guide/`) with its own git repo.

```
<app>-guide/
├── <app>-guide.html                  # the guide: one self-contained HTML file
├── <app>-guide-no-screenshots.html   # share version without screenshots (only built when screenshots exist)
├── guide_config.py                   # title, brand color, logo, parts/pages, collapse defaults
├── sections/<id>.html                # one source file per section
├── diagrams.py                       # SVG architecture/flow diagrams
├── shots.py, screenshots/            # optional screenshot gallery
├── build/                            # build engine copied from the skill (python3 build/build.py)
├── qa/                               # qa_check.py output and glossary drafts (git-ignored)
├── PROGRESS.md                       # phase checklist, scope, decisions, open questions (survives across sessions)
├── outline.json                      # the questions each part answers, what was left out and why
├── statements.json                   # what each statement rests on, written by ledger.py
├── update.json                       # drafts of new wording, while an update waits for a yes
├── progress.json                     # which sections were checked, for progress.py
└── README.md                         # how to rebuild, and how the guide is shared internally
```
