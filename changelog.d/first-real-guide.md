### Changed

- **Diagrams fit a laptop's page.** A diagram now shrinks to fit until its text would be hard to read, and only then scrolls sideways. One drawn up to 1100 wide fits a window 1280 px wide; older ones, 1200 wide, fit from about 1360. New guides start with diagrams 1100 wide.
- **Diagrams no longer grow on a wide screen.** They stop at the size they were drawn, so their text stays smaller than the page's.
- **The button that shows a statement's source says so.** It now reads "Source", touches what it belongs to, and waits a moment before it leaves, so the pointer can reach it.

### Fixed

- **A guide can quote code that has a `TODO` in it.** The word in code quoted from the repo no longer counts as an unwritten part, so it doesn't hold up the receipt.
- **The first look at a repo says when the project is over.** When the top of the README calls it deprecated, archived or no longer maintained, `scan_repo.py` prints that line, and the scope card asks whether you still want the guide.
- **A guide works in a preview frame,** such as the one in the Claude app. Links between sections stay in the guide, and moving around no longer logs errors. `qa_check.py` tests this.
