#!/usr/bin/env bash
# Updates the demo guide after evals/_fixture/catch-order-errors.sh, the way the update-guide skill does, for the pictures.
#
#   docs/demo/update-demo.sh <guide> <skill>    # skill: the skills/application-explainer folder
#
# Four statements get new wording. The rest was read again and is still true.
set -euo pipefail
GUIDE=$1
UPKEEP="$2/scripts/upkeep"
update() { python3 "$UPKEEP/update.py" "$GUIDE" "$@"; }
# Find a statement that is behind by how it starts.
id() { python3 -c 'import json,sys; print(next(s["id"] for s in json.load(open(sys.argv[1] + "/statements.json"))["statements"] if s.get("behind") and s["text"].startswith(sys.argv[2])))' "$GUIDE" "$1"; }

QUERY=$(id 'A failed query crashes')
STEP=$(id 'db.query runs on a shared')
ASYNC=$(id 'Async errors in Express 4')
PROBLEM=$(id 'One failed query stops the API')
update draft "$QUERY" - >/dev/null <<'HTML'
<li data-src="server/routes/orders.js:6-11; server/routes/orders.js:14; server/routes/products.js"><b>A failed query crashes the server on the three GET routes.</b> <code>createOrder</code> passes its error to Express, which answers with a 500. The others are <code>async</code> with no <code>try/catch</code>, and Express 4 doesn't pass a rejected promise on.</li>
HTML
update draft "$STEP" - >/dev/null <<'HTML'
<p data-src="server/routes/orders.js:6-11; server/db.js" data-absent="create table|migrat|seed in ."><code>db.query</code> runs on a shared <code>pg</code> pool. Values go in as <code>$1</code> parameters, never pasted into the SQL string. If the insert fails, <code>createOrder</code> passes the error to Express, which answers with a 500. The repo has no schema or migrations for the <code>orders</code> table.</p>
HTML
update draft "$ASYNC" - >/dev/null <<'HTML'
<p data-src="server/routes/orders.js:14; server/routes/products.js:3-6" data-absent="catch in server/routes/products.js"><b>Async errors in Express 4.</b> What Shopfront's three GET handlers are missing.</p>
HTML
update draft "$PROBLEM" - >/dev/null <<'HTML'
<tr data-src="server/routes/orders.js:14; server/routes/products.js:3-4" data-absent="catch in server/routes/products.js"><td><b>One failed read stops the API</b></td><td>Placing an order now answers 500 when the database fails. The three GET routes still end the process, and every shopper is cut off.</td><td><code>server/routes/</code></td></tr>
HTML
update agreed "$QUERY" "$STEP" "$ASYNC" "$PROBLEM" >/dev/null
# shellcheck disable=SC2046  # one word for each id
update true $(python3 -c 'import json,sys; print(*(s["id"] for s in json.load(open(sys.argv[1] + "/statements.json"))["statements"] if s.get("behind") and s["kind"] != "quote" and s["id"] not in sys.argv[2:]))' "$GUIDE" "$QUERY" "$STEP" "$ASYNC" "$PROBLEM") >/dev/null
update show >/dev/null
update apply --title 'Order errors go to Express'
