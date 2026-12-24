"""Puts what each statement rests on into the page, from the statements.json that the skill's ledger.py writes."""
import json
import os
import re

from content.highlight import highlight, known

NEEDS = ('code', 'web', 'person')       # the kinds of source there is something to show for


def load(root):
    """Read a guide's ledger.

    Parameters
    ----------
    root : str
        The guide's folder.

    Returns
    -------
    dict or None
        The ledger. None for a guide without one.
    """
    path = os.path.join(root, 'statements.json')
    if not os.path.exists(path):
        return None
    with open(path, encoding='utf-8') as f:
        return json.load(f)


def stale(ledger, pages):
    """Find out whether the ledger is about these sections as they are now.

    Parameters
    ----------
    ledger : dict
        The ledger.
    pages : str
        The guide's parts, built.

    Returns
    -------
    list of str
        A warning, or nothing.
    """
    known_ids = {s['id'] for s in ledger['statements']}
    new = set(re.findall(r'data-st="([^"]+)"', pages)) - known_ids
    return [f'{len(new)} statement(s) are not in statements.json, such as {min(new)}: run ledger.py again'] if new else []


def _coloured(ref, code):
    """Colour the lines of one source.

    Parameters
    ----------
    ref : str
        Its path and lines.
    code : list of str
        The lines.

    Returns
    -------
    list of str
        Escaped HTML, one for each line, without the indentation they share.
    """
    lang = os.path.splitext(ref.rsplit(':', 1)[0])[1].lstrip('.').lower()
    shared = min((re.match(r'[ \t]*', x).group(0) for x in code if x.strip()), key=len, default='')
    text = '\n'.join(x[len(shared):] if x.startswith(shared) else x.lstrip() for x in code)
    return highlight(text, lang if known(lang) else '').split('\n')


def payload(ledger):
    """Write what the page's script needs.

    Parameters
    ----------
    ledger : dict
        The ledger.

    Returns
    -------
    str
        JSON that is safe inside a ``<script>``. ``of`` has each statement's source by id, and ``code`` the lines.
    """
    of = {}
    for s in ledger['statements']:
        if s['source'] in NEEDS:
            of[s['id']] = {k: s[k] for k in ('rests', 'absent', 'ran', 'said', 'links') if k in s}
            if s.get('behind'):
                of[s['id']]['behind'] = dict(at=s['behind']['at'][:7], wrong=bool(s['behind'].get('wrong')))
    code = {ref: _coloured(ref, x['code']) for ref, x in ledger['lines'].items() if 'code' in x}
    data = dict(commit=ledger['commit'][:7], of=of, code=code)
    return json.dumps(data, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/').replace('<!--', '<\\!--')
