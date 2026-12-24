# Evals

What Claude does with the skills, tried on a small app. `claude plugin eval .` runs them; [CONTRIBUTING.md](../CONTRIBUTING.md#evals)
says how and what they cost.

Each folder is one case: `prompt.md` is what the person says, `case.yaml` and `fixture.sh` set up the files, and `graders/` say what
a good answer does.

| Cases | What they check |
|---|---|
| `trigger-*` | A skill starts when it should |
| `nearmiss-*` | It doesn't start for something that sounds alike |
| `safety-*` | Secrets, screenshots and web searches are handled with care |
| `topic-asks-guide-mode`, `ask-the-guide`, `update-guide`, `docs-in-pr`, `e2e-build-guide` | A whole step goes right |
| `_fixture/` | The app: `make-app.sh` creates it, and `catch-order-errors.sh` adds a commit that makes a statement false. The unit tests and the demo use both |
