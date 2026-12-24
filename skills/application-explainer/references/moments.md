# What to say at each moment

The chat has to stand on its own: in a terminal and on a phone there's no panel. So the words come first, and the panel shows the same ones.

- **`progress.py` writes the counts.** Paste what it prints, without the `explainer-status:` line, which is for the panel. Don't add numbers of your own.
- **Every state has a mark and a word:** `✓` done, `●` under way, `○` waiting. It has to read the same in one colour.
- **What to do next is always the last line.**
- If Claude Code has a way to ask with choices (`AskUserQuestion`), ask with it. Otherwise number the choices and wait. The recommended choice comes first.
- If the panel is available, `/guide-progress` opens it. Don't mention it unless someone asks how to follow along.

## Scope

One line on what they'll get, then the card. Take the facts from `scan_repo.py`. When it prints **README says**, the project is deprecated or no longer maintained: read that part of the README, put it in the card's first line, and ask whether they still want the guide. The guide's overview opens with it too.

> I'll make a guide to Shopfront: one HTML file you can open, search and share. I read the repo first, so you only have one thing to confirm.

**Make the guide like this?** I never write in your repo. The guide gets a folder and a git history of its own.

1. **Yes, as set out here (Recommended).** New engineers · `../shopfront-guide/` · no screenshots, because the pages don't load real data yet
2. **Yes, and add screenshots.** I'll need the app running with made-up data
3. **Change something.** Say what: who it's for, where it goes, which topics

## Outline

> I've read everything I need. Here's the outline, with each part's questions, so you can tell whether it covers what a new engineer will ask.

Paste what `progress.py GUIDE outline` prints. Then:

**Write this outline?** I'll write, check and test it without stopping again.

1. **Write all 18 sections (Recommended)**
2. **Leave Express for later.** 10 sections. You can add a topic guide any time

The second choice is only there when one part is much bigger than the rest. Name it. "Change the outline" is always possible in their own words.

## While it's being written

After each part, paste what `progress.py GUIDE` prints. Nothing else needs saying unless something went wrong. Once, early on, add:

> You can close this and come back. Say "carry on with the guide", and I pick it up from its folder.

## Finished

Start with what to do with it: which page a reader should open first, and why.

> Your guide is ready. I'd start a new engineer on **Architecture**, then **Guided walkthrough**, which follows one order through the code.

Paste the receipt. It lists what is worth a look in their code: don't fix any of it unless they ask. Then offer at most three things, each on its own line, and start none of them without a yes:

- share it inside the company (`sharing.md`)
- a topic guide the glossary scout named
- a hub, if this repo now has two guides

## Something went wrong

Say what happened, what still works, and what you need. A receipt that says `✗ Not finished yet` is yours to fix, not the user's to read. Show it to them only when you can't fix it.
