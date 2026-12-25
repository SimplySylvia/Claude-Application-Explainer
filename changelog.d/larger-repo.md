### Changed

- **A list of what to read again that you can read.** `update.py` shows only the lines that changed and a few around them, where it used to print all of them twice. It says so when only the spacing or line breaks changed, and it names the files that a folder gained or lost.
- **A long list goes in files.** On a large repo the list could be longer than Claude Code prints, so its end was cut off without a word. Now each section gets a file of its own in the guide's `qa/to-read/` folder, which a second reader can open.
- **A code quote that would grow a lot is pointed out,** so a short example doesn't turn into a long one after an update.

### Fixed

- **A repo with a `TODO.md` can finish its guide.** A source or a sentence that named the file counted as a part of the guide still to write.
