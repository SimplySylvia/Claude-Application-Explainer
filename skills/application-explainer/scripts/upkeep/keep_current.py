#!/usr/bin/env python3
"""Bring a guide up to the repo's current commit, as far as a script can.

    python3 keep_current.py <guide or repo>     # now, for one guide or for every guide next to a repo
    python3 keep_current.py <guide> --here      # also when another branch than the guide's is checked out
    python3 keep_current.py --hook              # from Claude Code after a git command; reads the call from stdin

It compares each statement's lines with the commit (check_statements.py), and then:

    moved          writes the new line numbers into the guide. The lines are the same, so there is nothing to judge
    changed        marks the statement as behind, on the page and in statements.json, until update.py says it was read again
    true again     takes the mark off, when the lines are back as they were
    waiting        puts in wording that was approved in a pull request, once its code is here (waiting.py)

No other wording changes, and no model is involved. The guide is built again and gets a commit of its own, unless someone has
changes in it that aren't committed.

A guide follows one branch, normally the one that pull requests go into (branch.py). With another one checked out nothing in the
guide changes. --hook then tells Claude how many statements the branch would leave behind, so a pull request can say so.

With --hook it never fails and never holds anything up: Claude Code runs it in the background. It only touches guides that
were finished on this computer, because building one runs its Python. ``git config engram.check false`` in a guide's folder
turns that off, and ``true`` turns it on.
"""
import argparse
import json
import os
import re
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from checks import progress  # noqa: E402
from shared.console import utf8  # noqa: E402
from shared.guide_files import git, read, repo_of, section_text, settings, write  # noqa: E402
from upkeep import anchors, branch, history, loose_ends, waiting  # noqa: E402
from upkeep.check_statements import Checker, check, guides_for, only_places  # noqa: E402
from upkeep.ledger import all_statements, key_of, load, make, plain_ref, save  # noqa: E402

# The git commands that add commits to the branch you're on. Switching branches isn't one: a guide follows one line of work.
MOVES_ON = re.compile(r'\bgit\b[^|;&\n]*\s(?:commit|merge|pull|rebase|cherry-pick|revert|am)\b')
LOCK_AGE = 300      # seconds after which a lock was left behind by something that stopped


def set_commit(guide, commit):
    """Record the commit that a guide is about, in its settings and its footer.

    Parameters
    ----------
    guide : str
        Its folder.
    commit : str
        The commit.
    """
    path = os.path.join(guide, 'guide_config.py')
    text, old = read(path), getattr(settings(guide), 'SOURCE_COMMIT', '') or ''
    text, n = re.subn(r'^SOURCE_COMMIT = .*$', f"SOURCE_COMMIT = '{commit}'", text, flags=re.M)
    text += '' if n else f"\nSOURCE_COMMIT = '{commit}'\n"
    if len(old) >= 7:
        text = re.sub(rf'^(FOOTER = .*?)\b{old[:7]}[0-9a-f]*', lambda m: m.group(1) + commit[:7], text, flags=re.M)
    write(path, text)


def _box(s, guide_boxes):
    """Find a diagram box from its statement.

    Parameters
    ----------
    s : dict
        The statement.
    guide_boxes : dict
        Diagram and node id, by statement id.

    Returns
    -------
    tuple or None
        The diagram and the node id. None for a statement in a section.
    """
    return guide_boxes.get(s['id']) if s['kind'] == 'box' else None


def boxes_of(guide, cfg):
    """List a guide's diagram boxes.

    Parameters
    ----------
    guide : str
        Its folder.
    cfg : module
        Its settings.

    Returns
    -------
    dict
        Diagram and node id, by statement id.
    """
    import diagram
    all_statements(guide, cfg)       # loads diagrams.py
    out = {}
    for name, draw in diagram.REGISTRY.items():
        drawing = draw()[0]
        out.update({sid: (name, nid) for nid, sid in drawing.ids.items()})
    return out


def rewrite(guide, statements, moves):
    """Write new places into a guide's files.

    Parameters
    ----------
    guide : str
        Its folder.
    statements : list of dict
        Its statements, with ``id``, ``section`` and ``kind``.
    moves : dict
        For each one that moved, by id: where things are now, by where they were.
    """
    cfg = settings(guide)
    for sid in sorted({s['section'] for s in statements if s['id'] in moves and s['kind'] != 'box'}):
        text = section_text(guide, sid)
        new = anchors.in_text(text, sid, moves)
        if new != text:
            write(os.path.join(guide, 'sections', sid + '.html'), new)
    known = boxes_of(guide, cfg) if any(s['kind'] == 'box' and s['id'] in moves for s in statements) else {}
    drawn = {_box(s, known): moves[s['id']] for s in statements if s['id'] in moves and _box(s, known)}
    path = os.path.join(guide, 'diagrams.py')
    if drawn:
        text = read(path)
        new = anchors.in_boxes(text, drawn)
        if new != text:
            write(path, new)


def bring_forward(guide, at='HEAD'):
    """Bring one guide's sources up to a commit.

    Parameters
    ----------
    guide : str
        Its folder. It has a statements.json.
    at : str, optional
        The commit.

    Returns
    -------
    dict
        ``from`` and ``to``, the commits; ``fixed``, each place that moved with its ``section``, ``was`` and ``now``;
        ``read``, the ids of the statements that are behind; ``again``, those that are true again; and ``listed``, the
        problems on the receipt whose code changed just now.
    """
    last, result = load(guide), check(guide, at)
    old = {s['id']: s for s in last['statements']}
    before, loose = [s['id'] for s in all_statements(guide, settings(guide))], only_places(guide)
    moves, carried, lines, fixed, again = {}, [], {}, [], []
    for s in result['statements']:
        row = old[s['id']]
        if s['state'] in ('changed', 'found') or row.get('behind', {}).get('found'):     # what a reader found wrong stays so, whatever its lines do
            since = row.get('behind', {}).get('at', result['from'])
            rests = [key_of(plain_ref(r), since) for r in row.get('rests', [])]
            lines.update({key: last['lines'][r] for key, r in zip(rests, row.get('rests', []))})
            broke = [x['what'] for x in s['links'] if x['state'] in ('changed', 'found')]
            behind = dict(at=since, seen=row.get('behind', {}).get('seen', result['to']), broke=broke)
            if row.get('behind', {}).get('wrong'):
                behind['wrong'] = True
            if row.get('behind', {}).get('found'):
                behind['found'] = True
            carried.append(dict(row, **(dict(rests=rests) if rests else {}), behind=behind))
            continue
        if s['state'] == 'moved':
            moves[s['id']] = {x['what']: x['now'] for x in s['links'] if x['state'] == 'moved'}
            fixed += [dict(section=s['section'], was=x['what'], now=x['now']) for x in s['links'] if x['state'] == 'moved']
        if row.get('behind'):
            again.append(s['id'])
    record = os.path.join(guide, 'progress.json')
    log = progress.load(record, progress.EMPTY)
    stood = progress.standing(guide, log)
    rewrite(guide, result['statements'], moves)
    marked = {p['what'] for p in loose_ends.problems(guide) if p.get('changed')}
    loose_ends.follow_problems(guide, Checker(repo_of(guide, settings(guide)), result['to']), result['from'])
    set_commit(guide, result['to'])
    ledger, _ = make(guide, dict(statements=carried, lines=lines))
    # Prove it: a statement that moved has to rest on the very same lines. One that doesn't is read again like the rest.
    now = {was: row for was, row in zip(before, ledger['statements'])}
    for sid in moves:
        want = [last['lines'][r]['hash'] for r in old[sid].get('rests', [])]
        if sid not in loose and [ledger['lines'][r]['hash'] for r in now[sid].get('rests', [])] != want:
            rests = [key_of(plain_ref(r), result['from']) for r in old[sid]['rests']]
            lines.update({key: last['lines'][r] for key, r in zip(rests, old[sid]['rests'])})
            carried.append(dict(old[sid], id=now[sid]['id'], text=now[sid]['text'], rests=rests,
                                behind=dict(at=result['from'], seen=result['to'], broke=[plain_ref(r) for r in rests])))
            fixed = [f for f in fixed if f['was'] not in moves[sid] or f['section'] != old[sid]['section']]
    ledger, _ = make(guide, dict(statements=carried, lines=lines))
    save(guide, ledger)
    fixed = [f for i, f in enumerate(fixed) if f not in fixed[:i]]
    if stood:
        progress.stamp(guide, log, stood)
        progress.dump(record, log)
    return {'from': result['from'], 'to': result['to'], 'fixed': fixed, 'again': again,
            'read': [s['id'] for s in ledger['statements'] if s.get('behind')],
            'listed': [p['what'] for p in loose_ends.problems(guide) if p.get('changed') and p['what'] not in marked]}


def is_clean(guide):
    """Find out whether a guide has a git history of its own with everything committed.

    Parameters
    ----------
    guide : str
        Its folder.

    Returns
    -------
    bool
        False when someone is in the middle of something there.

    Notes
    -----
    Git for Windows can check files out with other line endings than the scripts write. Its status then lists a file that was
    written again as changed, with no difference in it.
    """
    top = git(guide, 'rev-parse', '--show-toplevel', check=False)
    if not top or os.path.realpath(top.strip()) != os.path.realpath(guide):
        return False
    rows = git(guide, 'status', '--porcelain').splitlines()
    return not rows or all(row.startswith(' M ') for row in rows) and not git(guide, 'diff', '--name-only', '--no-ext-diff')


def commit(guide, title, by, notes=(), entry=''):
    """Commit a guide's files to its own history.

    Parameters
    ----------
    guide : str
        Its folder.
    title : str
        What happened.
    by : {'script', 'person', 'rule'}
        Who decided it.
    notes : sequence of str, optional
        A line for each change.
    entry : str, optional
        The id of its entry in the guide's history.
    """
    text = '\n'.join([title, '', *notes, *([''] if notes else []), f'Engram-By: {by}', *([f'Engram-Entry: {entry}'] if entry else [])])
    who = [] if git(guide, 'config', 'user.email', check=False) else ['-c', 'user.name=Engram', '-c', 'user.email=engram@localhost']
    subprocess.run(['git', '-C', guide, 'add', '-A'], capture_output=True)
    subprocess.run(['git', '-C', guide, *who, 'commit', '-q', '--no-verify', '-m', text], capture_output=True)


def build(guide):
    """Build a guide's page, and the hub it's on.

    Parameters
    ----------
    guide : str
        Its folder.

    Returns
    -------
    str
        What went wrong, or nothing.
    """
    r = subprocess.run([sys.executable, os.path.join(guide, 'build', 'build.py')], capture_output=True, text=True, encoding='utf-8', errors='replace')
    return '' if r.returncode == 0 else (r.stderr.strip().split('\n') or ['the build failed'])[-1]


def put_in_waiting(guide, clean, got):
    """Put in wording that was approved in a pull request and whose code is here now, with a commit for each.

    Parameters
    ----------
    guide : str
        The guide's folder.
    clean : bool
        Nobody has changes in it that aren't committed.
    got : dict
        What ``bring_forward()`` gave. ``read`` and ``problem`` are changed in place.

    Returns
    -------
    int
        How many statements have new wording.
    """
    record = os.path.join(guide, 'progress.json')
    log = progress.load(record, progress.EMPTY)
    n, stood = 0, progress.standing(guide, log)
    for title, by, entry, notes in waiting.land(guide):
        n += len(notes)
        progress.stamp(guide, log, stood)
        if os.path.exists(record):
            progress.dump(record, log)
        got['problem'] = build(guide)
        if clean:
            commit(guide, title, by, notes, entry)
    if n:
        got['read'] = [s['id'] for s in load(guide)['statements'] if s.get('behind')]
        progress.dump(os.path.join(guide, 'qa', 'status.json'), progress.view(guide, log))
    return n


def keep(guide, at='HEAD'):
    """Bring a guide up to a commit, build it, and record what happened.

    Parameters
    ----------
    guide : str
        Its folder.
    at : str, optional
        The commit.

    Returns
    -------
    dict or None
        What ``bring_forward()`` gives. None when the guide was already there, isn't finished, or is being changed right now.
    """
    record = os.path.join(guide, 'progress.json')
    log = progress.load(record, progress.EMPTY)
    ledger = load(guide)
    if not ledger or (os.path.exists(record) and log['stage'] != 'ready'):
        return None
    if git(repo_of(guide, settings(guide)), 'rev-parse', at + '^{commit}').strip() == ledger['commit']:
        return None
    lock = os.path.join(guide, 'qa', 'keep.lock')
    os.makedirs(os.path.dirname(lock), exist_ok=True)
    if os.path.exists(lock) and time.time() - os.path.getmtime(lock) > LOCK_AGE:
        os.remove(lock)
    try:
        os.close(os.open(lock, os.O_CREAT | os.O_EXCL))
    except FileExistsError:
        return None
    try:
        clean = is_clean(guide)
        if not history.load(guide):
            history.begin(guide, ledger)
        got = bring_forward(guide, at)
        log = progress.load(record, progress.EMPTY)
        log['after'] = {k: got[k] for k in ('from', 'to', 'fixed')}
        if os.path.exists(record):
            progress.dump(record, log)
        entry = history.add(guide, {'title': f'Followed the code to {got["to"][:7]}', 'from': got['from'], 'to': got['to'], 'by': 'script', 'fixed': got['fixed']})
        got['problem'] = build(guide)
        progress.dump(os.path.join(guide, 'qa', 'status.json'), progress.view(guide, log))
        if clean:
            commit(guide, f'Follow the code to {got["to"][:7]}: ' + summary(got), 'script', [f'{f["section"]}: {f["was"]} is now {f["now"]}' for f in got['fixed']], entry)
        got['landed'] = put_in_waiting(guide, clean, got)
        return got
    finally:
        os.remove(lock)


def summary(got):
    """Say what happened in one line.

    Parameters
    ----------
    got : dict
        What ``keep()`` gave.

    Returns
    -------
    str
        Such as ``5 sources moved and fixed. 2 statements to read again``.
    """
    n, m = len(got['fixed']), len(got['read'])
    out = ([f'{progress.plural(n, "source")} moved and fixed'] if n else []) + ([f'{progress.plural(len(got["again"]), "statement")} true again'] if got['again'] else [])
    out += [f'{progress.plural(got["landed"], "statement")} settled in a pull request put in'] if got.get('landed') else []
    out += [f'{progress.plural(m, "statement")} to read again' if m else 'every statement matches the code']
    return '. '.join(out + ([f'{progress.plural(len(got["listed"]), "listed problem")} to look at again'] if got['listed'] else []))


def hook():
    """Do it for Claude Code: read the call from stdin, and tell Claude what was found."""
    call = json.load(sys.stdin)
    started = call.get('hook_event_name') == 'SessionStart'
    if not started and not MOVES_ON.search((call.get('tool_input') or {}).get('command') or ''):
        return
    top = git(call.get('cwd') or '.', 'rev-parse', '--show-toplevel', check=False)
    if not top:
        return
    from start.new_hub import guides_beside
    repo = os.path.realpath(top.strip())
    said, elsewhere = [], []
    for guide in guides_beside(os.path.join(os.path.dirname(repo), '.none'), repo):
        if (git(guide, 'config', '--local', '--type=bool', 'engram.check', check=False) or '').strip() != 'true' or not load(guide):
            continue
        if branch.is_elsewhere(guide, repo):
            told = branch.news(guide, repo)
            elsewhere += [told] if told else []
            continue
        if started and git(repo, 'merge-base', '--is-ancestor', load(guide)['commit'], 'HEAD', check=False) is None:
            continue        # another branch is checked out
        got = keep(guide)
        if got:
            said.append(f'{os.path.basename(guide)} at {got["to"][:7]}: {summary(got)}.' + (f' The page did not build: {got["problem"]}' if got['problem'] else '')
                        + (f' Guide folder: {guide}' if got['read'] else ''))
    text = ''
    if said:
        text = 'Engram checked the guide to this repo against the new commit, in the background.\n' + '\n'.join(said)
        if any('to read again' in x for x in said):
            text += ('\nFinish what the user asked for first. Then say this in one line, and offer to read those statements again with the '
                     'update-guide skill.' + ('' if any('put in' in x for x in said) else ' Nothing in the guide\'s wording has changed.'))
        if any('put in' in x for x in said):
            text += '\nSay in one line that the guide now has the wording that was approved in the pull request.'
        if any('to look at again' in x for x in said):
            text += '\nThe code of a problem that the guide lists has changed, so it may be fixed. Offer in one line to look, with the update-guide skill.'
    if elsewhere:
        text = '\n'.join(filter(None, [text, 'Engram checked this branch against the guide to this repo. The guide follows another branch, so nothing in it changed.',
                                       *elsewhere, 'Say nothing about this now. When you open or update a pull request for the branch, use the docs-in-pr skill first.']))
    if text:
        print(json.dumps(dict(hookSpecificOutput=dict(hookEventName=call.get('hook_event_name') or 'PostToolUse', additionalContext=text))))


def main():
    """Bring guides forward, for a person or for Claude Code."""
    utf8()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('guide', nargs='?')
    ap.add_argument('--hook', action='store_true')
    ap.add_argument('--here', action='store_true')
    a = ap.parse_args()
    if a.hook:
        try:
            hook()
        except (Exception, SystemExit) as e:      # a guide that can't be checked is no reason to bother anyone's commit
            print(f'keep_current.py: {e}', file=sys.stderr)
        sys.exit(0)
    if not a.guide:
        ap.error('name a guide or a repo')
    for guide in guides_for(a.guide):
        repo = repo_of(guide, settings(guide))
        if branch.is_elsewhere(guide, repo) and not a.here:
            print(f'{os.path.basename(guide)} follows {branch.followed(guide, repo)}, and {branch.current(repo) or "a commit"} is checked out. Nothing changed. --here goes to this commit anyway.')
            continue
        got = keep(guide)
        print('explainer-status: ' + os.path.join(guide, 'qa', 'status.json').replace(os.sep, '/'))
        print(f'{os.path.basename(guide)} at {got["to"][:7]}: {summary(got)}.' if got else f'{os.path.basename(guide)}: nothing to do. '
              'It is at this commit already, not finished yet, or being updated right now.')
        for f in got['fixed'] if got else []:
            print(f'  ✓ {f["section"]}: {f["was"]} is now {f["now"]}')
        if got and got['problem']:
            sys.exit(f'✗ The page did not build: {got["problem"]}')


if __name__ == '__main__':
    main()
