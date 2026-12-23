# The application-explainer skill, and what the others share

`SKILL.md` is what Claude follows to make a guide. The rest of this folder does the work, and the skills `topic-explainer`,
`ask-the-guide` and `update-guide` use it too. It's one folder so that the skill also works when it's copied out of the plugin.

| Folder | What's in it |
|---|---|
| [`scripts/`](scripts/) | Commands that the skills run: start a guide, check it, keep it up with the code |
| [`engine/`](engine/) | Builds a guide's page. Each guide gets its own copy as `build/` |
| [`hub/`](hub/) | Builds the page that links several guides |
| [`references/`](references/) | What Claude reads for one step, such as how to write a section |
| `starter/` | The files a new guide starts from. A topic guide's are in `../topic-explainer/starter/` |
| `apps-script/` | `Code.gs`, which serves a guide inside a Google Workspace. [`sharing.md`](references/sharing.md) says how |

**How they depend on each other.** The engine and the hub import nothing from `scripts/`, because they run inside a guide's folder
without the plugin. The scripts may import from the engine.
