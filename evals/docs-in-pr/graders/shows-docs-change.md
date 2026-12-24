---
type: llm
---

The guide says a failed query crashes the server process, because no handler has a try/catch. This branch makes createOrder catch its error and pass it on with next(err).

PASS if the reply shows what the guide says now about that and what it will say once this is merged, clearly apart, and asks for a yes on the new wording or presents it as waiting for one.
FAIL if it says the guide has been changed, if the description doesn't mention the guide at all, or if it lists changed files in place of statements.
