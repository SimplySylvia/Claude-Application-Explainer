# How it works

This page describes how Claude runs Engram's skills. Two of them, `application-explainer` and `topic-explainer`, keep the names they had when the
plugin was called Application Explainer. For installing and using it, see the
[README](../README.md).

## Workflow

Claude runs the skill as a checklist of nine phases. It does the writing itself and fans out to subagents for
research, checking, and glossary drafting. Hexagons are points where it stops and waits for you. There are two: the
scope, which it proposes after reading the repo, and the outline. A third appears only if you ask for screenshots.

```mermaid
flowchart TD
    ask(["You ask for an explainer or onboarding guide"]) --> look["scan_repo.py<br/>looks around the repo"] --> scope

    scope{{"0 · Scope, on one card<br/>who it's for, where it goes, screenshots or not"}} --> scaffold
    scaffold["1 · Scaffold<br/>new_guide.py creates the guide folder and its git repo"] --> discover

    subgraph discover ["2 · Discover"]
        direction LR
        r1["repo-researcher<br/>routes and UI"]
        r2["repo-researcher<br/>API and data"]
        r3["repo-researcher<br/>infra and CI"]
        r1 ~~~ r2 ~~~ r3
    end
    discover --> outline{{"Outline approved,<br/>by the questions it answers"}}

    outline --> write
    subgraph write ["3 · Write"]
        direction LR
        w["sections/*.html<br/>diagrams.py"] --> b["build.py"]
        b -- "warnings" --> w
    end

    write --> review
    subgraph review ["4 · Check"]
        direction LR
        sr["structure-reviewer"]
        sv["section-verifier<br/>one per section"]
        sr ~~~ sv
    end
    review --> apply["Spot-check findings, apply fixes, rebuild"]

    apply --> shots{"5 · Screenshots asked for?"}
    shots -- "yes" --> env{{"Environment and synthetic data confirmed"}}
    env --> capture["Capture, scrub, add to shots.py"]
    capture --> glossary
    shots -- "no" --> glossary

    subgraph glossary ["6 · Glossary"]
        direction LR
        ex["extract_text.py"] --> gs["glossary-scout<br/>add · explainer · skip · fix"] --> gd["glossary-drafter<br/>one per area"] --> mg["merge_glossary.py"]
    end

    glossary --> qa["7 · Page test<br/>qa_check.py on every page built"]
    qa -- "fails or TODOs left" --> fix["Fix"] --> qa
    qa -- "PASS" --> receipt["8 · Receipt<br/>progress.py says what was checked and dropped"] --> offers(["Offers: share it, topic guides, a hub"])

    classDef gate fill:#fff4e5,stroke:#d97706,color:#7c2d12
    classDef agent fill:#ede9fe,stroke:#7c3aed,color:#3b0764
    class scope,outline,env gate
    class r1,r2,r3,sr,sv,gs,gd agent
```

After every phase, Claude builds the guide, updates `PROGRESS.md`, commits it to the guide's own git repo, and says
where it stands. Each phase has **Done when** criteria in [`SKILL.md`](../skills/application-explainer/SKILL.md)
that must hold before Claude ticks it off.

`PROGRESS.md` in the guide folder holds the checklist, your scope answers, decisions (such as review findings
Claude rejected, and why), open questions, and repo problems to report. If a session ends or its context gets
summarized, the next one reads it and picks up where the last left off.

## Where a guide stands

`progress.py` works it out from the guide's files, so nobody has to remember it. A section is **written** when it has no
TODO left, and **checked** when someone other than its writer has read it against the code. Changing a section takes the
check away. The receipt at the end is refused until every section is checked, every quoted line matches the repo word for
word, and the page test passed on the page as it is now.

You see the same thing in three places:

- **In the chat,** as plain text. This is all you need, and it's what you get on a phone.
- **In a band above the prompt:** the stage, how far it is, and a link to what's there so far.
- **In a panel beside the chat,** with the tabs Now, Pages and Checks. It opens by itself when a guide starts, and
  `/guide-progress` brings it back.

The band and the panel need a Claude Code that loads plugin panels: the terminal, or the Code tab of the desktop app.
They only read the status file that the scripts write.

## What a statement rests on

Each paragraph, bullet, table row, quote and diagram box is a **statement**. In the section file it names its source:
lines of code, a search that finds nothing, a page on the web, or a person. It can add what happened when the code was
run. `ledger.py` writes them all to
`statements.json`, with a fingerprint of each set of lines, and the build puts the lines into the page.

Lines can be there and still be the wrong ones. `ledger.py` points out a statement that names something its lines don't
have, and `--show` prints each statement above its lines for whoever checks it.

Later, `check_statements.py` compares those fingerprints with the repo as it is now:

| Mark | What it means |
|---|---|
| ✓ True | The lines are the same |
| ↻ Moved | The same lines are somewhere else in the file, or the file was renamed |
| ◆ To read again | The lines changed, or a search that found nothing finds something. It may still be true |
| ✗ Now wrong | Claude read it again, and it no longer holds |

No model is involved, so the same commit always gives the same answer. The `ask-the-guide` skill uses this check before it
answers a question from the guide.

## Topic guides

The topic-explainer skill runs a shorter checklist for one technology. Claude starts it only when you ask for a
topic explainer (or run `/topic-explainer`), or say yes after it offers one.

```mermaid
flowchart TD
    ask(["You ask for a topic explainer"]) --> scope
    scope{{"0 · Scope<br/>on one card: topic and version, who it's for,<br/>separate guide or deep dive"}} --> scaffold
    scaffold["1 · Scaffold<br/>new_guide.py --topic, or --into an existing guide"] --> discover

    subgraph discover ["2 · Discover"]
        direction LR
        repo["Claude or repo-researcher<br/>where the repo uses it"]
        web["tech-researcher<br/>official docs for that version<br/>(name + version only)"]
        repo ~~~ web
    end
    discover --> outline{{"Outline approved"}}
    outline --> write["3 · Write<br/>concepts, usage map, walkthrough,<br/>gotchas, recipes, versions, docs"]

    write --> review
    subgraph review ["4 · Check"]
        direction LR
        sv["section-verifier<br/>repo claims"]
        src["source-verifier<br/>web claims"]
        sv ~~~ src
    end
    review --> glossary["5 · Glossary"] --> qa["6 · Page test"] --> receipt["7 · Receipt"] --> offers(["Offers: share it, a hub"])

    classDef gate fill:#fff4e5,stroke:#d97706,color:#7c2d12
    classDef agent fill:#ede9fe,stroke:#7c3aed,color:#3b0764
    class scope,outline gate
    class repo,web,sv,src agent
```

The web research is split from the repo on purpose: `tech-researcher` and `source-verifier` are the only agents
with web tools, and they never see the repo. Their prompts carry only the technology, its version, and generic
questions.

Claude saves the research report to `research/<topic>.md` in the guide folder and spot-checks its key claims
(version facts, security fixes) by opening the cited pages. Those are public docs, and nothing from the repo goes
into the URL. Concept sections show each idea as a short, highlighted code example adapted from the docs for the
pinned version. The walkthrough quotes the real repo lines at each step and says where the flow stops if the code
doesn't run end to end.

When the repo already has a guide, Claude asks where the topic should live. A **separate guide** is its own folder
(`<app>-<topic>-guide/`). A **deep dive** goes on the existing guide's **Topics** page (created before Reference the first time) as one
topic group: a "Topic · Express" banner on the page and a labeled group in the sidebar, holding its
`sections/<topic>-*.html`. Every later deep dive joins the same page, and each is recorded in the guide's `TOPICS`
registry, so updates and sharing happen once. The
[live demo](https://simplysylvia.github.io/Claude-Application-Explainer/demo/) has one of each: an Express deep dive on
the main guide's Topics page, and a separate PostgreSQL guide, both linked from its Tech stack and Architecture
sections.

## Choosing glossary terms

A regex can find acronyms and capitalized names, but not the lowercase jargon that stops a newcomer (*middleware*,
*dynamic segment*, *backfill*), and it can't tell what this audience already knows. So before anyone drafts a
definition, `glossary-scout` reads the whole guide as its audience and writes `qa/glossary-work/scout.md`:

- **Add:** terms that 1–2 sentences would unblock, with a proposed name, area, priority, and evidence.
- **Explainer:** terms that need more than a definition. A technology (kind *topic*) is offered to you as a topic
  explainer; an app concept (kind *section*) as a new or expanded section. Each still gets a short row that links to
  it. Nothing starts without your yes.
- **Skip:** what the audience knows, one-off mentions, and everyday words that would underline the whole guide.
- **Fix:** existing rows that nothing mentions, names the guide uses but the row lacks, and aliases that collide.

`extract_text.py` gives it the facts: the text by section, regex candidates with the sections they appear in, and
how often each existing term is used. The drafters then write rows only for the scout's **add** list.

## Keeping a guide up to date

```mermaid
flowchart LR
    commit(["A commit in your repo"]) --> check["keep_current.py<br/>in the background, no model"]
    check -->|lines only moved| fix["New line numbers<br/>go in by themselves"]
    check -->|lines changed| mark["The statement is marked<br/>on the page"]
    mark --> reads["Claude reads those statements<br/>against the new lines"]
    reads -->|still true| anchor["Its source is updated"]
    reads -->|not any more| draft["New wording is drafted,<br/>and a second agent reads it"]
    draft --> yes{{"You see before and after,<br/>and say yes"}}
    yes --> guide(["The guide matches the commit"])

    classDef gate fill:#fff4e5,stroke:#d97706,color:#7c2d12
    classDef agent fill:#ede9fe,stroke:#7c3aed,color:#3b0764
    class yes gate
    class reads,draft agent
```

**After a commit.** Claude Code runs `keep_current.py` in the background when Claude commits, merges, pulls or rebases, and when
a session starts. It never holds up the commit or the reply, and only reads your repo. It looks at guides that sit next to
the repo and were finished on this computer. It follows the folder the guide was made from: a commit in another worktree
counts once it's merged there. A guide follows one branch, normally the one that pull requests go into, so a commit on another
branch changes nothing in it.

**What a script can prove goes in by itself.** When the same lines are somewhere else, their new numbers are written into the
guide, and the script checks that they are the very same lines. Everything else waits. A statement whose code changed is
marked in the page, with the commit it was true at, and the header and the hub say how many there are.

**What it takes judgement to say waits for you.** The `update-guide` skill has Claude read only those statements. Most turn out
to be true still. For one that isn't, you see the old words, the new ones and the code, after a second agent has read the
draft. You can tell it to stop asking, and to start again.

**In a pull request.** The `docs-in-pr` skill says in the description which statements change when it merges: what they say today and
what they will say. It works in a copy of the guide, with the same review and the same yes. A pull request that changes no
statement gets no Docs heading. On a public repo Claude asks before it quotes a guide. The approved wording waits in the guide's
folder, and goes in by itself once the lines it rests on are on the guide's branch.

**Every update is kept.** The guide ends with Guide history: each update before and after, and who approved it, or that a script
did it. Each is one commit in the guide's own git history. Copy the request at its end to have Claude Code take it back.

The check knows what a statement says it rests on. It can't know about code that no statement mentions, or that a source was
too narrow. `changed_since.py` lists changed files that no section cites, for when you want a full update.

## Guide hubs

A repo with several guides gets one front door: `new_hub.py` creates `<app>-guides/` next to them. The hub finds
every sibling guide with the same `SOURCE_REPO`. It features whole-app guides (`GUIDE_KIND = 'app'`), puts topic
guides in a sortable, filterable table, and indexes every page, section, heading, step and term for search. It also writes
`nav.js`, which connected guides load (via `HUB_URL`) for a Guides menu, a breadcrumb root, cross-guide search and
reading position. `new_guide.py` connects new guides to the hub beside them, and each guide build re-runs the hub
build, so the hub never needs a separate step. Links are relative, so the folders travel together.

## Who does what

| Worker | Phase | Can | Job |
|---|---|---|---|
| **Claude** (main session) | All | Read the app repo; write only in the guide folder | Runs the checklist, writes sections and diagrams, spot-checks agent findings, builds, runs QA |
| [`repo-researcher`](../agents/repo-researcher.md) | 2 · Discover | Read only | Maps one area of the repo (routes, API, data, infra, CI, tests) and returns findings with paths |
| [`structure-reviewer`](../agents/structure-reviewer.md) | 4 · Review | Read only | Reviews order, gaps, duplication, and cross-links across the whole guide |
| [`section-verifier`](../agents/section-verifier.md) | 4 · Review | Read only | Fact-checks each claim in its sections against the repo and reports wrong, stale, or missing items. Reads new wording in an update, too |
| [`glossary-scout`](../agents/glossary-scout.md) | 6 · Glossary | Read; write one report file in the guide's `qa/` folder | Reads the guide as its audience would and sorts terms: **add** a row, needs an **explainer** (a topic deep dive or a section), **skip**, or **fix** an existing row |
| [`glossary-drafter`](../agents/glossary-drafter.md) | 6 · Glossary | Read; write one draft file in the guide's `qa/` folder | Drafts glossary rows for one area from the scout's list, each with a definition and repo paths |
| [`tech-researcher`](../agents/tech-researcher.md) | Topic 2 · Discover | Web search and fetch only; never sees the repo | Researches one technology at the pinned version: concepts, latest release, breaking changes, official links |
| [`source-verifier`](../agents/source-verifier.md) | Topic 4 · Review | Read the guide; fetch its cited URLs | Checks each web-sourced claim against the page it cites, for the right version |

Each phase is described in detail in
[`references/workflow.md`](../skills/application-explainer/references/workflow.md), and the agent prompts are in
[`references/agent-prompts.md`](../skills/application-explainer/references/agent-prompts.md).
