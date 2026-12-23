"""Finds the guides for a hub's repo, and reads what the hub shows of each."""
import ast
import datetime
import importlib.util
import json
import os
import re
import sys

import hub_config as cfg
from page import assets

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PARENT = os.path.dirname(ROOT)
# SOURCE_DATE_EPOCH (the reproducible-builds convention) pins every date, so a committed hub doesn't change by rebuilding.
EPOCH = os.environ.get('SOURCE_DATE_EPOCH')
TODAY = datetime.datetime.fromtimestamp(int(EPOCH), datetime.timezone.utc).date() if EPOCH else datetime.date.today()

warnings = []


def real(path, base):
    """Resolve a path from a settings file.

    Parameters
    ----------
    path : str
        The path as it's written there. It may start with ``~``.
    base : str
        The folder a relative path starts from.

    Returns
    -------
    str
        The full path, with links followed.
    """
    return os.path.realpath(os.path.join(base, os.path.expanduser(path)))


HUB_REPO = real(cfg.SOURCE_REPO, ROOT)


def load_config(folder):
    """Load a guide's settings.

    Parameters
    ----------
    folder : str
        The guide's folder, beside this one.

    Returns
    -------
    module
        Its guide_config.py.
    """
    spec = importlib.util.spec_from_file_location('cfg_' + re.sub(r'[^A-Za-z0-9]', '_', folder),
                                                  os.path.join(PARENT, folder, 'guide_config.py'))
    mod = importlib.util.module_from_spec(spec)
    sys.path.insert(0, os.path.join(PARENT, folder))
    try:
        spec.loader.exec_module(mod)
    finally:
        sys.path.pop(0)
    return mod


def parts_literal(path):
    """Read PARTS from the builder script of a guide that wasn't made by this plugin.

    Parameters
    ----------
    path : str
        A Python file with a ``PARTS = [...]`` literal of ``(id, [number,] title, blurb, items)``.

    Returns
    -------
    list of tuple
        ``(id, title, blurb, items)`` for each part.
    """
    for node in ast.parse(assets.read(path)).body:
        if isinstance(node, ast.Assign) and any(getattr(t, 'id', None) == 'PARTS' for t in node.targets):
            return [(p[0], p[-3], p[-2], p[-1]) for p in ast.literal_eval(node.value)]
    sys.exit(f'{path} has no PARTS literal')


def built_on(path):
    """Find when a guide was last built.

    Parameters
    ----------
    path : str
        Its HTML file.

    Returns
    -------
    str or None
        A date. None if it isn't built yet.
    """
    if not os.path.exists(path):
        return None
    return TODAY.isoformat() if EPOCH else datetime.date.fromtimestamp(os.path.getmtime(path)).isoformat()


def kind_of(g):
    """Tell a whole-app guide from a topic guide.

    Parameters
    ----------
    g : module
        The guide's settings.

    Returns
    -------
    {'app', 'topic'}
        Its ``GUIDE_KIND``, or a guess from its title for an older guide.
    """
    kind = getattr(g, 'GUIDE_KIND', None)
    if kind in ('app', 'topic'):
        return kind
    return 'topic' if 'Topic Guide' in getattr(g, 'TITLE', '') else 'app'


def marker(color):
    """Choose the colour of a guide's marker.

    Parameters
    ----------
    color : str or None
        Its ``BRAND_COLOR``.

    Returns
    -------
    str
        That colour, or the plugin's own blue for a guide that hasn't set one.
    """
    return color or assets.DEFAULT_BRAND


def freshness(folder):
    """Find out whether a guide still matches the code, from its ledger.

    Parameters
    ----------
    folder : str
        The guide's folder. Empty for a guide that this plugin didn't make.

    Returns
    -------
    dict
        ``behind``, how many statements are. None when nothing has checked the guide.
    """
    path = os.path.join(folder, 'statements.json') if folder else ''
    if not path or not os.path.exists(path):
        return dict(behind=None)
    return dict(behind=sum(bool(s.get('behind')) for s in json.loads(assets.read(path))['statements']))


def find_guides():
    """List every guide for this hub's repo.

    Returns
    -------
    list of dict
        Whole-app guides first, then topic guides by name.
    """
    guides, blurbs = [], getattr(cfg, 'BLURBS', {})
    for folder in sorted(os.listdir(PARENT)):
        here = os.path.join(PARENT, folder)
        if folder == os.path.basename(ROOT) or not os.path.isfile(os.path.join(here, 'guide_config.py')):
            continue
        g = load_config(folder)
        if real(getattr(g, 'SOURCE_REPO', '') or '.', here) != HUB_REPO:
            continue
        out = os.path.join(here, g.OUTPUT_NAME + '.html')
        if not os.path.exists(out):
            warnings.append(f'{folder}: {g.OUTPUT_NAME}.html is not built yet; run python3 {folder}/build/build.py')
        hub_url = getattr(g, 'HUB_URL', None)
        if not hub_url or real(os.path.dirname(hub_url), here) != os.path.realpath(ROOT):
            warnings.append(f'{folder} is listed here but not connected (its header has no Guides menu); run new_hub.py --connect {folder}')
        guides.append(dict(kind=kind_of(g), folder=folder, href=f'../{folder}/{g.OUTPUT_NAME}.html', title=g.SHORT_TITLE,
                           blurb=blurbs.get(folder) or g.PARTS[0][2], parts=g.PARTS, color=marker(getattr(g, 'BRAND_COLOR', None)),
                           topics=getattr(g, 'TOPICS', {}) or {}, commit=(getattr(g, 'SOURCE_COMMIT', '') or '')[:7], path=out,
                           built=built_on(out), **freshness(here)))
    # Guides built some other way (no guide_config.py): listed by hand, with PARTS read from their builder script.
    for x in getattr(cfg, 'OTHER_GUIDES', []):
        out = os.path.join(PARENT, x['folder'], x['html'])
        guides.append(dict(kind=x.get('kind', 'app'), folder=x['folder'], href=f'../{x["folder"]}/{x["html"]}', title=x['title'],
                           blurb=x.get('blurb', ''), parts=parts_literal(os.path.join(PARENT, x['folder'], x['parts_from'])),
                           topics={}, color=marker(x.get('color')), commit='', path=out, built=built_on(out), **freshness('')))
    guides.sort(key=lambda g: (g['kind'] != 'app', g['title'].lower()))
    if not guides:
        warnings.append(f'no guides found next to this hub for {HUB_REPO}')
    return guides


def flat_sections(items):
    """List a part's sections in reading order.

    Parameters
    ----------
    items : list of tuple
        The part's items.

    Returns
    -------
    list of tuple
        ``(id, label, topic)``. The topic is None outside a topic group.
    """
    out = []
    for it in items:
        if len(it) == 4:
            out.extend((sid, label, it[1]) for sid, label in it[3])
        else:
            out.append((it[0], it[1], None))
    return out


def count(gd):
    """Count a guide's sections.

    Parameters
    ----------
    gd : dict
        The guide.

    Returns
    -------
    int
        How many.
    """
    return sum(len(flat_sections(items)) for *_, items in gd['parts'])
