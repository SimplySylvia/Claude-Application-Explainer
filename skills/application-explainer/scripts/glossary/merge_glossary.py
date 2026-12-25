#!/usr/bin/env python3
"""Merge agent-drafted glossary rows into sections/glossary.html, dropping duplicates.

    python3 merge_glossary.py <guide>/sections/glossary.html drafts/*.html [--write] [--order "Group A" "Group B" ...]

Draft files contain only rows, grouped by comments:
    <!-- GROUP: Existing group name -->
    <!-- NEW GROUP: New group name | icon-key | var(--c-run) -->
    <tr><td><b>Term / Other name (expansion)</b></td><td>Meaning.</td><td><code>path</code></td></tr>

A draft row is skipped when any of its names (split on " / " and the parenthetical) matches an existing name.
Rows are sorted A–Z inside each group. Without --write it only prints what it would do.
Review the printed list: rename aliases that are everyday words or would mislead the auto-linker.
"""
import argparse
import collections
import html
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from shared.console import utf8  # noqa: E402

GROUP_ROW = re.compile(r'\s*<tr class="group" style="--accent: ([^"]+)"><td colspan="3"><span class="row-icon" data-icon="([\w-]+)"></span>(.*?)</td></tr>')
TERM_ROW = re.compile(r'<tr[^>]*><td><b>(.*?)</b>')


def aliases(term):
    """List the names that a glossary row defines.

    Parameters
    ----------
    term : str
        The row's bold text, such as ``Main name / Other name (MN)``.

    Returns
    -------
    list of str
        Each name in small letters. ``(as …)`` says how a word is used, so it isn't a name.
    """
    t = html.unescape(re.sub(r'<[^>]+>', '', term))
    paren = re.search(r'\(([^)]*)\)', t)
    out = [a for a in re.split(r'\s+/\s+', re.sub(r'\s*\([^)]*\)', '', t)) if a]
    if paren and not re.match(r'as ', paren.group(1), re.I):
        out += [a.strip() for a in re.split(r'\s*[,/]\s*', re.sub('["“”…]', '', paren.group(1))) if a.strip()]
    return [a.lower() for a in out if len(a) > 1]


def sort_key(row):
    """Say where a row goes in its group.

    Parameters
    ----------
    row : str
        The row.

    Returns
    -------
    str
        Its term in small letters, without a leading ``@`` or dot.
    """
    return html.unescape(re.sub(r'<[^>]+>', '', TERM_ROW.match(row).group(1))).lstrip('@.').lower()


def read_groups(body):
    """Read the glossary's groups.

    Parameters
    ----------
    body : str
        The rows of its table.

    Returns
    -------
    tuple
        The rows of each group by name, in order, and each group's icon and colour.
    """
    groups, looks, name = {}, {}, None
    for line in body.splitlines():
        m = GROUP_ROW.match(line)
        if m:
            name = m.group(3)
            groups[name], looks[name] = [], (m.group(2), m.group(1))
        elif TERM_ROW.match(line.strip()):
            groups[name].append(line.strip())
    return groups, looks


def add_draft(path, groups, looks, known):
    """Add a draft's rows to their groups, and print the ones that can't go in.

    Parameters
    ----------
    path : str
        The draft.
    groups, looks : dict
        What ``read_groups()`` gave. Changed in place.
    known : dict
        The term that has each name so far. Changed in place.

    Returns
    -------
    collections.Counter
        How many rows went into each group.
    """
    added, name = collections.Counter(), None
    with open(path, encoding='utf-8') as f:
        lines = [line.strip() for line in f]
    for line in lines:
        m = re.match(r'<!-- (?:NEW GROUP: (.*?) \| ([\w-]+) \| (.*?)|GROUP: (.*?)) -->', line)
        if m:
            name = m.group(1) or m.group(4)
            groups.setdefault(name, [])
            if m.group(1):
                looks.setdefault(name, (m.group(2), m.group(3) if m.group(3).startswith('var(') else f'var({m.group(3)})'))
            continue
        m = re.match(r'<tr[^>]*><td><b>(.*?)</b></td>', line)
        if not m:
            continue
        term = m.group(1)
        clash = [a for a in aliases(term) if a in known]
        if line.count('<td>') != 3:
            print(f'BAD  {path}: {term} (needs exactly 3 cells)')
        elif name not in looks:
            print(f'BAD  {path}: {term} (group {name!r} has no icon/accent; use NEW GROUP)')
        elif clash:
            print(f'dup  {path}: {term!r} <-> {known[clash[0]]!r} [{", ".join(clash)}]')
        else:
            known.update({a: term for a in aliases(term)})
            groups[name].append(line)
            added[name] += 1
    return added


def table_rows(names, groups, looks):
    """Write the glossary's rows.

    Parameters
    ----------
    names : list of str
        The groups, in order.
    groups, looks : dict
        Their rows, and their icons and colours.

    Returns
    -------
    str
        The rows, sorted in each group.
    """
    out = []
    for name in names:
        icon, accent = looks[name]
        out.append(f'    <tr class="group" style="--accent: {accent}"><td colspan="3"><span class="row-icon" data-icon="{icon}"></span>{name}</td></tr>')
        out += ['    ' + r for r in sorted(groups[name], key=sort_key)] + ['']
    return '\n'.join(out).lstrip()


def main():
    """Merge the drafts on the command line, and print what goes where."""
    utf8()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('glossary')
    ap.add_argument('drafts', nargs='+')
    ap.add_argument('--write', action='store_true')
    ap.add_argument('--order', nargs='+')
    a = ap.parse_args()
    with open(a.glossary, encoding='utf-8') as f:
        head, rest = f.read().split('<tr class="group"', 1)
    body, tail = ('<tr class="group"' + rest).split('  </table>', 1)
    groups, looks = read_groups(body)
    terms = [TERM_ROW.match(r).group(1) for rows in groups.values() for r in rows]
    known, added = {name: term for term in terms for name in aliases(term)}, collections.Counter()
    for path in a.drafts:
        added += add_draft(path, groups, looks, known)
    names = a.order or list(groups)
    if set(names) != set(groups):
        ap.error(f'--order must list exactly these groups: {list(groups)}')
    text = table_rows(names, groups, looks)
    for name in names:
        print(f'{len(groups[name]):4} rows (+{added[name]})  {html.unescape(name)}')
    print('total', sum(len(v) for v in groups.values()))
    if a.write:
        with open(a.glossary, 'w', encoding='utf-8') as f:
            f.write(f'{head}{text}\n  </table>{tail}')
        print('written', a.glossary)


if __name__ == '__main__':
    main()
