#!/usr/bin/env python3
"""Write down what every statement in a guide rests on.

    python3 ledger.py <guide>          # writes <guide>/statements.json, and says what has no source
    python3 ledger.py <guide> --list   # and names each statement that has none
    python3 ledger.py <guide> --show features arch   # only prints: each statement in these sections, above the lines it rests on

A statement is one paragraph, bullet, table row, code quote or diagram box; engine/evidence/statements.py says how one names its
source. Lines are read at the guide's SOURCE_COMMIT, so the same guide and commit always give the same file. A source that
can't be right stops it with exit code 1: a file that isn't there, lines past its end, or a search that finds something.
Lines that are there can still be the wrong ones. It says so when they're empty, or when a statement names something in the code
that its lines don't have and the rest of the file does. That is a reason to look, so it stops nothing.

A statement that a later commit may have broken has ``behind`` in statements.json. It keeps the lines it was written from, as
``path:lines@commit``, until update.py says that someone read it again. This script never clears that by itself.
"""
import argparse
import hashlib
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import shared.paths  # noqa: E402,F401  (the engine's folder)
from shared.console import utf8  # noqa: E402
from shared.guide_files import blob, git, load_source, parts, read, repo_of, section_text, settings, write  # noqa: E402
from evidence import statements  # noqa: E402


SHOWN = 60      # how many lines of code one source can show on the page. sources.js shows the first 14 until it's expanded
SECRET = re.compile(r'''(?ix) -----BEGIN | \b(?:AKIA|ghp_|gho_|github_pat_|sk-|xox[abp]-|AIza)[\w-]{8,}
    | (?:secret|token|passw(?:or)?d|api_?key|private_?key|credential)\w*["']?\s*[:=]\s*["'][^"'\s$<{]{6,}["'] | ://[^/\s:@]+:[^/\s@${<]+@''')
PATH = re.compile(r'^[\w.@()\[\]-]+(?:/[\w.@()\[\]-]+)*/?$')
NAME = re.compile(r'^([A-Za-z_$][\w$]*(?:\.[A-Za-z_$][\w$]*)*)(?:\(.*\))?$')     # orders, req.body or createOrder()
FILE = re.compile(r'\.(?:[cm]?[jt]sx?|json|md|ya?ml|toml|py|rb|go|rs|java|kt|php|css|html|sql|sh|prisma|env|lock)$')

_SEARCHED = {}  # what each search found, because the same commit always gives the same answer


class Repo:
    """A repo at one commit. Files are read once.

    Parameters
    ----------
    path : str
        Its folder.
    commit : str
        A commit, or anything git takes for one.
    """

    def __init__(self, path, commit):
        self.path, self.commit = path, git(path, 'rev-parse', '--verify', commit + '^{commit}').strip()
        self.files = {}
        for line in git(path, 'ls-tree', '-r', '-z', '--full-tree', self.commit).split('\0'):
            if line:
                about, name = line.split('\t', 1)
                self.files[name] = about.split()[2]
        self._lines = {}

    def lines(self, name):
        """Read a file.

        Parameters
        ----------
        name : str
            Its path from the repo's root.

        Returns
        -------
        list of str
            Its lines. None are there for a file that isn't.
        """
        if name not in self._lines:
            text = blob(self.path, self.files[name]).replace('\r\n', '\n') if name in self.files else ''
            self._lines[name] = text[:-1].split('\n') if text.endswith('\n') else text.split('\n') if text else []
        return self._lines[name]

    def find(self, name):
        """Find the file or folder that a guide means.

        Parameters
        ----------
        name : str
            A path from the root, or the end of one if only one file has it.

        Returns
        -------
        str or None
            The path from the root. A folder ends in ``/``.
        """
        if name in self.files:
            return name
        folder = name.rstrip('/') + '/'
        if any(f.startswith(folder) for f in self.files):
            return folder
        ends = [f for f in self.files if f.endswith('/' + name)]
        return ends[0] if len(ends) == 1 else None

    def fingerprint(self, name, first=None, last=None):
        """Make a fingerprint of a file, a folder or some lines.

        Parameters
        ----------
        name : str
            The path, as ``find()`` gives it.
        first, last : int, optional
            The lines.

        Returns
        -------
        str or None
            Twelve characters. None if it isn't there.
        """
        if first:
            have = self.lines(name)
            return digest('\n'.join(have[first - 1:last])) if last <= len(have) else None
        if name.endswith('/'):
            inside = sorted(f for f in self.files if f.startswith(name))      # what's in it, not what each file says
            return digest('\n'.join(inside)) if inside else None
        return self.files[name][:12] if name in self.files else None

    def matches(self, pattern, where):
        """Search the repo.

        Parameters
        ----------
        pattern : str
            As ``git grep -E`` takes it.
        where : list of str
            Files and folders. None for all of it.

        Returns
        -------
        list of str
            ``path:line`` for each match, in order.
        """
        key = (self.path, self.commit, pattern, *where)
        if key in _SEARCHED:
            return _SEARCHED[key]
        found = git(self.path, 'grep', '-I', '-n', '-z', '-E', '-e', pattern, self.commit, '--', *where, check=False)
        out = []
        for line in (found or '').split('\n'):
            bits = line.split('\0')
            if len(bits) >= 3:
                out.append(f'{bits[0].split(":", 1)[1]}:{bits[1]}')
        _SEARCHED[key] = out
        return out


def digest(text):
    """Make a fingerprint of a text.

    Parameters
    ----------
    text : str
        The text.

    Returns
    -------
    str
        Twelve characters.
    """
    return hashlib.sha256(text.encode()).hexdigest()[:12]


def name_of(path, first=None, last=None):
    """Write a source the way the ledger does.

    Parameters
    ----------
    path : str
        The file or folder.
    first, last : int, optional
        The lines.

    Returns
    -------
    str
        Such as ``server/app.js:4-8``.
    """
    return path if not first else f'{path}:{first}' if first == last else f'{path}:{first}-{last}'


def key_of(ref, commit):
    """Name lines as they were at an earlier commit.

    Parameters
    ----------
    ref : str
        As ``name_of()`` writes it.
    commit : str
        The commit.

    Returns
    -------
    str
        Such as ``server/app.js:4-8@a4812ee``.
    """
    return f'{ref}@{commit[:7]}'


def plain_ref(key):
    """Take the commit off a source that has one.

    Parameters
    ----------
    key : str
        A source, with or without a commit.

    Returns
    -------
    str
        Its path and lines.
    """
    return re.sub(r'@[0-9a-f]{7}$', '', key)


def cited(s, repo):
    """Read what a statement rests on from the paths it cites, for one that doesn't say.

    Parameters
    ----------
    s : dict
        The statement.
    repo : Repo
        The repo.

    Returns
    -------
    list of tuple
        ``(path, first, last)``. Text that only looks like a path is passed over.
    """
    out = []
    for code in s['codes']:
        for name, first, last in statements.places(code):
            if not PATH.match(name) or ('/' not in name and '.' not in name and name not in repo.files):
                continue
            path = repo.find(name)
            if path and (first is None or last <= len(repo.lines(path))):
                out.append((path, first, last))
    return out


def all_statements(guide, cfg):
    """List every statement in a guide, in the order it's read.

    Parameters
    ----------
    guide : str
        Its folder.
    cfg : module
        Its settings.

    Returns
    -------
    list of dict
        As ``statements.in_section()`` gives them, with their ``section``.
    """
    import diagram
    sys.path.insert(0, guide)
    try:
        diagram.REGISTRY.clear()
        if os.path.exists(os.path.join(guide, 'diagrams.py')):
            load_source('diagrams', os.path.join(guide, 'diagrams.py'))
    finally:
        sys.path.remove(guide)
    out = []
    for part in parts(cfg):
        for sid, _title in part['sections']:
            text = section_text(guide, sid)
            out += [dict(s, section=sid) for s in statements.in_section(text, sid)]
            for name in re.findall(r'data-diagram="([\w-]+)"', text):
                if name in diagram.REGISTRY:
                    out += statements.in_diagram(diagram.REGISTRY[name]()[0], sid)
    return out


def row_for(s, repo, lines):
    """Work out one statement's entry.

    Parameters
    ----------
    s : dict
        The statement, with its section.
    repo : Repo
        The repo, at the commit to read it at.
    lines : dict
        The lines that statements rest on, by source. This one's are added.

    Returns
    -------
    tuple
        The entry, and a line about each source that can't be right.
    """
    row, wrong, rests, absent = dict(id=s['id'], section=s['section'], kind=s['kind'], text=s['text'], source='unsourced'), [], [], []
    own = s['src'] and s['src'] != 'none'
    for path, first, last in statements.places(s['src']) if own else [] if s['src'] or s['absent'] or s['said'] else cited(s, repo):
        found = repo.find(path)
        mark = found and repo.fingerprint(found, first, last)
        if not mark or (first and not 0 < first <= last):
            wrong.append(f'{s["section"]}: {name_of(path, first, last)} is not in the repo at {repo.commit[:7]}, for “{s["text"][:70]}”')
            continue
        ref = name_of(found, first, last)
        rests.append(ref)
        if ref not in lines:
            lines[ref] = dict(hash=mark)
            if first:
                lines[ref]['code'] = ['(left out: this line may hold a secret)' if SECRET.search(x) else x
                                      for x in repo.lines(found)[first - 1:min(last, first + SHOWN - 1)]]
    if s['ran'] and not rests and not wrong:
        wrong.append(f'{s["section"]}: name the lines that ran in data-src, so a change to them is noticed, for “{s["text"][:70]}”')
    for pattern, where in statements.searches(s['absent']):
        hits = repo.matches(pattern, where)
        if hits:
            wrong.append(f'{s["section"]}: “{pattern}” is in {hits[0]}, so this isn\'t true: “{s["text"][:70]}”')
        absent.append({'pattern': pattern, 'in': where})
    if rests or absent:
        row['source'] = 'code'
    elif s['said']:
        row['source'] = 'person'
    elif s['links']:
        row['source'] = 'web'
    elif s['src'] == 'none':
        row['source'] = 'none'
    elif s['section'] == 'glossary' and s['kind'] == 'row':
        row['source'] = 'general'
    for key, value in (('rests', list(dict.fromkeys(rests))), ('absent', absent), ('ran', s['ran']), ('said', s['said']), ('links', s['links'])):
        if value:
            row[key] = value
    return row, wrong


def doubts(s, repo):
    """Find signs that a statement points at the wrong lines.

    Parameters
    ----------
    s : dict
        The statement, with its section.
    repo : Repo
        The repo, at the commit to read it at.

    Returns
    -------
    list of str
        What to look at. Nothing for one that rests on a whole file, or that doesn't say what it rests on.
    """
    spots = [(repo.find(path), first, last) for path, first, last in statements.places(s['src'])]
    if s['kind'] == 'quote' or not spots or not all(path and first for path, first, _ in spots):
        return []
    texts = ['\n'.join(repo.lines(path)[first - 1:last]) for path, first, last in spots]
    out = [f'{name_of(*spot)} has nothing on it' for spot, text in zip(spots, texts) if not re.search(r'\w', text)]
    for code in dict.fromkeys(s['codes']):
        m = NAME.match(code)
        if not m or len(m.group(1)) < 3 or FILE.search(code):
            continue
        word = re.compile(rf'(?<![\w$]){re.escape(m.group(1).split(".")[-1])}(?![\w$])')
        if any(word.search(text) for text in texts):
            continue
        for path in dict.fromkeys(path for path, _, _ in spots):
            at = [i for i, line in enumerate(repo.lines(path), 1) if word.search(line)]
            if at:
                out.append(f'{code} is not on the lines given. In {path} it is on line {", ".join(map(str, at[:4]))}{" and more" if len(at) > 4 else ""}')
    return out


def beside(guide, sections):
    """Write statements above the lines they rest on, for someone to check that the lines show it.

    Parameters
    ----------
    guide : str
        Its folder.
    sections : list of str
        The sections' ids.

    Returns
    -------
    list of str
        Its lines. One that may hold a secret is left out. Stops at a section that isn't in the guide.
    """
    cfg = settings(guide)
    known = [sid for part in parts(cfg) for sid, _title in part['sections']]
    unknown = [sid for sid in sections if sid not in known]
    if unknown:
        sys.exit(f'Not a section of this guide: {", ".join(unknown)}')
    repo, out = Repo(repo_of(guide, cfg), getattr(cfg, 'SOURCE_COMMIT', '') or 'HEAD'), []
    for s in all_statements(guide, cfg):
        if s['section'] not in sections:
            continue
        row, wrong = row_for(s, repo, {})
        out += ['', f'● {s["section"]} ({s["kind"]}): {s["text"]}']
        for ref in row.get('rests', []):
            (path, first, last), = statements.places(ref)
            out.append(f'  {ref}' + ('' if first else '  (which files are in it)' if path.endswith('/') else '  (the whole file)'))
            code = repo.lines(path)[first - 1:last] if first else []
            out += [f'  {first + i:>5}  ' + ('(left out: this line may hold a secret)' if SECRET.search(x) else x) for i, x in enumerate(code[:SHOWN])]
            out += [f'         … {len(code) - SHOWN} more'] if len(code) > SHOWN else []
        out += [f'  no {a["pattern"]} in {" ".join(a["in"]) or "the repo"}' for a in row.get('absent', [])]
        out += [f'  tried: {row["ran"]}'] if 'ran' in row else []
        out += [f'  said by: {row["said"]}'] if 'said' in row else []
        out += [f'  no source ({row["source"]})'] if row['source'] in ('unsourced', 'none', 'general') else []
        out += [f'  ✗ {w}' for w in wrong] + [f'  ? {d}' for d in doubts(s, repo)]
    return out[1:]


def load(guide):
    """Read a guide's ledger as it was last written.

    Parameters
    ----------
    guide : str
        Its folder.

    Returns
    -------
    dict or None
        The ledger. None for a guide without one.
    """
    text = read(os.path.join(guide, 'statements.json'))
    return json.loads(text) if text else None


def make(guide, last=None):
    """Work out a guide's ledger.

    Parameters
    ----------
    guide : str
        Its folder.
    last : dict, optional
        The ledger to take the statements that are behind from. The one in the guide, unless given.

    Returns
    -------
    tuple
        The ledger, and a line about each source that can't be right.
    """
    cfg = settings(guide)
    repo = Repo(repo_of(guide, cfg), getattr(cfg, 'SOURCE_COMMIT', '') or 'HEAD')
    last = last or load(guide) or dict(statements=[], lines={})
    behind = {s['id']: s for s in last['statements'] if s.get('behind')}
    lines, rows, wrong = {}, [], []
    for s in all_statements(guide, cfg):
        kept = behind.get(s['id'])
        if kept:
            rows.append(kept)
            lines.update({ref: last['lines'][ref] for ref in kept.get('rests', [])})
            continue
        row, bad = row_for(s, repo, lines)
        rows.append(row)
        wrong += bad
    date = git(repo.path, 'show', '-s', '--format=%cs', repo.commit).strip()
    return dict(commit=repo.commit, date=date, statements=rows, lines={k: lines[k] for k in sorted(lines)}), wrong


def text_of(ledger):
    """Write a ledger as the file has it: one statement on a line, so a change to one is a change to one line.

    Parameters
    ----------
    ledger : dict
        The ledger.

    Returns
    -------
    str
        JSON.
    """
    def one(x):  # numpydoc ignore=GL08
        return json.dumps(x, ensure_ascii=False)
    rows = ',\n'.join('  ' + one(s) for s in ledger['statements'])
    lines = ',\n'.join(f'  {one(k)}: {one(v)}' for k, v in ledger['lines'].items())
    return f'{{\n "commit": {one(ledger["commit"])},\n "date": {one(ledger["date"])},\n "statements": [\n{rows}\n ],\n "lines": {{\n{lines}\n }}\n}}\n'


def save(guide, ledger):
    """Write a guide's ledger, if it changed.

    Parameters
    ----------
    guide : str
        Its folder.
    ledger : dict
        The ledger.
    """
    path, text = os.path.join(guide, 'statements.json'), text_of(ledger)
    if text != read(path):
        write(path, text)


def summary(ledger):
    """Count statements by where they come from.

    Parameters
    ----------
    ledger : dict
        The ledger.

    Returns
    -------
    str
        One line, leaving out what there's none of.
    """
    words = [('code', 'rest on the code'), ('web', 'link to a page on the web'), ('person', 'come from a person'),
             ('general', 'define a general term'), ('none', 'say nothing about the app'), ('unsourced', 'have no source')]
    n = {key: sum(s['source'] == key for s in ledger['statements']) for key, _ in words}
    ran = sum('ran' in s for s in ledger['statements'])
    old = sum(bool(s.get('behind')) for s in ledger['statements'])
    return (f'{len(ledger["statements"])} statements: ' + ', '.join(f'{n[k]} {w}' for k, w in words if n[k])
            + (f'. {ran} of them {"was" if ran == 1 else "were"} tried by running the code' if ran else '')
            + (f'. {old} behind the code' if old else ''))


def main():
    """Write one guide's ledger."""
    utf8()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('guide')
    ap.add_argument('--list', action='store_true', help='name each statement that has no source')
    ap.add_argument('--show', nargs='+', metavar='SECTION', help='print the statements of these sections above the lines they rest on')
    a = ap.parse_args()
    guide = os.path.abspath(os.path.expanduser(a.guide))
    if a.show:
        print('\n'.join(beside(guide, a.show)))
        return
    ledger, wrong = make(guide)
    for line in wrong:
        print('✗', line)
    if a.list:
        for s in ledger['statements']:
            if s['source'] == 'unsourced':
                print(f'○ {s["section"]} ({s["kind"]}): {s["text"][:150]}')
    cfg = settings(guide)
    repo = Repo(repo_of(guide, cfg), ledger['commit'])
    behind = {s['id'] for s in ledger['statements'] if s.get('behind')}
    unsure = [(s, d) for s in all_statements(guide, cfg) if s['id'] not in behind for d in doubts(s, repo)]
    if unsure:
        print(f'? {len(unsure)} to look at, because the lines may be the wrong ones:')
    for s, d in unsure:
        print(f'  · {s["section"]} ({s["kind"]}): “{s["text"][:70]}” {d}')
    if wrong:
        print(f'{len(wrong)} to fix. Nothing was written.')
        sys.exit(1)
    save(guide, ledger)
    from checks import progress
    from upkeep import history
    record = os.path.join(guide, 'progress.json')
    log = progress.load(record, progress.EMPTY)
    history.begin(guide, ledger, first=os.path.exists(record) and log['stage'] != 'ready' and not log['before'])
    print(summary(ledger))


if __name__ == '__main__':
    main()
