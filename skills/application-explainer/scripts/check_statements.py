#!/usr/bin/env python3
"""Find the statements in a guide that a change to the code may have broken. No model is involved.

    python3 check_statements.py <guide>                 # against the repo's current commit
    python3 check_statements.py <guide> --at <commit>   # or another one
    python3 check_statements.py <guide> --json          # everything, for another script
    python3 check_statements.py <guide> --about "empty cart"   # the statements closest to these words, whatever their state

The guide can also be the repo, when the guide is in a folder next to it.

It compares what statements.json recorded with the repo, and says one of these for each thing a statement rests on:

    unchanged   the same lines in the same place
    moved       the same lines somewhere else
    changed     different lines, or none: read the statement again
    found       a search that found nothing finds something now: read the statement again

The same guide and commit always give the same bytes: no times, no absolute paths, and the guide's own order. Exit code 1 when
something has to be read again.
"""
import argparse
import json
import os
import re
import sys

from guide_files import git, read, repo_of, settings
from ledger import Repo, name_of
from statements import places

STATES = ('unchanged', 'moved', 'changed', 'found')
COMMON = set('what when where which who why how does did the and for with that this from into are was has have can will happens happen someone something'.split())
WORDS = dict(unchanged='✓ True', moved='↻ Moved', changed='◆ To read again', found='◆ To read again')


class Change:
    """What happened to a repo's files between two commits.

    Parameters
    ----------
    old, new : Repo
        The repo at each commit.
    """

    def __init__(self, old, new):
        self.old, self.new = old, new
        self.renamed, self._shifts = {}, {}
        rows = git(new.path, 'diff', '-z', '-M', '--name-status', '--diff-filter=R', '--no-ext-diff', old.commit, new.commit).split('\0')
        for i in range(0, len(rows) - 2, 3):
            self.renamed[rows[i + 1]] = rows[i + 2]

    def shift(self, path, now):
        """List where a file's lines were added and taken out.

        Parameters
        ----------
        path, now : str
            Its old and new path.

        Returns
        -------
        list of tuple
            ``(first old line, how many, how many new)`` for each place, from the top. A place with no old lines is after
            the line it names.
        """
        if path not in self._shifts:
            text = git(self.new.path, 'diff', '-U0', '--no-color', '--no-ext-diff', '--no-textconv', f'{self.old.commit}:{path}', f'{self.new.commit}:{now}')
            self._shifts[path] = [(int(a), int(n or 1), int(m or 1)) for a, n, m in
                                  re.findall(r'(?m)^@@ -(\d+)(?:,(\d+))? \+\d+(?:,(\d+))? @@', text)]
        return self._shifts[path]

    def place(self, path, first, last, mark):
        """Find where some lines are now.

        Parameters
        ----------
        path : str
            The file they were in.
        first, last : int
            Where they were.
        mark : str
            Their fingerprint.

        Returns
        -------
        str or None
            Their place now. None if they changed, or if more than one place has them.
        """
        now = path if path in self.new.files else self.renamed.get(path)
        if not now:
            return None
        by = 0
        for at, was, new in self.shift(path, now):
            start, end = (at, at + was - 1) if was else (at + 1, at)      # an insertion comes after line `at`
            if start <= last and (end >= first if was else start > first):
                break
            if start <= first:
                by += new - was
        else:
            if self.new.fingerprint(now, first + by, last + by) == mark:
                return name_of(now, first + by, last + by)
        n, size = len(self.new.lines(now)), last - first + 1
        want = self.old.lines(path)[first - 1:last]
        same = [i + 1 for i in range(n - size + 1) if self.new.lines(now)[i:i + size] == want]
        return name_of(now, same[0], same[0] + size - 1) if len(same) == 1 and ''.join(want).strip(' \t{}()[];,') else None


def check(guide, at='HEAD'):
    """Compare a guide's ledger with its repo.

    Parameters
    ----------
    guide : str
        The guide's folder.
    at : str, optional
        The commit to compare with.

    Returns
    -------
    dict
        ``from`` and ``to``, the commits, and ``statements``: each with its ``state``, and its ``links`` with theirs.
    """
    path = os.path.join(guide, 'statements.json')
    if not os.path.exists(path):
        sys.exit(f'{guide} has no statements.json. Run ledger.py on it first.')
    ledger, repo = json.loads(read(path)), repo_of(guide, settings(guide))
    old, new = Repo(repo, ledger['commit']), Repo(repo, at)
    change, links, out = Change(old, new), {}, []
    for ref, was in ledger['lines'].items():
        (name, first, last), = places(ref)
        if new.fingerprint(name, first, last) == was['hash'] and (not first or name not in new.files or old.files.get(name) == new.files[name]):
            links[ref] = dict(what=ref, state='unchanged')
            continue
        now = change.place(name, first, last, was['hash']) if first else None
        if not first and name in change.renamed and new.fingerprint(change.renamed[name]) == was['hash']:
            now = change.renamed[name]
        links[ref] = dict(what=ref, state='unchanged' if now == ref else 'moved' if now else 'changed')
        if now and now != ref:
            links[ref]['now'] = now
    seen = {}
    for s in ledger['statements']:
        rests = [links[ref] for ref in s.get('rests', [])]
        for a in s.get('absent', []):
            key = (a['pattern'], *a['in'])
            if key not in seen:
                seen[key] = new.matches(a['pattern'], a['in'])
            hits = seen[key]
            row = dict(what=f'no {a["pattern"]} in {" ".join(a["in"]) or "."}', state='found' if hits else 'unchanged')
            rests.append(dict(row, now=hits[0], times=len(hits)) if hits else row)
        state = max((r['state'] for r in rests), key=STATES.index, default='')
        out.append(dict(id=s['id'], section=s['section'], kind=s['kind'], text=s['text'], source=s['source'], state=state, links=rests))
    return {'from': old.commit, 'to': new.commit, 'statements': out}


def about(result, words):
    """Keep only the statements that have some words, best first.

    Parameters
    ----------
    result : dict
        What ``check()`` gave.
    words : str
        The words, in any order.

    Returns
    -------
    list of dict
        At most eight statements. Those with every word come first, then those with the most of them.
    """
    stems = [w[:-1] if w.endswith('s') and len(w) > 3 else w for w in re.findall(r'[\w-]{3,}', words.lower()) if w not in COMMON]
    scored = [(sum(w in s['text'].lower() for w in stems), -i, s) for i, s in enumerate(result['statements'])]
    best = max((n for n, _, _ in scored), default=0)
    return [s for n, _, s in sorted(scored, key=lambda x: x[:2], reverse=True) if n and n >= max(1, best - 1)][:8]


def lines_for(s):
    """Write one statement and what it rests on.

    Parameters
    ----------
    s : dict
        The statement, as ``check()`` gives it.

    Returns
    -------
    list of str
        Its lines.
    """
    word = WORDS[s['state']] if s['state'] else {'person': '· Someone said so', 'web': '· From the web'}.get(s['source'], '· Not from the code')
    out = [f'{word} · {s["section"]} · {s["text"][:300]}']
    for r in s['links']:
        after = {'unchanged': '', 'moved': f' is now {r.get("now")}', 'changed': ' changed',
                 'found': f': found {r.get("times")}, first in {r.get("now")}'}[r['state']]
        out.append(f'    {r["what"]}{after}')
    return out


def report(result):
    """Write the result for a person.

    Parameters
    ----------
    result : dict
        What ``check()`` gave.

    Returns
    -------
    list of str
        Its lines: counts, then what moved and what has to be read again.
    """
    groups = {k: [s for s in result['statements'] if s['state'] in v] for k, v in
              dict(true=['unchanged'], moved=['moved'], read=['changed', 'found']).items()}
    other = len(result['statements']) - sum(map(len, groups.values()))
    out = [f'{result["from"][:7]} to {result["to"][:7]} · {len(result["statements"])} statements',
           f'✓ {len(groups["true"])} true · ↻ {len(groups["moved"])} moved · ◆ {len(groups["read"])} to read again · {other} the code can\'t show']
    for s in groups['read'] + groups['moved']:
        out += ['', *lines_for(s)]
    return out


def guides_for(folder):
    """Find the guides that a folder means.

    Parameters
    ----------
    folder : str
        A guide, or a repo with guides next to it.

    Returns
    -------
    list of str
        Folders of guides with a ledger.
    """
    folder = os.path.realpath(os.path.expanduser(folder))
    if os.path.exists(os.path.join(folder, 'guide_config.py')):
        return [folder]
    from new_hub import guides_beside
    found = [g for g in guides_beside(os.path.join(os.path.dirname(folder), '.none'), folder)
             if os.path.exists(os.path.join(g, 'statements.json'))]
    if not found:
        sys.exit(f'There is no guide with a statements.json next to {folder}.')
    return found


def answer(guides, at, words):
    """Print the statements closest to a question, and hand them to the panel.

    Parameters
    ----------
    guides : list of str
        The guides to look in.
    at : str
        The commit to check them against.
    words : str
        The question's words.
    """
    import progress
    total = 0
    for guide in guides:
        found = about(check(guide, at), words)
        total += len(found)
        page = os.path.join(guide, settings(guide).OUTPUT_NAME + '.html')
        status = progress.view(guide, progress.load(os.path.join(guide, 'progress.json'), progress.EMPTY))
        status['answer'] = [dict(mark=WORDS[s['state']] if s['state'] else '· Not from the code', section=s['section'], text=s['text'][:200],
                                 rests=[r.get('now', r['what']) if r['state'] == 'moved' else r['what'] for r in s['links']]) for s in found]
        path = os.path.join(guide, 'qa', 'status.json')
        progress.dump(path, status)
        print('explainer-status: ' + path.replace(os.sep, '/'))
        for s in found:
            print('\n'.join([*lines_for(s), f'    {page}#{s["section"]}', '']))
    print(f'{total} statement{"" if total == 1 else "s"} matched' if total else 'The guide has nothing on this. Look in the code.')


def main():
    """Check one guide."""
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('guide')
    ap.add_argument('--at', default='HEAD', metavar='COMMIT')
    ap.add_argument('--json', action='store_true')
    ap.add_argument('--about', metavar='WORDS')
    a = ap.parse_args()
    guides = guides_for(a.guide)
    if a.about:
        answer(guides, a.at, a.about)
        return
    if len(guides) > 1:
        sys.exit('More than one guide is next to it. Name one:\n' + '\n'.join(guides))
    result = check(guides[0], a.at)
    print(json.dumps(result, indent=1, ensure_ascii=False) if a.json else '\n'.join(report(result)))
    sys.exit(1 if any(s['state'] in ('changed', 'found') for s in result['statements']) else 0)


if __name__ == '__main__':
    main()
