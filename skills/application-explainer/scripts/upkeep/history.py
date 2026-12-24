"""Keeps a guide's history: what it used to say, what it says since, and who decided that.

The history is in ``history.json`` in the guide's folder, oldest entry first. Other scripts import this and add to it. The page
shows it as Guide history. An entry holds:

    id                an id that stays the same. The commit of new wording has it as ``Engram-Entry``
    title, date
    from, to          the app's commits before and after
    by, who           ``person`` said yes, or once said to stop asking (``rule``), or it took no one's word (``script``)
    changes           each new wording: its section, kind, where it stands, before and after
    fixed             each place that a script moved: its section, was and now
    again             each statement that was read again and is still true
    branch            the branch whose pull request it was approved in
    sections, statements    how many there were, for the first entry and for one that adds sections
"""
import datetime
import hashlib
import html
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from shared.guide_files import git, parts, read, section_text, settings, write  # noqa: E402

FILE = 'history.json'
AGENTS = ('claude', 'engram')       # names git may have that aren't a person's


def load(guide):
    """Read a guide's history.

    Parameters
    ----------
    guide : str
        Its folder.

    Returns
    -------
    list of dict
        Its entries, oldest first.
    """
    return json.loads(read(os.path.join(guide, FILE)) or '[]')


def save(guide, entries):
    """Write a guide's history, one entry on a line.

    Parameters
    ----------
    guide : str
        Its folder.
    entries : list of dict
        Its entries, oldest first.
    """
    write(os.path.join(guide, FILE), '[\n' + ',\n'.join(json.dumps(e, ensure_ascii=False) for e in entries) + '\n]\n')


def today():
    """Tell the date.

    Returns
    -------
    str
        Such as ``2026-12-23``. ``SOURCE_DATE_EPOCH`` sets it, so that a build can be repeated.
    """
    epoch = os.environ.get('SOURCE_DATE_EPOCH')
    return (datetime.datetime.fromtimestamp(int(epoch), datetime.timezone.utc).date() if epoch else datetime.date.today()).isoformat()


def someone(guide):
    """Name the person who works on a guide.

    Parameters
    ----------
    guide : str
        Its folder.

    Returns
    -------
    str
        The name git has. Nothing when it has none, or when it's an agent's.
    """
    name = (git(guide, 'config', 'user.name', check=False) or '').strip()
    return '' if name.lower() in AGENTS else name


def wording(block):
    """Reduce a statement's HTML to its words, with bold and code kept.

    Parameters
    ----------
    block : str
        The whole element.

    Returns
    -------
    str
        HTML with only ``<b>``, ``<i>`` and ``<code>``, without attributes.
    """
    text = re.sub(r'</t[dh]>\s*<t[dh][^>]*>', ' · ', block)
    text = re.sub(r'<(/?)(?:strong|b)\b[^>]*>', r'<\1b>', text)
    text = re.sub(r'<(/?)(?:em|i)\b[^>]*>', r'<\1i>', text)
    text = re.sub(r'<code\b[^>]*>', '<code>', text)
    return ' '.join(re.sub(r'<(?!/?(?:b|i|code)>)[^>]*>', '', text).split())


def place(text, at):
    """Find the heading that a statement is under.

    Parameters
    ----------
    text : str
        The section's HTML.
    at : int
        Where the statement starts.

    Returns
    -------
    str
        The heading's text, such as ``5 · The order is saved``. Nothing when it's right under the section's title.
    """
    heads = re.findall(r'<h3[^>]*>(.*?)</h3>', text[:at], re.S)
    return html.unescape(re.sub(r'<[^>]+>', '', heads[-1])).strip() if heads else ''


def _follow(old, new):
    """Join two lists of places that moved.

    Parameters
    ----------
    old, new : list of dict
        ``section``, ``was`` and ``now`` for each, the earlier ones first.

    Returns
    -------
    list of dict
        One for each place, from where it first was to where it is now. Those that came back are left out.
    """
    out = [dict(f) for f in old]
    for f in new:
        before = next((o for o in out if (o['section'], o['now']) == (f['section'], f['was'])), None)
        if before:
            before['now'] = f['now']
        else:
            out.append(dict(f))
    return [f for f in out if f['was'] != f['now']]


def add(guide, entry):
    """Add an entry. It takes in the script's work just before it, so one update is one entry.

    Parameters
    ----------
    guide : str
        The guide's folder.
    entry : dict
        ``title``, ``from``, ``to``, ``by``, and what happened.

    Returns
    -------
    str
        The entry's id. Nothing when there was nothing to tell.
    """
    entries = load(guide)
    last = entries[-1] if entries else {}
    if last.get('by') == 'script' and 'sections' not in last:
        entries.pop()
        entry = dict(entry, **{'from': last['from']}, fixed=_follow(last.get('fixed', []), entry.get('fixed', [])),
                     again=last.get('again', []) + [s for s in entry.get('again', []) if s not in last.get('again', [])])
    entry = {k: v for k, v in entry.items() if v or k == 'who'}
    if not any(entry.get(k) for k in ('changes', 'fixed', 'again', 'sections')):
        save(guide, entries)
        return ''
    entry['date'] = today()
    if entry['by'] != 'script':
        entry.setdefault('who', someone(guide))
    before = entries[-1]['id'] if entries else ''
    entry['id'] = hashlib.sha256((before + json.dumps(entry, sort_keys=True)).encode()).hexdigest()[:7]
    save(guide, entries + [entry])
    return entry['id']


def begin(guide, ledger, first=False):
    """Start a guide's history, or note the sections it has gained.

    Parameters
    ----------
    guide : str
        Its folder.
    ledger : dict
        Its ledger.
    first : bool, optional
        The guide is being written now, so this is about its first version. Otherwise it was there before its history was.
    """
    entries, cfg = load(guide), settings(guide)
    titles = {sid: title for part in parts(cfg) for sid, title in part['sections'] if section_text(guide, sid)}
    counted = dict(to=ledger['commit'], sections=list(titles), statements=len(ledger['statements']))
    if len(entries) == 1 and first:
        entries = []        # still being written: count again
    if not entries:
        save(guide, [])
        add(guide, dict(title='First guide' if first else 'Start of this history', by='person' if first else 'script', **counted))
        return
    known = {sid for e in entries for sid in e.get('sections', [])}
    new = [sid for sid in titles if sid not in known]
    if new:
        named = ', '.join(titles[s] for s in new[:3]) + (f' and {len(new) - 3} more' if len(new) > 3 else '')
        n = sum(s['section'] in new for s in ledger['statements'])
        add(guide, dict(title=f'Added {named}', by='person', **dict(counted, sections=new, statements=n)))
