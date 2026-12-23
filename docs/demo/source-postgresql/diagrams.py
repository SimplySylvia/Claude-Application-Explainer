"""Diagrams placed with <div class="diagram" data-diagram="NAME"></div> in a section."""
from diagram import Diagram, diagram, mid


@diagram('postgresql-flow')
def t_postgresql_flow():
    # Placing an order, from the database's side: numbered to match the PostgreSQL walkthrough.
    d = Diagram('postgresql-flow', 1200, 292, rows=True)
    d.zone(16, 20, 700, 256, 'API PROCESS · SERVER/')
    d.zone(736, 20, 448, 256, 'POSTGRESQL')
    h = d.node('h', 32, 50, 192, 'run', 'code', 'createOrder', ['orders.js:6'], num=1, src='server/routes/orders.js:6')
    p = d.node('p', 276, 50, 180, 'edge', 'layers', 'Pool', ['server/db.js'], num=2, src='server/db.js:1-2')
    c = d.node('c', 508, 50, 192, 'edge', 'link', 'Client', ['one connection'], num=3, src='none')
    q = d.node('q', 752, 50, 260, 'data', 'db', 'INSERT … RETURNING', ['orders table'], num=4, src='server/routes/orders.js:6')
    r = d.node('r', 276, 180, 424, 'run', 'table', 'Result', ['rows[0].id → 201 { id }'], num=5, src='server/routes/orders.js:6-7')
    d.edge([mid(h, 'r'), mid(p, 'l')], 'sync')
    d.edge([mid(p, 'r'), mid(c, 'l')], 'sync')
    d.edge([mid(c, 'r'), mid(q, 'l')], 'sync')
    d.edge([mid(q, 'b'), (882, 220), mid(r, 'r')], 'async', label='rows', at=(882, 172))
    return d, 'How a query travels from a handler to PostgreSQL and back'
