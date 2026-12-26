"""Keeps wording that was approved in a pull request until the code it describes is on the guide's branch.

It waits in ``waiting.json`` in the guide's folder, by branch. ``pr_docs.py`` puts it there, and ``keep_current.py`` calls
``land()`` after each step forward. How the pull request was merged doesn't matter: wording goes in when every line it rests on is
there, word for word, and the statement it replaces is behind.
"""
import datetime
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import shared.paths  # noqa: E402,F401  (the engine's folder)
from shared.guide_files import git, read, write  # noqa: E402
from upkeep import anchors, history  # noqa: E402
from upkeep.check_statements import Change  # noqa: E402
from upkeep.ledger import Repo  # noqa: E402
from evidence.statements import in_section, places  # noqa: E402

FILE = 'waiting.json'
KEPT = 180      # days after which wording for a branch that never landed is dropped


def load(guide):
    """Read what waits.

    Parameters
    ----------
    guide : str
        The guide's folder.

    Returns
    -------
    dict
        For each branch: ``head``, ``title``, ``by``, ``who``, ``date`` and ``changes``. A change that is ``same`` was read again there
        and is still true, so only its lines change.
    """
    return json.loads(read(os.path.join(guide, FILE)) or '{}')


def save(guide, waiting):
    """Write what waits, or take the file away when nothing does.

    Parameters
    ----------
    guide : str
        The guide's folder.
    waiting : dict
        As ``load()`` gives it.
    """
    path = os.path.join(guide, FILE)
    if waiting:
        write(path, json.dumps(waiting, indent=1, ensure_ascii=False) + '\n')
    elif os.path.exists(path):
        os.remove(path)


def fit(change, moved, repo):
    """Fit new wording to a commit.

    Parameters
    ----------
    change : dict
        ``section``, ``kind``, ``after``, ``src`` for a diagram box, and ``marks``, a fingerprint for each source.
    moved : Change
        What happened to the code since the wording was approved.
    repo : Repo
        The repo at the commit.

    Returns
    -------
    str or None
        The wording with its lines as they are there. None when something it rests on is different, or it rests on no code.
    """
    moves = {}
    for ref, mark in change['marks'].items():
        if ref.startswith('no '):
            pattern, where = ref[3:].rsplit(' in ', 1)
            if len(repo.matches(pattern, where.split())) != mark:
                return None
            continue
        (path, first, last), = places(ref)
        now = moved.place(path, first, last, mark) if first else moved.now(path) or path
        if not now or not first and repo.fingerprint(now) != mark:
            return None
        if now != ref:
            moves[ref] = now
    if not change['marks'] or moves and change['kind'] == 'box':
        return None
    if not moves:
        return change['after']
    ids = [s['id'] for s in in_section(change['after'], change['section'])]
    return anchors.in_text(change['after'], change['section'], {i: moves for i in ids})


def put_in(guide, item):
    """Put the wording of one branch in a guide, as far as it fits.

    Parameters
    ----------
    guide : str
        The guide's folder. It's at the commit to fit.
    item : dict
        What waits for the branch.

    Returns
    -------
    tuple
        The update with what it changed, and the changes that are left.
    """
    from upkeep.update import Update
    u, ready, left = Update(guide), [], []
    known = git(u.repo.path, 'rev-parse', '-q', '--verify', item['head'] + '^{commit}', check=False)
    moved = Change(Repo(u.repo.path, item['head']) if known else None, u.repo)
    # Nothing marks a statement that a reader found wrong. So its new wording goes in with the rest, once some of that fits.
    here = known and git(u.repo.path, 'merge-base', '--is-ancestor', item['head'], u.ledger['commit'], check=False) is not None
    for c in sorted(item['changes'], key=lambda c: bool(c.get('found'))):
        after = fit(c, moved, u.repo) if c['id'] in u.behind or c.get('found') and (here or ready) else None
        if after is not None and c['id'] not in u.behind:
            if c['id'] not in {s['id'] for s in u.ledger['statements']}:
                left.append(c)
                continue
            u.found_wrong([c['id']])
        if after is None:
            left.append(c)
            continue
        try:
            u.draft(u.behind[c['id']], after, c.get('src'))
        except SystemExit:
            left.append(c)
            continue
        u.drafts[c['id']].update(agreed=True, shown=True, same=c.get('same', False))
        ready.append(c['id'])
    if ready:
        u.apply(ready)
    u.keep()
    return u, left


def land(guide):
    """Put in the approved wording whose code has arrived, one branch at a time.

    Parameters
    ----------
    guide : str
        The guide's folder, at the commit it follows now.

    Yields
    ------
    tuple
        The title, who decided it (``person`` or ``rule``), the history entry's id, and a line for each change. The guide's files
        have only this branch's changes, and those before it, when it's given.
    """
    waiting = load(guide)
    for name, item in list(waiting.items()):
        u, left = put_in(guide, item)
        entry = ''
        if u.changes or u.again:
            at = u.ledger['commit']
            entry = history.add(guide, {'title': item['title'], 'from': u.changes[0]['since'] if u.changes else at, 'to': at, 'by': item['by'], 'who': item['who'], 'changes': u.changes, 'again': u.again, 'branch': name})
        merged = git(u.repo.path, 'merge-base', '--is-ancestor', item['head'], u.ledger['commit'], check=False) is not None
        old = (datetime.date.fromisoformat(history.today()) - datetime.date.fromisoformat(item['date'])).days > KEPT
        if entry or merged or old or not left:      # what's left stays marked on the page, and is read again like the rest
            del waiting[name]
            save(guide, waiting)
        if entry:
            yield (item['title'], item['by'], entry, [f'{c["section"]}: reworded as approved in the pull request' for c in u.changes]
                   + [f'{s["section"]}: “{s["text"][:160]}” was read again there, and is still true' for s in u.again])
