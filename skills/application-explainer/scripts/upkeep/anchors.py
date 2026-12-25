"""Rewrites where a guide says its statements come from, in its sections and diagrams. Other scripts import this.

Only places change: ``data-src``, the paths in ``data-absent``, the title of a code quote, a path in ``<code>``, and the ``src=`` and lines of a diagram box.
Never the words around them.
"""
import ast
import html
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import shared.paths  # noqa: E402,F401  (the engine's folder)
from evidence.statements import OWN, PLACE, in_section, places  # noqa: E402

RANGE = re.compile(r'(\d+)(?:([-–])(\d+))?')
CITED = re.compile(r'[\w.@()\[\]/-]+\.\w+(?::\d+(?:[-–]\d+)?(?:, ?\d+(?:[-–]\d+)?)*)?')


def _new_name(written, old, new):
    """Rename a file the way the guide writes it.

    Parameters
    ----------
    written : str
        What the guide says: the whole path, or the end of it.
    old, new : str
        Its whole path before and now.

    Returns
    -------
    str
        The new path, as short as the old one was.
    """
    if old == new:
        return written
    return new if '/' in written or '/' not in old else new.rsplit('/', 1)[-1]


def respec(text, moves):
    """Change where a source points.

    Parameters
    ----------
    text : str
        Such as ``server/app.js:4-8,10; client/``. A file can be named by the end of its path.
    moves : dict
        Where things are now, by where they were. Both are whole paths, with lines or without.

    Returns
    -------
    str
        The same with new places. Text that nothing in ``moves`` is about comes back as it was.
    """
    found = {}
    for was, now in moves.items():
        (path, first, last), = places(was)
        (to, start, end), = places(now)
        found[path, first, last] = (to, start, end)
        found.setdefault((path, None, None), (to, None, None))

    def lookup(name, first, last):  # numpydoc ignore=GL08
        for (path, a, b), now in found.items():
            if (a, b) == (first, last) and (path == name or path.endswith('/' + name)):
                return path, now
        return None

    out = []
    for item in re.split(r'(;\s*)', text):
        m = PLACE.match(item.strip())
        if not m:
            hit = item.strip() and lookup(item.strip(), None, None)
            out.append(_new_name(item, hit[0], hit[1][0]) if hit else item)
            continue
        name, groups = m.group(1), []
        for r in RANGE.finditer(m.group(2)):
            first, last = int(r.group(1)), int(r.group(3) or r.group(1))
            hit = lookup(name, first, last)
            to, start, end = hit[1] if hit else (None, first, last)
            label = _new_name(name, hit[0], to) if hit else name
            words = f'{start}' if start == end else f'{start}{r.group(2) or "-"}{end}'
            if groups and groups[-1][0] == label:
                groups[-1][1].append(words)
            else:
                groups.append((label, [words]))
        comma = ', ' if ', ' in m.group(2) else ','
        out.append('; '.join(f'{label}:{comma.join(ranges)}' for label, ranges in groups))
    return ''.join(out)


def research(text, moves):
    """Change where a search looks.

    Parameters
    ----------
    text : str
        A ``data-absent`` value.
    moves : dict
        As for ``respec()``.

    Returns
    -------
    str
        The same with new paths. The patterns stay as they are.
    """
    out = []
    for item in re.split(r'(;\s+)', text):
        pattern, within, where = item.rpartition(' in ')
        out.append(pattern + within + re.sub(r'\S+', lambda m: moves.get(m.group(0), m.group(0)), where) if within else item)
    return ''.join(out)


def relight(tag, now):
    """Keep the lit lines of a code quote on the lines they were on.

    Parameters
    ----------
    tag : str
        The quote's ``<pre>`` tag. Its ``data-mark`` has the repo's line numbers.
    now : callable
        Gives a line's number now, or None if it's gone.

    Returns
    -------
    str
        The tag. Without ``data-mark`` when none of its lines are left.
    """
    def ranges(m):  # numpydoc ignore=GL08
        lit = sorted({n for a, b in re.findall(r'(\d+)(?:-(\d+))?', m.group(1)) for n in map(now, range(int(a), int(b or a) + 1)) if n})
        runs = []
        for n in lit:
            if runs and runs[-1][1] == n - 1:
                runs[-1][1] = n
            else:
                runs.append([n, n])
        return f' data-mark="{",".join(str(a) if a == b else f"{a}-{b}" for a, b in runs)}"' if runs else ''
    return re.sub(r'\sdata-mark="([^"]*)"', ranges, tag)


def in_text(source, sid, moves):
    """Change where statements in a section point.

    Parameters
    ----------
    source : str
        The section's HTML, as it was written.
    sid : str
        Its id.
    moves : dict
        For each statement that moved, by id: where things are now, by where they were.

    Returns
    -------
    str
        The section.
    """
    edits = []
    for s in in_section(source, sid):
        move = moves.get(s['id'])
        if not move:
            continue
        for m in re.finditer(r'\bdata-absent="([^"]*)"', source[s['at']:s['end']]):
            edits.append((s['at'] + m.start(1), s['at'] + m.end(1), html.escape(research(html.unescape(m.group(1)), move))))
        for m in re.finditer(r'\b(data-src|data-title)="([^"]*)"', source[s['at']:s['end']]):
            edits.append((s['at'] + m.start(2), s['at'] + m.end(2), html.escape(respec(html.unescape(m.group(2)), move))))
        if s['kind'] == 'quote':
            lines = [(places(was)[0][1], places(now)[0][1]) for was, now in move.items()]
            by = lines[0][1] - lines[0][0] if lines and all(lines[0]) else 0
            lit = re.search(r'\sdata-mark="[^"]*"', source[s['at']:s['end']])
            if lit and by:
                edits.append((s['at'] + lit.start(), s['at'] + lit.end(), relight(lit.group(0), lambda n, by=by: n + by)))
        for at in s['code_at']:
            end = source.find('<', at)
            edits.append((at, end, html.escape(respec(html.unescape(source[at:end]), move), quote=False)))
    for start, end, new in sorted(set(edits), reverse=True):
        if html.unescape(source[start:end]) != html.unescape(new):
            source = source[:start] + new + source[end:]
    return source


def set_source(source, sid, which, attrs):
    """Give a statement in a section another source.

    Parameters
    ----------
    source : str
        The section's HTML, as it was written.
    sid : str
        Its id.
    which : str
        The statement's id.
    attrs : dict
        ``data-src`` and the like, with their values. They replace the ones it has.

    Returns
    -------
    str
        The section.
    """
    s = next(x for x in in_section(source, sid) if x['id'] == which)
    tag = re.sub(rf'\s(?:{"|".join(OWN)})="[^"]*"', '', source[s['at']:s['end']])
    tag = tag[:-1] + ''.join(f' {k}="{html.escape(v)}"' for k, v in attrs.items()) + '>'
    return source[:s['at']] + tag + source[s['end']:]


def box_strings(code):
    """Find the texts of every diagram box that are written out in diagrams.py.

    Parameters
    ----------
    code : str
        The text of diagrams.py.

    Returns
    -------
    dict
        For each box, by diagram and node id: ``title``, ``lines`` and ``src``, as lists of ``(start, end, value)``. The
        places are bytes. What the file works out some other way isn't there.
    """
    starts = [0]
    for line in code.encode().split(b'\n'):
        starts.append(starts[-1] + len(line) + 1)

    def texts(node):  # numpydoc ignore=GL08
        return [(starts[n.lineno - 1] + n.col_offset, starts[n.end_lineno - 1] + n.end_col_offset, n.value)
                for n in ast.walk(node) if isinstance(n, ast.Constant) and isinstance(n.value, str)]

    out = {}
    for f in ast.parse(code).body:
        name = next((d.args[0].value for d in getattr(f, 'decorator_list', []) if isinstance(d, ast.Call) and d.args
                     and getattr(d.func, 'id', getattr(d.func, 'attr', '')) == 'diagram' and isinstance(d.args[0], ast.Constant)), None)
        for call in ast.walk(f) if name else []:
            if not (isinstance(call, ast.Call) and getattr(call.func, 'attr', '') == 'node' and call.args and isinstance(call.args[0], ast.Constant)):
                continue
            named = {k.arg: k.value for k in call.keywords}
            parts = {key: call.args[at] if len(call.args) > at else named.get(key) for key, at in (('title', 6), ('lines', 7), ('src', 10))}
            out[name, call.args[0].value] = {key: texts(node) if node else [] for key, node in parts.items()}
    return out


def in_boxes(code, moves):
    """Change where diagram boxes point.

    Parameters
    ----------
    code : str
        The text of diagrams.py.
    moves : dict
        For each box that moved, by diagram and node id: where things are now, by where they were.

    Returns
    -------
    str
        The new text of diagrams.py.
    """
    edits, strings = [], box_strings(code) if moves else {}
    for box, move in moves.items():
        parts = strings.get(box, {})
        edits += [(a, b, respec(v, move), v) for a, b, v in parts.get('src', [])]
        edits += [(a, b, CITED.sub(lambda m, move=move: respec(m.group(0), move), v), v) for a, b, v in parts.get('lines', [])]
    data = code.encode()
    for start, end, new, old in sorted(set(edits), reverse=True):
        if new != old:
            data = data[:start] + repr(new).encode() + data[end:]
    return data.decode()
