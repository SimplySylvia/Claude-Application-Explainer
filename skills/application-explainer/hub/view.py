"""Writes the hub's page: search, the main guides as cards, and the topic guides as a table."""
import html
import json
import os

import hub_config as cfg
from find import HUB_REPO, ROOT, TODAY, count, flat_sections
from page import assets
from search import search_index

HERE = os.path.dirname(os.path.abspath(__file__))
FILTER_FROM = 7       # topic guides it takes before the table gets a filter box
REPO_NAME = os.path.basename(HUB_REPO)


def esc(s):
    """Escape text for HTML, attributes included.

    Parameters
    ----------
    s : object
        Anything with a text form.

    Returns
    -------
    str
        The escaped text.
    """
    return html.escape(str(s), quote=True)


def plural(n, word):
    """Write a count.

    Parameters
    ----------
    n : int
        How many.
    word : str
        One of them.

    Returns
    -------
    str
        Such as ``1 guide`` or ``3 guides``.
    """
    return f'{n} {word}' + ('' if n == 1 else 's')


def fresh(gd):
    """Write a guide's freshness as a sign and a word.

    Parameters
    ----------
    gd : dict
        The guide.

    Returns
    -------
    str
        A ``<span>``.
    """
    state, word = (('unknown', '○ Not checked') if gd['behind'] is None else ('behind', f'◆ {gd["behind"]} behind') if gd['behind']
                   else ('true', '✓ Matches the code'))
    return f'<span class="fresh is-{state}">{word}</span>'


def hue(color):
    """Write a guide's marker colour as a style.

    Parameters
    ----------
    color : str
        A CSS colour.

    Returns
    -------
    str
        A ``style`` attribute.
    """
    return f'style="--h: {esc(color)}"'


def built_from(gd):
    """Say what a guide was built from.

    Parameters
    ----------
    gd : dict
        The guide.

    Returns
    -------
    str
        The repo and commit, or the date it was built if it doesn't record a commit.
    """
    if gd['built'] and gd['commit']:
        return f'{REPO_NAME}@{gd["commit"]}'
    return gd['built'] or 'not built yet'


def contents(gd):
    """List every section of a guide, in a column for each part.

    Parameters
    ----------
    gd : dict
        The guide.

    Returns
    -------
    str
        A ``<div class="toc">``.
    """
    cols = []
    for i, (pid, ptitle, _blurb, items) in enumerate(gd['parts']):
        rows, last = [], None
        for sid, label, topic in flat_sections(items):
            if topic and topic != last:
                rows.append(f'<li class="toc-topic">{esc(topic)}</li>')
            last = topic
            rows.append(f'<li><a href="{gd["href"]}#{sid}">{esc(label)}</a></li>')
        cols.append(f'<div><a class="toc-part" href="{gd["href"]}#part-{pid}"><span class="num-ring">{i + 1}</span>{esc(ptitle)}</a>'
                    f'<ul>{"".join(rows)}</ul></div>')
    return f'<div class="toc">{"".join(cols)}</div>'


def main_guide(gd, primary):
    """Write the card for a whole-app guide.

    Parameters
    ----------
    gd : dict
        The guide.
    primary : bool
        True for the first one, which has the page's one main button.

    Returns
    -------
    str
        An ``<article>``.
    """
    tiles = ''.join(
        f'<li><a class="tile" href="{gd["href"]}#part-{pid}"><span class="num-ring">{i + 1}</span><span class="tile-body">'
        f'<b>{esc(ptitle)}</b><span class="tile-blurb">{esc(blurb)}</span><span class="tile-count">{plural(len(flat_sections(items)), "section")}'
        f'</span></span></a></li>' for i, (pid, ptitle, blurb, items) in enumerate(gd['parts']))
    return (f'<article class="guide" {hue(gd["color"])} aria-labelledby="g-{gd["folder"]}"><div class="guide-head"><div>'
            f'<h2 id="g-{gd["folder"]}"><i class="dot"></i>{esc(gd["title"])}{fresh(gd)}</h2><p>{esc(gd["blurb"])}</p></div>'
            f'<a class="btn{" btn-primary" if primary else ""}" href="{gd["href"]}">Open guide{assets.icon("right")}</a></div>'
            f'<ol class="tiles">{tiles}</ol><details><summary>{assets.icon("right", "chev")}{plural(count(gd), "section")} · built from '
            f'{esc(built_from(gd))}</summary>{contents(gd)}</details></article>')


def topic_row(i, gd):
    """Write one topic guide's rows in the table: the guide, and a preview of its sections.

    Parameters
    ----------
    i : int
        Its place in the table.
    gd : dict
        The guide.

    Returns
    -------
    str
        A ``<tbody>``.
    """
    name = esc(gd['title'])
    parts = ''.join(f'<li><a href="{gd["href"]}#part-{pid}">{esc(ptitle)}</a></li>' for pid, ptitle, _b, _items in gd['parts'])
    find = ' '.join([gd['title'], gd['blurb']] + [t['name'] for t in gd['topics'].values()]).lower()
    return (f'<tbody {hue(gd["color"])} data-words="{esc(find)}" data-name="{esc(gd["title"].lower())}" data-sections="{count(gd)}" '
            f'data-updated="{gd["built"] or ""}"><tr class="row"><th scope="row"><a href="{gd["href"]}"><i class="dot"></i>{name}</a>'
            f'<span>{esc(gd["blurb"])}</span></th><td data-th="Parts"><ul class="parts">{parts}</ul></td>'
            f'<td class="n" data-th="Sections"><button type="button" class="preview-btn" aria-expanded="false" aria-controls="pv-{i}" '
            f'aria-label="{plural(count(gd), "section")}. Preview the sections of {name}">{count(gd)}{assets.icon("right", "chev")}</button></td>'
            f'<td class="from" data-th="Built from" title="{esc("Built " + gd["built"] if gd["built"] else "")}">{fresh(gd)}<br>{esc(built_from(gd))}</td></tr>'
            f'<tr class="preview" id="pv-{i}" hidden><td colspan="4">{contents(gd)}</td></tr></tbody>')


def topic_table(guides):
    """Write the table of topic guides.

    Parameters
    ----------
    guides : list of dict
        The topic guides.

    Returns
    -------
    str
        A ``<section>``, or nothing when there are none.
    """
    if not guides:
        return ''
    tools = ('<div class="table-tools"><label class="sr-only" for="tf">Filter topic guides</label><input id="tf" type="search" '
             'placeholder="Filter topic guides" autocomplete="off"><span id="tf-count" aria-live="polite"></span></div>'
             if len(guides) >= FILTER_FROM else '')
    rows = ''.join(topic_row(i, g) for i, g in enumerate(guides))
    return f'''<section aria-labelledby="h-topics"><h2 id="h-topics">Topic guides <span class="count">{len(guides)}</span></h2>
{tools}<table class="guides" id="guides"><thead><tr>
<th scope="col" aria-sort="ascending"><button type="button" data-sort="name">Guide</button></th><th scope="col">Parts</th>
<th scope="col" class="n" aria-sort="none"><button type="button" data-sort="sections">Sections</button></th>
<th scope="col" aria-sort="none"><button type="button" data-sort="updated">Built from</button></th></tr></thead>
{rows}</table>
<p id="tf-empty" hidden>No topic guide matches that filter.</p></section>'''


def page(guides, store):
    """Write the hub's page.

    Parameters
    ----------
    guides : list of dict
        The guides.
    store : str
        The prefix of what it keeps in the browser.

    Returns
    -------
    str
        A whole HTML document.
    """
    n = sum(count(g) for g in guides)
    apps = [g for g in guides if g['kind'] == 'app']
    headline = getattr(cfg, 'HEADLINE', None)
    headline = esc(headline) if headline else f'Learn the <b>{esc(cfg.APP)}</b> codebase'
    footer = getattr(cfg, 'FOOTER', None) or (f'Built {TODAY.isoformat()} from {plural(len(guides), "guide")} for the '
                                              f'<code>{esc(REPO_NAME)}</code> repository. Internal use only.')
    index = json.dumps(search_index(guides)).replace('</', '<\\/')
    names = json.dumps([dict(folder=g['folder'], title=g['title'], color=g['color']) for g in guides]).replace('</', '<\\/')
    return f'''<!DOCTYPE html>
<html lang="en" data-theme="dark">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(cfg.TITLE)}</title>
<style>
{assets.styles(ROOT, cfg, ('base', 'bar'), assets.read(HERE, 'hub.css'))}
</style>
{assets.script(os.path.join(HERE, 'scripts', 'theme.js'), THEME_KEY=store + '-theme')}</head>
<body class="hub-page">
<a class="skip" href="#main">Skip to the guides</a>
<header class="topbar"><div class="logo">{assets.logo(getattr(cfg, 'LOGO_SVG', None))}</div><span class="brand">{esc(cfg.TITLE)}</span>
{assets.THEME_BUTTON}</header>
<main id="main" tabindex="-1">
<div class="hero"><p class="eyebrow">{plural(len(guides), 'guide')} · {plural(n, 'section')}</p>
<h1>{headline}</h1>
<div class="search" role="search">{assets.icon('search')}
<input id="q" type="search" placeholder="Search all guides, sections and headings" aria-label="Search every guide" autocomplete="off" role="combobox" aria-expanded="false" aria-autocomplete="list" aria-controls="results">
<kbd aria-hidden="true">/</kbd></div></div>
<p id="status" class="sr-only" aria-live="polite"></p>
<ul id="results" class="results" role="listbox" hidden aria-label="Search results"></ul>
<div id="browse">
<section id="continue" class="continue" hidden aria-labelledby="h-cont"><h2 id="h-cont" class="eyebrow">Continue reading</h2><ul id="continue-list"></ul>
<button type="button" id="continue-clear" class="btn">Clear</button></section>
{''.join(main_guide(g, not i) for i, g in enumerate(apps))}
{topic_table([g for g in guides if g['kind'] != 'app'])}
<aside class="marks" aria-label="What the marks mean"><dl><div><dt class="fresh is-true">✓ Matches the code</dt><dd>every line it rests on is as it was</dd></div>
<div><dt class="fresh is-behind">◆ Behind</dt><dd>some statements have to be read again</dd></div>
<div><dt class="fresh is-unknown">○ Not checked</dt><dd>nothing has compared it with the code since</dd></div></dl>
<p>A copy that someone sent you can’t know about later commits. It says which one it was checked at.</p></aside>
</div>
<footer>{footer}</footer>
</main>
<script type="application/json" id="guide-names">{names}</script>
<script type="application/json" id="search-index">{index}</script>
{assets.script(os.path.join(HERE, 'hub.js'), STORE=store)}</body>
</html>
'''
