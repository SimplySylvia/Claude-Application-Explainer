# Page scripts

Plain scripts that the build puts in the page. A guide can be read without any of them. `layout.js` runs first and shares
`window.guideDoc` with the rest.

| File | What it does |
|---|---|
| `theme.js` | Light and dark. Runs in the head, before anything is drawn |
| `layout.js` | Shows one part at a time, folds sections, fills the contents panel and follows the reader |
| `search.js` | Finds text, marks every match and steps through them |
| `walkthrough.js` | Previous and Next through numbered steps, lighting each in the diagram |
| `sources.js` | Shows what a statement rests on: its lines, its searches, what running it showed, or who said it |
| `history.js` | Shows one entry of the guide's history at a time, and copies the words that take one back |
| `glossary.js` | Links terms and shows their cards |
| `code.js` | Copy buttons on code blocks |
| `diagram-viewer.js` | Opens a diagram over the whole window, to pan and zoom |
| `shots-viewer.js` | Opens screenshots over the whole window |
