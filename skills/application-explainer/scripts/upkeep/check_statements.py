#!/usr/bin/env python3
"""Find the statements in a guide that a change to the code may have broken. No model is involved.

    python3 check_statements.py <guide>                 # against the repo's current commit
    python3 check_statements.py <guide> --at <commit>   # or another one
    python3 check_statements.py <guide> --json          # everything, for another script
    python3 check_statements.py <guide> --about "empty cart"   # the statements closest to these words, whatever their state

The guide can also be the repo, when the guide is in a folder next to it.

It compares what statements.json recorded with the repo, and says one of these for each thing a statement rests on:

    unchanged   the same lines in the same place
    moved       the same lines somewhere else, in the file or in another one
    changed     different lines, or none: read the statement again
    found       a search that found nothing finds something now: read the statement again

The same guide and commit always give the same bytes: no times, no absolute paths, and the guide's own order. Exit code 1 when
something has to be read again.
"""
import argparse
import collections
import difflib
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import shared.paths  # noqa: E402,F401  (the engine's folder)
from shared.console import utf8  # noqa: E402
from shared.guide_files import git, repo_of, settings  # noqa: E402
from upkeep.ledger import FILE, Repo, all_statements, digest, load, name_of, plain_ref  # noqa: E402
from evidence.statements import places  # noqa: E402

STATES = ('unchanged', 'moved', 'changed', 'found')
COMMON = set('what when where which who why how does did the and for with that this from into are was has have can will happens happen someone something'.split())
TOGETHER = 5    # lines with words in them that have to move to another file as one block, before the script calls it the same code
ENOUGH = 0.5     # of the words in some lines, how many have to be in the ones that took their place
MOST = 0.6       # the same, for a place in another file
ALIKE = 3        # lines in or near that code that have to be the very same there, when it was changed on the way
AROUND = 10      # how many lines on each side are near
LONGER = 40      # how many lines a guess may grow by, to reach the bracket that closes it
HUNK = re.compile(r'@@ -(\d+)(?:,(\d+))? \+\d+(?:,(\d+))? @@')      # where git says that lines changed
WORDS = dict(unchanged='✓ True', moved='↻ Moved', changed='◆ To read again', found='◆ To read again')


def kept(old, new):
    """Tell how much of some code is left.

    Parameters
    ----------
    old, new : list of str
        The lines before and now.

    Returns
    -------
    float
        From 0 to 1: how many of the old words are in the new lines. 1 when the old lines have no words.
    """
    was, now = (collections.Counter(re.findall(r'\w{2,}', ' '.join(rows))) for rows in (old, new))
    return sum((was & now).values()) / sum(was.values()) if was else 1.0


def key_of_line(line):
    """Find what a line can be known by when it moves.

    Parameters
    ----------
    line : str
        The line.

    Returns
    -------
    str
        The name it gives a value to, as ``next`` in ``"next": "15.1.0",``. The whole line when it doesn't, and nothing when
        it has no words.
    """
    named = re.match(r'''\s*(?:(["'])([^"']{2,})\1|(?:(?:export|const|let|var)\s+)*([\w@$/.-]{2,}))\s*[:=](?![:=])''', line)
    return named.group(2) or named.group(3) if named else line.strip() if re.search(r'\w{2}', line) else ''


def dropped(old, new, whole):
    """Find lines that a guess leaves out, though they are still in the file.

    Parameters
    ----------
    old, new : list of str
        The lines before, and the ones guessed now.
    whole : list of str
        The file now.

    Returns
    -------
    list of int
        Where they are now. A line that is there more than once isn't listed: nobody can tell which one it is.
    """
    have, at = {key_of_line(x) for x in new}, collections.defaultdict(list)
    for i, x in enumerate(whole, 1):
        at[key_of_line(x)].append(i)
    keys = dict.fromkeys(key_of_line(x) for x in old)
    return [at[k][0] for k in keys if k and k not in have and len(at.get(k, [])) == 1]


def closest(was, have):
    """Find the part of a file that has most of some code.

    Parameters
    ----------
    was, have : list of str
        The code's lines, and the file's.

    Returns
    -------
    score : float
        How much of it is there, as ``kept()`` counts.
    at : int
        How many lines come before it.
    """
    words, size = set(re.findall(r'\w{2,}', ' '.join(was))), len(was)
    near = [i for i, x in enumerate(have) if words & set(re.findall(r'\w{2,}', x))]
    tries = sorted({max(0, i - by) for i in near for by in range(size)})
    score, _, at = max(((kept(was, have[i:i + size]), have[i].strip() == was[0].strip(), -i) for i in tries), default=(0, False, 0))
    return score, -at


def indent(line):
    """Count the spaces before a line.

    Parameters
    ----------
    line : str
        The line.

    Returns
    -------
    int
        How many.
    """
    return len(line) - len(line.lstrip())


def still_open(rows):
    """Count the brackets that some lines open and don't close.

    Parameters
    ----------
    rows : list of str
        The lines.

    Returns
    -------
    int
        How many. Below zero when more are closed than opened.
    """
    text = ''.join(rows)
    return sum(map(text.count, '([{')) - sum(map(text.count, ')]}'))


def fitted(was, have, start, end):
    """Make a guess end where the code does: not in the middle of a list, and not after the next function.

    Parameters
    ----------
    was, have : list of str
        The lines before, and the file now.
    start, end : int
        The first and last line of the guess.

    Returns
    -------
    int
        The last line. Unchanged when the lines don't say where the code ends.
    """
    said = [x for x in was if re.search(r'\w', x)]
    if not said or not was[-1].strip() or start > end:
        return end
    rows, words = have[start - 1:end], set(re.findall(r'\w+', said[-1]))
    alike = [len(words & set(re.findall(r'\w+', x))) / len(words) for x in rows]
    if max(alike) >= ENOUGH:
        at = max(i for i, x in enumerate(alike) if x == max(alike))         # what took the place of the last line with words
        depth = indent(rows[at])
        if re.fullmatch(r'[\s)\]};,]+', was[-1]):        # after a }, the next code is as deep as that is
            depth += indent(was[-1]) - indent(said[-1]) + 1
        for i in range(at + 1, len(rows) - 1):
            if not rows[i].strip() and rows[i + 1].strip() and indent(rows[i + 1]) < depth:
                own = '\n'.join(rows[:i]).rstrip().split('\n')
                end = start - 1 + len(own) if kept(was, own) > kept(was, rows) - 0.1 else end
                break
    if not still_open(was) and still_open(have[start - 1:end]) > 0:
        return next((i for i in range(end + 1, min(len(have), end + LONGER) + 1) if not still_open(have[start - 1:i])), end)
    return end


class Change:
    """What happened to a repo's files between two commits.

    Parameters
    ----------
    old : Repo or None
        The repo at the earlier commit. None when git doesn't have that commit any more, as after a rebase and a clone.
    new : Repo
        The repo at the later one.
    """

    def __init__(self, old, new):
        self.old, self.new = old, new
        self.renamed, self._shifts, self._written, self._fresh = {}, {}, None, None
        if not old:
            return
        rows = git(new.path, 'diff', '-z', '-M', '--name-status', '--diff-filter=R', '--no-ext-diff', old.commit, new.commit).split('\0')
        for i in range(0, len(rows) - 2, 3):
            self.renamed[rows[i + 1]] = rows[i + 2]

    def now(self, path):
        """Find what a file is called now.

        Parameters
        ----------
        path : str
            Its old path.

        Returns
        -------
        str or None
            Its path. None if it's gone.
        """
        return path if path in self.new.files else self.renamed.get(path)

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
        self.added()
        if path not in self._shifts:
            text = git(self.new.path, 'diff', '-U0', '--no-color', '--no-ext-diff', '--no-textconv', f'{self.old.commit}:{path}', f'{self.new.commit}:{now}')
            self._shifts[path] = [(int(a), int(n or 1), int(m or 1)) for a, n, m in (found.groups() for found in map(HUNK.match, text.split('\n')) if found)]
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
        now = self.now(path)
        if not now:
            return self.elsewhere(path, first, last)
        by = 0
        for at, was, new in self.shift(path, now) if self.old else [(0, 0, 0)]:
            start, end = (at, at + was - 1) if was else (at + 1, at)      # an insertion comes after line `at`
            if not self.old or start <= last and (end >= first if was else start > first):
                break
            if start <= first:
                by += new - was
        else:
            if self.new.fingerprint(now, first + by, last + by) == mark:
                return name_of(now, first + by, last + by)
        have, size = self.new.lines(now), last - first + 1
        same = [i for i in range(len(have) - size + 1) if digest('\n'.join(have[i:i + size])) == mark]
        if not same:
            return self.elsewhere(path, first, last)
        if len(same) != 1 or not ''.join(have[same[0]:same[0] + size]).strip(' \t{}()[];,'):
            return None
        return name_of(now, same[0] + 1, same[0] + size)

    def elsewhere(self, path, first, last):
        """Find lines that were taken out of a file and put in another one.

        Parameters
        ----------
        path : str
            The file they were in.
        first, last : int
            Where they were.

        Returns
        -------
        str or None
            Their place now. None if no other file got them, or if it isn't sure.

        Notes
        -----
        A line or two can be the same in two files by chance, and mean something else there. So the lines have to be in one
        place in the whole repo, in a file that didn't have them before, with enough of the lines around them.
        """
        was = self.old.lines(path) if self.old else []
        block = was[first - 1:last]
        rare = max(block, key=lambda x: len(x.strip()), default='').strip()
        if not re.search(r'\w', rare):
            return None
        if not self.arrived(rare):
            return None
        found = git(self.new.path, 'grep', '-I', '-l', '-z', '-F', '-e', rare, self.new.commit, check=False) or ''
        places_now = []
        for name in (x.split(':', 1)[1] for x in found.split('\0') if x):
            have = self.new.lines(name)
            places_now += [(name, i) for i in range(len(have) - len(block) + 1) if have[i:i + len(block)] == block]
        if len(places_now) != 1:
            return None
        (name, at), = places_now
        before = self.old.lines(name)
        if any(before[i:i + len(block)] == block for i in range(len(before) - len(block) + 1)):
            return None
        have, start, end = self.new.lines(name), 0, len(block)
        while first - 1 + start > 0 and at + start > 0 and was[first - 2 + start] == have[at + start - 1]:
            start -= 1
        while first - 1 + end < len(was) and at + end < len(have) and was[first - 1 + end] == have[at + end]:
            end += 1
        if sum(bool(re.search(r'\w', x)) for x in have[at + start:at + end]) < TOGETHER:
            return None
        return name_of(name, at + 1, at + len(block))

    def added(self):
        """Compare every file at once, because starting git for each one is slow.

        Notes
        -----
        It fills in ``shift()`` for each file that has the same name in both commits and whose name git writes as it is.
        """
        if self._fresh is not None:
            return
        fresh = []
        text = git(self.new.path, 'diff', '-U0', '--no-renames', '--src-prefix=a/', '--dst-prefix=b/', '--no-color', '--no-ext-diff', '--no-textconv',
                   self.old.commit, self.new.commit)
        for part in re.split(r'(?m)^diff --git ', text)[1:]:
            rows = part.split('\n')
            fresh += [x[1:] for x in rows if x.startswith('+')]
            name = re.fullmatch(r'a/(.+) b/\1', rows[0])
            spots = [HUNK.match(x).groups() for x in rows if HUNK.match(x)]
            if name and spots and name.group(1) in self.old.files and name.group(1) in self.new.files:
                self._shifts[name.group(1)] = [(int(a), int(n or 1), int(m or 1)) for a, n, m in spots]
        self._fresh = '\n'.join(fresh)

    def arrived(self, line):
        """Tell whether a file may have got a line that it didn't have.

        Parameters
        ----------
        line : str
            The line, without the spaces around it.

        Returns
        -------
        bool
            Whether a line with it was added anywhere. Asking git to search the whole repo is slow, and mostly this says that it needn't.
        """
        self.added()
        return line in self._fresh

    def written(self):
        """List the files that have new lines.

        Returns
        -------
        set of str
            Their paths now.
        """
        if self._written is None:
            rows = git(self.new.path, 'diff', '-z', '--no-renames', '--name-only', '--diff-filter=AM', '--no-ext-diff', self.old.commit, self.new.commit)
            self._written = set(filter(None, rows.split('\0')))
        return self._written

    def carried(self, path, first, last):
        """Guess which other file got some code that was changed on the way there. Someone still has to read it.

        Parameters
        ----------
        path : str
            The file it was in.
        first, last : int
            Where it was.

        Returns
        -------
        str or None
            Its place now. None if no file has most of it, or if two of them do.

        Notes
        -----
        ``elsewhere()`` follows lines that stayed the same, and is sure. This one looks for a file that got most of the code's words
        and didn't have them before, with enough lines in and around the code that did stay the same.
        """
        was = self.old.lines(path)
        block = was[first - 1:last]
        rare = sorted({x.strip() for x in block if re.search(r'\w{2}', x)}, key=lambda x: (-len(x), x))[:TOGETHER]
        if len(set(re.findall(r'\w{2,}', ' '.join(block)))) < TOGETHER:
            return None
        found = git(self.new.path, 'grep', '-I', '-l', '-z', '-F', *(y for x in rare for y in ('-e', x)), self.new.commit, check=False) or ''
        tries = []
        for name in sorted({x.split(':', 1)[1] for x in found.split('\0') if x} & self.written() - {self.now(path)}):
            have = self.new.lines(name)
            score, at = closest(block, have)
            if score < MOST or closest(block, self.old.lines(name))[0] >= ENOUGH:
                continue
            low, part = max(0, at - len(block)), have[max(0, at - len(block)):at + 2 * len(block)]       # new lines in it push the ends apart
            same = [(m.a + i, low + m.b + i) for m in difflib.SequenceMatcher(None, [x.strip() for x in block], [x.strip() for x in part], False).get_matching_blocks()
                    for i in range(m.size) if re.search(r'\w{2}', block[m.a + i])]
            start = max(0, same[0][1] - same[0][0]) if same else at
            end = min(len(have), same[-1][1] + len(block) - same[-1][0]) if same else at + len(block)
            around = [collections.Counter(x.strip() for x in rows if re.search(r'\w{2}', x)) for rows in
                      (was[max(0, first - 1 - AROUND):last + AROUND], have[max(0, start - AROUND):end + AROUND])]
            if kept(block, have[start:end]) >= MOST and sum((around[0] & around[1]).values()) >= ALIKE:
                tries.append((score, name_of(name, start + 1, end)))
        tries.sort(reverse=True)
        return tries[0][1] if tries and (len(tries) == 1 or tries[0][0] - tries[1][0] > 0.1) else None

    def stretch(self, path, first, last):
        """Guess which lines took the place of some that changed. Someone still has to read them.

        Parameters
        ----------
        path : str
            The file they were in.
        first, last : int or None
            Where they were. None for a whole file.

        Returns
        -------
        str or None
            The lines around the change. None if the file or all of the lines are gone.
        """
        now = self.now(path) or (path if path.endswith('/') and self.new.find(path) else None)
        if not now or not first:
            return now
        if not self.old:
            return None
        start, by = first, 0
        for at, was, new in self.shift(path, now):
            a, b = (at, at + was - 1) if was else (at + 1, at)
            if b < first:                            # above the lines
                start += new - was
            elif a <= last:                          # among them, or over an edge
                start = min(start, a + by)
                if b > last:
                    return name_of(now, start, a + by + new - 1) if start < a + by + new else None
            else:
                break
            by += new - was
        return name_of(now, start, last + by) if start <= last + by else None

    def likely(self, path, first, last):
        """Guess where code that changed is now, and say whether the guess is any good.

        Parameters
        ----------
        path : str
            The file it was in.
        first, last : int or None
            Where it was. None for a whole file.

        Returns
        -------
        place : str or None
            As ``stretch()`` gives it. When little of the code is there, the part of the file that has most of it, or the file that
            got most of it.
        sure : bool
            False when no place has much of the code. Then the lines are only where it used to be, and may be about
            something else.
        lost : list of int
            Lines of the file that were part of the code, and that the guess leaves out. See ``dropped()``.
        """
        place, sure = self._likely(path, first, last)
        if not first or not self.old or not place:
            return place, sure, []
        (name, start, end), = places(place)
        have = self.new.lines(name)
        return place, sure, dropped(self.old.lines(path)[first - 1:last], have[start - 1:end], have)

    def _likely(self, path, first, last):
        """Do the guessing for ``likely()``.

        Parameters
        ----------
        path : str
            The file it was in.
        first, last : int or None
            Where it was. None for a whole file.

        Returns
        -------
        place : str or None
            The guess.
        sure : bool
            Whether it's any good.
        """
        place = self.stretch(path, first, last)
        if not first or not self.old:
            return place, True
        if not self.now(path):
            return self.carried(path, first, last), True
        was, name, size = self.old.lines(path)[first - 1:last], self.now(path), last - first + 1
        have = self.new.lines(name)
        if size == 1 and key_of_line(was[0]):
            before, after = ([i for i, x in enumerate(rows, 1) if key_of_line(x) == key_of_line(was[0])] for rows in (self.old.lines(path), have))
            if len(before) == len(after) == 1:
                return name_of(name, after[0], fitted(was, have, after[0], after[0])), True
        if place:
            (_, start, end), = places(place)
            end = fitted(was, have, start, end)
            place = name_of(name, start, end)
            if kept(was, have[start - 1:end]) >= ENOUGH:
                return place, True
        if len(set(re.findall(r'\w{2,}', ' '.join(was)))) < TOGETHER:              # so few words can be anywhere
            return place, not place
        score, at = closest(was, have)
        if score > ENOUGH:
            return name_of(name, at + 1, min(len(have), at + size)), True
        other = self.carried(path, first, last)
        return (other, True) if other else (place, not place)


class Checker:
    """Compares what statements rest on with the repo at one commit.

    Parameters
    ----------
    repo : str
        The repo's folder.
    at : str
        The commit.
    """

    def __init__(self, repo, at):
        self.path, self.new, self._changes, self._seen = repo, Repo(repo, at), {}, {}

    def since(self, commit):
        """Find what changed since a commit.

        Parameters
        ----------
        commit : str
            The commit.

        Returns
        -------
        Change
            The change. Each is worked out once.
        """
        if commit not in self._changes:
            known = git(self.path, 'rev-parse', '-q', '--verify', commit + '^{commit}', check=False)
            self._changes[commit] = Change(Repo(self.path, commit) if known else None, self.new)
        return self._changes[commit]

    def pointer(self, ref, commit):
        """Check a source that only says where to look, as a glossary row's does. What the file says doesn't matter.

        Parameters
        ----------
        ref : str
            Its path.
        commit : str
            When it was read.

        Returns
        -------
        dict
            As ``lines()`` gives it.
        """
        now = ref if self.new.find(ref) == ref else self.since(commit).now(ref)
        return dict(what=ref, state='changed') if not now else dict(what=ref, state='unchanged') if now == ref else dict(what=ref, state='moved', now=now)

    def lines(self, ref, mark, commit):
        """Check one source.

        Parameters
        ----------
        ref : str
            Its path and lines.
        mark : str
            Its fingerprint at the commit.
        commit : str
            When it was read.

        Returns
        -------
        dict
            ``what``, its ``state``, and where it is ``now`` if it moved. ``left`` is there when the lines went to another file
            and the file they were in didn't: it's still there, or it's gone.
        """
        (name, first, last), = places(ref)
        change, new = self.since(commit), self.new
        same_file = change.old and name in new.files and change.old.files.get(name) == new.files[name]
        if same_file or new.fingerprint(name, first, last) == mark and not first:
            return dict(what=ref, state='unchanged')
        now = change.place(name, first, last, mark) if first else None
        if not first and name in change.renamed and new.fingerprint(change.renamed[name]) == mark:
            now = change.renamed[name]
        if not now:
            return dict(what=ref, state='changed')
        if now == ref:
            return dict(what=ref, state='unchanged')
        left = places(now)[0][0] != change.now(name)
        return dict(what=ref, state='moved', now=now, **({'left': True} if left else {}))

    def search(self, absent, commit):
        """Repeat a search that found nothing.

        Parameters
        ----------
        absent : dict
            Its ``pattern``, and what it looked ``in``.
        commit : str
            When it was last run.

        Returns
        -------
        list of dict
            ``what``, its ``state``, and the first and how many it found. After it, each file it looks in that has another name now.
        """
        change, moved, gone = self.since(commit), [], []
        for name in absent['in'] if change.old else []:
            if not self.new.find(name) and change.old.find(name):      # git finds nothing in a file that isn't there
                now = change.now(name)
                moved += [dict(what=name, state='moved', now=now)] if now else []
                gone += [] if now else [name]
        names = {m['what']: m['now'] for m in moved}
        where = [names.get(name, name) for name in absent['in']]
        key = (absent['pattern'], *where)
        if key not in self._seen:
            self._seen[key] = self.new.matches(absent['pattern'], where)
        hits = self._seen[key]
        row = dict(what=f'no {absent["pattern"]} in {" ".join(absent["in"]) or "."}', state='found' if hits else 'changed' if gone else 'unchanged')
        return [dict(row, now=hits[0], times=len(hits)) if hits else row, *moved]


def only_places(guide):
    """Find the glossary rows that define a general term, so that the file they name is only a place to look.

    A row that names something in the code, or gives a number, says what the file does. It's checked like any other.

    Parameters
    ----------
    guide : str
        The guide's folder.

    Returns
    -------
    set of str
        Their ids.
    """
    out = set()
    for s in all_statements(guide, settings(guide)):
        if s['section'] != 'glossary' or s['kind'] != 'row' or s['src'] or s['absent'] or s['ran']:
            continue
        words = s['text']
        for path in (c for c in s['codes'] if '/' in c or FILE.search(c)):
            words = words.replace(path, '')
        named = [c for c in s['codes'] if c in words]
        if not named and not re.search(r'\d|\b[a-z]+[A-Z]|\w_\w', words):
            out.add(s['id'])
    return out


def left_folder(s, link):
    """Tell whether a file went out of a folder that the statement names, as in "The tests in `lib/` do nothing".

    Parameters
    ----------
    s : dict
        The statement.
    link : dict
        What ``Checker.lines()`` says of the file.

    Returns
    -------
    bool
        Then the lines are the same, and the words may not be true.
    """
    if link['state'] != 'moved':
        return False
    was, now = (os.path.dirname(places(link[k])[0][0]) for k in ('what', 'now'))
    return was != now and bool(was) and bool(re.search(rf'(?<![\w/.-]){re.escape(was)}/(?![\w@(\[])', s['text']))


def left_file(s, link):
    """Tell whether lines went out of a file that the statement talks about, as in "`cart.js` empties the cart".

    Parameters
    ----------
    s : dict
        The statement.
    link : dict
        What ``Checker.lines()`` says of the lines.

    Returns
    -------
    bool
        Then the lines are the same, and the words may not be true. A file named with its lines only says where to look.
    """
    name = os.path.basename(places(link['what'])[0][0]) if link.get('left') else ''
    return bool(name) and bool(re.search(rf'(?<![\w.-]){re.escape(name)}(?!:\d|[\w-]|\.\w)', s['text']))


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
    ledger = load(guide)
    if not ledger:
        sys.exit(f'{guide} has no statements.json. Run ledger.py on it first.')
    checker, links, loose, out = Checker(repo_of(guide, settings(guide)), at), {}, only_places(guide), []
    for s in ledger['statements']:
        since = s['behind']['at'] if s.get('behind') else ledger['commit']
        rests = []
        for ref in s.get('rests', []):
            if s['id'] in loose and not places(plain_ref(ref))[0][1]:
                rests.append(checker.pointer(plain_ref(ref), since))
                continue
            if ref not in links:
                links[ref] = checker.lines(plain_ref(ref), ledger['lines'][ref]['hash'], since)
            rests.append(links[ref] if not left_folder(s, links[ref]) and not left_file(s, links[ref]) else dict(what=links[ref]['what'], state='changed'))
        rests += [row for a in s.get('absent', []) for row in checker.search(a, since)]
        state = max((r['state'] for r in rests), key=STATES.index, default='')
        row = dict(id=s['id'], section=s['section'], kind=s['kind'], text=s['text'], source=s['source'], state=state, links=rests)
        out.append(dict(row, **{k: s[k] for k in ('ran', 'behind') if s.get(k)}))
    return {'from': ledger['commit'], 'to': checker.new.commit, 'statements': out}


def stems_of(words):
    """Take the words out of a question that say what it's about.

    Parameters
    ----------
    words : str
        The question.

    Returns
    -------
    dict
        Each word, by the part of it to look for: ``orders`` by ``order``.
    """
    return {w[:-1] if w.endswith('s') and len(w) > 3 else w: w for w in re.findall(r'[\w-]{3,}', words.lower()) if w not in COMMON}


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
    stems = stems_of(words)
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
    word = '✗ Now wrong' if s.get('behind', {}).get('wrong') and s['state'] in ('changed', 'found') else WORDS[s['state']] if s['state'] else {'person': '· Someone said so', 'web': '· From the web'}.get(s['source'], '· Not from the code')
    out = [f'{word} · {s["section"]} · {s["text"][:300]}']
    for r in s['links']:
        after = {'unchanged': '', 'moved': f' is now {r.get("now")}', 'changed': ' changed',
                 'found': f': found {r.get("times")}, first in {r.get("now")}'}[r['state']]
        out.append(f'    {r["what"]}{after}')
    if s.get('ran'):
        out.append(f'    tried: {s["ran"]}' + (' (before the change)' if s['state'] in ('changed', 'found') else ''))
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
    from start.new_hub import guides_beside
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
    from checks import progress
    total, unknown = 0, stems_of(words)
    for guide in guides:
        result = check(guide, at)
        found = about(result, words)
        unknown = {stem: w for stem, w in unknown.items() if not any(stem in s['text'].lower() for s in result['statements'])}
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
    if total and unknown:
        print(f'No statement says anything about: {", ".join(unknown.values())}. Look in the code for that.')


def main():
    """Check one guide."""
    utf8()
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
