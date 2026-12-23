"""The icons a guide uses, by short name: Lucide outlines, from the .svg files in icons/.

Add one with the skill's scripts/start/fetch_icons.py. A guide made before the Lucide set can still have Material icons
here, registered by their MUI name (icons/<Name>.js); those draw filled.
"""
import os
import re

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# short name -> file name in icons/
ICON_FILES = dict(
    monitor='monitor', puzzle='puzzle', users='users', zap='zap', shield='shield', server='server',
    cog='settings', radio='radio', clock='clock', key='key', db='database', folder='folder',
    chart='chart-column', layers='layers', fn='square-function', globe='globe', chat='message-square',
    ai='sparkles', pulse='activity', hospital='hospital', tree='network', code='code', check='circle-check',
    package='package', terminal='terminal', eye='eye', rocket='rocket', merge='git-merge', book='book-open',
    link='link', hub='waypoints', dash='layout-dashboard', filter='funnel', list='list', table='table-2',
    sync='refresh-cw', play='circle-play', upload='cloud-upload', lock='lock', person='user', cloud='cloud',
    build='wrench', expand='maximize-2', zoomIn='plus', zoomOut='minus', fit='maximize', close='x',
    search='search', inbox='inbox', calendar='calendar', member='circle-user', apps='layout-grid',
    admin='shield-user', menu='menu', sun='sun', moon='moon', right='chevron-right', left='chevron-left',
    up='chevron-up', down='chevron-down', image='image',
)


def load(name):
    """Read one icon's shapes.

    Parameters
    ----------
    name : str
        A Lucide name (``server``) or a Material one (``Dns``).

    Returns
    -------
    str
        The markup to put inside ``<svg viewBox="0 0 24 24">``. Outline icons are in a ``<g class="ln">``, which the
        styles draw as a stroke in the current colour.
    """
    path = os.path.join(HERE, 'icons', name + '.svg')
    if os.path.exists(path):
        with open(path, encoding='utf-8') as f:
            shapes = re.search(r'<svg[^>]*>(.*?)</svg>', f.read(), re.S).group(1)
        return '<g class="ln">' + re.sub(r'\s*\n\s*', '', shapes).replace(' />', '/>') + '</g>'
    with open(os.path.join(HERE, 'icons', name + '.js'), encoding='utf-8') as f:
        return ''.join(f'<path d="{d}"/>' for d in re.findall(r'd: "([^"]+)"', f.read()))


ICONS = {key: load(name) for key, name in ICON_FILES.items()}
