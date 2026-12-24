"""Styles, fonts, scripts and the logo, read from the engine's folders and put into the page as text."""
import base64
import json
import os
import re

from page.icons import ICONS

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONTS = [('Urbanist', '300 900', 'urbanist.woff2'), ('Atkinson Hyperlegible Mono', '200 800', 'atkinson-mono.woff2')]
GUIDE_STYLES = ('base', 'bar', 'contents', 'page', 'content', 'diagram', 'search', 'glossary', 'gallery', 'walkthrough', 'sources', 'behind', 'history')
DEFAULT_BRAND = '#1f6feb'
# The 2x2 grid the starters used to come with. Guides that still have it never chose a logo, so they get the mark too.
OLD_LOGO = 'M4 4h7v7H4zM13 4h7v7h-7zM4 13h7v7H4zM13 13h7v7h-7z'


def read(*parts):
    """Read a text file.

    Parameters
    ----------
    *parts : str
        Path parts.

    Returns
    -------
    str
        Its text.
    """
    with open(os.path.join(*parts), encoding='utf-8') as f:
        return f.read()


def data_uri(path, mime):
    """Put a file into a ``data:`` link, so the page needs no other files.

    Parameters
    ----------
    path : str
        The file.
    mime : str
        Its type, such as ``font/woff2``.

    Returns
    -------
    str
        The link.
    """
    with open(path, 'rb') as f:
        return f'data:{mime};base64,{base64.b64encode(f.read()).decode()}'


def font_face(family, weight, path):
    """Write the rule that embeds one font.

    Parameters
    ----------
    family : str
        Its name in ``font-family``.
    weight : str or int
        A weight, or a range such as ``300 900`` for a variable font.
    path : str
        A .woff2 file.

    Returns
    -------
    str
        An ``@font-face`` rule.
    """
    return (f"@font-face{{font-family:'{family}';font-weight:{weight};font-display:swap;"
            f"src:url({data_uri(path, 'font/woff2')}) format('woff2');}}")


def brand(color):
    """Write the rule that gives a guide its own colour. The logo tile and the part marks use it.

    Parameters
    ----------
    color : str or None
        A CSS colour. None, or the default one, keeps the plugin's gradient.

    Returns
    -------
    str
        CSS, or nothing.
    """
    if not color or color.lower() == DEFAULT_BRAND:
        return ''
    return (f':root {{ --brand: {color}; --brand-from: {color}; --brand-to: color-mix(in oklab, {color} 60%, white); '
            f'--brand-text: color-mix(in oklab, {color} 45%, white); }}\n'
            f"[data-theme='light'] {{ --brand-to: color-mix(in oklab, {color} 75%, white); "
            f'--brand-text: color-mix(in oklab, {color} 75%, black); }}')


def styles(root, cfg, names=GUIDE_STYLES, extra=''):
    """Put a page's styles together.

    Parameters
    ----------
    root : str
        The guide's or hub's folder, which its settings' paths start from.
    cfg : module
        Its settings: ``TOKENS_CSS``, ``FONTS`` and ``BRAND_COLOR``.
    names : sequence of str, optional
        Files in ``styles/``, in order.
    extra : str, optional
        More CSS, after those.

    Returns
    -------
    str
        CSS.
    """
    tokens = read(HERE, 'styles', 'tokens.css')
    own = getattr(cfg, 'TOKENS_CSS', None)
    if not own and os.path.exists(os.path.join(HERE, 'tokens.css')):
        own = os.path.join(os.path.basename(HERE), 'tokens.css')      # an older guide that changed its copy in place
    fonts = [font_face(f, w, os.path.join(HERE, 'fonts', p)) for f, w, p in FONTS]
    fonts += [font_face(f, w, os.path.join(root, p)) for f, w, p in getattr(cfg, 'FONTS', [])]
    out = fonts + [tokens]
    if own:
        out += [read(HERE, 'styles', 'bridge.css'), read(root, own)]
    else:
        out.append(read(HERE, 'styles', 'aliases.css'))
    out += [read(HERE, 'styles', n + '.css') for n in names]
    out += [extra, brand(getattr(cfg, 'BRAND_COLOR', None)), read(HERE, 'styles', 'print.css')]
    if not own:
        light = re.search(r"\[data-theme='light'\] \{(.*?)\n\}", tokens, re.S).group(1)
        out.append(f"@media print {{\n:root, [data-theme='dark'] {{{light}\n}}\n}}")
    return '\n'.join(filter(None, out))


def script(path, **values):
    """Read a script and fill in what the build knows.

    Parameters
    ----------
    path : str
        The .js file.
    **values : object
        ``NAME=value`` replaces ``__NAME__``. Text goes in as it is, and anything else as JSON. ``__ICONS__`` is filled
        in without being asked, with the icons that the script draws by calling ``icon('name')``.

    Returns
    -------
    str
        A ``<script>`` element.
    """
    src = read(path)
    if '__ICONS__' in src:
        values['ICONS'] = {k: ICONS[k] for k in sorted(set(re.findall(r"\bicon\('(\w+)'", src)))}
    for key, value in values.items():
        src = src.replace(f'__{key}__', value if isinstance(value, str) else json.dumps(value))
    return f'<script>\n{src}</script>\n'


def icon(name, cls=''):
    """Draw one icon.

    Parameters
    ----------
    name : str
        A key of ``ICONS``.
    cls : str, optional
        A class for the ``<svg>``.

    Returns
    -------
    str
        An ``<svg>``, hidden from screen readers: the control around it carries the name.
    """
    attr = f' class="{cls}"' if cls else ''
    return f'<svg{attr} viewBox="0 0 24 24" aria-hidden="true">{ICONS[name]}</svg>'


def logo(svg):
    """Choose the picture on the logo tile.

    Parameters
    ----------
    svg : str or None
        The guide's own ``LOGO_SVG``.

    Returns
    -------
    str
        That, or the Engram mark if the guide has none.
    """
    if svg and OLD_LOGO not in svg:
        return svg
    return f'<img src="{data_uri(os.path.join(HERE, "marks", "engram-mark.svg"), "image/svg+xml")}" alt="">'


THEME_BUTTON = ('<button id="theme-toggle" class="icon-btn" type="button" data-theme-toggle aria-label="Switch between light and dark" '
                f'title="Switch between light and dark">{icon("sun", "icon-sun")}{icon("moon", "icon-moon")}</button>')
