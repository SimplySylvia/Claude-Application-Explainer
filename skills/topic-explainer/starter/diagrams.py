"""Diagrams placed with <div class="diagram" data-diagram="NAME"></div> in a section.

Coordinates are in SVG units (canvas width at most 1100). Node categories: client, edge, run, data, ext, ci.
Icons: keys of ICON_FILES in build/page/icons.py. Edges must be horizontal/vertical segments.
The build prints geometry warnings (overlaps, labels on nodes, overflowing text): fix them all.
"""
from diagram import Diagram, diagram, mid


@diagram('__T__flow')
def __TFN__flow():
    # One real flow through __TOPIC__ in __APP__, numbered to match the steps in the guided walkthrough.
    d = Diagram('__T__flow', 1100, 152, rows=True)
    d.zone(15, 20, 257, 120, 'CALLER')
    d.zone(290, 20, 513, 120, 'APP CODE')
    d.zone(821, 20, 264, 120, 'DOWNSTREAM')
    a = d.node('a', 29, 46, 227, 'client', 'monitor', 'Entry point', ['TODO: file or component'], num=1)
    b = d.node('b', 304, 46, 224, 'run', 'server', 'TODO: layer', ['TODO: file'], num=2)
    c = d.node('c', 576, 46, 213, 'run', 'code', 'TODO: handler', ['TODO: file'], num=3)
    e = d.node('e', 836, 46, 235, 'data', 'db', 'TODO: data source', ['TODO: what it reads'], num=4)
    d.edge([mid(a, 'r'), mid(b, 'l')], 'sync')
    d.edge([mid(b, 'r'), mid(c, 'l')], 'sync')
    d.edge([mid(c, 'r'), mid(e, 'l')], 'sync')
    return d, '__TOPIC__ request flow'
