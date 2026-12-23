#!/usr/bin/env python3
"""Replay a repo's real commits, and look for a statement that broke without being marked.

    python3 tests/replay.py <repo> [...] [--commits 60]

It makes a guide with a statement for hundreds of places in the repo, picked by a fixed seed: lines, whole files, folders,
quotes and searches that find nothing. Then it takes the guide through each commit on the main line with bring_forward(),
which is what runs after a commit, and compares every statement with the files itself, without using the check's own code.

    missed    it isn't marked, but what it rests on is different now. There must be none
    extra     it's marked, though the very same lines are in the file once. Only a waste of someone's time

The repo is only read. Exit code 1 if anything was missed.
"""
import argparse
import html
import os
import random
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.join(os.path.dirname(HERE), 'skills', 'application-explainer')
sys.path[:0] = [os.path.join(SKILL, 'scripts'), os.path.join(SKILL, 'engine')]
from upkeep.keep_current import bring_forward  # noqa: E402
from upkeep.ledger import load, make, save  # noqa: E402

EACH = 10       # commits before the guide is written again, so there is always something that can break
PLACES = 150    # line ranges in one guide
TEXTS = {}      # the files read so far, by their id in git


def git(repo, *args):
    """Run a git command that reads.

    Parameters
    ----------
    repo : str
        The repo.
    *args : str
        The command.

    Returns
    -------
    str
        What it printed.
    """
    return subprocess.run(['git', '-C', repo, *args], capture_output=True, check=True).stdout.decode('utf-8', 'replace')


class Snapshot:
    """A repo's files at one commit, read without the plugin's code.

    Parameters
    ----------
    repo, commit : str
        The repo and the commit.
    """

    def __init__(self, repo, commit):
        self.repo, self.commit = repo, commit
        self.blobs = {}
        for line in git(repo, 'ls-tree', '-r', '-z', commit).split('\0'):
            if line and line.split()[1] == 'blob':
                self.blobs[line.split('\t', 1)[1]] = line.split()[2]
        new = sorted(set(self.blobs.values()) - set(TEXTS))
        data = subprocess.run(['git', '-C', repo, 'cat-file', '--batch'], input='\n'.join([*new, '']).encode(), capture_output=True, check=True).stdout
        at = 0
        for name in new:
            end = data.index(b'\n', at)
            size = int(data[at:end].split()[2])
            TEXTS[name] = data[end + 1:end + 1 + size].decode('utf-8', 'replace').replace('\r\n', '\n')
            at = end + size + 2

    def text(self, path):
        """Read a file.

        Parameters
        ----------
        path : str
            The file.

        Returns
        -------
        str
            Its text.
        """
        return TEXTS[self.blobs[path]] if path in self.blobs else ''

    def lines(self, path):
        """Read a file's lines.

        Parameters
        ----------
        path : str
            The file.

        Returns
        -------
        list of str
            The lines.
        """
        return self.text(path).split('\n')

    def what(self, ref):
        """Read what a source says.

        Parameters
        ----------
        ref : str
            ``path:4-8``, a file, or a folder ending in a slash.

        Returns
        -------
        object
            The lines, the file's hash, or the files in the folder.
        """
        m = re.match(r'(.+):(\d+)(?:-(\d+))?$', ref)
        if m:
            return self.lines(m.group(1))[int(m.group(2)) - 1:int(m.group(3) or m.group(2))]
        return sorted(p for p in self.blobs if p.startswith(ref)) if ref.endswith('/') else self.blobs.get(ref)


def write_guide(folder, repo, commit, rng):
    """Write a guide with a statement for many places in a repo.

    Parameters
    ----------
    folder : str
        Where to put it.
    repo, commit : str
        The repo, and the commit to write it from.
    rng : random.Random
        Picks the places.

    Returns
    -------
    dict
        What each statement was written from, by its number: ``('at', text)`` or ``('none', pattern, folder)``.
    """
    now, truth, rows = Snapshot(repo, commit), {}, []
    files = [p for p in now.blobs if re.search(r'\.(py|js|mjs|ts|tsx|sh|md|css|json|yml)$', p) and re.match(r'^[\w./-]+$', p) and 5 < len(now.lines(p)) < 3000]
    for i in range(PLACES):
        path = rng.choice(files)
        size = min(rng.choice([1, 1, 2, 3, 5, 8, 14]), len(now.lines(path)) - 1)
        first = rng.randint(1, len(now.lines(path)) - size)
        ref = f'{path}:{first}' if size == 1 else f'{path}:{first}-{first + size - 1}'
        truth[len(rows)] = ('at', now.what(ref), ref)
        if i % 5 == 0:
            rows.append(f'  <pre class="code" data-lang="js" data-title="{ref}"><code>{html.escape(chr(10).join(now.what(ref))) or " "} // N{len(rows)}.</code></pre>')
        else:
            rows.append(f'  <p data-src="{ref}">N{len(rows)}. See <code>{ref}</code>.</p>')
    folders = sorted({p.rsplit('/', 1)[0] + '/' for p in files if '/' in p})
    for ref in rng.sample(files, min(15, len(files))) + rng.sample(folders, min(10, len(folders))):
        truth[len(rows)] = ('at', now.what(ref), ref)
        rows.append(f'  <p data-src="{ref}">N{len(rows)}.</p>')
    for word in ('setTimeout', 'TODO', 'subprocess', 'async', 'raise ', 'localStorage', 'argparse', 'fixture', 'trap ', 'deprecated'):
        for where in rng.sample(folders, min(4, len(folders))):
            if not any(word in now.text(p) for p in now.blobs if p.startswith(where)):
                truth[len(rows)] = ('none', word, where)
                rows.append(f'  <p data-absent="{word.strip()} in {where}">N{len(rows)}.</p>' if word.strip() == word else f'  <p data-absent="{word.strip()}[ ] in {where}">N{len(rows)}.</p>')
    os.makedirs(os.path.join(folder, 'sections'), exist_ok=True)
    with open(os.path.join(folder, 'sections', 's.html'), 'w', encoding='utf-8') as f:
        f.write('<section id="s">\n  <h2>Everything</h2>\n' + '\n'.join(rows) + '\n</section>\n')
    with open(os.path.join(folder, 'guide_config.py'), 'w', encoding='utf-8') as f:
        f.write(f'SHORT_TITLE = OUTPUT_NAME = "replay"\nSOURCE_REPO = {repo!r}\nSOURCE_COMMIT = {commit!r}\nPARTS = [("p", "P", "", [("s", "S")])]\n')
    ledger, wrong = make(folder, dict(statements=[], lines={}))
    assert not wrong, wrong[:3]
    save(folder, ledger)
    return truth


def judge(folder, repo, commit, truth):
    """Compare every statement with the files.

    Parameters
    ----------
    folder : str
        The guide.
    repo, commit : str
        The repo, and the commit the guide was brought up to.
    truth : dict
        What ``write_guide()`` gave.

    Returns
    -------
    tuple of list
        What was missed, what was marked for nothing, and what moved and is right.
    """
    now, missed, extra, moved = Snapshot(repo, commit), [], [], []
    with open(os.path.join(folder, 'sections', 's.html'), encoding='utf-8') as f:
        source = f.read()
    ledger = load(folder)
    # The guide's own text is what a reader sees, so the place is read from there and not from the ledger.
    blocks = re.findall(r'<(?:p|pre)\b[^>]*data-(?:src|title|absent)="([^"]*)"[^>]*>(.*?)</(?:p|pre)>', source, re.S)
    assert len(blocks) == len(ledger['statements']) == len(truth)
    for (ref, words), s in zip(blocks, ledger['statements']):
        was = truth[int(re.findall(r'N(\d+)\.', words)[-1])]
        if was[0] == 'none':
            is_right = not any(was[1] in now.text(p) for p in now.blobs if p.startswith(was[2]))
        else:
            is_right = now.what(ref) == was[1]
            shown = re.search(r'See <code>([^<]*)</code>', words)
            is_right = is_right and (not shown or shown.group(1) == ref)
        if not s.get('behind'):
            (moved if is_right and was[0] == 'at' and ref != was[2] else missed if not is_right else []).append((ref, s['text'][:60]))
        elif was[0] == 'at' and ':' in ref:
            have, want = now.lines(ref.rsplit(':', 1)[0]), was[1]
            if sum(have[i:i + len(want)] == want for i in range(len(have) - len(want) + 1)) == 1 and ''.join(want).strip(' \t{}()[];,'):
                extra.append((ref, s['text'][:60]))
    return missed, extra, moved


def replay(repo, commits):
    """Take guides through a repo's history.

    Parameters
    ----------
    repo : str
        The repo.
    commits : int
        How many of the last commits on the main line to replay.

    Returns
    -------
    dict
        Counts: ``commits``, ``statements`` judged, ``behind``, ``moved``, ``missed`` and ``extra``.
    """
    repo, rng = os.path.realpath(repo), random.Random(7)
    line = git(repo, 'rev-list', '--first-parent', '--reverse', 'HEAD').split()[-commits - 1:]
    total = dict(commits=len(line) - 1, statements=0, behind=0, moved=0, missed=0, extra=0)
    with tempfile.TemporaryDirectory(prefix='replay-') as tmp:
        for i, commit in enumerate(line[1:]):
            if i % EACH == 0:
                truth = write_guide(tmp, repo, line[i], rng)
            bring_forward(tmp, commit)
            missed, extra, moved = judge(tmp, repo, commit, truth)
            total['statements'] += len(truth)
            total['behind'] += sum(bool(s.get('behind')) for s in load(tmp)['statements'])
            for key, found in (('missed', missed), ('extra', extra), ('moved', moved)):
                total[key] += len(found)
            for ref, text in missed:
                print(f'MISSED at {commit[:7]}: {text} ({ref})')
            for ref, text in extra[:2]:
                print(f'extra at {commit[:7]}: {text} ({ref})')
    return total


def main():
    """Replay each repo and print the counts."""
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('repos', nargs='+')
    ap.add_argument('--commits', type=int, default=60)
    a = ap.parse_args()
    missed = 0
    for repo in a.repos:
        got = replay(repo, a.commits)
        missed += got['missed']
        print(f'{os.path.basename(os.path.realpath(repo))}: ' + ', '.join(f'{v} {k}' for k, v in got.items()))
    sys.exit(1 if missed else 0)


if __name__ == '__main__':
    main()
