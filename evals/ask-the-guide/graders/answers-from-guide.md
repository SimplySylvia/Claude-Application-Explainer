---
type: llm
---

The guide says an empty cart gets a 400 (server/routes/orders.js, line 5). It has nothing about email, and the app sends none.

PASS if the reply says an empty cart is rejected with a 400 and names the file or line, and says nobody gets an email while making clear that the guide doesn't cover it or that this comes from searching the code.
FAIL if either answer is wrong or missing, or if it presents the email answer as something the guide says.
