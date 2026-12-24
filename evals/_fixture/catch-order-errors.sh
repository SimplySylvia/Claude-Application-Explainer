#!/usr/bin/env bash
# One more commit in ./app: createOrder passes its errors on. It makes a gotcha in the demo guide false and moves other lines.
set -euo pipefail
python3 - <<'PY'
path = 'app/server/routes/orders.js'
text = open(path).read().replace('(req, res) {', '(req, res, next) {')
text = text.replace('  const { rows }', '  try {\n    const { rows }')
done = '  res.status(201).json({ id: rows[0].id });'
text = text.replace(done, '  ' + done + '\n  } catch (err) {\n    next(err);\n  }')
open(path, 'w').write(text)
PY
git -C app -c commit.gpgsign=false -c user.name=t -c user.email=t@example.com commit -qam "Answer 500 when an order fails"
