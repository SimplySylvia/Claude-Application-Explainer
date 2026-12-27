---
name: docs-in-pr
description: Adds a Docs section to a pull request description that says which statements in the app's guide change when it merges, before and after. Use when you open or update a pull request in a repo that has a guide next to it (a sibling folder with guide_config.py and statements.json), when the background check says a branch leaves statements to read again, or when someone asks what a branch or pull request changes in the docs or the guide. Not when there's no guide, and not for bringing a guide up to date with code that is merged (that's update-guide).
---

# Docs in a pull request

A reviewer who knows the code can catch a wrong sentence here, before anyone reads it in the guide. The section lists statements, not files. A pull request that changes no statement doesn't mention the guide.

`AE_DIR` is `${CLAUDE_PLUGIN_ROOT}/skills/application-explainer` (outside the plugin: the `application-explainer` folder next to this one). `GUIDE` is the guide's folder. If there's no guide, or it has no `statements.json`, open the pull request as you normally would and leave this out.

**The rules**

- The guide itself doesn't change until the pull request is merged. You work in a copy that the script makes.
- The words go in the description, not in a comment.
- **A guide is private.** Never quote it on a public repo without a yes for that.
- One command in each call, with full paths in place of the names used here: no `&&`, `;`, `|` or loop, and no `cd` in front. That goes for looking around in the code too, where the Read and Grep tools do more than a chain of `cat` and `find`. Claude Code asks about chained commands and shell variables more often, and nobody may be there to answer.
- Don't hold a pull request up. If the user wants it open now, open it without the section and add it after.

## Steps

1. **Commit first,** with the branch checked out. Then see what it changes:
   ```bash
   python3 AE_DIR/scripts/upkeep/pr_docs.py GUIDE start
   ```
   Add `--base <branch>` when the pull request goes into another branch than the guide follows. If it says to leave Docs out, do that, and stop here. Otherwise it names a `COPY` of the guide and the statements to read again.
2. **Read them against the branch,** as steps 2 to 5 of the `update-guide` skill say (`../update-guide/SKILL.md`), with `COPY` in place of `GUIDE`. Leave alone the ones it says didn't match before this branch. When the second reader finds another statement that this branch makes wrong, run `update.py COPY wrong <id>` on it and draft it like the rest.
3. **Know who can read the repo.** If the user hasn't said, run `gh repo view --json visibility`, or ask. `HOW` is what the next steps use:
   - Private or internal: `--private`.
   - Public: ask first. **This repo is public, and the section would quote your guide. Put it in?**
     1. **Only say how many statements change (Recommended).** Nothing from the guide is shown: `--counts`
     2. **Quote them.** Anyone can read those sentences: `--said-yes`
     3. **Leave Docs out.** Use `--counts` anyway, so the wording waits for the merge, and don't use what it prints
   - You can't tell: treat it as public.
4. **Show the new wording and ask.** Run `update.py COPY show` first: nothing can go in before it, and it also lists the headings over the new wording. Then ask as step 6 there says, with this question: **Say this in the guide once the pull request is merged?** If you're writing the description too, show it whole, with the section at its end, so they see what they say yes to:
   ```bash
   python3 AE_DIR/scripts/upkeep/pr_docs.py GUIDE text HOW --draft
   ```
   A heading that `show` lists and that won't fit isn't part of this: say so, and change it in the guide after the merge. When nothing needs new wording there is nothing to ask.
5. **On a yes,** `update.py COPY apply --title "…"`, where the title is what changed in the app. If they said to stop asking, use `--by-rule`. Then `pr_docs.py GUIDE text HOW`, without `--draft`: that also keeps the wording for the merge.
6. **Put what it prints at the end of the description,** as it is, with its two markers. If the description has those markers already, replace what's between them. If it prints nothing, take the old section out. Don't use a description with this section as a commit message.

## When the branch changes again

After a push, do the same from step 1. Wording that was approved stays, where the lines it rests on are still the same, so usually little is left to read.

## After the merge

The approved wording waits in the guide's folder. The next time Claude Code runs on the branch that the guide follows, and the merged code is there, it goes in by itself, and Guide history says who approved it and in which pull request's branch. It doesn't matter whether it was merged, squashed or rebased. If the code was changed on the way, the statements it touches are marked to be read again instead. When the change also fixes a problem that the guide lists, Claude is told, and offers to take it off the list.

`pr_docs.py GUIDE drop` forgets the wording for a branch that won't be merged.

## Which branch a guide follows

The repo's default branch, as `origin` has it. `git -C GUIDE config engram.branch <name>` picks another. A repo without a remote has no pull requests, so its guide follows whatever is committed.
