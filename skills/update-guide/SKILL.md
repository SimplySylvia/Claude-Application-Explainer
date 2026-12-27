---
name: update-guide
description: Brings a guide that application-explainer or topic-explainer built up to date with the code. Reads again the statements that commits left behind, drafts new wording, and shows it before and after with the code behind it. Use when someone says "update the guide", "is the guide still right?" or "show me the update", after the background check says statements have to be read again, when they answer an update that was shown, or when they want an update taken back. Not for making a new guide, adding a topic, or answering a question from one.
---

# Update a guide

A script finds the statements that a commit may have broken and fixes the places of code that only moved, also to another file. You read the rest again. The user decides what the guide says.

`AE_DIR` is `${CLAUDE_PLUGIN_ROOT}/skills/application-explainer` (outside the plugin: the `application-explainer` folder next to this one). `GUIDE` is the guide's folder, usually next to the repo.

**The rules**

- The app's repo is read-only. You write in the guide's folder, and only through `update.py`, except where a step below says otherwise.
- New wording goes in after the user has seen it before and after, and said yes. Line numbers don't need that: a script proves them.
- "The code changed" doesn't mean "the statement is wrong". Most are still true. Read the lines before you decide.
- Say what `update.py` counts. Don't count yourself.
- One command in each call, with full paths in place of the names used here: no `&&`, `;`, `|` or loop, and no `cd` in front. That goes for looking around in the code too, where the Read and Grep tools do more than a chain of `cat` and `find`. Claude Code asks about chained commands and shell variables more often, and nobody may be there to answer.

## Steps

1. **Bring it up to the current commit.** Usually the background check has done this already, and it's quick when there's nothing to do:
   ```bash
   python3 AE_DIR/scripts/upkeep/keep_current.py GUIDE
   ```
   If it says another branch than the guide's is checked out, the guide has nothing to catch up with yet: the `docs-in-pr` skill is for that. If it says the guide has no `statements.json`, it's from before 1.9: see [An older guide](#an-older-guide).
2. **List what is behind,** with the code then and now. After the statements it lists problems on the receipt whose code changed, and headings that name a file that is gone. When there is a lot, it writes a file for each section and lists those:
   ```bash
   python3 AE_DIR/scripts/upkeep/update.py GUIDE
   ```
3. **Read each statement against the code now.** With more than about ten, share them out between `section-verifier` agents, a section or two each. Give each agent the path of its section's file when there is one. Start with what the changed words say: most changes near a statement have nothing to do with it. For each one:
   - **Still true:** `update.py GUIDE true <id> …`. The script moves its source to the lines that took the old ones' place, and names them: look at them. That can be in another file, when most of the code went there and was changed on the way. It refuses when little of the old code is left, or when a line the statement is about went somewhere else. If the lines it names aren't the right ones, give them with `--src "path:lines; other:lines"`, one id at a time. It takes the place of all the statement's sources, so name every one. When the list says `!` that a source changed before and the statement stayed true, the source is probably wider than the statement: give it only the lines that would have to change for it to become false. A statement that counts or lists, such as "three routers" or "every route", also becomes false when something is added: give it one unbroken range, from the line before the first to the line after the last, or leave the source as it is. If a search it relied on finds something now, but the statement holds, give a better search with `--absent`. An earlier "tried by running it" was of the old code, so it comes off, unless you ran it again and say what happened with `--ran`.
   - **Not true any more:** run `update.py GUIDE wrong <id> …` straight away, so the page says so while you write. Then draft it.
   - **Still true, but it now leaves out something a reader needs:** draft it. That's a rewording like any other.
4. **Draft** the fewest words that make it true again, in the guide's voice (`AE_DIR/references/authoring.md`). It is also read alone, in a table without the lines around it, so name the thing instead of "the first half" or "this". Write the whole element, with its own source, and hand it over:
   ```bash
   python3 AE_DIR/scripts/upkeep/update.py GUIDE draft <id> - <<'HTML'
   <li data-src="server/routes/orders.js:6-11"><b>If the insert fails, the caller gets a 500.</b> …</li>
   HTML
   ```
   It refuses a source that isn't there. Code quotes are drafted by the script. When `show` says that one grew a lot, draft a shorter one yourself: the whole `<pre>`, with the part that still makes the point. When the words have quotes inside braces, such as JSON, write them to a file in `GUIDE/qa/` and give its path in place of `-`, or Claude Code may ask about the command. For a diagram box, the text is its title and then its lines, one on each, with `--src`. Use `drop <id>` when nothing should replace it.
5. **Have someone else read the drafts.** Give a `section-verifier` each draft and its source, not your reasons. Fix what it finds, in the sources as well as in the words, and draft again. A statement that something isn't there needs a `data-absent` search that would find it if someone adds it later. If you leave out something it asked for, say so when you show the update. Then `update.py GUIDE agreed <id> …`. Never agree with your own draft: if no agent can run, say so when you show the update.
   Ask it one more thing: does anything else in the guide contradict the new wording? Give it the whole `sections` folder. `show` lists the headings and table groups over the new wording: have it read those too.
6. **Show the update.** Run `update.py GUIDE show`. In the chat, give each change its section, then **Before** with its commit and **After** with its lines, clearly apart. A table with those two columns works where it renders. Put the code under it when it's short. Mention code quotes in one line, since their text is copied. When a heading that `show` lists doesn't fit the new wording, give it a before and after too. If someone found something in the code that's worth a look, name it in one line with its place. Then ask:

   **Put these in the guide?**
   1. **Yes, all of them (Recommended).** The guide will match `<commit>`
   2. **Change the wording.** Tell me what to say instead
   3. **Yes, and stop asking for ones like this.** Rewordings go in by themselves after a second agent agrees. You see them in the guide's history and can undo any of them

   The third is never first and never recommended. Offer it only from the second update on.
7. **On a yes,** `update.py GUIDE apply --title "…"`, or with the ids they said yes to. The title is what changed in the app, in a few words, such as "Order errors go to Express". The guide's history shows it. On the third answer, `update.py GUIDE stop-asking` first, then `apply`. "Ask me again" is `ask-again`. If they had already said to stop asking, skip steps 6 and 7: run `apply --by-rule`, and say in one line what changed.
8. **Follow up by hand,** in the guide's files, once the yes is there. In `outline.json`, take a problem that is fixed out of `look`. If it's still there, give it its lines now and take off `changed`. Change the headings they said yes to, and those that name a file that is gone. Then run `ledger.py GUIDE` and `python3 GUIDE/build/build.py`, and, once the second reader has seen those sections, `progress.py GUIDE checked <section> …`.
9. **Test the page:** `python3 AE_DIR/scripts/checks/qa_check.py GUIDE/<name>.html`, then `python3 AE_DIR/scripts/checks/progress.py GUIDE receipt`. Commit the guide if anything is left.
10. **Finish** with one or two sentences: what changed, how many sources you made smaller, and the commit the guide matches now. If reading the code turned up something worth a look in it, name it with its line, and leave it alone.

## What the check can't see

- **New things.** It knows about statements that exist. `python3 AE_DIR/scripts/upkeep/changed_since.py GUIDE --since <commit>` lists changed files that no section cites. When someone asks for a full update, run it from the commit the guide had before, and offer a section for anything big.
- **Technology docs.** The same script says `DOCS STALE` when a topic's official docs were last read more than 90 days ago. The topic-explainer skill says how to refresh them.
- **Whether a heading still fits.** It lists the headings and table groups over wording that changes, and those that name a file that is gone. You read them.
- **A source that was too narrow.** If you find a statement that is wrong and wasn't marked, run `update.py GUIDE wrong <id>` on it and draft it like the rest, with the lines that would have caught it. `check_statements.py GUIDE --json` has every id.

## Undoing an update

The guide's page ends with **Guide history**: each update before and after, and who approved it. When someone wants one back, they may paste its words from there, with the entry's id.

```bash
python3 AE_DIR/scripts/upkeep/undo.py GUIDE            # what can be taken back
python3 AE_DIR/scripts/upkeep/undo.py GUIDE <entry>    # take that one back
```

The old wording comes back, and is marked behind if the code no longer supports it. Say how many the script counts, and offer to reword them. If it says the wording was changed again since, show them the later update first.

## Turning the check off

It runs in the background after a commit, and when a session starts, for guides that were finished on this computer and sit next to the repo. `git -C GUIDE config engram.check false` turns it off for one guide, and `true` turns it on. It never blocks a commit or a reply, and never writes in the app's repo.

## An older guide

A guide from before 1.9 has no `statements.json`. If `PROGRESS.md` says it was never finished, finish it with the application-explainer skill instead. Otherwise do this once, before you change a word, while `SOURCE_COMMIT` is still the commit it was written from:

1. `progress.py GUIDE adopt`, unless it has a `progress.json`. Its sections then count as they are.
2. `update_engine.py GUIDE`, so the page can show sources and marks. It keeps the guide's own `tokens.css` and icons.
3. `ledger.py GUIDE --list`. Paths the guide cites become sources. It lists the statements without one, which the check can't watch. You can give them sources later, a section at a time (`authoring.md`, "Sources").
4. `python3 GUIDE/build/build.py`, then `qa_check.py` and `progress.py GUIDE receipt`, as in step 9. The receipt turns the check on. Commit the guide, then start at step 1.
