"""Marks what is behind the code: the statements, the sections they're in, and the guide as a whole.

The ledger says which statements a later commit may have broken. The marks are part of the page, so they show with scripts
off, in print and in a copy that someone was sent. Every one has a sign and a word.
"""
import html
import re



def _short(ref):
    """Write a source without its folder.

    Parameters
    ----------
    ref : str
        Such as ``server/routes/orders.js:4-8``.

    Returns
    -------
    str
        Such as ``orders.js``. A search or a folder stays as it is.
    """
    return ref if ref.startswith('no ') or ref.endswith('/') else re.sub(r':\d+(-\d+)?$', '', ref).rsplit('/', 1)[-1]


def rows(ledger):
    """List the statements that are behind.

    Parameters
    ----------
    ledger : dict or None
        The ledger.

    Returns
    -------
    dict
        Each one's entry, by id, in the guide's order.
    """
    return {s['id']: s for s in (ledger or {}).get('statements', []) if s.get('behind')}


def note(s):
    """Write what a reader has to know about a statement that is behind.

    Parameters
    ----------
    s : dict
        Its entry.

    Returns
    -------
    str
        A ``<div>``.
    """
    old, seen = s['behind']['at'][:7], s['behind']['seen'][:7]
    if s['behind'].get('found'):
        return f'<div class="behind-note"><b>◆ This isn’t true</b> Someone found that while reading the code at <code>{seen}</code>. New wording is on its way.</div>'
    files = list(dict.fromkeys(_short(r) for r in s['behind']['broke'] if not r.startswith('no ')))
    what = ' and '.join(f'<code>{html.escape(f)}</code>' for f in files[:2]) + (' and more' if len(files) > 2 else '')
    changed = f'{what} {"has" if len(files) == 1 else "have"} changed since' if files else 'Something it said wasn’t there has been added since'
    if s['behind'].get('wrong'):
        head, tail = 'This isn’t true any more', f'{changed}, in <code>{seen}</code>. New wording is on its way.'
    else:
        head, tail = 'Don’t rely on this one yet', f'{changed}, in <code>{seen}</code>, and nobody has read it again yet.'
    return f'<div class="behind-note"><b>◆ {head}</b> It was true at <code>{old}</code>. {tail}</div>'


def edits(source, statements, behind):
    """Work out the marks for the statements of a section that are behind.

    Parameters
    ----------
    source : str
        The section's HTML, as it was written.
    statements : list of dict
        Its statements, as ``in_section()`` gives them for the same HTML.
    behind : dict
        The entries of those that are behind, by id.

    Returns
    -------
    list of tuple
        ``(place, text)`` to put in the HTML: ``data-behind`` on each one's tag, and a note in it or right after it.
    """
    out = []
    for s in statements:
        if s['id'] not in behind:
            continue
        state = 'wrong' if behind[s['id']]['behind'].get('wrong') else 'read'
        out.append((s['end'] - 1, f' data-behind="{state}"'))
        inside = s['kind'] in ('bullet', 'row')
        at = source.rfind('</td>' if s['kind'] == 'row' else '</li>', s['end'], s['stop']) if inside else s['stop']
        out.append((at if at > 0 else s['stop'], note(behind[s['id']])))
    return out


def boxes(section, behind):
    """Mark the diagram boxes of a section that are behind.

    Parameters
    ----------
    section : str
        The section, with its diagrams drawn.
    behind : dict
        The entries of those that are behind, by id.

    Returns
    -------
    str
        The section.
    """
    for sid, s in behind.items():
        if s['kind'] == 'box':
            state = 'wrong' if s['behind'].get('wrong') else 'read'
            section = section.replace(f'data-st="{html.escape(sid)}"', f'data-st="{html.escape(sid)}" data-behind="{state}"')
    return section


def banner(sid, behind):
    """Say at the top of a section how much of it is behind.

    Parameters
    ----------
    sid : str
        The section.
    behind : dict
        The entries of those that are behind, by id.

    Returns
    -------
    str
        A ``<div>``, or nothing.
    """
    here = [s for s in behind.values() if s['section'] == sid]
    if not here:
        return ''
    drawn = list(dict.fromkeys(s['text'].split(' · ')[0] for s in here if s['kind'] == 'box'))
    seen = list(dict.fromkeys(s['behind']['seen'][:7] for s in here))
    text = f'<span class="fresh is-behind">◆</span> {len(here)} {"statement" if len(here) == 1 else "statements"} in this section {"is" if len(here) == 1 else "are"} behind the code, which changed in '
    text += ' and '.join(f'<code>{c}</code>' for c in seen[-2:]) + '.'
    if drawn:
        text += ' In the diagram: ' + ', '.join(html.escape(d) for d in drawn) + '.'
    return f'<div class="behind-banner">{text}</div>'


def pill(ledger, titles):
    """Say in the header how much of the guide is behind, with a list that leads to each section.

    Parameters
    ----------
    ledger : dict or None
        The ledger.
    titles : dict
        Each section's title, by id.

    Returns
    -------
    str
        A ``<details>``, or nothing when the guide matches the code or was never checked.
    """
    behind = rows(ledger)
    if not behind:
        return ''
    n, where = len(behind), {}
    for s in behind.values():
        where.setdefault(s['section'], []).append(s)
    items = ''.join(f'<li><a href="#{sid}">{html.escape(titles.get(sid, sid))}</a> <span>{len(found)}</span></li>' for sid, found in where.items())
    return (f'<details class="behind-pill"><summary aria-label="{n} of {len(ledger["statements"])} statements are behind the code"><span aria-hidden="true">◆ {n}<span class="of"> of '
            f'{len(ledger["statements"])}</span><span class="word"> behind</span></span></summary><div class="behind-list"><p>The code changed after these were written. Everything else still matches '
            f'<code>{ledger["commit"][:7]}</code>.</p><ul>{items}</ul></div></details>')


def footer(ledger):
    """Say at the end of the page whether the guide matches the code, and what a copy of it can't know.

    Parameters
    ----------
    ledger : dict or None
        The ledger.

    Returns
    -------
    str
        A sentence or two of HTML.
    """
    if not ledger:
        return '<b class="fresh is-unknown">○ Not checked</b> against later commits. '
    n, at = len(rows(ledger)), f'<code>{ledger["commit"][:7]}</code>' + (f' ({ledger["date"]})' if ledger.get('date') else '')
    word = f'<b class="fresh is-behind">◆ Behind</b> in {n} {"statement" if n == 1 else "statements"}, checked at {at}. ' if n else f'<b class="fresh is-true">✓ Matches the code</b> at {at}. '
    return word + 'A copy of this page can’t know about later commits. '
