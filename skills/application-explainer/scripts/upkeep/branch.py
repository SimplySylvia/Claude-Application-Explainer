"""Knows which branch a guide follows, and what another branch would change in it.

A guide says what is true on one branch, normally the one that pull requests go into. ``git config engram.branch <name>`` in the
guide's folder picks another. A repo without a remote has no such branch, so a guide to it follows whatever is committed.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from shared.guide_files import git, read, write  # noqa: E402
from upkeep.check_statements import check  # noqa: E402
from upkeep.ledger import load  # noqa: E402


def current(repo):
    """Name the branch that is checked out.

    Parameters
    ----------
    repo : str
        The repo.

    Returns
    -------
    str
        Its name. Nothing when a commit is checked out instead.
    """
    return (git(repo, 'symbolic-ref', '--short', '-q', 'HEAD', check=False) or '').strip()


def followed(guide, repo):
    """Name the branch that a guide follows.

    Parameters
    ----------
    guide : str
        The guide's folder.
    repo : str
        Its repo.

    Returns
    -------
    str
        The name. Nothing when it follows whatever is committed.
    """
    own = (git(guide, 'config', '--local', 'engram.branch', check=False) or '').strip()
    if own:
        return own
    head = (git(repo, 'symbolic-ref', '--short', '-q', 'refs/remotes/origin/HEAD', check=False) or '').strip()
    if head:
        return head.split('/', 1)[1]
    return next((b for b in ('main', 'master') if git(repo, 'rev-parse', '-q', '--verify', f'refs/remotes/origin/{b}', check=False)), '')


def is_elsewhere(guide, repo):
    """Tell whether another branch than the guide's is checked out.

    Parameters
    ----------
    guide : str
        The guide's folder.
    repo : str
        Its repo.

    Returns
    -------
    bool
        True when a commit here says nothing about the guide yet.
    """
    want = followed(guide, repo)
    return bool(want) and current(repo) != want


def broken(guide, repo, base):
    """List the statements that the checked out branch would leave behind, without changing the guide.

    Parameters
    ----------
    guide : str
        The guide's folder.
    repo : str
        Its repo.
    base : str
        The commit where the branch left the one that the guide follows.

    Returns
    -------
    list of str
        Their ids. Those that didn't match the code at the base either are left out: the branch didn't do that.
    """
    def off(at):  # numpydoc ignore=GL08
        return [s['id'] for s in check(guide, at)['statements'] if s['state'] in ('changed', 'found')]
    before = set(off(base)) if base != load(guide)['commit'] else {s['id'] for s in load(guide)['statements'] if s.get('behind')}
    return [i for i in off('HEAD') if i not in before]


def left_at(guide, repo, name=''):
    """Find where the checked out branch left the one that the guide follows.

    Parameters
    ----------
    guide : str
        The guide's folder.
    repo : str
        Its repo.
    name : str, optional
        Another branch than the guide's, for a pull request that goes into that one.

    Returns
    -------
    str
        The commit. Nothing when they have none in common.
    """
    name = name or followed(guide, repo)
    for ref in (f'refs/remotes/origin/{name}', f'refs/heads/{name}'):
        found = (git(repo, 'merge-base', ref, 'HEAD', check=False) or '').strip()
        if found:
            return found
    return ''


def news(guide, repo):
    """Work out what there is to tell about the checked out branch, once.

    Parameters
    ----------
    guide : str
        The guide's folder.
    repo : str
        Its repo.

    Returns
    -------
    str
        A line, or nothing when it's the same as last time. What was told is kept in ``qa/branch.json``.
    """
    name, base = current(repo), left_at(guide, repo)
    if not name or not base:
        return ''
    ids = broken(guide, repo, base)
    path = os.path.join(guide, 'qa', 'branch.json')
    told = json.loads(read(path) or '{}')
    if told.get(name, []) == ids:
        return ''
    write(path, json.dumps({**told, name: ids}, indent=1) + '\n')
    n = f'{len(ids)} statement{"" if len(ids) == 1 else "s"}' if ids else 'No statement'
    return f'{os.path.basename(guide)}: {n} to read again if the branch {name} is merged. Guide folder: {guide}'
