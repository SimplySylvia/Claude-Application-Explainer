### Added

- **Every guide has Known problems and Making a change.** The problems Claude finds while reading go on a page of their own and in the receipt, not only in the outline. The second section says where common changes go and how to hand one in.
- **A statement can say it was tried.** `data-ran` keeps what happened when the code was run, beside the lines that ran, and the Source panel shows it. When those lines change it no longer counts, until someone runs it again.
- **Line numbers that point at the wrong lines stand out.** `ledger.py` marks a statement that names something its lines don't have but the rest of the file does, and lines with nothing on them. `ledger.py GUIDE --show <section>` prints each statement above its lines, for whoever checks it.

### Fixed

- **No more warning about a "Sources:" line** for a section whose statements already name their sources.
