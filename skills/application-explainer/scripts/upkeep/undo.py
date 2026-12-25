#!/usr/bin/env python3
"""Take one update to a guide back.

    python3 undo.py <guide>             # the updates that can be taken back, newest first
    python3 undo.py <guide> <entry>     # take this one back. The page shows its id under Guide history

The old wording comes back. If the code has moved on from it, which is usually why it was changed, the page marks it as behind
again. Line numbers that a script fixed stay fixed. The history keeps the update, and gets an entry that says it was taken back.
Either all of it happens or nothing does.
"""
import argparse
import json
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import shared.paths  # noqa: E402,F401  (the engine's folder)
from checks import progress  # noqa: E402
from shared.console import utf8  # noqa: E402
from shared.guide_files import git, section_text, write  # noqa: E402
from upkeep import history, keep_current  # noqa: E402
from upkeep.check_statements import guides_for  # noqa: E402
from upkeep.ledger import load, make, save  # noqa: E402
from evidence.statements import in_section  # noqa: E402

FILES = ('sections', 'diagrams.py')


def can_go(e):
    """Tell whether an entry changed wording that is still in the guide.

    Parameters
    ----------
    e : dict
        The entry.

    Returns
    -------
    bool
        True for one that can be taken back.
    """
    return bool(e.get('changes')) and not e.get('undone')


def put_back(guide, entry, commit):
    """Write the old wording into the guide's files.

    Parameters
    ----------
    guide : str
        Its folder.
    entry : dict
        The update to take back.
    commit : str
        Its commit in the guide's own history.

    Returns
    -------
    bool
        False when the wording was changed again since, so there is nothing to put the old one in place of.
    """
    patch = subprocess.run(['git', '-C', guide, 'diff', '-U1', commit, commit + '^', '--', *FILES], capture_output=True).stdout
    if subprocess.run(['git', '-C', guide, 'apply', '-'], input=patch, capture_output=True).returncode == 0:
        return True
    # A line number next to it, or in it, was fixed since. Then find each statement by its wording.
    texts = {}
    for c in entry['changes']:
        sid = c['section']
        text = texts.get(sid) or section_text(guide, sid)
        old = git(guide, 'show', f'{commit}^:sections/{sid}.html', check=False) or ''
        was = next((s for s in in_section(old, sid) if s['id'] == c['id']), None)
        now = [s for s in in_section(text, sid) if s['id'] in c['now']]
        if c['kind'] == 'box' or not was or not now or len(now) != len(c['now']):
            return False
        texts[sid] = text[:now[0]['at']] + old[was['at']:was['stop']] + text[now[-1]['stop']:]
    for sid, text in texts.items():
        write(os.path.join(guide, 'sections', sid + '.html'), text)
    return True


def undo(guide, eid):
    """Take an update back, build the guide and commit it.

    Parameters
    ----------
    guide : str
        Its folder. Everything in it is committed.
    eid : str
        The entry's id.
    """
    entries = history.load(guide)
    entry = next((e for e in entries if e['id'] == eid), None)
    if not entry or not can_go(entry):
        sys.exit(f'{eid} is not an update that can be taken back. Run undo.py {guide} to list them.')
    if not keep_current.is_clean(guide):
        sys.exit('The guide has changes that aren\'t committed. Commit them first, so that only this update is taken back.')
    commit = (git(guide, 'log', '-1', '--format=%H', f'--grep=^Engram-Entry: {eid}$', check=False) or '').strip()
    if not commit:
        sys.exit('This update has no commit of its own, because the guide had other changes in it then. Reword it with update.py instead.')
    then, ledger = json.loads(git(guide, 'show', commit + '^:statements.json')), load(guide)
    record = os.path.join(guide, 'progress.json')
    log = progress.load(record, progress.EMPTY)
    stood = progress.standing(guide, log)
    if not put_back(guide, entry, commit):
        sys.exit('That wording was changed again since, so it can\'t be taken back by itself. Take the later update back first, or reword it.')
    ids = {c['id'] for c in entry['changes']}
    late = [s for s in then['statements'] if s['id'] in ids and s.get('behind')]
    made, wrong = make(guide, dict(statements=late + [s for s in ledger['statements'] if s.get('behind')], lines={**then['lines'], **ledger['lines']}))
    if wrong:
        subprocess.run(['git', '-C', guide, 'checkout', '-q', '--', '.'], check=True)
        sys.exit('Nothing was taken back. The old wording points at code that isn\'t there any more:\n' + '\n'.join(f'  ✗ {w}' for w in wrong))
    save(guide, made)
    progress.stamp(guide, log, stood)
    if os.path.exists(record):
        progress.dump(record, log)
    title = f'Took back: {entry["title"]}'
    back = [dict(c, id=(c['now'] or [''])[0], now=[c['id']], since=made['commit'],
                 **({} if c['kind'] == 'quote' else dict(before=c['after'], after=c['before']))) for c in entry['changes']]
    new = history.add(guide, {'title': title, 'from': made['commit'], 'to': made['commit'], 'by': 'person', 'changes': back})
    history.save(guide, [dict(e, undone=new) if e['id'] == eid else e for e in history.load(guide)])
    problem = keep_current.build(guide)
    keep_current.commit(guide, title, 'person', [f'{c["section"]}: the wording from before {commit[:7]} is back' for c in back], new)
    n = sum(bool(s.get('behind')) for s in made['statements'])
    print(f'✓ Taken back: {entry["title"]}. ' + (f'{progress.plural(n, "statement")} behind the code now. update.py lists them' if n else 'Every statement matches the code.'))
    if problem:
        sys.exit(f'✗ The page did not build: {problem}')


def main():
    """List what can be taken back, or take one back."""
    utf8()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('guide')
    ap.add_argument('entry', nargs='?')
    a = ap.parse_args()
    guides = guides_for(a.guide)
    if len(guides) > 1:
        sys.exit('More than one guide is next to it. Name one:\n' + '\n'.join(guides))
    if a.entry:
        undo(guides[0], a.entry)
        return
    found = [e for e in reversed(history.load(guides[0])) if can_go(e)]
    print('\n'.join(f'{e["id"]}  {e["date"]}  {e["title"]}' for e in found) or 'No update to this guide can be taken back.')


if __name__ == '__main__':
    main()
