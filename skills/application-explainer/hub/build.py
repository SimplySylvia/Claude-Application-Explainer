"""Builds a guide hub: one page that links every guide built for the same app repo.

It also writes nav.js, which those guides load for their Guides menu, reading position and cross-guide search.

    python3 build/build.py   # from the hub folder; writes index.html and nav.js

Guides in sibling folders whose guide_config.py has the same SOURCE_REPO are found on their own. A guide's own build
re-runs this when its HUB_URL points here, so the hub stays current. Links are relative: keep the folders side by side.
"""
import json
import os
import re
import sys

E = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(E)
sys.path[:0] = [E, ROOT]
# A compiled copy counts as current when its time in seconds and its size match, and scripts change settings faster than that.
sys.dont_write_bytecode = True
import hub_config as cfg  # noqa: E402
from find import count, find_guides, warnings  # noqa: E402
from page import assets  # noqa: E402
from view import page, plural  # noqa: E402


def nav_js(guides, store):
    """Write the script that every connected guide loads from this folder.

    Parameters
    ----------
    guides : list of dict
        The guides.
    store : str
        The prefix of what's kept in the browser.

    Returns
    -------
    str
        The text of nav.js.
    """
    manifest = dict(hub='index.html', title=cfg.TITLE, themeKey=store + '-theme', recentKey=store + '-recent',
                    guides=[{k: g[k] for k in ('folder', 'title', 'kind', 'href', 'color')} for g in guides])
    return assets.read(E, 'nav.src.js').replace('__MANIFEST__', json.dumps(manifest))


def main():
    """Write index.html and nav.js."""
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding='utf-8')   # Windows gives a script an older encoding, which can't print every title
    store = getattr(cfg, 'STORAGE_KEY', None) or re.sub(r'[^a-z0-9]+', '-', cfg.APP.lower()).strip('-') + '-guides'
    guides = find_guides()
    for name, text in (('nav.js', nav_js(guides, store)), ('index.html', page(guides, store))):
        with open(os.path.join(ROOT, name), 'w', encoding='utf-8') as f:
            f.write(text)
    print(f'OK {os.path.join(ROOT, "index.html")}: {plural(len(guides), "guide")}, {plural(sum(count(g) for g in guides), "section")}')
    for w in warnings:
        print('WARNING', w)


if __name__ == '__main__':
    main()
