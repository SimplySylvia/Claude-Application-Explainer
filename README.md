<div align="center">

<img src=".claude-plugin/icon.png" alt="Engram icon" width="96">

# Engram

**Engram turns a repo into a guide your team can read, and keeps it true as the code changes.**

Claude reads the app, writes how it works, and has separate agents check each section against the code. You get one
HTML file you can open anywhere: diagrams, search, a glossary, and the lines of code behind each statement. After a commit, a
script marks what it may have broken, and Claude drafts the fix for you to approve.

Engram was called Application Explainer until 2.0. `/application-explainer` and `/topic-explainer` still work.

<p>
  <a href="https://docs.claude.com/en/docs/claude-code/plugins"><img src="https://img.shields.io/badge/Claude_Code-plugin-D97757?logo=claude&logoColor=white" alt="Claude Code plugin"></a>
  <a href=".claude-plugin/plugin.json"><img src="https://img.shields.io/badge/dynamic/json?url=https%3A%2F%2Fraw.githubusercontent.com%2FSimplySylvia%2FClaude-Application-Explainer%2Fmain%2F.claude-plugin%2Fplugin.json&query=%24.version&label=version&color=1f6feb" alt="Version"></a>
  <a href="#quick-start"><img src="https://img.shields.io/badge/python-3.9%2B-3776AB?logo=python&logoColor=white" alt="Python 3.9+"></a>
  <a href="docs/WHAT-IT-GENERATES.md"><img src="https://img.shields.io/badge/output-single_HTML_file-E34F26?logo=html5&logoColor=white" alt="Output: one HTML file"></a>
  <a href="https://github.com/SimplySylvia/Claude-Application-Explainer/actions/workflows/ci.yml"><img src="https://github.com/SimplySylvia/Claude-Application-Explainer/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <a href="CONTRIBUTING.md#evals"><img src="https://img.shields.io/badge/evals-claude_plugin_eval-6E56CF" alt="Evals"></a>
  <a href="LICENSE"><img src="https://img.shields.io/github/license/SimplySylvia/Claude-Application-Explainer" alt="License: MIT"></a>
  <a href="https://github.com/SimplySylvia/Claude-Application-Explainer/commits/main"><img src="https://img.shields.io/github/last-commit/SimplySylvia/Claude-Application-Explainer" alt="Last commit"></a>
</p>

<a href="https://simplysylvia.github.io/Claude-Application-Explainer/demo/"><img src="https://img.shields.io/badge/%E2%96%B6%20Open%20the%20live%20demo-1f6feb?style=for-the-badge&logo=googlechrome&logoColor=white" alt="Open the live demo" height="40"></a>

[Why](#why) · [Quick start](#quick-start) · [What you get](#what-you-get) · [How it works](#how-it-works) ·
[Guardrails](#guardrails) · [Guides](#guides)

<img src="docs/images/guide-engineering.png" alt="The Engineering page of the Shopfront guide: page tabs along the top, a contents list on the left, and an architecture diagram of the web client, API server, SSO proxy, PostgreSQL, and the delivery pipeline." width="880">

</div>

## Why

New engineers and PMs spend their first weeks piecing an app together from READMEs, Slack threads, and the code.
Docs that would help go wrong in predictable ways, and Engram answers each one with a mechanism:

- **Nobody has time to write them.** Claude researches the repo and drafts the whole guide. You approve the outline.
- **They sound right and aren't.** Separate agents fact-check every section against the repo, and a claim that can't
  be verified is left out.
- **They go stale.** Every statement knows its lines. After a commit a script fixes the line numbers that moved and marks the
  statements whose code changed, so readers know which ones to trust until they're read again. A pull request says which ones it will change.
- **They're scattered.** One file holds the whole guide, and a hub page links and searches every guide for the app.
- **The jargon stops people.** Domain terms, acronyms, and internal names show their definition on hover.

The caption under the diagram above is an example. The code comment says a signed cookie identifies staff, but the
code only checks for a header, so the guide says so and asks which one is true.

## Quick start

You need [Claude Code](https://code.claude.com/docs) with plugin support, Python 3.9+, and Google Chrome or Chromium (Edge will do on Windows)
for the final checks. Topic guides also need web access. This repo is both the plugin and its marketplace:

```
/plugin marketplace add SimplySylvia/Claude-Application-Explainer
/plugin install engram@application-explainer
```

Then open Claude Code in the app's repo and ask:

```
Build an onboarding guide for this repo for new engineers.
```

Claude reads the repo, then asks you two things: whether the guide it proposes is the right one, and whether its outline
answers the right questions. After that it writes, checks and tests the guide without stopping. You can close the session
and say "carry on with the guide" later.

| You want | Ask for |
|---|---|
| A guide to the whole app | "Explain this codebase: architecture, tech stack, and how we deploy" |
| One technology, and how this app uses it | `/topic-explainer GraphQL`, or "build a topic explainer for React Router" |
| That topic inside the guide you already have | The same. Claude asks whether you want a separate guide or a deep dive in the existing one |
| An answer from the guide, checked against the code | "What happens when someone orders with an empty cart?" |
| A guide brought up to date with the code | "Update the guide". You see each change before and after |
| One front page for several guides | "Link these guides with a hub" |

A plain question, such as "what is GraphQL and how does this app use it?", gets a normal answer and an offer to
build a topic guide. It never starts one on its own.

<details>
<summary>Other ways to install</summary>

From a local clone:

```
/plugin marketplace add /path/to/application-explainer
/plugin install engram@application-explainer
```

To try it without installing: `claude --plugin-dir /path/to/application-explainer`.

For agents that don't load plugins, use the kickoff prompt in
[`skills/application-explainer/PROMPT.md`](skills/application-explainer/PROMPT.md).

If you installed it as `application-explainer`, updating the marketplace moves you to `engram`. The full commands start with
`/engram:` now, such as `/engram:topic-explainer`.

</details>

## What you get

**[Open the live demo](https://simplysylvia.github.io/Claude-Application-Explainer/demo/)** to click through all three
kinds, built for a small fictional app called Shopfront.

### A guide to the whole app

Five parts: what the product does, how it's built, how it ships, how the team works in it, and a reference with
commands and a glossary. Sections for auth, the data model, background jobs, or security are added when the app has
them. It works offline, in dark and light, and on a phone.

<p align="center">
  <img src="docs/images/guide-glossary.png" alt="The Product page in the dark theme, with a glossary term's definition and repo path shown on hover." width="880">
</p>

### A guide to one technology

What it is, its core ideas as short code examples, where your app uses it, and one real flow followed through your
code. It's researched for the version your repo pins, and links to the official docs for it.

<p align="center">
  <img src="docs/images/guide-walkthrough.png" alt="A guided walkthrough in the Express deep dive: numbered steps with Previous and Next, and the current step lit in the diagram." width="880">
</p>

Point at any statement and select **Source** to see the lines of code it rests on, over the whole page or beside the text:

<p align="center">
  <img src="docs/images/guide-sources.png" alt="A gotcha in the guide, selected. Beside it, the source panel shows three code excerpts and says that a search for catch in server/ found none." width="880">
</p>

When a commit changes that code, the page says so until someone has read the statement again:

<p align="center">
  <img src="docs/images/guide-behind.png" alt="The same section after a commit: the header says how many statements are behind, and one gotcha is marked with the commit it was true at and the file that changed." width="880">
</p>

In a pull request, Claude says which statements will change when it merges, before and after. The guide then keeps what it
used to say, and who approved the new wording:

<p align="center">
  <img src="docs/images/guide-history.png" alt="Guide history: a list of updates, and the newest one open with each statement before and after, approved by Dana." width="880">
</p>

### A hub for all of them

One page that features the main guide, lists the topic guides, and searches the text of all of them.
It refreshes each time a guide is built.

<p align="center">
  <img src="docs/images/hub.png" alt="The Shopfront hub: a search box, Continue reading cards, and the main guide with a tile for each part." width="880">
</p>

Every section, file, and option is in [What it generates](docs/WHAT-IT-GENERATES.md).

## How it works

Claude writes the guide itself and hands the research, fact-checking, and glossary to subagents that run in
parallel:

1. **Scope.** Claude reads the repo and proposes who the guide is for and where it lives. You confirm, once.
2. **Scaffold.** The guide gets its own folder and git repo, outside your app.
3. **Discover.** Researchers map the repo area by area. You approve the outline by the questions it answers, and see what
   was left out and why.
4. **Write.** Claude writes the sections and draws the diagrams.
5. **Check.** One agent checks the structure, and others check each section's claims against the code.
6. **Screenshots,** if you asked for them, from an environment with synthetic data that you confirm.
7. **Glossary.** A scout reads the guide as its audience would and picks the terms to define.
8. **Page test.** An automated check covers links, search, both themes, phone width, print and no scripts.
9. **Receipt.** You see what was checked and what was dropped. Then you can share it inside your company.

The guide is committed after every phase, so a new session can pick up where the last one stopped. Topic guides run a
shorter version, with the web research kept apart from your repo. [How it works](docs/HOW-IT-WORKS.md) has both
workflows as diagrams and what each agent does.

## Guardrails

- **Your app's repo is read-only.** Claude reports stale docs, bugs, and odd config to you instead of fixing them.
- **New wording waits for your yes.** Only line numbers that a script can prove go in by themselves.
- **Every statement names its source,** and you can open those lines in the guide. A script checks them, not a model.
- **No secrets or personal data** in the guide. A suspected secret is reported by file and line only.
- **Claude asks before** it writes anything (until you've agreed the scope), changes accounts, flags, or roles, goes
  through OAuth consent, deploys or publishes, or captures a screen that might show real personal data.
- **Your repo stays off the web.** Topic research runs in a separate agent that only gets the technology's name, its
  version, and generic questions. Fetched pages are treated as untrusted.
- **The guide is internal.** It documents your architecture and security controls, so don't publish it (see
  [Sharing](skills/application-explainer/references/sharing.md)).

These are rules Claude follows, and the [safety evals](CONTRIBUTING.md#evals) test the main ones.

## Guides

| Guide | What's in it |
|---|---|
| [What it generates](docs/WHAT-IT-GENERATES.md) | Every part of a guide, topic guides, hubs, and the files in the guide folder |
| [How it works](docs/HOW-IT-WORKS.md) | The workflows as diagrams, how a guide keeps up with the code, and who does what |
| [Section catalog](skills/application-explainer/references/sections.md) | The sections a guide can have, and when each fits |
| [Guide hubs](skills/application-explainer/references/hub.md) | Setting up a hub and connecting guides to it |
| [Sharing](skills/application-explainer/references/sharing.md) | Ways to share a guide inside your company |

## Contributing

Tests, evals, the demo, and releasing are in [CONTRIBUTING.md](CONTRIBUTING.md). [CHANGELOG.md](CHANGELOG.md) has the
release notes.

## License

[MIT](LICENSE). The guides you generate document your own systems, so keep them internal.
