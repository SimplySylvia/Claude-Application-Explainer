"""Follows what a guide says outside its statements: problems listed in outline.json, and headings. Imported.

The ledger covers paragraphs, bullets, rows, quotes and boxes. These can go out of date as well, and no statement says so. A heading
has no source of its own: it sums up what is under it, so it may be wrong once that gets new wording.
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
from upkeep.check_statements import stems_of  # noqa: E402
from upkeep.ledger import Repo  # noqa: E402
from evidence.statements import in_section, places  # noqa: E402


HEAD = re.compile(r'<h([2-4])\b[^>]*>(.*?)</h\1>|<tr\b[^>]*\bclass="(?:[^"]*\s)?group(?:\s[^"]*)?"[^>]*>(.*?)</tr>|</table>', re.S)
NUMBER = re.compile(r'(?i)\b(?:one|two|three|four|five|six|seven|eight|nine|ten|both|\d+)\b(?!\s*·)')      # "4 · The worker" is only a step


def headings(text):
    """List a section's headings and table groups, with what each is over.

    Parameters
    ----------
    text : str
        The section's HTML.

    Returns
    -------
    list of dict
        ``text``; ``at``, where it starts; ``level``, from 2 for the section's title to 5 for a table group; and ``stop``, where the
        next one of its level or above starts.
    """
    out, still = [], []
    for m in HEAD.finditer(text):
        level = int(m.group(1) or 5)
        for head in [h for h in still if h['level'] >= level]:
            head['stop'] = m.start()
            still.remove(head)
        if m.group(1) or m.group(3):
            words = html.unescape(re.sub(r'<[^>]*>', '', m.group(2) or m.group(3) or ''))
            still.append(dict(text=' '.join(words.split()), at=m.start(), level=level, stop=len(text)))
            out.append(still[-1])
    return out


def over(text, sid, changes):
    """Find the headings that may not fit any more once some statements in a section have new wording.

    Parameters
    ----------
    text : str
        The section's HTML, before the new wording is in.
    sid : str
        Its id.
    changes : list of tuple
        For each statement: where it starts, its wording now, its new wording, and how many statements it becomes.

    Returns
    -------
    list of dict
        ``heading``, how many ``changes`` are under it, and ``counts``, how many statements are under it now and how many there
        will be, for a heading with a number in it when those differ. The one right above a change is always listed. One further
        up, or a section's title, is listed when it has a word that the new wording lost.
    """
    out, found = [], in_section(text, sid)
    heads = headings(text)
    for head in heads:
        n = more = 0
        for at, before, after, becomes in changes:
            if not head['at'] < at < head['stop']:
                continue
            more += becomes - 1
            nearest = head['level'] > 2 and not any(head['at'] < h['at'] < at < h['stop'] for h in heads)
            lost, title = set(stems_of(before)) - set(stems_of(after)), set(stems_of(head['text']))
            n += nearest or bool(lost & title)
        under = sum(head['at'] < s['at'] < head['stop'] for s in found)
        counts = (under, under + more) if more and NUMBER.search(head['text']) else None
        if n or counts:
            out.append(dict(heading=head['text'], changes=n, counts=counts))
    return out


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
