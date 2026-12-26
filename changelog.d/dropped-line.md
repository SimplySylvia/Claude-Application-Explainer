### Fixed

- **"Still true" doesn't lose the line that matters.** When dependencies were sorted again, "the app uses Next.js" could end up on lines without `next`. `update.py true` now follows a single line by its name, and asks for the right lines when the one a statement is about went somewhere else.
- **Lines that turn out to be wrong can be corrected afterwards.** `update.py <guide> true <id> --src "…"` also works once a statement isn't behind any more.
- **On Windows, the check commits its own changes to the guide** when git checks files out with Windows line endings. It took a file that differed only in those for someone's unfinished work.
