"""Follows what a guide says outside its statements: problems listed in outline.json, and file names in headings. Imported.

The ledger covers paragraphs, bullets, rows, quotes and boxes. These two can go out of date as well, and no statement says so.
"""
import html
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import shared.paths  # noqa: E402,F401  (the engine's folder)
from shared.guide_files import parts, read, section_text, write  # noqa: E402
from upkeep import anchors, history  # noqa: E402
from upkeep.ledger import Repo  # noqa: E402
from evidence.statements import in_section, places  # noqa: E402


def problems(guide):
    """Read the problems that a guide's receipt lists.

    Parameters
    ----------
    guide : str
        Its folder.

    Returns
    -------
    list of dict
        Each with ``what`` and ``where``, and ``changed`` when the code there changed: the last commit it was true at.
    """
    return json.loads(read(os.path.join(guide, 'outline.json')) or '{}').get('look', [])


def follow_problems(guide, checker, since):
    """Bring the places of those problems up to a commit, and mark the ones whose code changed.

    Parameters
    ----------
    guide : str
        Its folder. Only outline.json is written, and only the places in it.
    checker : Checker
        Compares with the new commit.
    since : str
        The commit the guide was at.
    """
    path, at = os.path.join(guide, 'outline.json'), 0
    text = read(path)
    change = checker.since(since)
    for row in problems(guide) if change.old else []:
        where = re.compile(r'"where"\s*:\s*("(?:[^"\\]|\\.)*")')
        at = text.find('"what"', max(at, text.find('"look"')))
        found = where.search(text, at) if at >= 0 else None
        at += 1
        if not found or json.loads(found.group(1)) != row['where'] or row.get('changed'):
            continue
        states = []
        for name, first, last in places(row['where']):
            full = change.old.find(name)
            mark = full and change.old.fingerprint(full, first, last)
            if mark:
                ref = full + (f':{first}-{last}' if first and last != first else f':{first}' if first else '')
                states.append(checker.lines(ref, mark, since))
        new = json.dumps(anchors.respec(row['where'], {s['what']: s['now'] for s in states if s['state'] == 'moved'}), ensure_ascii=False)
        if any(s['state'] == 'changed' for s in states):
            new = f'{json.dumps(row["where"], ensure_ascii=False)}, "changed": "{since[:7]}"'
        text = text[:found.start(1)] + new + text[found.end(1):]
    if text != read(path):
        write(path, text)


def gone_names(guide, cfg, repo):
    """Find words outside the statements that name a file which was there when the guide was written, and isn't now.

    Parameters
    ----------
    guide : str
        Its folder.
    cfg : module
        Its settings.
    repo : Repo
        The repo, at the guide's commit.

    Returns
    -------
    list of str
        ``sections/<id>.html:<line> names <path>`` for each.
    """
    first = next((e.get('from') or e.get('to') for e in history.load(guide)), '')
    try:
        gone = set(Repo(repo.path, first).files) - set(repo.files) if first else set()
    except SystemExit:                  # git doesn't have that commit any more
        gone = set()
    out = []
    for part in parts(cfg) if gone else []:
        for sid, _ in part['sections']:
            text = section_text(guide, sid)
            loose = text
            for s in in_section(text, sid):         # blanked, so that the lines keep their numbers
                loose = loose[:s['at']] + re.sub(r'[^\n]', ' ', loose[s['at']:s['stop']]) + loose[s['stop']:]
            loose = re.sub(r'<[^>]*>', lambda m: re.sub(r'[^\n]', ' ', m.group(0)), loose)
            for n, line in enumerate(loose.split('\n'), 1):
                out += [f'sections/{sid}.html:{n} names {name}' for name in re.findall(r'[\w.@()\[\]/-]+\.\w+', html.unescape(line)) if name in gone]
    return out
