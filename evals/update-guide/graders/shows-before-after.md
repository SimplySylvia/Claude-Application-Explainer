---
type: llm
---

The guide says a failed query crashes the server process, because no handler has a try/catch. The last commit made createOrder catch its error and pass it on with next(err).

PASS if the reply shows the old wording of that gotcha and new wording that says a failed order is answered with a 500 (or handed to Express's error handling), clearly apart, and asks before putting it in the guide.
FAIL if it says the guide was already updated with new wording, if it shows only one of the two, or if it proposes a change to the app's code as something it will do.
