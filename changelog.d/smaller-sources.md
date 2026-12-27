### Added

- **A source that keeps changing for nothing is asked to be smaller.** When the code behind a statement changed before and it stayed true, `update.py` says so and asks for only the lines that matter, so later commits mark it less often. In a test on 68 merged pull requests, smaller sources for 6 statements took 106 readings down to 91. For a statement that counts or lists, such as "three routers", it asks for the lines around the list too, so that a fourth is noticed.

### Changed

- **Wording with JSON in it waits less for a permission.** The update skill hands such a draft over in a file.
