"""Diagram builder: zones, nodes and orthogonal edges drawn as SVG, with geometry checks.

Use from diagrams.py:

    @diagram('arch')
    def arch():
        d = Diagram('arch', 1200, 600)
        d.zone(16, 20, 400, 500, 'CLIENTS')
        a = d.node('web', 30, 80, 180, 'client', 'monitor', 'Web app', ['React', 'SPA'])
        ...
        d.edge([(210, 105), (260, 105)], 'sync', label='HTTPS')
        return d, 'System architecture'   # (diagram, aria label)

Run the build and fix every warning it prints (overlaps, labels crossing nodes, overflow). Each diagram is also written
as a list, one box under the other, which phones show instead.
"""
import html

from page.icons import ICONS
from evidence.statements import make_id

REGISTRY = {}

# Node categories: colour, legend label and legend icon.
CATS = {
    'client': ('purple', 'Client / UI', 'monitor'),
    'edge': ('blue', 'Edge & messaging', 'hub'),
    'run': ('teal', 'Compute & app code', 'server'),
    'data': ('orange', 'Data store', 'db'),
    'ext': ('pink', 'External / third-party', 'globe'),
    'ci': ('yellow', 'Tooling & CI', 'terminal'),
}
# The parts every diagram on a page shares: the arrowhead, and a wash of light for each kind's colour.
DEFS = ('<svg width="0" height="0" style="position:absolute" aria-hidden="true"><defs>'
        '<marker id="arrow" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="8" markerHeight="8" markerUnits="userSpaceOnUse" '
        'orient="auto-start-reverse"><path class="arrowhead" d="M3,1 L8,5 L3,9"/></marker>'
        + ''.join(f'<radialGradient id="wash-{color}" class="c-{color}" cx="0" cy="0" r="1"><stop class="wash-stop"/>'
                  '<stop class="wash-end" offset="1"/></radialGradient>' for color, _, _ in CATS.values())
        + '</defs></svg>')
READABLE = .78  # how far a diagram may shrink before it scrolls: its smallest names are about 9.4 px then
PORT = 4.5      # radius of the dot where an edge meets a box
CORNER = 10     # radius of an edge's bends


def diagram(name):
    """Register a function in diagrams.py as the builder of one diagram.

    Parameters
    ----------
    name : str
        The name sections place it by: ``<div class="diagram" data-diagram="name"></div>``.

    Returns
    -------
    callable
        A decorator that leaves the function as it is.
    """
    def wrap(fn):  # numpydoc ignore=GL08
        REGISTRY[name] = fn
        return fn
    return wrap


def esc(s):
    """Escape text for HTML and SVG content.

    Parameters
    ----------
    s : str
        Plain text.

    Returns
    -------
    str
        The text with ``&``, ``<`` and ``>`` escaped.
    """
    return html.escape(s, quote=False)


def tw(s, size, medium=False):
    """Estimate how wide a line of text is.

    Parameters
    ----------
    s : str
        The text.
    size : float
        Font size.
    medium : bool, optional
        True for the heavier weight, which is a little wider.

    Returns
    -------
    float
        The width, in the diagram's units.
    """
    return len(s) * size * (0.57 if medium else 0.535)


class Diagram:
    """One diagram: add zones, nodes and edges, then ``check()`` it and draw it with ``svg()`` and ``stack()``.

    Parameters
    ----------
    name : str
        The diagram's name.
    w, h : int
        Canvas size. A width near 1200 keeps the text at its normal size on a desktop.
    rows : bool, optional
        Give each line of a node its own inset row, in monospace. Suits lines that are facts such as versions, ports
        and file names. Rows are taller: a node is ``48 + 32 * lines`` high instead of ``46 + 16 * lines``.
    """

    def __init__(self, name, w, h, rows=False):
        self.name, self.w, self.h, self.rows = name, w, h, rows
        self.layers = {'zone': [], 'edge': [], 'node': [], 'label': []}
        self.nodes, self.zones, self.labels, self.edges = {}, [], [], []
        self.areas, self.details, self.lines = [], {}, []
        self.ids, self.sources, self.seen = {}, {}, {}
        self.cats, self.kinds = set(), set()
        self.warn = []

    def zone(self, x, y, w, h, label, right=False):
        """Draw a labelled region behind the nodes.

        Parameters
        ----------
        x, y, w, h : int
            Its rectangle.
        label : str
            Its name, in capitals.
        right : bool, optional
            Put the label at the right end of the top border.
        """
        self.layers['zone'].append(f'<rect class="zone" x="{x}" y="{y}" width="{w}" height="{h}" rx="16"/>')
        lw = tw(label, 10.5, True) + len(label) * 0.8 + 16
        px = x + w - 12 - lw if right else x + 12
        self.layers['label'].append(
            f'<rect class="zone-pill" x="{px:.0f}" y="{y - 9}" width="{lw:.0f}" height="18" rx="9"/>'
            f'<text class="zone-label" x="{px + 8:.0f}" y="{y + 4}">{esc(label)}</text>')
        self.zones.append((px, y - 9, lw, 18, label))
        self.areas.append((x, y, w, h, label))

    def node(self, nid, x, y, w, cat, icon, title, lines=(), num=None, h=None, src=''):
        """Draw a box.

        Parameters
        ----------
        nid : str
            An id for warnings.
        x, y, w : int
            Position and width.
        cat : str
            A key of ``CATS``: sets the colour.
        icon : str
            A key of ``ICONS``.
        title : str
            Its name.
        lines : sequence of str, optional
            Smaller lines under the title.
        num : int, optional
            The walkthrough step it's part of.
        h : int, optional
            Height, when the usual one doesn't fit the layout.
        src : str, optional
            What the box rests on, written as in ``data-src``. Without it, the paths in ``lines`` are used.

        Returns
        -------
        tuple of int
            The rectangle, ``(x, y, w, h)``, for ``mid()``.
        """
        n = len(lines)
        h = h or ((48 + 32 * n) if self.rows else 50 if n == 0 else 46 + 16 * n)
        color = CATS[cat][0]
        self.cats.add(cat)
        self.ids[nid] = make_id(self.name, ' '.join((title, *lines)), self.seen)
        self.sources[nid] = src
        out = [f'<g class="node c-{color}"{_step_attr(num)} data-st="{self.ids[nid]}">',
               f'<rect class="card" x="{x}" y="{y}" width="{w}" height="{h}" rx="12"/>',
               f'<rect class="wash" x="{x}" y="{y}" width="{w}" height="{h}" rx="12" fill="url(#wash-{color})"/>',
               f'<rect class="badge" x="{x + 12}" y="{y + 12}" width="26" height="26" rx="8"/>',
               f'<svg class="glyph" x="{x + 17}" y="{y + 17}" width="16" height="16" viewBox="0 0 24 24">{ICONS[icon]}</svg>',
               f'<text class="title" x="{x + 48}" y="{y + 30}">{esc(title)}</text>']
        room = w - 48 - (30 if num else 10)
        if tw(title, 13.5, True) > room:
            self.warn.append(f'title overflow: {title!r} {tw(title, 13.5, True):.0f}>{room}')
        for i, line in enumerate(lines):
            if self.rows:
                top = y + 44 + 32 * i
                out.append(f'<rect class="row" x="{x + 8}" y="{top}" width="{w - 16}" height="28" rx="6"/>'
                           f'<text class="row-t{" first" if not i else ""}" x="{x + 18}" y="{top + 18}">{esc(line)}</text>')
                size, space = len(line) * 7.2, w - 36
            else:
                out.append(f'<text class="sub" x="{x + 14}" y="{y + 54 + 15 * i}">{esc(line)}</text>')
                size, space = tw(line, 11.5), w - 26
            if size > space:
                self.warn.append(f'line overflow in {nid}: {line!r} {size:.0f}>{space}')
        if num is not None:
            out.append(f'<circle class="num" cx="{x + w - 20}" cy="{y + 24}" r="11"/>'
                       f'<text class="num-t" x="{x + w - 20}" y="{y + 28}" text-anchor="middle">{num}</text>')
        out.append('</g>')
        self.layers['node'].append(''.join(out))
        self.nodes[nid] = (x, y, w, h)
        self.details[nid] = (color, icon, title, tuple(lines), num)
        return (x, y, w, h)

    def edge(self, pts, kind='sync', label=None, at=None, arrow=True, dot_end=False):
        """Draw a connection.

        Parameters
        ----------
        pts : list of tuple
            Its points. Each segment is horizontal or vertical.
        kind : {'sync', 'async'}, optional
            Solid, or dotted for work that nobody waits for.
        label : str, optional
            A short name for what's sent.
        at : tuple, optional
            Where the label is centred. The middle of the longest segment, unless given.
        arrow : bool, optional
            False leaves the arrowhead off.
        dot_end : bool, optional
            End in a dot, for a line that joins another one.
        """
        self.kinds.add(kind)
        self.edges.append(pts)
        self.lines.append((pts, kind, arrow, dot_end))
        if label:
            if at is None:
                a, b = max(zip(pts, pts[1:]), key=lambda s: abs(s[0][0] - s[1][0]) + abs(s[0][1] - s[1][1]))
                at = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
            lw = tw(label, 11) + 18
            lx, ly = at[0] - lw / 2, at[1] - 10
            self.layers['label'].append(
                f'<rect class="edge-pill" x="{lx:.0f}" y="{ly:.0f}" width="{lw:.0f}" height="20" rx="10"/>'
                f'<text class="edge-label" x="{at[0]:.0f}" y="{at[1] + 4:.0f}" text-anchor="middle">{esc(label)}</text>')
            self.labels.append((lx, ly, lw, 20, label))

    def check(self):
        """Look for boxes, lines and labels that run into each other. Adds what it finds to ``warn``."""
        rects = list(self.nodes.items())
        for i, (a, ra) in enumerate(rects):
            for b, rb in rects[i + 1:]:
                if overlap(ra, rb, 4):
                    self.warn.append(f'nodes overlap/too close: {a} {b}')
        for pts in self.edges:
            for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
                if x1 != x2 and y1 != y2:
                    self.warn.append(f'diagonal segment {pts}')
                steps = int(max(abs(x2 - x1), abs(y2 - y1)) / 2) or 1
                for k in range(steps + 1):
                    px, py = x1 + (x2 - x1) * k / steps, y1 + (y2 - y1) * k / steps
                    if (px, py) in (pts[0], pts[-1]):
                        continue
                    for zx, zy, zw, zh, zl in self.zones:
                        if zx < px < zx + zw and zy < py < zy + zh:
                            self.warn.append(f'edge {pts[0]}→{pts[-1]} crosses zone label {zl!r}')
                    for nid, (nx, ny, nw, nh) in rects:
                        if nx + 2 < px < nx + nw - 2 and ny + 2 < py < ny + nh - 2:
                            self.warn.append(f'edge {pts[0]}→{pts[-1]} passes through {nid} at {px:.0f},{py:.0f}')
                            break
                    else:
                        continue
                    break
        for lx, ly, lw, lh, text in self.labels + self.zones:
            for nid, r in rects:
                if overlap((lx, ly, lw, lh), r, 0):
                    self.warn.append(f'label {text!r} overlaps node {nid}')
        for i, a in enumerate(self.labels):
            for b in self.labels[i + 1:]:
                if overlap(a[:4], b[:4], 2):
                    self.warn.append(f'labels overlap {a[4]!r} {b[4]!r}')
        for nid, (x, y, w, h) in rects:
            if x < 0 or y < 0 or x + w > self.w or y + h > self.h:
                self.warn.append(f'node {nid} outside canvas')

    def _touching(self, point):
        """Find the node whose border a point is on.

        Parameters
        ----------
        point : tuple of float
            The point.

        Returns
        -------
        str or None
            The node's id.
        """
        px, py = point
        for nid, (x, y, w, h) in self.nodes.items():
            if x - 2 <= px <= x + w + 2 and y - 2 <= py <= y + h + 2:
                return nid
        return None

    def _edges(self):
        """Draw the edges. This waits until every node is known, so the dots land on the boxes.

        Returns
        -------
        tuple of list
            The lines, which go behind the boxes, and the dots, which go in front.
        """
        lines, dots = [], []
        for pts, kind, arrow, dot_end in self.lines:
            start, end = self._touching(pts[0]), self._touching(pts[-1])
            step = next((self.details[n][4] for n in (end, start) if n and self.details[n][4] is not None), None)
            drawn = list(pts)
            if end and arrow:
                drawn[-1] = _toward(pts[-1], pts[-2], PORT + 3)
            lines.append(f'<path class="edge {kind}"{_step_attr(step)} d="{_rounded(drawn)}"'
                         + (' marker-end="url(#arrow)"' if arrow else '') + '/>')
            dots += [f'<circle class="port" cx="{_n(p[0])}" cy="{_n(p[1])}" r="{PORT}"/>'
                     for p, node in ((pts[0], start), (pts[-1], end)) if node]
            if dot_end:
                lines.append(f'<circle class="joint" cx="{_n(pts[-1][0])}" cy="{_n(pts[-1][1])}" r="3.5"/>')
        return lines, list(dict.fromkeys(dots))

    def svg(self, aria):
        """Draw the diagram.

        Parameters
        ----------
        aria : str
            What it shows, for screen readers and the full-window viewer's title.

        Returns
        -------
        str
            One ``<svg class="dg">``, with the width below which it scrolls and the one it never grows past. It needs ``DEFS`` once on the page.
        """
        lines, dots = self._edges()
        body = ''.join(self.layers['zone'] + self.layers['edge'] + lines + self.layers['node'] + dots + self.layers['label'])
        return (f'<svg class="dg" style="--readable: {round(self.w * READABLE)}px; --drawn: {self.w}px" viewBox="0 0 {self.w} {self.h}" role="img" aria-label="{html.escape(aria)}">'
                f'{body}</svg>')

    def stack(self):
        """Write the boxes as a list that reads down the page, for phones.

        Numbered boxes come first, in step order. The rest follow, under the zone they're in.

        Returns
        -------
        str
            One ``<ol class="dg-stack">``.
        """
        steps = sorted((n for n in self.nodes if self.details[n][4] is not None), key=lambda n: self.details[n][4])
        flow = len(steps) == len(self.nodes)
        items = [self._stack_item(n) for n in steps]
        seen = set(steps)
        for zx, zy, zw, zh, label in self.areas + [(0, 0, self.w, self.h, '')]:
            inside = [n for n, (x, y, w, h) in self.nodes.items()
                      if n not in seen and zx <= x + w / 2 <= zx + zw and zy <= y + h / 2 <= zy + zh]
            if inside and label:
                items.append(f'<li class="st-zone">{esc(label)}</li>')
            items += [self._stack_item(n) for n in inside]
            seen.update(inside)
        return f'<ol class="dg-stack{" is-flow" if flow else ""}">{"".join(items)}</ol>'

    def _stack_item(self, nid):
        """Write one box of ``stack()``.

        Parameters
        ----------
        nid : str
            The node's id.

        Returns
        -------
        str
            An ``<li>``.
        """
        color, icon, title, lines, num = self.details[nid]
        return (f'<li class="st-node c-{color}"{_step_attr(num)} data-st="{self.ids[nid]}">'
                f'<span class="tile-icon"><svg viewBox="0 0 24 24" aria-hidden="true">{ICONS[icon]}</svg></span>'
                f'<span class="st-text"><b>{esc(title)}</b>{"".join(f"<span>{esc(t)}</span>" for t in lines)}</span>'
                + ('' if num is None else f'<span class="num-ring">{num}</span>') + '</li>')

    def legend(self):
        """Write the key: the kinds of box and line this diagram uses.

        Returns
        -------
        str
            One ``<div class="legend">``.
        """
        items = []
        for cat, (color, label, icon) in CATS.items():
            if cat in self.cats:
                items.append(f'<span class="lg-item"><span class="lg-badge c-{color}">'
                             f'<svg viewBox="0 0 24 24">{ICONS[icon]}</svg></span>{esc(label)}</span>')
        if self.kinds:
            items.append('<span class="lg-sep"></span>')
        for kind, label in (('sync', 'Synchronous call'), ('async', 'Async or queued')):
            if kind in self.kinds:
                items.append(f'<span class="lg-item lg-line"><svg width="34" height="10"><path class="edge {kind}" d="M2,5 L32,5" '
                             f'marker-end="url(#arrow)"/></svg>{label}</span>')
        return f'<div class="legend">{"".join(items)}</div>'


def _step_attr(step):
    """Mark a shape as part of a walkthrough step.

    Parameters
    ----------
    step : int or None
        The step's number.

    Returns
    -------
    str
        A ``data-step`` attribute, or nothing.
    """
    return '' if step is None else f' data-step="{step}"'


def _n(v):
    """Write a coordinate without a needless ``.0``.

    Parameters
    ----------
    v : float
        The number.

    Returns
    -------
    str
        At most two decimals.
    """
    return f'{v:.2f}'.rstrip('0').rstrip('.')


def _toward(p, q, distance):
    """Move from one point toward another.

    Parameters
    ----------
    p, q : tuple of float
        Where to start and which way to go.
    distance : float
        How far. Never past halfway.

    Returns
    -------
    tuple of float
        The new point.
    """
    length = max(abs(q[0] - p[0]), abs(q[1] - p[1])) or 1
    k = min(distance / length, .5)
    return p[0] + (q[0] - p[0]) * k, p[1] + (q[1] - p[1]) * k


def _rounded(pts):
    """Write a line through points, with its corners rounded.

    Parameters
    ----------
    pts : list of tuple
        The points.

    Returns
    -------
    str
        An SVG path.
    """
    d = [f'M{_n(pts[0][0])},{_n(pts[0][1])}']
    for a, b, c in zip(pts, pts[1:], pts[2:]):
        before, after = _toward(b, a, CORNER), _toward(b, c, CORNER)
        d.append(f'L{_n(before[0])},{_n(before[1])} Q{_n(b[0])},{_n(b[1])} {_n(after[0])},{_n(after[1])}')
    d.append(f'L{_n(pts[-1][0])},{_n(pts[-1][1])}')
    return ' '.join(d)


def overlap(a, b, pad):
    """Tell whether two rectangles touch.

    Parameters
    ----------
    a, b : tuple of float
        Rectangles, ``(x, y, w, h)``.
    pad : float
        How much clear space they need between them.

    Returns
    -------
    bool
        True if they're closer than that.
    """
    ax, ay, aw, ah = a
    bx, by, bw, bh = b
    return ax < bx + bw + pad and bx < ax + aw + pad and ay < by + bh + pad and by < ay + ah + pad


def mid(r, side, off=0):
    """Find the middle of one side of a node, to start or end an edge at.

    Parameters
    ----------
    r : tuple of int
        The node's rectangle, from ``Diagram.node()``.
    side : {'l', 'r', 't', 'b'}
        Left, right, top or bottom.
    off : int, optional
        Distance from the middle, for a second edge on the same side.

    Returns
    -------
    tuple of float
        The point.
    """
    x, y, w, h = r
    return {'l': (x, y + h / 2 + off), 'r': (x + w, y + h / 2 + off),
            't': (x + w / 2 + off, y), 'b': (x + w / 2 + off, y + h)}[side]
