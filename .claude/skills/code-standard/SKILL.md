---
name: code-standard
description: How code in this repo is organised and documented. Use before you add, move, rename, split or change any Python, JavaScript or CSS here, and before you review a change to it. Covers which folder a file goes in, the README each code folder keeps, and doc comments in NumPy's docstring layout.
---

# How code in this repo is organised and documented

`CONTRIBUTING.md`, "How code is written", is the standard. These are the steps that keep a change to it. It's the same standard as
Whorl's.

## Before you write

1. Read the README of the folder you are about to change. It says what each file holds and how they work together.
2. Choose the folder by the job the code does, not by what calls it. `skills/application-explainer/README.md` lists the big ones, and
   the READMEs in `scripts/` and `engine/` the jobs inside them.
3. Look for a file that already does this job, and add to it. Start a new file for a new job, and a new folder only when several
   files share a job that no folder has.
4. Keep the direction of imports:
   - `engine/` and `hub/` never import from `scripts/`: they run inside a guide's folder, without the plugin.
   - In the engine, `page/assets.py` and `page/icons.py` import nothing from other folders, because the hub uses them too.
   - `scripts/shared/` imports from no other folder of scripts. A script in `scripts/` that imports from another folder starts with
     the line that puts `scripts/` on Python's path. Copy it from a script that has it.
5. `engine/build.py`, `engine/diagram.py` and the names in it are used by every guide that was ever made. Don't move or rename them.

## While you write

- **One job for each function.** When one needs comments to mark its parts, or passes about 60 lines, split it into functions named for
  those parts. Data tables may be longer.
- **Every file opens with a comment that says what it holds.** Every function and class has a doc comment, and so does a constant whose
  name doesn't say it all.
- **Python** uses a docstring, **JavaScript and TypeScript** a `/** */` comment, and both use NumPy's layout. Don't use `@param` or
  `@returns`.

```js
/**
 * Find a term's card.
 *
 * Parameters
 * ----------
 * id : string
 *     The term's id.
 *
 * Returns
 * -------
 * Element or null
 *     The card, or null when the term has none.
 */
```

- Leave out a section that has nothing in it. One line is enough for a function that takes and returns nothing:
  `/** Save which sections are folded. */`
- Say what a caller can't see from the name: units, what None or null means, what is changed in place. Put why it works this way under
  `Notes`.
- When you change what a function takes or returns, change its doc comment in the same edit.
- A test function needs only a name that says what it checks. A helper in a test file is documented like any other function. A function of
  a few lines inside another one needs no doc comment: mark it `# numpydoc ignore=GL08`.

## Before you finish

1. **READMEs.** If you added, moved, renamed or removed a file, or changed its job, update its folder's README. A new folder gets a
   `README.md` with a table of its files and how they work together, and a row in the README of the folder above it.
2. **The other places that name files.** The skills call scripts by path: search for the old path in `skills/`, `hooks/`, `docs/`, `evals/`
   and `tests/`. A file that moves out of `engine/` also goes in `OLD_FILES` in `scripts/start/update_engine.py`, so that it leaves older
   guides. A file that joins the hub goes in `HUB_FILES` there.
3. **Run the checks**, and fix what they name:

   ```bash
   python3 -m numpydoc lint $(git ls-files -co --exclude-standard "*.py" ":!:*starter*" ":!:docs/demo/source*")   # pip install numpydoc
   python3 tests/test_code_docs.py
   ```

   They compare names and files, not meaning. Read each doc comment you touched once more and check that it is still true.
4. After a change in `engine/` or `hub/`, run `docs/demo/make-demo.sh --no-screenshots` and commit `docs/demo/` with it.
