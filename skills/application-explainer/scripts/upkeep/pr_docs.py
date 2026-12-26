#!/usr/bin/env python3
"""Say in a pull request what it changes in the guide, and keep the new wording until it's merged.

    python3 pr_docs.py <guide> start [--base main]     # what the checked out branch would leave behind, in a copy of the guide
    python3 pr_docs.py <guide> text --private          # the Docs section, for a repo that only people who may read the guide can see
    python3 pr_docs.py <guide> text --said-yes         # the same on a public repo, once someone said the guide may be quoted there
    python3 pr_docs.py <guide> text --counts           # a Docs section that quotes nothing
                                    [--draft]          # with one of those: also what still waits for a yes. It keeps nothing
    python3 pr_docs.py <guide> drop                    # forget what was approved for this branch

``start`` makes the copy in <guide>/qa/pr/<branch>/ and brings it to the branch. Then update.py works on the copy as it does on a
guide: true, draft, agreed, show, and apply after a yes. ``text`` prints the section between two markers, so that it can be
replaced later, and prints nothing when the branch changes no wording. It also puts the approved wording in the guide's
waiting.json. keep_current.py puts it in the guide once the code is on the branch that the guide follows.
"""
import argparse
import html
import json
import os
import re
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import shared.paths  # noqa: E402,F401  (the engine's folder)
from checks.progress import plural  # noqa: E402
from shared.console import utf8  # noqa: E402
from shared.guide_files import git, parts, read, repo_of, section_text, settings, write  # noqa: E402
from upkeep import branch, history, keep_current, waiting  # noqa: E402
from upkeep.check_statements import guides_for  # noqa: E402
from upkeep.ledger import SECRET, load  # noqa: E402
from upkeep.update import Update  # noqa: E402
from evidence.statements import in_section  # noqa: E402

OPEN, CLOSE = '<!-- engram:docs -->', '<!-- /engram:docs -->'
NUMBERS = ('No', 'One', 'Two', 'Three', 'Four', 'Five', 'Six', 'Seven', 'Eight', 'Nine')


def copy_of(guide, name):
    """Say where the copy for a branch is.

    Parameters
    ----------
    guide : str
        The guide's folder.
    name : str
        The branch.

    Returns
    -------
    str
        A folder that the guide's git leaves out.
    """
    return os.path.join(guide, 'qa', 'pr', re.sub(r'[^\w.-]+', '-', name))


def make_copy(guide, repo, name):
    """Copy a guide, to try a branch on.

    Parameters
    ----------
    guide : str
        The guide's folder.
    repo : str
        Its repo.
    name : str
        The branch.

    Returns
    -------
    str
        The copy's folder. One that was there is replaced.
    """
    copy = copy_of(guide, name)
    if os.path.exists(copy):
        shutil.rmtree(copy)
    shutil.copytree(guide, copy, ignore=lambda folder, names: [n for n in names if n in ('.git', '__pycache__', history.FILE, waiting.FILE, 'update.json')
                                                               or n == 'qa' and folder == guide])
    config = os.path.join(copy, 'guide_config.py')
    write(config, read(config).rstrip('\n') + f'\n\n# Only in this copy\nSOURCE_REPO = {repo!r}\nHUB_URL = None\n')
    return copy


def start(guide, repo, name, base):
    """Find what a branch would leave behind.

    Parameters
    ----------
    guide : str
        The guide's folder.
    repo : str
        Its repo.
    name : str
        The branch, which is checked out.
    base : str
        The commit where it left the branch it goes into.
    """
    copy = make_copy(guide, repo, name)
    if load(copy)['commit'] != base:
        keep_current.bring_forward(copy, base)
    before = [s['id'] for s in load(copy)['statements'] if s.get('behind')]
    got = keep_current.bring_forward(copy, 'HEAD')
    again = waiting.load(guide).get(name)
    if again:       # wording that was approved for an earlier commit of the branch, where it still fits
        u, _ = waiting.put_in(copy, again)
        history.add(copy, {'title': again['title'], 'from': base, 'to': got['to'], 'by': again['by'], 'who': again['who'], 'changes': u.changes, 'again': u.again})
    record = dict(branch=name, head=got['to'], base=base, before=before, fixed=len(got['fixed']))
    write(os.path.join(copy, 'pr.json'), json.dumps(record, indent=1) + '\n')
    left = own(copy, record)
    if not left and not history.load(copy):
        forget(guide, name)
        print('This branch changes nothing that the guide says. Leave Docs out of the pull request, and take it out if it\'s there.')
        return
    print(f'explainer-copy: {copy}')
    print(f'{plural(len(left), "statement")} to read again on {name}: ' + ' '.join(left) if left else f'Everything that was approved for {name} still fits. Run text.')
    if before:
        print(f'{plural(len(before), "statement")} didn\'t match the code before this branch. Leave those: ' + ' '.join(before))


def own(copy, record):
    """List the statements that this branch left behind and nobody has dealt with.

    Parameters
    ----------
    copy : str
        The copy's folder.
    record : dict
        Its ``pr.json``.

    Returns
    -------
    list of str
        Their ids.
    """
    return [s['id'] for s in load(copy)['statements'] if s.get('behind') and s['id'] not in record['before']]


def approved(copy, proposed=()):
    """List what was approved in a copy.

    Parameters
    ----------
    copy : str
        The copy's folder.
    proposed : list of dict, optional
        Changes that wait for a yes, to list as if they had it.

    Returns
    -------
    tuple
        The changes as the history tells them, each from what the guide says today to what it will say, the statements that are
        still true, and the last entry with a yes.
    """
    out, same, last = [], [], {}
    for entry in [*history.load(copy), dict(changes=proposed)]:
        same += entry.get('again', [])
        for c in entry.get('changes', []):
            before = next((o for o in out if c['id'] in o['now']), None)
            if before:      # reworded twice in the same review
                before.update(now=c['now'], **({'after': c['after']} if 'after' in c else {}))
            else:
                out.append(dict(c))
            last = entry
    return out, same, last


def keep_waiting(guide, copy, record, changes, same, last):
    """Put approved wording where it waits for the merge.

    Parameters
    ----------
    guide : str
        The guide's folder.
    copy : str
        The copy's folder.
    record : dict
        Its ``pr.json``.
    changes : list of dict
        What was approved.
    same : list of dict
        The statements that were read again and are still true.
    last : dict
        The history entry with the yes. Empty when nothing needed one.
    """
    u, items = Update(copy), []
    rows = {s['id']: s for s in u.ledger['statements']}
    boxes = keep_current.anchors.box_strings(read(os.path.join(copy, 'diagrams.py')))
    where = keep_current.boxes_of(copy, u.cfg)
    for c in changes + [dict(s, kind=rows[s['now'][0]]['kind'], same=True) for s in same if s['now'][0] in rows]:
        found = [rows[i] for i in c['now'] if i in rows]
        item = dict(id=c['id'], section=c['section'], kind=c['kind'], after='', marks=u.marks(found), **{k: True for k in ('same', 'found') if c.get(k)})
        if c['kind'] == 'box':
            box = boxes[where[c['now'][0]]]
            item.update(after='\n'.join(x[2] for x in box['title'] + box['lines']), src=box['src'][0][2])
        elif c['now']:
            text = section_text(copy, c['section'])
            spans = [s for s in in_section(text, c['section']) if s['id'] in c['now']]
            item['after'] = text[spans[0]['at']:spans[-1]['stop']]
        items.append(item)
    everything = waiting.load(guide)
    everything[record['branch']] = dict(head=record['head'], base=record['base'], title=last.get('title') or f'Read again on {record["branch"]}', by=last.get('by', 'script'), who=last.get('who', ''), date=history.today(), changes=items)
    save_waiting(guide, everything, f'Wording for {record["branch"]}, for when it is merged')


def save_waiting(guide, everything, title):
    """Write what waits, and commit it if the guide had no changes of its own.

    Parameters
    ----------
    guide : str
        The guide's folder.
    everything : dict
        What waits, by branch.
    title : str
        The commit's first line.
    """
    if everything == waiting.load(guide):
        return
    clean = keep_current.is_clean(guide)
    waiting.save(guide, everything)
    if clean:
        keep_current.commit(guide, title, 'script')


def forget(guide, name):
    """Drop a branch's copy and what was approved for it.

    Parameters
    ----------
    guide : str
        The guide's folder.
    name : str
        The branch.
    """
    shutil.rmtree(copy_of(guide, name), ignore_errors=True)
    save_waiting(guide, {k: v for k, v in waiting.load(guide).items() if k != name}, f'Nothing waits for {name} any more')


def markdown(words):
    """Write a statement for a table on GitHub.

    Parameters
    ----------
    words : str
        Its wording, as ``history.wording()`` keeps it.

    Returns
    -------
    str
        Markdown on one line. It mentions nobody and links to no issue.
    """
    def code(m):  # numpydoc ignore=GL08
        text = html.unescape(re.sub(r'<[^>]+>', '', m.group(1))).replace('|', '\\|')
        fence = '`' * (max((len(x) for x in re.findall('`+', text)), default=0) + 1)
        pad = ' ' if text.startswith('`') or text.endswith('`') else ''
        return f'{fence}{pad}{text}{pad}{fence}'

    out = []
    for i, piece in enumerate(re.split(r'(<code>.*?</code>)', words)):
        if i % 2:
            out.append(re.sub(r'<code>(.*?)</code>', code, piece))
            continue
        for j, bit in enumerate(re.split(r'(</?[bi]>)', piece)):
            if j % 2:
                out.append('**' if 'b' in bit else '*')
            else:
                bit = re.sub(r'([\\`*_\[\]<>|~])', r'\\\1', html.unescape(bit))
                out.append(re.sub(r'([@#])(?=\w)', r'\1<!-- -->', bit).replace('://', ':<!-- -->//'))
    return ''.join(out)


def write_section(copy, record, changes, quote):
    """Write the Docs section.

    Parameters
    ----------
    copy : str
        The copy's folder.
    record : dict
        Its ``pr.json``.
    changes : list of dict
        What was approved.
    quote : bool
        Quote the guide. Otherwise it only says how much changes.

    Returns
    -------
    str
        Markdown between two markers, or nothing when no wording changes.
    """
    cfg = settings(copy)
    titles = {sid: title for part in parts(cfg) for sid, title in part['sections']}
    words = [c for c in changes if c['kind'] != 'quote']
    if not words:
        return ''
    n = len(words)
    name = f'the {cfg.SHORT_TITLE.removesuffix(" Guide")} guide' if quote else 'the guide to this repo'
    count = NUMBERS[n] if n < len(NUMBERS) else str(n)
    out = [OPEN, '## Docs', '', f'{count} statement{" in" if n == 1 else "s in"} {name} {"changes" if n == 1 else "change"} when this merges. '
           + (f'{plural(len(record["before"]), "other statement")} didn\'t match the code before this either.' if record['before'] else 'The check found nothing else in it that this changes.')]
    if quote:
        out += ['', '| Page | Says today | Will say |', '| --- | --- | --- |']
        for c in words:
            step = re.match(r'(\d+) · ', c.get('at', ''))
            page = html.escape(titles.get(c['section'], c['section']), quote=False) + (f', step {step.group(1)}' if step else '')
            out.append(f'| {markdown(page)} | {markdown(c["before"])} | {markdown(c["after"]) or "*(taken out)*"} |')
    quotes = [titles.get(c['section'], c['section']) for c in changes if c['kind'] == 'quote']
    also = [f'{"a new code quote" if len(quotes) == 1 else f"{len(quotes)} new code quotes"}' + (f' in {markdown(", ".join(dict.fromkeys(quotes)))}' if quote else '')] if quotes else []
    also += [plural(record['fixed'], 'line number')] if record['fixed'] else []
    out += ['', f'Also {" and ".join(also)}.'] if also else []
    return '\n'.join(out + [CLOSE])


def text(guide, repo, name, how, draft=False):
    """Print the Docs section, and put the wording where it waits.

    Parameters
    ----------
    guide : str
        The guide's folder.
    repo : str
        Its repo.
    name : str
        The branch.
    how : {'private', 'said_yes', 'counts'}
        Why the guide may be quoted, or that it isn't.
    draft : bool, optional
        Print it as it will be once the wording that was agreed has its yes. Nothing is kept.
    """
    copy = copy_of(guide, name)
    record = json.loads(read(os.path.join(copy, 'pr.json')) or '{}')
    if not record:
        sys.exit(f'There is nothing for {name} yet. Run pr_docs.py {guide} start.')
    if git(repo, 'rev-parse', 'HEAD').strip() != record['head']:
        sys.exit(f'{name} has moved on since. Run start again: what was approved stays, where it still fits.')
    left, proposed = own(copy, record), []
    if draft and left:
        u = Update(copy)
        ready = [i for i in left if i in u.ready()]
        left, proposed = [i for i in left if i not in ready], u.tell(ready)
    if left:
        sys.exit(f'{plural(len(left), "statement")} still to read again or to {"be agreed" if draft else "approve"} in {copy}: ' + ' '.join(left))
    changes, same, last = approved(copy, proposed)
    if not changes and not same:
        if not draft:
            forget(guide, name)
        print('Everything the guide says still holds. Leave Docs out of the pull request.', file=sys.stderr)
        return
    out = write_section(copy, record, changes, how != 'counts')
    if SECRET.search(out):
        sys.exit('The wording may hold a secret. Nothing was written.')
    if not draft:
        keep_waiting(guide, copy, record, changes, same, last)
    if out:
        print(out)
        if draft:
            print('A draft: this is not kept for the merge until someone says yes, and text runs without --draft.', file=sys.stderr)
    else:
        print('No wording changes. Leave Docs out of the pull request.', file=sys.stderr)


def main():
    """Do one step for the branch that is checked out."""
    utf8()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('guide')
    ap.add_argument('step', choices=['start', 'text', 'drop'])
    ap.add_argument('--base', help='the branch it goes into, unless that is the one the guide follows')
    how = ap.add_mutually_exclusive_group()
    for name in ('private', 'said_yes', 'counts'):
        how.add_argument('--' + name.replace('_', '-'), action='store_const', const=name, dest='how')
    ap.add_argument('--draft', action='store_true')
    a = ap.parse_args()
    guides = guides_for(a.guide)
    if len(guides) > 1:
        sys.exit('More than one guide is next to it. Do this for each:\n' + '\n'.join(guides))
    guide = guides[0]
    repo = os.path.realpath(repo_of(guide, settings(guide)))
    name, into = branch.current(repo), a.base or branch.followed(guide, repo)
    if not name or name == into:
        sys.exit('Check out the branch of the pull request first.')
    if a.step == 'drop':
        forget(guide, name)
    elif a.step == 'text':
        if not a.how:
            ap.error('text needs --private, --said-yes or --counts. A guide is private: on a public repo, ask before you quote it')
        text(guide, repo, name, a.how, a.draft)
    else:
        base = branch.left_at(guide, repo, a.base)
        if not base:
            sys.exit(f'{name} has no commit in common with {into or "another branch"}. Name the one it goes into with --base.')
        start(guide, repo, name, base)


if __name__ == '__main__':
    main()
