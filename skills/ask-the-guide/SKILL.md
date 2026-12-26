---
name: ask-the-guide
description: Answers a question about how this app works from the guide that application-explainer built for it, checking that the lines each statement rests on haven't changed. Use when someone asks how, where or why something happens in an app that has a guide next to its repo (a sibling folder with guide_config.py and statements.json), or says "ask the guide". Not for making or updating a guide, for questions about a file or function they've already named, or when there's no guide.
---

# Ask the guide

A guide holds statements that were checked against the code, each with the lines it rests on. Look there first, and go to the code for the rest.

`AE_DIR` is `${CLAUDE_PLUGIN_ROOT}/skills/application-explainer` (outside the plugin: the `application-explainer` folder next to this one).

1. **Look in the guide,** with the two to five words that matter most in the question:
   ```bash
   python3 AE_DIR/scripts/upkeep/check_statements.py <repo or guide> --about "empty cart order"
   ```
   Given a repo, it finds the guides next to it. It lists the closest statements, whether their lines are still the same, and which page they're on. If it finds no guide, answer from the code as you normally would, and leave the guide out of it.
2. **Use a statement only as its mark allows:**
   - `✓ True` or `↻ Moved`: use it. For a moved one, give the new lines. If it says `tried:`, say that it was run, not only read.
   - `◆ To read again`: read those lines in the repo now, and answer from what they say. If the guide is wrong, say so in one line.
   - `· Someone said so`: use it, and say who said it. `· From the web`: use it, with the link.
3. **Answer first, in a sentence or two.** Then the line it rests on, quoted if it's short, as `path:line`. Then where to keep reading: the guide's page and section, with a link to the file.
4. **If the guide doesn't cover it,** or the script says that no statement is about one of the words, say so for that part, and look in the code. When the answer is that something isn't there, say what you searched. That answer is your own reading until it's in the guide, so say it isn't checked, and offer once: "Add it to the guide?"
5. **On a yes,** write the statement into the section it belongs in, with its source (`AE_DIR/references/authoring.md`, "Sources"). Run `ledger.py`, build, have a `section-verifier` read the section, record it with `progress.py GUIDE checked <section>`, run `qa_check.py`, and commit the guide. That's the only thing this skill writes, and never in the app's repo.

Don't read the whole guide to answer one question, and don't paste the script's output: it's for you.
