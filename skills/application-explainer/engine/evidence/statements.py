"""Finds the statements in a guide, and what each says it rests on.

A statement is one paragraph, bullet, table row, code quote or diagram box. The build uses this to show a statement's
source on the page, and the skill's ledger.py uses it to write statements.json. In a section, a statement says what it
rests on with attributes:

    data-src="server/routes/orders.js:4-8,10; server/index.js"    lines, a whole file, or a folder ending in /
    data-src="none"                                               it says nothing about the app, like "Select a row to open it"
    data-absent="\\.catch\\( in server/; catch in server/"          searches that find nothing, as git grep -E patterns
    data-said="Dana, 14 Dec 2026"                                 someone said so; the code can't show it
    data-ran="npm test, 14 Dec 2026: 10 of 10 pass"               it was tried, beside the lines that ran

A diagram box says the same with ``src=`` on ``node()``. A statement with none of these is read from the paths it cites.
"""
import hashlib
import html
import re
from html.parser import HTMLParser

from evidence import behind

KINDS = {'p': 'paragraph', 'li': 'bullet', 'tr': 'row', 'pre': 'quote'}
OWN = ('data-src', 'data-absent', 'data-said', 'data-ran')
PLACE = re.compile(r'^(.+?):(\d+(?:[-–]\d+)?(?:, ?\d+(?:[-–]\d+)?)*)$')
VOID = {'area', 'base', 'br', 'col', 'embed', 'hr', 'img', 'input', 'link', 'meta', 'source', 'track', 'wbr'}


def make_id(place, text, seen):
    """Make a statement's id. It stays the same for as long as its wording does, wherever it moves in its section.

    Parameters
    ----------
    place : str
        Its section or diagram.
    text : str
        Its wording.
    seen : dict
        How often each id was made. Changed in place.

    Returns
    -------
    str
        Such as ``features.3fa1c2``, with ``.2`` after it for the second one with the same words.
    """
    out = f'{place}.{hashlib.sha256(" ".join(text.split()).encode()).hexdigest()[:6]}'
    seen[out] = seen.get(out, 0) + 1
    return out if seen[out] == 1 else f'{out}.{seen[out]}'


class _Reader(HTMLParser):
    """Collects the statements of one section while it's read.

    Parameters
    ----------
    source : str
        The section's HTML.
    """

    def __init__(self, source):
        super().__init__(convert_charrefs=True)
        self.source = source
        self.starts = [0]
        for line in source.split('\n'):
            self.starts.append(self.starts[-1] + len(line) + 1)
        self.open, self.found, self.table_head = [], [], False
        self.feed(source)
        self.close()

    def handle_starttag(self, tag, attrs):
        """Open a statement, unless this tag is inside one that already covers it.

        Parameters
        ----------
        tag : str
            The tag's name.
        attrs : list of tuple
            Its attributes.
        """
        attrs = dict(attrs)
        if tag in VOID:
            return
        inside = next((o for o in reversed(self.open) if o['item'] is not None), None)
        item = None
        is_group = tag == 'tr' and 'group' in (attrs.get('class') or '').split()
        if tag in KINDS and not is_group and not (inside and tag == 'p') and not (inside and inside['tag'] == 'tr'):
            line, col = self.getpos()
            at = self.starts[line - 1] + col
            item = dict(kind=KINDS[tag], at=at, end=at + len(self.get_starttag_text()), attrs=attrs, text=[], codes=[], code_at=[], links=[], cells=0)
            self.found.append(item)
        if inside and tag == 'a' and (attrs.get('href') or '').startswith(('http://', 'https://')):
            inside['item']['links'].append(attrs['href'])
        if inside and tag == 'td':
            inside['item']['cells'] += 1
            inside['item']['text'].append(' ')
        if inside and tag == 'code':
            line, col = self.getpos()
            inside['item']['codes'].append('')
            inside['item']['code_at'].append(self.starts[line - 1] + col + len(self.get_starttag_text()))
        self.open.append(dict(tag=tag, item=item))

    def handle_endtag(self, tag):
        """Close the tag, and any that were left open in it.

        Parameters
        ----------
        tag : str
            The tag's name.
        """
        if any(o['tag'] == tag for o in self.open):
            line, col = self.getpos()
            at = self.starts[line - 1] + col
            while True:
                closed = self.open.pop()
                own = closed['tag'] == tag
                if closed['item'] is not None:
                    closed['item']['stop'] = self.source.find('>', at) + 1 if own else at
                if own:
                    break

    def handle_data(self, data):
        """Give text to the innermost statement around it.

        Parameters
        ----------
        data : str
            The text.
        """
        inside = next((o['item'] for o in reversed(self.open) if o['item'] is not None), None)
        if inside is not None:
            inside['text'].append(data)
            if inside['codes'] and any(o['tag'] == 'code' for o in self.open):
                inside['codes'][-1] += data


def in_section(source, sid):
    """List the statements of a section.

    Parameters
    ----------
    source : str
        The section's HTML, as it was written.
    sid : str
        Its id.

    Returns
    -------
    list of dict
        ``id``, ``kind``, ``text``, ``src``, ``absent``, ``said``, ``ran``, ``codes`` and where each starts (``code_at``), ``links``,
        where its tag starts and ends (``at``, ``end``), and where the whole of it ends (``stop``). Header rows, and code blocks that aren't quotes from the repo, are left out.
    """
    out, seen = [], {}
    for s in _Reader(source).found:
        attrs = s['attrs']
        text = ' '.join(''.join(s['text']).split())
        title = attrs.get('data-title') or ''
        if s['kind'] == 'row' and not s['cells'] or not text:
            continue
        if s['kind'] == 'quote' and ('data-example' in attrs or not PLACE.match(title)):
            continue
        out.append(dict(id=make_id(sid, title + ' ' + text if s['kind'] == 'quote' else text, seen), kind=s['kind'],
                        text=title if s['kind'] == 'quote' else text,
                        src=attrs.get('data-src') or (title if s['kind'] == 'quote' else ''), absent=attrs.get('data-absent') or '',
                        said=attrs.get('data-said') or '', ran=attrs.get('data-ran') or '', codes=[c.strip() for c in s['codes']], links=s['links'],
                        code_at=s['code_at'], at=s['at'], end=s['end'], stop=s.get('stop', len(source))))
    return out


def in_diagram(drawing, sid):
    """List the statements of a diagram: its boxes.

    Parameters
    ----------
    drawing : Diagram
        The diagram.
    sid : str
        The section it's in.

    Returns
    -------
    list of dict
        As ``in_section()`` gives them, without a place in the text.
    """
    return [dict(id=drawing.ids[nid], kind='box', text=' · '.join((title, *lines)), src=drawing.sources.get(nid, ''), absent='',
                 said='', ran='', codes=list(lines), links=[], section=sid)
            for nid, (_color, _icon, title, lines, _num) in drawing.details.items()]


def mark(source, sid, late=None):
    """Give each statement in a section its id on the page, and take off the attributes that only the ledger needs.

    Parameters
    ----------
    source : str
        The section's HTML, as it was written.
    sid : str
        Its id.
    late : dict, optional
        The entries of the statements that are behind the code, by id.

    Returns
    -------
    str
        The section, with ``data-st`` on each statement.
    """
    found = in_section(source, sid)
    edits = [(s['end'] - 1, f' data-st="{html.escape(s["id"])}"') for s in found] + behind.edits(source, found, late or {})
    for at, text in sorted(edits, key=lambda e: e[0], reverse=True):
        source = source[:at] + text + source[at:]
    return re.sub(rf'\s(?:{"|".join(OWN)})="[^"]*"', '', source)


def places(spec):
    """Read a ``data-src`` value.

    Parameters
    ----------
    spec : str
        Paths separated by semicolons, each with lines after a colon or without.

    Returns
    -------
    list of tuple
        ``(path, first, last)`` for each range. The lines are None for a whole file or folder.
    """
    out = []
    for item in filter(None, (x.strip() for x in spec.split(';'))):
        m = PLACE.match(item)
        if not m:
            out.append((item, None, None))
            continue
        for r in m.group(2).replace('–', '-').split(','):
            a, _, b = r.strip().partition('-')
            out.append((m.group(1), int(a), int(b or a)))
    return out


def searches(spec):
    """Read a ``data-absent`` value.

    Parameters
    ----------
    spec : str
        ``pattern in path path``, separated by semicolons.

    Returns
    -------
    list of tuple
        ``(pattern, [paths])``. The paths are empty when the whole repo is searched.
    """
    out = []
    for item in filter(None, (x.strip() for x in re.split(r';\s', spec))):
        pattern, _, where = item.rpartition(' in ')
        out.append((pattern, where.split()) if pattern else (item, []))
    return out
