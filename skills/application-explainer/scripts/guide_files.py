"""Reads a guide's own files: its settings, its sections, and the repo it's about. Other scripts import this."""
import html
import importlib.util
import os
import re
import subprocess
import sys


def read(path):
    """Read a text file.

    Parameters
    ----------
    path : str
        The file.

    Returns
    -------
    str
        Its text, or nothing if it isn't there.
    """
    if not os.path.exists(path):
        return ''
    with open(path, encoding='utf-8') as f:
        return f.read()


def write(path, text):
    """Write a text file.

    Parameters
    ----------
    path, text : str
        The file and what goes in it.
    """
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        f.write(text)


def git(repo, *args, check=True):
    """Run a git command that only reads.

    Parameters
    ----------
    repo : str
        The repo.
    *args : str
        The command.
    check : bool, optional
        True to stop when it fails. Otherwise the answer is None.

    Returns
    -------
    str or None
        What it printed, with every space kept.
    """
    r = subprocess.run(['git', '-C', repo, *args], capture_output=True)
    if r.returncode:
        if check:
            sys.exit(f'git {" ".join(args)} failed in {repo}: {r.stderr.decode("utf-8", "replace").strip()}')
        return None
    return r.stdout.decode('utf-8', 'replace')


def settings(guide):
    """Load a guide's settings.

    Parameters
    ----------
    guide : str
        Its folder.

    Returns
    -------
    module
        Its guide_config.py. Stops if there isn't one.
    """
    path = os.path.join(guide, 'guide_config.py')
    if not os.path.exists(path):
        sys.exit(f'{guide} has no guide_config.py, so it is not a guide.')
    spec = importlib.util.spec_from_file_location('guide_config', path)
    cfg = importlib.util.module_from_spec(spec)
    writes, sys.dont_write_bytecode = sys.dont_write_bytecode, True
    sys.path.insert(0, guide)
    try:
        spec.loader.exec_module(cfg)
    finally:
        sys.path.pop(0)
        sys.dont_write_bytecode = writes
    return cfg


def repo_of(guide, cfg):
    """Find the repo that a guide is about.

    Parameters
    ----------
    guide : str
        The guide's folder.
    cfg : module
        Its settings.

    Returns
    -------
    str
        The repo's folder.
    """
    repo = getattr(cfg, 'SOURCE_REPO', '') or ''
    if not repo or repo.startswith('__'):
        sys.exit(f'{guide}/guide_config.py has no SOURCE_REPO.')
    return os.path.normpath(os.path.join(guide, os.path.expanduser(repo)))


def parts(cfg):
    """List a guide's parts with their sections.

    Parameters
    ----------
    cfg : module
        The guide's settings.

    Returns
    -------
    list of dict
        ``id``, ``title`` and ``sections``, which are ``(id, title)`` in reading order.
    """
    out = []
    for pid, title, _blurb, items in cfg.PARTS:
        flat = []
        for it in items:
            flat += list(it[3]) if len(it) == 4 else [(it[0], it[1])]
        out.append(dict(id=pid, title=title, sections=flat))
    return out


def section_text(guide, sid):
    """Read a section.

    Parameters
    ----------
    guide : str
        The guide's folder.
    sid : str
        The section's id.

    Returns
    -------
    str
        Its HTML, or nothing if it isn't written.
    """
    return read(os.path.join(guide, 'sections', sid + '.html'))


def plain(fragment):
    """Read the text of some HTML.

    Parameters
    ----------
    fragment : str
        The HTML.

    Returns
    -------
    str
        Its text on one line.
    """
    text = re.sub(r'</(?:p|li|tr|td|th|h\d|div|pre)>', ' ', re.sub(r'<!--.*?-->', '', fragment, flags=re.S))
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', '', text))).strip()
