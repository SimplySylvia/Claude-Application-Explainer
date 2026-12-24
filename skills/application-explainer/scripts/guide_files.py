"""Reads a guide's own files: its settings, its sections, and the repo it's about. Other scripts import this."""
import atexit
import html
import os
import re
import subprocess
import sys
import types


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


_READERS = {}


def blob(repo, name):
    """Read a file's contents by its id in git. One git process reads them all, because starting one for each is slow.

    Parameters
    ----------
    repo : str
        The repo.
    name : str
        The id, as ``git ls-tree`` gives it.

    Returns
    -------
    str
        The text.
    """
    if repo not in _READERS:
        _READERS[repo] = subprocess.Popen(['git', '-C', repo, 'cat-file', '--batch'], stdin=subprocess.PIPE, stdout=subprocess.PIPE)
        atexit.register(_stop, _READERS[repo])
    reader = _READERS[repo]
    reader.stdin.write(name.encode() + b'\n')
    reader.stdin.flush()
    head = reader.stdout.readline().split()
    if len(head) != 3 or head[1] != b'blob':
        return ''           # a submodule, or an object that a partial clone left out
    text = reader.stdout.read(int(head[2]))
    reader.stdout.read(1)
    return text.decode('utf-8', 'replace')


def _stop(reader):
    """End a git process that ``blob()`` started.

    Parameters
    ----------
    reader : subprocess.Popen
        The process.
    """
    reader.stdin.close()
    reader.stdout.close()
    reader.wait()


def load_source(name, path):
    """Run a Python file from a guide, as it is now.

    Parameters
    ----------
    name : str
        The module's name.
    path : str
        The file.

    Returns
    -------
    module
        The module. It isn't in ``sys.modules``.

    Notes
    -----
    ``import`` would do, but it trusts a compiled copy whose time, in whole seconds, and size match. These scripts change a commit
    or a line number for one of the same length, and can do that twice in a second.
    """
    module = types.ModuleType(name)
    module.__file__ = path
    exec(compile(read(path), path, 'exec'), module.__dict__)
    return module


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
    sys.path.insert(0, guide)
    try:
        cfg = load_source('guide_config', path)
    finally:
        sys.path.remove(guide)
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
