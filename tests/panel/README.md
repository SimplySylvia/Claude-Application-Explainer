# tests/panel

Tests of the panel and the band in [`hooks/panel`](../../hooks/panel/). They run inside Claude Code's own test runner: `claude plugin test .` from the repo's root. CI runs them on every pull request.

| File | What it tests |
|---|---|
| `panel.test.tsx` | What each stage says, how the status file is found and read, and that the band and panel appear |
