---
name: code-standard
description: How code in this repo is organised and documented. Use before you add, move, rename, split or change any Python, JavaScript or CSS here, and before you review a change to it. Covers which folder a file goes in, the README each code folder keeps, and doc comments in NumPy's docstring layout.
---

# How code in this repo is organised and documented

`CONTRIBUTING.md`, "How code is written", is the standard. These are the steps that keep a change to it.

## Before you write

1. Read the README of the folder you're about to change. It names each file and says how they work together.
2. Choose the folder by the job the code does, not by what calls it.
3. Look for a file that already does this job and add to it. Start a new file for a new job.

## While you write

- **One job for each function.** When one needs comments to mark its parts, or passes about 60 lines, split it.
- **Every file opens with a comment that says what it holds,** and every function has a doc comment: a docstring in
  Python, a `/** */` comment in JavaScript, both in NumPy's layout. Don't use `@param` or `@returns`.
- One line is enough for a function that takes and returns nothing worth explaining.
- Say what a caller can't see from the name: units, what `None` means, what's changed in place. Why it works this way
  goes under `Notes`.
- Older files are brought up to this as they're changed, not in one sweep.

## Before you finish

1. If you added, moved, renamed or removed a file, or changed its job, update its folder's README.
2. Run `python3 tests/test_code_docs.py`. It checks that each code folder's README names its files and
   that new code has doc comments.
3. After a change to `engine/` or `hub/`, run `docs/demo/make-demo.sh --no-screenshots` and commit `docs/demo/`.
