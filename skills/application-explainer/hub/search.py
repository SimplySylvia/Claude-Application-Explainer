"""Lists what the hub's search can find: every part, section, heading and term of every guide."""
import html
import os
import re

from find import flat_sections
from page import assets

TEXT_MAX = 1200       # characters of each heading's text kept for search
# Page chrome and pictures, which aren't the guide's words.
NOT_TEXT = re.compile(r'<(script|style|svg|figcaption|h2|h3)\b.*?</\1>|<ol class="dg-stack.*?</ol>|<div class="legend">.*?</div>|'
                      r'<nav\b.*?</nav>|<span class="sec-state.*?</span>', re.S)
# Where a section or subsection starts. What follows it, up to the next one, is its text.
MARKER = re.compile(r'<section id="(?P<sec>[\w-]+)"|<div class="subsec[^"]*" id="(?P<sub>[^"]+)"[^>]*>\s*<h3[^>]*>(?P<title>.*?)</h3>', re.S)
TERM = re.compile(r'<tr(?: id="(?P<id>gl-[^"]+)")?[^>]*><td[^>]*><b>(?P<term>.*?)</b></td>\s*<td[^>]*>(?P<text>.*?)</td>', re.S)


def words(fragment, limit=TEXT_MAX):
    """Read the text of some HTML.

    Parameters
    ----------
    fragment : str
        The HTML. It may stop in the middle of an element.
    limit : int, optional
        Where to cut it.

    Returns
    -------
    str
        Its text, on one line.
    """
    text = re.sub(r'</(?:p|li|tr|td|h\d|div|pre)>', ' ', NOT_TEXT.sub(' ', fragment))
    text = html.unescape(re.sub(r'<[^>]*>?', '', text))
    return re.sub(r'\s+', ' ', text).strip()[:limit]


def search_index(guides):
    """List everything the hub's search can find.

    Parameters
    ----------
    guides : list of dict
        The guides.

    Returns
    -------
    list of dict
        ``t`` title, ``k`` kind, ``u`` guide folder, ``c`` where it is, ``h`` link and ``x`` text.
    """
    index = []
    for gd in guides:
        def entry(title, kind, crumb, frag='', text='', gd=gd):
            index.append(dict(t=title, k=kind, u=gd['folder'], c=crumb, h=gd['href'] + frag, x=text))
        entry(gd['title'], 'Guide', '', text=gd['blurb'])
        where = {}
        for pid, ptitle, blurb, items in gd['parts']:
            entry(ptitle, 'Part', '', f'#part-{pid}', blurb)
            for it in items:
                if len(it) == 4:
                    entry(it[1], 'Topic', ptitle, f'#topic-{it[0]}', it[2])
            for sid, label, topic in flat_sections(items):
                where[sid] = (' › '.join(filter(None, (ptitle, topic))), label)
        doc = assets.read(gd['path']) if os.path.exists(gd['path']) else ''
        doc = doc[doc.find('<main'):doc.rfind('</main>')]
        marks = list(MARKER.finditer(doc))
        seen = set()
        for m, after in zip(marks, marks[1:] + [None]):
            chunk = doc[m.end():after.start() if after else len(doc)]
            if m.group('sec') in where:
                sid = m.group('sec')
                seen.add(sid)
                entry(where[sid][1], 'Section', where[sid][0], '#' + sid, words('<i' + chunk))
            elif m.group('sub'):
                crumb, label = where.get(m.group('sub').split('--')[0], ('', ''))
                title = html.unescape(re.sub(r'<svg.*?</svg>|<[^>]+>', '', m.group('title'), flags=re.S)).strip()
                step = re.match(r'\d+ · (.+)', title)
                entry(step.group(1) if step else title, 'Step' if step else 'Heading', ' › '.join(filter(None, (crumb, label))),
                      '#' + m.group('sub'), words(chunk))
        for t in TERM.finditer(doc[doc.find('<section id="glossary"'):] if 'glossary' in seen else ''):
            entry(words(t.group('term')), 'Term', where['glossary'][1], '#' + (t.group('id') or 'glossary'), words(t.group('text')))
        for sid in where:
            if sid not in seen:
                entry(where[sid][1], 'Section', where[sid][0], '#' + sid)
    return index
