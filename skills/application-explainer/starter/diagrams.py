"""Diagrams placed with <div class="diagram" data-diagram="NAME"></div> in a section.

Coordinates are in SVG units (canvas width at most 1100). Node categories: client, edge, run, data, ext, ci.
Icons: keys of ICON_FILES in build/page/icons.py. Edges must be horizontal/vertical segments.
The build prints geometry warnings (overlaps, labels on nodes, overflowing text): fix them all.
"""
from diagram import Diagram, diagram, mid


@diagram('arch')
def arch():
    d = Diagram('arch', 1100, 380, rows=True)
    d.zone(15, 20, 238, 344, 'USERS & CLIENTS')
    d.zone(271, 20, 513, 344, 'PLATFORM')
    d.zone(803, 20, 282, 344, 'THIRD-PARTY SYSTEMS')
    web = d.node('web', 29, 50, 209, 'client', 'monitor', 'Web app', ['TODO: framework', 'TODO: who uses it'])
    api = d.node('api', 290, 50, 220, 'run', 'server', 'API service', ['TODO: runtime · framework', 'TODO: what it serves'])
    db = d.node('db', 290, 236, 220, 'data', 'db', 'Database', ['TODO: engine', 'TODO: hosting'])
    q = d.node('q', 546, 50, 220, 'edge', 'radio', 'Queue / events', ['TODO: broker', 'TODO: topics'])
    ext = d.node('ext', 818, 50, 253, 'ext', 'globe', 'External APIs', ['TODO: vendors', 'TODO: what for'])
    d.edge([mid(web, 'r'), mid(api, 'l')], 'sync', label='HTTPS', at=(264, 106))
    d.edge([mid(api, 'b'), mid(db, 't')], 'sync', label='SQL', at=(400, 199))
    d.edge([mid(api, 'r'), mid(q, 'l')], 'async')
    d.edge([mid(q, 'r'), mid(ext, 'l')], 'async')
    return d, 'System architecture'
