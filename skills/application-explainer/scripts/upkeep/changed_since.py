#!/usr/bin/env python3
"""List guide sections that may be stale because the app repo changed since the guide was last verified.

    python3 changed_since.py <guide>            # report: changed files, affected sections, uncovered changes
    python3 changed_since.py <guide> --since <commit>   # the same, from another commit
    python3 changed_since.py <guide> --mark     # after updating: record the repo's current HEAD as SOURCE_COMMIT
    python3 changed_since.py <guide> --mark-docs <slug> [...]   # after re-checking a topic's web docs: record today

Reads SOURCE_REPO and SOURCE_COMMIT from <guide>/guide_config.py, diffs the repo from that commit to HEAD
(read-only git commands), and matches changed files against the repo paths each section cites in <code> spans.
A section is affected when it cites a changed file or a folder containing one. Changed files that no section cites
are listed separately: they may need new content. --mark also updates the commit in FOOTER.

Guides with technology deep dives (TOPICS in guide_config.py) also get a docs check: a topic whose official docs
were never checked, or were checked more than DOCS_MAX_AGE days ago, is listed as DOCS STALE.
"""
import ast
import datetime
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from shared.console import utf8  # noqa: E402

CODE = re.compile(r'<code>([^<]+)</code>')
DOCS_MAX_AGE = 90      # days
SHOWN = 12             # files listed for one section
SHOWN_UNCITED = 30     # files listed that no section cites


def git(repo, *args):
    """Run a git command that only reads.

    Parameters
    ----------
    repo : str
        The repo.
    *args : str
        The command.

    Returns
    -------
    str
        What it printed. Stops the script when it fails.
    """
    r = subprocess.run(['git', '-C', repo, *args], capture_output=True, encoding='utf-8', errors='replace')
    if r.returncode:
        sys.exit(f'git {" ".join(args)} failed in {repo}: {r.stderr.strip()}')
    return r.stdout.strip()


def config(guide):
    """Read where a guide came from, without running its settings.

    Parameters
    ----------
    guide : str
        Its folder.

    Returns
    -------
    tuple
        The path of guide_config.py, its text, the repo's folder, and the commit.
    """
    path = os.path.join(guide, 'guide_config.py')
    with open(path, encoding='utf-8') as f:
        src = f.read()
    vals = {}
    for key in ('SOURCE_REPO', 'SOURCE_COMMIT'):
        m = re.search(rf"^{key} = (.+)$", src, re.M)
        val = ast.literal_eval(m.group(1).split('  #')[0].strip()) if m else ''
        if not val or val.startswith('__'):
            sys.exit(f'{path} has no {key}. Add it (see the starter guide_config.py) to track the source commit.')
        vals[key] = val
    repo = vals['SOURCE_REPO']
    if not os.path.isabs(repo):
        repo = os.path.normpath(os.path.join(guide, repo))
    return path, src, repo, vals['SOURCE_COMMIT']


def topics(src):
    """Read the deep dives from a guide's settings.

    Parameters
    ----------
    src : str
        The text of guide_config.py.

    Returns
    -------
    dict
        Each topic's ``name`` and ``docs_checked``, by slug.
    """
    m = re.search(r'^TOPICS = (.+)$', src, re.M)
    return ast.literal_eval(m.group(1)) if m else {}


def docs_report(src, today):
    """Print which topics' official docs have to be read again.

    Parameters
    ----------
    src : str
        The text of guide_config.py.
    today : datetime.date
        Today.
    """
    for slug, t in sorted(topics(src).items()):
        checked = t.get('docs_checked') or ''
        if not checked:
            print(f'DOCS STALE {slug}: {t.get("name", slug)} docs never checked; run tech-researcher, then --mark-docs {slug}')
            continue
        age = (today - datetime.date.fromisoformat(checked)).days
        if age > DOCS_MAX_AGE:
            print(f'DOCS STALE {slug}: {t.get("name", slug)} docs last checked {checked} ({age} days ago); '
                  f're-run tech-researcher, then --mark-docs {slug}')
        else:
            print(f'docs ok {slug}: checked {checked} ({age} days ago)')


def mark_docs(path, src, slugs, today):
    """Record that topics' official docs were read today.

    Parameters
    ----------
    path, src : str
        The path of guide_config.py, and its text.
    slugs : list of str
        The topics.
    today : datetime.date
        Today.
    """
    ts = topics(src)
    unknown = [x for x in slugs if x not in ts]
    if not slugs or unknown:
        sys.exit(f'--mark-docs needs topic slug(s) from TOPICS: {", ".join(sorted(ts)) or "(none)"}'
                 + (f'; unknown: {", ".join(unknown)}' if unknown else ''))
    for x in slugs:
        ts[x]['docs_checked'] = today.isoformat()
    src = re.sub(r'^TOPICS = .*$', lambda _: f'TOPICS = {ts!r}', src, flags=re.M)
    with open(path, 'w', encoding='utf-8') as f:
        f.write(src)
    print(f'docs_checked = {today.isoformat()} for {", ".join(slugs)}')


def cited_paths(html):
    """Find the repo paths that a section names in ``<code>``.

    Parameters
    ----------
    html : str
        The section.

    Returns
    -------
    set of str
        Anything with a slash or a file extension, without URLs and routes.
    """
    out = set()
    for raw in CODE.findall(html):
        for tok in re.split(r'[\s,]+', raw):
            tok = tok.strip('`\'"()').removeprefix('./')
            if not tok or '://' in tok or tok.startswith('/') or ':' in tok:
                continue
            if '/' in tok or re.search(r'\.[A-Za-z]{1,6}$', tok) or tok in ('Makefile', 'Dockerfile'):
                out.add(tok.rstrip('/'))
    return out


def mark(path, src, repo, since):
    """Record that the guide is right for the repo's current commit.

    Parameters
    ----------
    path, src : str
        The path of guide_config.py, and its text.
    repo, since : str
        The repo, and the commit recorded until now.
    """
    head = git(repo, 'rev-parse', 'HEAD')
    short_old, short_new = git(repo, 'rev-parse', '--short', since), git(repo, 'rev-parse', '--short', 'HEAD')
    src = re.sub(r"^SOURCE_COMMIT = .*$", f"SOURCE_COMMIT = '{head}'", src, flags=re.M)
    src = re.sub(r"^(FOOTER = .*)$", lambda m: m.group(1).replace(short_old, short_new), src, flags=re.M)
    with open(path, 'w', encoding='utf-8') as f:
        f.write(src)
    print(f'SOURCE_COMMIT {short_old} -> {short_new}')


def show(files, most):
    """Print files, up to a number of them.

    Parameters
    ----------
    files : list of str
        Their paths.
    most : int
        How many.
    """
    for f in files[:most]:
        print(f'  {f}')
    if len(files) > most:
        print(f'  ... and {len(files) - most} more')


def report(guide, changed):
    """Print the sections that cite a changed file, then the changed files that none cites.

    Parameters
    ----------
    guide : str
        The guide's folder.
    changed : list of str
        The files.
    """
    folder, covered = os.path.join(guide, 'sections'), set()
    for name in sorted(n for n in os.listdir(folder) if n.endswith('.html')):
        with open(os.path.join(folder, name), encoding='utf-8') as f:
            cited = cited_paths(f.read())
        hits = sorted({f for f in changed for c in cited if f == c or f.startswith(c + '/')})
        if hits:
            covered.update(hits)
            print(f'\nAFFECTED {name[:-5]}  ({len(hits)} changed file(s) it cites)')
            show(hits, SHOWN)
    uncovered = [f for f in changed if f not in covered]
    if uncovered:
        print(f'\nNOT CITED by any section ({len(uncovered)}): check whether they need new content')
        show(uncovered, SHOWN_UNCITED)


def main():
    """Report what changed, or record a check, as the command line says."""
    utf8()
    args = sys.argv[1:]
    if not args or args[0].startswith('-'):
        sys.exit(__doc__)
    guide, today = os.path.abspath(args[0]), datetime.date.today()
    if '--mark-docs' in args:   # only touches TOPICS, so it works without SOURCE_REPO / SOURCE_COMMIT
        path = os.path.join(guide, 'guide_config.py')
        with open(path, encoding='utf-8') as f:
            src = f.read()
        mark_docs(path, src, [x for x in args[args.index('--mark-docs') + 1:] if not x.startswith('-')], today)
        return
    path, src, repo, since = config(guide)
    if '--mark' in args:
        mark(path, src, repo, since)
        return
    if '--since' in args[:-1]:
        since = git(repo, 'rev-parse', '--verify', args[args.index('--since') + 1] + '^{commit}')
    docs_report(src, today)
    changed = [f for f in git(repo, 'diff', '--name-only', f'{since}..HEAD').splitlines() if f]
    print(f'{len(changed)} file(s) changed in {repo} since {since[:10]} (HEAD {git(repo, "rev-parse", "HEAD")[:10]})')
    if changed:
        report(guide, changed)


if __name__ == '__main__':
    main()
