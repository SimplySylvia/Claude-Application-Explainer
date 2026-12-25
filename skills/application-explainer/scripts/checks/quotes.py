#!/usr/bin/env python3
"""Check that every code block quoted from the repo says exactly what the repo says.

    python3 quotes.py <guide>

A quote is a <pre class="code"> whose data-title is a path with line numbers, such as server/app.js:4-8. It's compared with
those lines at the guide's SOURCE_COMMIT. Only the indentation that every line shares may differ. Exit code 1 if any don't
match.
"""
import html
import os
import re
import sys
import textwrap

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from shared.console import utf8  # noqa: E402
from shared.guide_files import git, parts, repo_of, section_text, settings  # noqa: E402

BLOCK = re.compile(r'<pre class="code"([^>]*)><code>(.*?)</code></pre>', re.S)
WHERE = re.compile(r'^(\S+?):(\d+)(?:[-–](\d+))?$')


def quotes(section):
    """List the quotes in a section.

    Parameters
    ----------
    section : str
        Its HTML.

    Returns
    -------
    list of tuple
        ``(path, first line, last line, code)`` for each.
    """
    out = []
    for attrs, code in BLOCK.findall(section):
        title = re.search(r'data-title="([^"]*)"', attrs)
        where = WHERE.match(html.unescape(title.group(1))) if title else None
        if where and 'data-example' not in attrs:
            first = int(where.group(2))
            out.append((where.group(1), first, int(where.group(3) or first), html.unescape(code).strip('\n')))
    return out


def lines_at(repo, commit, path):
    """Read a file as it was at a commit.

    Parameters
    ----------
    repo, commit, path : str
        The repo, the commit, and the file from the repo's root.

    Returns
    -------
    list of str or None
        Its lines. None if it isn't there.
    """
    text = git(repo, 'show', f'{commit}:{path}', check=False)
    return None if text is None else text.replace('\r\n', '\n').split('\n')


def check(guide):
    """Compare every quote in a guide with the repo.

    Parameters
    ----------
    guide : str
        The guide's folder.

    Returns
    -------
    tuple
        How many quotes there are, and a line about each one that doesn't match.
    """
    cfg = settings(guide)
    repo, commit = repo_of(guide, cfg), getattr(cfg, 'SOURCE_COMMIT', '') or 'HEAD'
    n, wrong = 0, []
    for part in parts(cfg):
        for sid, _title in part['sections']:
            for path, first, last, code in quotes(section_text(guide, sid)):
                n += 1
                have = lines_at(repo, commit, path)
                if have is None:
                    wrong.append(f'{sid}: {path} is not in the repo at {commit[:7]}')
                elif textwrap.dedent('\n'.join(have[first - 1:last])).rstrip() != textwrap.dedent(code).rstrip():
                    wrong.append(f'{sid}: the quote from {path}:{first}-{last} differs from the repo')
    return n, wrong


def main():
    """Check one guide and print what was found."""
    utf8()
    if len(sys.argv) != 2 or sys.argv[1].startswith('-'):
        sys.exit(__doc__)
    n, wrong = check(os.path.abspath(os.path.expanduser(sys.argv[1])))
    for line in wrong:
        print('✗', line)
    print(f'{n - len(wrong)} of {n} quotes match the repo')
    sys.exit(1 if wrong else 0)


if __name__ == '__main__':
    main()
