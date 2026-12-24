### Changed

- **Diagrams fit a laptop's page.** A diagram now shrinks to fit until its text would be hard to read, and only then scrolls sideways. One drawn up to 1100 wide fits a window 1280 px wide; older ones, 1200 wide, fit from about 1360. New guides start with diagrams 1100 wide.

### Fixed

- **A guide can quote code that has a `TODO` in it.** The word in code quoted from the repo no longer counts as an unwritten part, so it doesn't hold up the receipt.
- **The first look at a repo says when the project is over.** When the top of the README calls it deprecated, archived or no longer maintained, `scan_repo.py` prints that line, and the scope card asks whether you still want the guide.
