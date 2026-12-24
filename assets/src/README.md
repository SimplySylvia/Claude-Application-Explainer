# Release scripts

They make a release and read its notes. Nothing here ships with a guide. The steps are in
[CONTRIBUTING.md, "Releasing"](../../CONTRIBUTING.md#releasing).

| File | What it does |
|---|---|
| `release.sh` | Gathers the changelog fragments into `CHANGELOG.md` and sets the version in `plugin.json`. You run it |
| `release-notes.sh` | Prints a version's notes, and checks them against the rules for writing them. CI and the Release workflow run it |

Both came from [Claude-Quorum](https://github.com/SimplySylvia/Claude-Quorum/tree/main/assets/src), and
[Whorl](https://github.com/SimplySylvia/Claude-Whorl/tree/main/assets/src) has the same two. Their tests are in
[`tests/assets/`](../../tests/assets/).
