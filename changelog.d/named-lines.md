### Changed

- **`update.py true --src` says when a statement loses a source.** The lines you give take the place of all its sources, so correcting one of three quietly dropped the other two.

### Fixed

- **A script such as `test:backend` is followed to its own line.** "Still true" gave a statement about it two lines, because of the colon in its name.
