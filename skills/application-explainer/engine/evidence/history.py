"""Shows how the guide changed: what it used to say, what it says since, and who approved that.

It reads ``history.json``, which the scripts in ``upkeep/`` write. Every entry is on the page, so it can be read with scripts off
and in print. ``scripts/history.js`` shows one at a time.
"""
import datetime
import html
import json
import os
import re

SECTION = 'guide-history'
SHOWN = 50          # entries on the page. Older ones stay in the guide's folder
ROWS = 40           # places moved by a script that one entry lists


def load(root):
    """Read the guide's history.

    Parameters
    ----------
    root : str
        The guide's folder.

    Returns
    -------
    list of dict
        Its entries, oldest first. Empty when it has none.
    """
    path = os.path.join(root, 'history.json')
    if not os.path.exists(path):
        return []
    with open(path, encoding='utf-8') as f:
        return json.load(f)


def _count(n, word):
    """Write a count.

    Parameters
    ----------
    n : int
        How many.
    word : str
        One of them.

    Returns
    -------
    str
        Such as ``2 sections``.
    """
    return f'{n} {word}' + ('' if n == 1 else 's')


def decided(e):
    """Say who decided an entry.

    Parameters
    ----------
    e : dict
        The entry.

    Returns
    -------
    str
        A person's name, or that a script did it.
    """
    who = e.get('who') or 'someone in Claude Code'
    # Nobody was asked to approve a guide or sections that are new.
    return {'person': f'Made by {who}' if e.get('sections') else f'Approved by {who}', 'rule': f'By a rule: {who} said to stop asking'}.get(e['by'], 'By a script')


def counts(e):
    """Count what an entry did.

    Parameters
    ----------
    e : dict
        The entry.

    Returns
    -------
    str
        Such as ``2 reworded, 1 quote, 5 line numbers``.
    """
    changes = e.get('changes', [])
    quotes = sum(c['kind'] == 'quote' for c in changes)
    out = [f'{len(changes) - quotes} reworded'] if len(changes) > quotes else []
    out += [_count(quotes, 'quote')] if quotes else []
    out += [f'{len(e["again"])} still true'] if e.get('again') else []
    out += [_count(len(e['fixed']), 'line number')] if e.get('fixed') else []
    out += [_count(len(e['sections']), 'section'), _count(e.get('statements', 0), 'statement')] if e.get('sections') else []
    return ', '.join(out)


def _why(f):
    """Say why a place moved.

    Parameters
    ----------
    f : dict
        ``was`` and ``now``.

    Returns
    -------
    str
        A few words.
    """
    was, now = (re.match(r'(.*?)(?::(\d+))?(?:-\d+)?$', f[k]) for k in ('was', 'now'))
    if was[1] != now[1]:
        return 'Same code, in another file'
    return 'Same code, further ' + ('down' if int(now[2] or 0) > int(was[2] or 0) else 'up')


def _change(c, e, titles):
    """Write one new wording, before and after.

    Parameters
    ----------
    c : dict
        The change.
    e : dict
        The entry it's in.
    titles : dict
        Each section's title, by id.

    Returns
    -------
    str
        Two cards under a heading.
    """
    where = html.escape(titles.get(c['section'], c['section'])) + html.escape(re.sub(r'^, (\d+) · ', r', step \1: ', f', {c["at"]}') if c.get('at') else '')
    after = c['after'] or '<i>Taken out.</i>'
    return (f'<h4>{where}</h4><div class="hist-pair"><div class="hist-before"><h5>Before <code>{c.get("since", e.get("from", ""))[:7]}</code></h5><p>{c["before"]}</p></div>'
            f'<div class="hist-after"><h5>After <code>{e["to"][:7]}</code></h5><p>{after}</p></div></div>')


def _entry(e, titles, app):
    """Write one entry in full.

    Parameters
    ----------
    e : dict
        The entry.
    titles : dict
        Each section's title, by id.
    app : str
        The guide's short name.

    Returns
    -------
    str
        An ``<article>``.
    """
    to = f'<code>{e["to"][:7]}</code>'
    if e.get('sections'):
        lead = f'{counts(e)}, written from {to}.'
    elif e.get('from') and e['from'] != e['to']:
        lead = f'What the guide said before this update, and what it says since. The code went from <code>{e["from"][:7]}</code> to {to}.'
    else:
        lead = f'What the guide said before this update, and what it says since. The code was at {to}.'
    out = [f'<article class="hist-entry" id="{SECTION}--{e["id"]}"><h3>{html.escape(e["title"])}</h3>'
           f'<p>{lead} {html.escape(decided(e))}' + (f' in the pull request for <code>{html.escape(e["branch"])}</code>' if e.get('branch') else '') + f', {_date(e["date"])}.' + (f' Taken back later, by <a href="#{SECTION}--{e["undone"]}">another entry</a>.' if e.get('undone') else '') + '</p>']
    words = [c for c in e.get('changes', []) if c['kind'] != 'quote']
    out += [_change(c, e, titles) for c in words]
    quotes = list(dict.fromkeys(titles.get(c['section'], c['section']) for c in e.get('changes', []) if c['kind'] == 'quote'))
    if quotes:
        out.append(f'<h4>Code quotes copied again</h4><p>In {html.escape(", ".join(quotes))}. The text is the file’s own.</p>')
    fixed = e.get('fixed', [])
    if fixed:
        rows = ''.join(f'<tr><td><b>{html.escape(titles.get(f["section"], f["section"]))}</b></td><td><code>{html.escape(f["was"])}</code></td>'
                       f'<td><code>{html.escape(f["now"])}</code></td><td>{_why(f)}</td></tr>' for f in fixed[:ROWS])
        out.append('<h4>Fixed by the script</h4><div class="table-wrap"><table><thead><tr><th>Section</th><th>Was</th><th>Is now</th><th>Why</th></tr></thead>'
                   f'<tbody>{rows}</tbody></table></div>' + (f'<p>And {len(fixed) - ROWS} more, in <code>history.json</code> in the guide’s folder.</p>' if len(fixed) > ROWS else ''))
    if e.get('again'):
        out.append(f'<details class="hist-again"><summary>{_count(len(e["again"]), "statement")} read again by Claude, still true</summary><ul>' + ''.join(
            f'<li><b>{html.escape(titles.get(s["section"], s["section"]))}:</b> {html.escape(s["text"])}</li>' for s in e['again']) + '</ul></details>')
    if words and not e.get('undone'):
        ask = f'Take back “{e["title"]}” in the {app.removesuffix(" Guide")} guide (history entry {e["id"]}).'
        out.append(f'<p class="hist-undo"><button type="button" class="btn" data-copy="{html.escape(ask)}" hidden>Copy the undo request</button> '
                   f'<span>To take this back, tell Claude Code: {html.escape(ask)}</span></p>')
    return ''.join(out) + '</article>'


def _date(iso):
    """Write a date for a reader.

    Parameters
    ----------
    iso : str
        Such as ``2026-12-03``.

    Returns
    -------
    str
        Such as ``3 Dec 2026``.
    """
    d = datetime.date.fromisoformat(iso)
    return f'{d.day} {"Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()[d.month - 1]} {d.year}'


def section(entries, titles, app):
    """Write the history as a section of the guide.

    Parameters
    ----------
    entries : list of dict
        The guide's history, oldest first.
    titles : dict
        Each section's title, by id.
    app : str
        The guide's short name.

    Returns
    -------
    str
        A ``<section>`` like the ones in ``sections/``, the newest entry first.
    """
    newest = entries[:-SHOWN - 1:-1]
    cards = ''.join(f'<li><a href="#{SECTION}--{e["id"]}"><b>{html.escape(e["title"])}</b><span>{counts(e)}</span>'
                    f'<span><code>{e["to"][:7]}</code> · {_date(e["date"])}</span><span>{html.escape(decided(e))}</span></a></li>' for e in newest)
    older = f' The {len(entries) - SHOWN} before these are in <code>history.json</code> in the guide’s folder.' if len(entries) > SHOWN else ''
    return (f'<section id="{SECTION}">\n<h2>Guide history</h2>\n<p class="sub">What this guide used to say, which commit changed it, and who approved that.{older}</p>\n'
            f'<div class="hist"><div class="hist-grid"><nav aria-label="Entries"><ol>{cards}</ol></nav><div class="hist-entries">'
            + ''.join(_entry(e, titles, app) for e in newest) + '</div></div></div>\n</section>')
