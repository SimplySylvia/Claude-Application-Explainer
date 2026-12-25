#!/usr/bin/env python3
"""Say where a guide stands, worked out from its files. The chat, the panel and the band all show what this says.

    python3 progress.py <guide>                              # where it stands now
    python3 progress.py <guide> outline                      # the outline to approve, from guide_config.py and outline.json
    python3 progress.py <guide> writing                      # the outline was approved
    python3 progress.py <guide> working <role> <what>        # an agent started, such as: working Verifier "Tech stack"
    python3 progress.py <guide> finished <role> <what>       # and is done
    python3 progress.py <guide> checked <section> [...]      # someone other than the writer read it against the code
    python3 progress.py <guide> checked --by-writer <section> [...]  # its own writer did, because no one else could
    python3 progress.py <guide> adopt                        # an older guide: its sections were finished before this step
    python3 progress.py <guide> fixed "<what changed>"       # something that checking corrected
    python3 progress.py <guide> dropped "<statement>" "<why>"  # a statement left out because the code doesn't show it
    python3 progress.py <guide> receipt                      # the guide is finished, if everything holds

A section is written when its file has no TODO left. A TODO inside code quoted from the repo is the app's own, and doesn't count, and neither does a file named TODO.md. It's checked when ``checked`` named it and its text hasn't changed since.
``receipt`` refuses until every section is checked, every statement has a source in statements.json (ledger.py writes it), every
quote matches the repo and qa_check.py has passed on every page that was built.

What was recorded is in <guide>/progress.json, which goes in the guide's git history. What to show is in <guide>/qa/status.json.
Neither has times in it. Every state has a mark and a word, so it reads the same with no colour.
"""
import argparse
import hashlib
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from checks.quotes import check as check_quotes  # noqa: E402
from shared.console import utf8  # noqa: E402
from shared.guide_files import git, parts, read, repo_of, section_text, settings, write  # noqa: E402
from upkeep.ledger import load as load_ledger, make as make_ledger, summary, text_of  # noqa: E402

EMPTY = dict(stage='outline', checked={}, by_writer=[], before={}, agents=[], fixed=[], dropped=[], after=None, trust=False)
MARKS = dict(done='✓', now='●', todo='○')


def load(path, default):
    """Read a JSON file.

    Parameters
    ----------
    path : str
        The file.
    default : dict
        What to use for anything it lacks.

    Returns
    -------
    dict
        Its contents over the default.
    """
    text = read(path)
    return {**json.loads(json.dumps(default)), **(json.loads(text) if text.strip() else {})}


def dump(path, data):
    """Write a JSON file.

    Parameters
    ----------
    path : str
        The file.
    data : dict
        What goes in it.
    """
    write(path, json.dumps(data, indent=1, ensure_ascii=False) + '\n')


def digest(text):
    """Make a short fingerprint of a text.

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


def plural(n, word):
    """Write a count.

    Parameters
    ----------
    n : int
        How many.
    word : str
        One of them.

    Returns
    -------
    str
        Such as ``1 section``.
    """
    return f'{n} {word}' + ('' if n == 1 else 's')


def qa_results(guide):
    """Read what qa_check.py last said about the guide as it's built now.

    Parameters
    ----------
    guide : str
        Its folder.

    Returns
    -------
    dict
        ``passed`` and ``checks``. Not passed when a file was built again since.
    """
    seen = load(os.path.join(guide, 'qa', 'qa.json'), {})
    name = settings(guide).OUTPUT_NAME
    built = [f for f in (name + '.html', name + '-no-screenshots.html') if os.path.exists(os.path.join(guide, f))]
    out = dict(passed=bool(built), checks=[])
    for f in built:
        r = seen.get(f, dict(passed=False, page='', checks=[]))
        out['passed'] = out['passed'] and r['passed'] and digest(read(os.path.join(guide, f))) == r['page']
        out['checks'] = r['checks']
    return out


def view(guide, log):
    """Work out where the guide stands.

    Parameters
    ----------
    guide : str
        Its folder.
    log : dict
        What was recorded in progress.json.

    Returns
    -------
    dict
        The status: ``stage``, ``app``, ``repo``, ``guide``, ``page``, ``parts`` with their sections, ``agents``, ``fixed``,
        ``dropped``, ``left_out``, ``unanswered``, ``look`` and, once there is one, ``receipt`` with what changed ``since``.
    """
    cfg = settings(guide)
    outline = load(os.path.join(guide, 'outline.json'), dict(questions={}, left_out=[], unanswered=[], look=[]))
    repo = repo_of(guide, cfg)
    shown = []
    for part in parts(cfg):
        sections = []
        for sid, title in part['sections']:
            text = section_text(guide, sid)
            written = bool(text) and not re.search(r'\bTODO\b(?!\.[a-z])', without_quotes(text))
            checked = written and digest(text) in (log['checked'].get(sid), log['before'].get(sid))
            sections.append(dict(id=sid, title=title, state='checked' if checked else 'written' if written else 'waiting'))
        shown.append(dict(id=part['id'], title=part['title'], questions=outline['questions'].get(part['id'], []), sections=sections))
    status = dict(stage=log['stage'], app=cfg.SHORT_TITLE.removesuffix(' Guide'),
                  repo=dict(name=os.path.basename(repo), commit=(getattr(cfg, 'SOURCE_COMMIT', '') or '')[:7]), guide=guide,
                  page=os.path.join(guide, cfg.OUTPUT_NAME + '.html'), parts=shown, agents=log['agents'], fixed=log['fixed'],
                  dropped=log['dropped'], left_out=outline['left_out'], unanswered=outline['unanswered'],
                  look=[dict(r, where=r['where'] + (', changed since: read it again' if r.get('changed') else '')) for r in outline['look']])
    if log['stage'] == 'ready':
        status['receipt'] = log.get('receipt', [])
        late = [x['title'] for p in shown for x in p['sections'] if x['state'] != 'checked']
        status['since'] = [f'to check again: {", ".join(late)}'] if late else []
        status['since'] += [] if qa_results(guide)['passed'] else ['the page test has to run again: qa_check.py']
    ledger = load_ledger(guide)
    status['after'] = log['after']
    status['behind'] = [dict(id=s['id'], section=s['section'], text=s['text'][:200], mark='✗ Now wrong' if s['behind'].get('wrong') else '◆ To read again',
                             rests=s['behind']['broke']) for s in (ledger or dict(statements=[]))['statements'] if s.get('behind')]
    return status


def without_quotes(text):
    """Take the code quoted from the repo out of a section.

    Parameters
    ----------
    text : str
        The section's HTML.

    Returns
    -------
    str
        The HTML with those blocks empty. Their opening tags stay.

    Notes
    -----
    A quote is a block titled ``path:lines``. ``quotes.py`` compares it with the repo word for word, so a TODO in it is the app's.
    """
    return re.sub(r'(<pre class="code"[^>]*\bdata-title="[^":]+:\d[\d-]*"[^>]*>).*?</pre>', r'\1</pre>', text, flags=re.S)


def count(status, *states):
    """Count sections.

    Parameters
    ----------
    status : dict
        The status.
    *states : str
        The states to count. None for every section.

    Returns
    -------
    int
        How many.
    """
    return sum(not states or s['state'] in states for p in status['parts'] for s in p['sections'])


def part_line(part):
    """Say how far a part is.

    Parameters
    ----------
    part : dict
        The part.

    Returns
    -------
    tuple of str
        Its mark, and the words after its name.
    """
    n = len(part['sections'])
    checked = sum(s['state'] == 'checked' for s in part['sections'])
    written = checked + sum(s['state'] == 'written' for s in part['sections'])
    if not written:
        return MARKS['todo'], 'not started'
    if written < n:
        return MARKS['now'], f'{written} of {n} written' + (f', {checked} checked' if checked else '')
    return MARKS['done' if checked == n else 'now'], f'{written} written, {checked} checked'


def outline_text(s):
    """Write the outline to approve.

    Parameters
    ----------
    s : dict
        The status.

    Returns
    -------
    list of str
        Its lines.
    """
    lines = [f'{s["app"]} guide · {plural(len(s["parts"]), "part")}, {plural(count(s), "section")}', '']
    wide = max(len(p['title']) for p in s['parts'])
    for i, p in enumerate(s['parts']):
        lines.append(f'{i + 1}  {p["title"]:<{wide}}  {" ".join(p["questions"]) or "(no questions yet: add them to outline.json)"}  '
                     f'· {plural(len(p["sections"]), "section")}')
    for title, rows in (('Left out, and why', [f'{r["what"]}: {r["why"]}' for r in s['left_out']]),
                        ("I couldn't work these out", [f'{r["question"]}  ({r["where"]})' for r in s['unanswered']]),
                        ('Worth a look in your code', [f'{r["what"]}  ({r["where"]})' for r in s['look']])):
        if rows:
            lines += ['', title] + [f'  · {r}' for r in rows]
    return lines


def progress_text(s):
    """Write how far the guide is.

    Parameters
    ----------
    s : dict
        The status.

    Returns
    -------
    list of str
        Its lines.
    """
    lines = [f'● Writing · {count(s, "written", "checked")} of {plural(count(s), "section")} written, {count(s, "checked")} checked']
    wide = max(len(p['title']) for p in s['parts'])
    for p in s['parts']:
        mark, words = part_line(p)
        lines.append(f'  {mark} {p["title"]:<{wide}}  {words}')
    if s['agents']:
        lines += ['', 'Working now'] + [f'  ● {a["role"]}: {a["what"]}' for a in s['agents']]
    if s['fixed']:
        lines += ['', 'Fixed by checking'] + [f'  · {f}' for f in s['fixed']]
    return lines


def standing(guide, log):
    """Find the sections that count as checked the way they are now.

    Parameters
    ----------
    guide : str
        Its folder.
    log : dict
        What was recorded in progress.json.

    Returns
    -------
    list of tuple
        ``checked`` or ``before``, and the section's id. Give it to ``stamp()`` after a change that needs no new check.
    """
    return [(kind, sid) for kind in ('checked', 'before') for sid, mark in log[kind].items() if mark == digest(section_text(guide, sid))]


def stamp(guide, log, stood):
    """Keep sections counted as checked, the way they are now.

    Parameters
    ----------
    guide : str
        Its folder.
    log : dict
        What was recorded in progress.json. Changed in place.
    stood : list of tuple
        What ``standing()`` gave before the change.
    """
    for kind, sid in stood:
        log[kind][sid] = digest(section_text(guide, sid))


def receipt_text(s):
    """Write the receipt of a finished guide.

    Parameters
    ----------
    s : dict
        The status.

    Returns
    -------
    list of str
        Its lines. What to do next comes last.
    """
    late = len(s['behind'])
    lines = [f'◆ {plural(late, "statement")} behind the code. update.py lists them'] if late else []
    if s['since']:
        lines += ['◆ Changed since it was finished. Then ask for a new receipt'] + [f'  · {x}' for x in s['since']] + ['', 'The last receipt']
    lines += [f'{"·" if s["since"] else "✓"} Guide ready · {plural(len(s["parts"]), "part")}, {plural(count(s), "section")}']
    lines += [f'  {k:<11} {v}' for k, v in s['receipt']]
    if s['dropped']:
        lines += ['', "Left out because the code doesn't show it"] + [f'  · “{d["what"]}” {d["why"]}' for d in s['dropped']]
    if s['look']:
        lines += ['', 'Worth a look in your code'] + [f'  · {r["what"]}  ({r["where"]})' for r in s['look']]
    if s['unanswered']:
        lines += ['', 'Answers that would make it better'] + [f'  · {q["question"]}' for q in s['unanswered']]
    return lines + ['', f'▶ Open {s["page"]}', f'▶ Next ask me anything about {s["app"]}']


def missing(guide, s, log):
    """List what still keeps the guide from being finished.

    Parameters
    ----------
    guide : str
        Its folder.
    s : dict
        The status.
    log : dict
        What was recorded in progress.json.

    Returns
    -------
    tuple
        The reasons, and the rows of the receipt if there are none.
    """
    why = []
    for state, words in (('waiting', 'not written yet'), ('written', 'not checked since it was last changed')):
        ids = [x['id'] for p in s['parts'] for x in p['sections'] if x['state'] == state]
        if ids:
            why.append(f'{words}: {", ".join(ids)}')
    n, wrong = check_quotes(guide)
    why += wrong
    ledger, broken = make_ledger(guide)
    why += broken
    loose = [x for x in ledger['statements'] if x['source'] == 'unsourced'
             and log['before'].get(x['section']) != digest(section_text(guide, x['section']))]
    if loose:
        why.append(f'{plural(len(loose), "statement")} with no source; ledger.py --list names them. The first is in {loose[0]["section"]}: '
                   f'“{loose[0]["text"][:70]}”')
    behind = [x['id'] for x in ledger['statements'] if x.get('behind')]
    if behind:
        why.append(f'{plural(len(behind), "statement")} behind the code; update.py lists them')
    if not broken and read(os.path.join(guide, 'statements.json')) != text_of(ledger):
        why.append('statements.json is older than the sections: run ledger.py, then build and test the page again')
    qa = qa_results(guide)
    if not qa['passed']:
        why.append('qa_check.py has not passed on the page as it is built now')
    commit = git(repo_of(guide, settings(guide)), 'rev-parse', '--short', 'HEAD', check=False)
    ids = {x['id'] for p in s['parts'] for x in p['sections']}
    old = sum(log['before'].get(i) == digest(section_text(guide, i)) and i not in log['checked'] for i in ids)
    own = len(ids & set(log['by_writer']))
    who = [f'{count(s) - old - own} checked by someone other than the writer'] if count(s) > old + own else []
    who += ([f'{own} checked by the writer'] if own else []) + ([f'{old} unchanged since before checks were recorded'] if old else [])
    rows = [['Sections', f'{count(s)} written: ' + ', '.join(who)],
            ['Statements', summary(ledger).replace(' statements: ', ' written: ').replace('1 have', '1 has')],
            ['Quotes', f'{plural(n, "code block")} from the repo, word for word' if n
             else 'none from the repo'],
            ['Left out', plural(len(s['dropped']), 'statement') + ' the code does not show' if s['dropped'] else 'nothing'],
            ['Page test', '✓ ' + ', '.join(qa['checks'])],
            ['Built from', f'{s["repo"]["name"]} @ {s["repo"]["commit"] or "(no commit recorded)"}' +
             (f' (the repo is now at {commit.strip()})' if commit and s['repo']['commit'] and not commit.strip().startswith(s['repo']['commit'][:7]) else '')]]
    return why, rows


def main():
    """Record what the command line says, then print where the guide stands."""
    utf8()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('guide')
    ap.add_argument('step', nargs='?', choices=['outline', 'writing', 'working', 'finished', 'checked', 'adopt', 'fixed', 'dropped', 'receipt'])
    ap.add_argument('words', nargs='*')
    ap.add_argument('--by-writer', action='store_true')
    a = ap.parse_intermixed_args()       # Python 3.9 can't take the section ids after --by-writer otherwise
    needs = dict(working=2, finished=2, fixed=1, dropped=2)
    if a.step in needs and len(a.words) != needs[a.step] or a.step == 'checked' and not a.words:
        ap.error(f'{a.step} takes ' + (f'{needs[a.step]} quoted text(s)' if a.step in needs else 'section ids'))
    guide = os.path.abspath(os.path.expanduser(a.guide))
    record = os.path.join(guide, 'progress.json')
    log = load(record, EMPTY)
    problems = []
    if a.step in ('outline', 'writing'):
        log['stage'] = a.step
    elif a.step == 'working':
        log['agents'] = [x for x in log['agents'] if x != dict(role=a.words[0], what=a.words[1])] + [dict(role=a.words[0], what=a.words[1])]
    elif a.step == 'finished':
        log['agents'] = [x for x in log['agents'] if x != dict(role=a.words[0], what=a.words[1])]
    elif a.step == 'checked':
        states = {x['id']: x['state'] for p in view(guide, log)['parts'] for x in p['sections']}
        for sid in a.words:
            if states.get(sid, 'waiting') == 'waiting':
                problems.append(f'{sid} ' + ('is not written yet' if sid in states else 'is not a section of this guide'))
            else:
                log['checked'][sid] = digest(section_text(guide, sid))
                log['by_writer'] = sorted(set(log['by_writer']) - {sid} | ({sid} if a.by_writer else set()))
    elif a.step == 'adopt':
        log['before'].update({x['id']: digest(section_text(guide, x['id'])) for p in view(guide, log)['parts']
                              for x in p['sections'] if x['state'] == 'written'})
    elif a.step == 'fixed' and a.words[0] not in log['fixed']:
        log['fixed'].append(a.words[0])
    elif a.step == 'dropped' and dict(what=a.words[0], why=a.words[1]) not in log['dropped']:
        log['dropped'].append(dict(what=a.words[0], why=a.words[1]))
    elif a.step == 'receipt':
        problems, rows = missing(guide, view(guide, log), log)
        if not problems:
            log.update(stage='ready', agents=[], receipt=rows)
            # The check after a commit builds the guide, which runs its Python: only for guides finished on this computer.
            if not git(guide, 'config', '--local', 'engram.check', check=False):
                git(guide, 'config', '--local', 'engram.check', 'true', check=False)
    if a.step:
        dump(record, log)
    s = view(guide, log)
    path = os.path.join(guide, 'qa', 'status.json')
    dump(path, s)
    print('explainer-status: ' + path.replace(os.sep, '/'))
    if a.step == 'receipt' and problems:
        print('✗ Not finished yet')
    elif problems:
        print('✗ Not recorded')
    if problems:
        print('\n'.join(f'  · {p}' for p in problems))
        raise SystemExit(1)
    print('\n'.join(dict(outline=outline_text, ready=receipt_text).get(s['stage'], progress_text)(s)))


if __name__ == '__main__':
    main()
