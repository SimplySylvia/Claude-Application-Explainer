"""Diagrams placed with <div class="diagram" data-diagram="NAME"></div> in a section."""
from diagram import Diagram, diagram, mid


@diagram('arch')
def arch():
    d = Diagram('arch', 1100, 380, rows=True)
    d.zone(15, 20, 246, 344, 'USERS & CLIENTS')
    d.zone(279, 20, 524, 344, 'PLATFORM')
    d.zone(821, 20, 264, 344, 'DELIVERY')
    web = d.node('web', 29, 50, 216, 'client', 'monitor', 'Web client', ['React 18 · Vite 5', 'client/src'], src='package.json:10-11; client/src/')
    sso = d.node('sso', 29, 236, 216, 'edge', 'shield', 'SSO proxy', ['identifies staff', 'outside this repo'], src='server/auth.js:1-3')
    api = d.node('api', 326, 50, 194, 'run', 'server', 'API server', ['Node 20 · Express 4', 'server/index.js'], src='Dockerfile:1; package.json:10; server/index.js:6-12')
    db = d.node('db', 601, 50, 187, 'data', 'db', 'PostgreSQL', ['products · orders', 'DATABASE_URL'], src='server/db.js:1-2; server/routes/orders.js:6; server/routes/products.js:3')
    ci = d.node('ci', 836, 50, 235, 'ci', 'zap', 'GitHub Actions', ['lint · jest', 'deploy on main'], src='.github/workflows/ci.yml:2-17')
    img = d.node('img', 836, 236, 235, 'ci', 'package', 'Docker image', ['node:20-slim', 'Dockerfile'], src='Dockerfile:1-5')
    d.edge([mid(web, 'r'), mid(api, 'l')], 'sync', label='/api/*', at=(282, 106))
    d.edge([mid(api, 'r'), mid(db, 'l')], 'sync', label='SQL', at=(557, 106))
    d.edge([mid(sso, 'r'), (423, 292), mid(api, 'b')], 'sync', label='/api/admin')
    d.edge([mid(ci, 'b'), mid(img, 't')], 'async', label='build', at=(953, 194))
    return d, 'System architecture'


# ---- Express deep dive (sections/express-*.html)
@diagram('express-steps')
def express_steps():
    # POST /api/orders, numbered to match the steps in the guided walkthrough.
    d = Diagram('express-steps', 1100, 184, rows=True)
    d.zone(15, 20, 191, 152, 'CALLER')
    d.zone(224, 20, 653, 152, 'EXPRESS APP · SERVER/')
    d.zone(895, 20, 191, 152, 'DATA')
    c = d.node('c', 29, 46, 161, 'client', 'monitor', 'Client', ['fetch or curl', 'POST /api/orders'], num=1, src='none')
    j = d.node('j', 238, 46, 188, 'edge', 'filter', 'express.json()', ['parses the body', 'index.js:7'], num=2, src='server/index.js:7')
    r = d.node('r', 466, 46, 180, 'run', 'tree', 'Orders router', ['/api/orders', 'index.js:9'], num=3, src='server/index.js:9')
    h = d.node('h', 686, 46, 176, 'run', 'code', 'createOrder', ['validates, inserts', 'orders.js:4-8'], num=4, src='server/routes/orders.js:4-8')
    db = d.node('db', 909, 46, 161, 'data', 'db', 'PostgreSQL', ['db.query()', 'server/db.js'], num=5, src='server/db.js:1-2; server/routes/orders.js:6')
    d.edge([mid(c, 'r'), mid(j, 'l')], 'sync')
    d.edge([mid(j, 'r'), mid(r, 'l')], 'sync')
    d.edge([mid(r, 'r'), mid(h, 'l')], 'sync')
    d.edge([mid(h, 'r'), mid(db, 'l')], 'sync')
    return d, 'One order, from the client to the database'


@diagram('express-flow')
def express_flow():
    d = Diagram('express-flow', 1100, 400, rows=True)
    d.zone(15, 20, 191, 364, 'CALLER')
    d.zone(224, 20, 653, 364, 'EXPRESS APP · SERVER/')
    d.zone(895, 20, 191, 364, 'DATA')
    c = d.node('c', 29, 50, 161, 'client', 'monitor', 'Client', ['fetch or curl', '/api/*'], src='none')
    j = d.node('j', 238, 50, 180, 'edge', 'filter', 'express.json()', ['parses the body', 'index.js:7'], src='server/index.js:7')
    r = d.node('r', 466, 50, 172, 'run', 'tree', 'Orders router', ['/api/orders', 'index.js:9'], src='server/index.js:9')
    h = d.node('h', 686, 50, 176, 'run', 'code', 'createOrder', ['validates, inserts', 'orders.js:4-8'], src='server/routes/orders.js:4-8')
    db = d.node('db', 909, 50, 161, 'data', 'db', 'PostgreSQL', ['db.query()', 'server/db.js'], src='server/db.js:1-2; server/routes/orders.js:6')
    s = d.node('s', 466, 250, 172, 'edge', 'shield', 'requireStaff', ['/api/admin only', 'server/auth.js'], src='server/auth.js:2-3; server/index.js:10')
    a = d.node('a', 686, 250, 176, 'run', 'code', 'Admin router', ['POST /products', 'products.js:5-6'], src='server/routes/products.js:5-6')
    d.edge([mid(c, 'r'), mid(j, 'l')], 'sync')
    d.edge([mid(j, 'r'), mid(r, 'l')], 'sync')
    d.edge([mid(r, 'r'), mid(h, 'l')], 'sync')
    d.edge([mid(h, 'r'), mid(db, 'l')], 'sync')
    d.edge([mid(j, 'b'), (328, 306), mid(s, 'l')], 'sync', label='/api/admin', at=(328, 226))
    d.edge([mid(s, 'r'), mid(a, 'l')], 'sync')
    return d, 'How Shopfront handles an API request'
