### Changed

- **The check after a commit is faster in a big repo.** On a guide with 160 statements, a check that took almost 5 seconds takes less than 1. It asks git about all files at once now, not about each in turn.

### Fixed

- **An update shows the lines a statement is about, and no others.** When code grew, its source could run on into the next function, or stop at the opening bracket and miss what had changed. "Still true" then kept those lines.
