#!/usr/bin/env python3
"""Bring a guide's or hub's build/ folder up to this version of the plugin.

    python3 update_engine.py <guide-or-hub> [<guide-or-hub> ...]

Copies the engine in and takes away files that earlier versions had. What the guide changed is kept: a tokens.css with the
app's own colours, and icons that were added with fetch_icons.py. Sections, diagrams and settings aren't touched. Rebuild
the guide afterwards: python3 <guide>/build/build.py
"""
import ast
import hashlib
import os
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from shared.console import utf8  # noqa: E402
from shared.paths import ENGINE, HUB  # noqa: E402

HUB_FILES = ('build.py', 'find.py', 'search.py', 'view.py', 'nav.src.js', 'hub.css', 'hub.js')
# What the hub's page shares with the guides'.
HUB_ENGINE_FILES = ('page/assets.py', 'page/icons.py', 'icons', 'fonts', 'marks', 'scripts/theme.js') + tuple(
    f'styles/{name}.css' for name in ('tokens', 'aliases', 'bridge', 'base', 'bar', 'print'))
# Files that were at the top of build/ before they had folders: styles/ and scripts/ from 1.7, the rest from 2.0.
OLD_FILES = ('assets.py', 'behind.py', 'gallery.py', 'highlight.py', 'icons.py', 'layout.py', 'sources.py', 'statements.py', 'tables.py',
             'styles.css', 'depth.css', 'code.js', 'diagram-viewer.js', 'glossary.js', 'layout.js', 'search.js', 'shots-viewer.js')
# The tokens.css that came with those versions. Any other one is the guide's own.
OLD_TOKENS = {
    'd75738375c7718610d0f752f6f5b1b838d8f32aabbf95387995eaabcbbd6f833',
}


def register_icon(src, key, name):
    """Add an icon to the text of icons.py.

    Parameters
    ----------
    src : str
        The file's text.
    key : str
        The short name that sections and diagrams use.
    name : str
        The icon's file in ``icons/``, without its ending.

    Returns
    -------
    str
        The new text.
    """
    return src.replace('\n)\n', f'\n    {key}={name!r},\n)\n', 1)


def icon_files(src):
    """Read the icons registered in the text of an icons.py.

    Parameters
    ----------
    src : str
        The file's text.

    Returns
    -------
    dict
        File names by short name.
    """
    for node in ast.parse(src).body:
        if isinstance(node, ast.Assign) and any(getattr(t, 'id', None) == 'ICON_FILES' for t in node.targets):
            if isinstance(node.value, ast.Call):
                return {k.arg: ast.literal_eval(k.value) for k in node.value.keywords}
            return ast.literal_eval(node.value)
    return {}


def icons_file(build):
    """Find the file that names a guide's icons.

    Parameters
    ----------
    build : str
        The guide's build/ folder, or the engine.

    Returns
    -------
    str
        Its path. It was at the top of the folder before 2.0.
    """
    new, old = os.path.join(build, 'page', 'icons.py'), os.path.join(build, 'icons.py')
    return new if os.path.exists(new) or not os.path.exists(old) else old


def _read(path):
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


def _copy(src, dest):
    """Copy a file or folder over what's there, without Python's caches.

    Parameters
    ----------
    src, dest : str
        From and to.
    """
    if os.path.isdir(src):
        shutil.copytree(src, dest, dirs_exist_ok=True, ignore=shutil.ignore_patterns('__pycache__', '*.pyc'))
    else:
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        shutil.copy2(src, dest)


def update_guide(guide):
    """Update a guide's engine.

    Parameters
    ----------
    guide : str
        Its folder.
    """
    build = os.path.join(guide, 'build')
    added = {k: v for k, v in icon_files(_read(icons_file(build))).items() if k not in icon_files(_read(icons_file(ENGINE)))}
    _copy(ENGINE, build)
    for name in OLD_FILES:
        if os.path.exists(os.path.join(build, name)):
            os.remove(os.path.join(build, name))
    tokens = os.path.join(build, 'tokens.css')
    if hashlib.sha256(_read(tokens).encode()).hexdigest() in OLD_TOKENS:
        os.remove(tokens)
    for name in os.listdir(os.path.join(build, 'icons')):
        if name.endswith('.js') and name[:-3] not in added.values():
            os.remove(os.path.join(build, 'icons', name))
    if added:
        registry = icons_file(build)
        src = _read(registry)
        for key, name in added.items():
            src = register_icon(src, key, name)
        with open(registry, 'w', encoding='utf-8') as f:
            f.write(src)


def update_hub(hub):
    """Update a hub's engine, or put it in a new one.

    Parameters
    ----------
    hub : str
        Its folder.
    """
    build = os.path.join(hub, 'build')
    for name in HUB_FILES:
        _copy(os.path.join(HUB, name), os.path.join(build, name))
    for name in HUB_ENGINE_FILES:
        _copy(os.path.join(ENGINE, name), os.path.join(build, name))
    for name in ('tokens.css', 'depth.css', 'assets.py', 'icons.py'):
        if os.path.exists(os.path.join(build, name)):
            os.remove(os.path.join(build, name))


def main():
    """Update every folder named on the command line."""
    utf8()
    if len(sys.argv) < 2 or sys.argv[1].startswith('-'):
        sys.exit(__doc__)
    for folder in sys.argv[1:]:
        folder = os.path.abspath(os.path.expanduser(folder))
        if os.path.exists(os.path.join(folder, 'guide_config.py')):
            update_guide(folder)
        elif os.path.exists(os.path.join(folder, 'hub_config.py')):
            update_hub(folder)
        else:
            sys.exit(f'{folder} has no guide_config.py or hub_config.py')
        print(f'Updated {folder}. Now run: python3 {folder}/build/build.py')


if __name__ == '__main__':
    main()
