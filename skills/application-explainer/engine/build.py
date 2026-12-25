"""Builds a self-contained guide from guide_config.py, sections/, diagrams.py and shots.py.

    python3 build/build.py                   # full guide (+ the no-screenshots share version if screenshots exist)
    python3 build/build.py --no-screenshots  # share version only
    python3 build/build.py --no-hub          # don't refresh the guide hub (HUB_URL) afterwards

Output goes to the guide root: <OUTPUT_NAME>.html and <OUTPUT_NAME>-no-screenshots.html.
"""
import os
import re
import subprocess
import sys

E = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(E)
sys.path[:0] = [E, ROOT]
# A compiled copy counts as current when its time in seconds and its size match, and scripts change these files faster than that.
sys.dont_write_bytecode = True

import guide_config as cfg  # noqa: E402
import diagram as dg  # noqa: E402
from content import highlight, tables  # noqa: E402
from content.gallery import Shots  # noqa: E402
from diagram import esc  # noqa: E402
from evidence import behind, history, sources, statements  # noqa: E402
from page import assets, layout  # noqa: E402
import diagrams  # noqa: E402,F401  (registers diagram builders)

# A <code> span that looks like a repo path or file name: has a slash (src/app, /api/x) or a file extension (Makefile excepted).
CITED_PATH = re.compile(r'<code>[^<]*(/|\.[A-Za-z]{1,6}\b|Makefile|Dockerfile)[^<]*</code>')
# A link to an outside page: topic guides cite official docs this way. Opened in a new tab, without a referrer.
EXTERNAL_LINK = re.compile(r'<a href="(https?://[^"]+)"(?![^>]*\btarget=)')
# A statement that names its source on its own tag.
OWN_SOURCE = re.compile(r'\sdata-(?:src|absent|said)="(?!none")[^"]')
DIAGRAM = re.compile(r'<div class="diagram" data-diagram="([\w-]+)"></div>')
SCRIPTS = ('layout', 'walkthrough', 'diagram-viewer', 'shots-viewer', 'search', 'glossary', 'code', 'sources', 'history')

warnings = []


def read_sections(parts):
    """Read every section that a part lists, in order.

    Parameters
    ----------
    parts : list of tuple
        ``(id, number, title, blurb, items)`` for each part.

    Returns
    -------
    dict
        Each section's HTML, by id. Every claim should lead back to the repo or a cited page, so a section with
        neither gets a warning. Unfinished ones (TODOs) are left to qa_check.py.
    """
    out = {}
    for *_, items in parts:
        for sid, _label in layout.flat(items):
            path = os.path.join(ROOT, 'sections', sid + '.html')
            src = assets.read(path)
            assert f'<section id="{sid}">' in src, f'{path} must contain <section id="{sid}">'
            out[sid] = EXTERNAL_LINK.sub(r'<a href="\1" target="_blank" rel="noopener noreferrer"', src.strip())
            if 'TODO' not in src and 'Sources:' not in src and not any(p.search(src) for p in (CITED_PATH, OWN_SOURCE, EXTERNAL_LINK)):
                warnings.append(f'section {sid!r} names no source: give its statements a data-src, or cite paths in a Where/Code column')
    return out


def place_diagrams(sections):
    """Draw each diagram where a section asks for it.

    Parameters
    ----------
    sections : dict
        Each section's HTML, by id. Changed in place.
    """
    built = {}

    def draw(m):  # numpydoc ignore=GL08
        name = m.group(1)
        assert name in dg.REGISTRY, f'a section uses diagram {name!r} but diagrams.py has no @diagram({name!r})'
        if name not in built:
            d, aria = dg.REGISTRY[name]()
            d.check()
            warnings.extend(f'[diagram {name}] {w}' for w in d.warn)
            built[name] = f'{d.legend()}\n  <div class="diagram" data-name="{name}">{d.svg(aria)}{d.stack()}</div>'
        return built[name]

    for sid in sections:
        sections[sid] = DIAGRAM.sub(draw, sections[sid])
    for name in sorted(set(dg.REGISTRY) - set(built)):
        warnings.append(f'diagram {name!r} is defined but not placed in any section')


def render(section, sid, shots):
    """Turn a section's shorthand into the page's markup: code, screens, tables and icons.

    Parameters
    ----------
    section : str
        The section's HTML.
    sid : str
        Its id, for warnings.
    shots : Shots
        The guide's screenshots.

    Returns
    -------
    str
        The section.
    """
    if re.search(r'<pre(?! class="code" data-lang=)', section):
        warnings.append(f'section {sid!r} has a <pre> without class="code" data-lang="…": it won\'t be highlighted')
    s = highlight.render_blocks(section, lambda w: warnings.append(f'section {sid!r}: {w}'))
    s = shots.add_columns(s)
    s = s.replace('<!-- SCREEN GALLERY -->', shots.gallery())
    s = tables.label_cells(s)
    if sid == 'glossary':
        s = tables.term_ids(s)
    s = re.sub(r'<svg viewBox="0 0 24 24" data-card-icon="(\w+)"></svg>', lambda m: assets.icon(m.group(1)), s)
    return re.sub(r'<span class="row-icon" data-icon="(\w+)"></span>',
                  lambda m: f'<span class="row-icon">{assets.icon(m.group(1))}</span>', s)


def build(no_shots):
    """Build one version of the guide and write it.

    Parameters
    ----------
    no_shots : bool
        Leave the screenshots out.

    Returns
    -------
    tuple
        The file's path, and whether it has screenshots.
    """
    out = os.path.join(ROOT, cfg.OUTPUT_NAME + ('-no-screenshots' if no_shots else '') + '.html')
    key = re.sub(r'[^a-z0-9]+', '-', cfg.OUTPUT_NAME.lower()).strip('-')
    for name in ('COLLAPSED_SECTIONS', 'COLLAPSED_SUBSECTIONS', 'COLLAPSED_GROUP_SECTIONS', 'OPEN_TABLE_GROUPS', 'COLLAPSED_TABLE_GROUPS'):
        setattr(layout, name, set(getattr(cfg, name, ())))
    parts = [(pid, str(i + 1), title, blurb, items) for i, (pid, title, blurb, items) in enumerate(cfg.PARTS)]
    shots = Shots(None if no_shots else ROOT, warnings.append)
    sections, subsections = read_sections(parts), {}
    ledger = sources.load(ROOT)
    late = behind.rows(ledger)
    for sid in sections:
        sections[sid] = render(statements.mark(sections[sid], sid, late), sid, shots)
    place_diagrams(sections)
    for sid in sections:
        sections[sid], subsections[sid] = layout.wrap_section(behind.boxes(sections[sid], late), sid, behind.banner(sid, late))
    past = history.load(ROOT)
    if past and parts:
        titles = {sid: label for *_, items in parts for sid, label in layout.flat(items)}
        sid = history.SECTION
        sections[sid], subsections[sid] = layout.wrap_section(history.section(past, titles, cfg.SHORT_TITLE), sid)
        parts[-1] = (*parts[-1][:-1], [*parts[-1][-1], (sid, 'Guide history')])
    pages = ''.join(layout.page(parts, i, sections, esc) for i in range(len(parts)))

    if ledger:
        warnings.extend(sources.stale(ledger, pages))

    # A guide hub (new_hub.py) lists every guide for the repo. Its nav.js adds the guide switcher, reading position and
    # cross-guide search; the guide still works without it.
    hub_url = getattr(cfg, 'HUB_URL', None)
    nav = f'<script src="{esc(os.path.dirname(hub_url) or ".")}/nav.js" defer></script>\n' if hub_url else ''
    header = layout.header(getattr(cfg, 'LOGO_SVG', ''), layout.page_tabs(parts, esc), esc(cfg.TITLE), esc(cfg.SHORT_TITLE),
                           hub_url and esc(hub_url), getattr(cfg, 'HUB_TITLE', None) or 'All guides',
                           behind.pill(ledger, {sid: label for *_, items in parts for sid, label in layout.flat(items)}))
    used = {'shots-viewer': bool(shots), 'code': 'class="code-copy"' in pages, 'walkthrough': 'class="sec walk"' in pages, 'sources': bool(ledger), 'history': bool(past)}
    tail = f'<script type="application/json" id="shots-data">{shots.payload()}</script>\n' if shots else ''
    tail += f'<script type="application/json" id="sources-data">{sources.payload(ledger)}</script>\n' if ledger else ''
    tail += ''.join(assets.script(os.path.join(E, 'scripts', name + '.js'), GUIDE_KEY=key) for name in SCRIPTS if used.get(name, True))
    footer = 'This share version leaves out the screenshots; the full guide includes them. ' if no_shots else ''
    doc = f'''<!DOCTYPE html>
<html lang="en" data-theme="dark">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>{esc(cfg.TITLE)}</title>
<style>
{assets.styles(ROOT, cfg)}
</style>
{assets.script(os.path.join(E, 'scripts', 'theme.js'), THEME_KEY=getattr(cfg, 'THEME_KEY', None) or f'{key}-theme')}</head>
<body>
<a class="skip" href="#main">Skip to the guide</a>
{dg.DEFS}
{header}
{layout.sidebar(parts, subsections, esc)}
<main id="main" tabindex="-1">
{pages}
<footer><p class="caption">{behind.footer(ledger)}{footer}{getattr(cfg, 'FOOTER', '')}</p></footer>
</main>
{tail}{nav}</body>
</html>
'''
    with open(out, 'w', encoding='utf-8') as f:
        f.write(doc)
    return out, bool(shots)


def refresh_hub():
    """Rebuild the hub this guide is connected to, so its contents, search and dates match."""
    hub = os.path.normpath(os.path.join(ROOT, os.path.dirname(cfg.HUB_URL)))
    script = os.path.join(hub, 'build', 'build.py')
    if not os.path.exists(script):
        print(f'WARNING HUB_URL points at {hub}, which has no build/build.py; see new_hub.py')
        return
    r = subprocess.run([sys.executable, script], capture_output=True, encoding='utf-8')
    if r.returncode == 0:
        for line in r.stdout.strip().splitlines():
            print('hub:', line)
    else:
        print(f'WARNING hub build failed: {r.stderr.strip()[-300:]}')


def main():
    """Build what the command line asks for."""
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding='utf-8')   # Windows gives a script an older encoding, which can't print every title
    no_shots = '--no-screenshots' in sys.argv
    out, has_shots = build(no_shots)
    for w in warnings:
        print('WARNING', w)
    print('OK' if not warnings else f'{len(warnings)} WARNINGS', out, f'{os.path.getsize(out) / 1e6:.2f} MB')
    if has_shots:
        subprocess.run([sys.executable, os.path.abspath(__file__), '--no-screenshots'], check=True)
    if getattr(cfg, 'HUB_URL', None) and not no_shots and '--no-hub' not in sys.argv:
        refresh_hub()


if __name__ == '__main__':
    main()
