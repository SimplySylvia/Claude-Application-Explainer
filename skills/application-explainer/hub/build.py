"""Builds a guide hub: one page that links every guide built for the same app repo, with its parts and sections, plus
nav.js, which those guides load for their Guides menu, reading position and cross-guide search.

    python3 build/build.py   # from the hub folder; writes index.html and nav.js

Guides in sibling folders whose guide_config.py has the same SOURCE_REPO are found on their own. A guide's own build
re-runs this when its HUB_URL points here, so the hub stays current. Links are relative: keep the folders side by side.
"""
import ast
import datetime
import html
import importlib.util
import json
import os
import re
import sys

E = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(E)
PARENT = os.path.dirname(ROOT)
sys.path[:0] = [E, ROOT]
# A compiled copy counts as current when its time in seconds and its size match, and scripts change settings faster than that.
sys.dont_write_bytecode = True
import hub_config as cfg  # noqa: E402
import assets  # noqa: E402

FILTER_FROM = 7       # topic guides it takes before the table gets a filter box
TEXT_MAX = 1200       # characters of each heading's text kept for search
# Page chrome and pictures, which aren't the guide's words.
NOT_TEXT = re.compile(r'<(script|style|svg|figcaption|h2|h3)\b.*?</\1>|<ol class="dg-stack.*?</ol>|<div class="legend">.*?</div>|'
                      r'<nav\b.*?</nav>|<span class="sec-state.*?</span>', re.S)
# Where a section or subsection starts. What follows it, up to the next one, is its text.
MARKER = re.compile(r'<section id="(?P<sec>[\w-]+)"|<div class="subsec[^"]*" id="(?P<sub>[^"]+)"[^>]*>\s*<h3[^>]*>(?P<title>.*?)</h3>', re.S)
TERM = re.compile(r'<tr(?: id="(?P<id>gl-[^"]+)")?[^>]*><td[^>]*><b>(?P<term>.*?)</b></td>\s*<td[^>]*>(?P<text>.*?)</td>', re.S)
# SOURCE_DATE_EPOCH (the reproducible-builds convention) pins every date, so a committed hub doesn't change by rebuilding.
EPOCH = os.environ.get('SOURCE_DATE_EPOCH')
TODAY = datetime.datetime.fromtimestamp(int(EPOCH), datetime.timezone.utc).date() if EPOCH else datetime.date.today()

warnings = []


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
REPO_NAME = os.path.basename(HUB_REPO)


# ---------------------------------------------------------------- find the guides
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


# ---------------------------------------------------------------- search
def words(fragment, limit=TEXT_MAX):
    """Read the text of some HTML.

    Parameters
    ----------
    fragment : str
        The HTML. It may stop in the middle of an element.
    limit : int, optional
        Where to cut it.

    Returns
    -------
    str
        Its text, on one line.
    """
    text = re.sub(r'</(?:p|li|tr|td|h\d|div|pre)>', ' ', NOT_TEXT.sub(' ', fragment))
    text = html.unescape(re.sub(r'<[^>]*>?', '', text))
    return re.sub(r'\s+', ' ', text).strip()[:limit]


def search_index(guides):
    """List everything the hub's search can find.

    Parameters
    ----------
    guides : list of dict
        The guides.

    Returns
    -------
    list of dict
        ``t`` title, ``k`` kind, ``u`` guide folder, ``c`` where it is, ``h`` link and ``x`` text.
    """
    index = []
    for gd in guides:
        def entry(title, kind, crumb, frag='', text='', gd=gd):
            index.append(dict(t=title, k=kind, u=gd['folder'], c=crumb, h=gd['href'] + frag, x=text))
        entry(gd['title'], 'Guide', '', text=gd['blurb'])
        where = {}
        for pid, ptitle, blurb, items in gd['parts']:
            entry(ptitle, 'Part', '', f'#part-{pid}', blurb)
            for it in items:
                if len(it) == 4:
                    entry(it[1], 'Topic', ptitle, f'#topic-{it[0]}', it[2])
            for sid, label, topic in flat_sections(items):
                where[sid] = (' › '.join(filter(None, (ptitle, topic))), label)
        doc = assets.read(gd['path']) if os.path.exists(gd['path']) else ''
        doc = doc[doc.find('<main'):doc.rfind('</main>')]
        marks = list(MARKER.finditer(doc))
        seen = set()
        for m, after in zip(marks, marks[1:] + [None]):
            chunk = doc[m.end():after.start() if after else len(doc)]
            if m.group('sec') in where:
                sid = m.group('sec')
                seen.add(sid)
                entry(where[sid][1], 'Section', where[sid][0], '#' + sid, words('<i' + chunk))
            elif m.group('sub'):
                crumb, label = where.get(m.group('sub').split('--')[0], ('', ''))
                title = html.unescape(re.sub(r'<svg.*?</svg>|<[^>]+>', '', m.group('title'), flags=re.S)).strip()
                step = re.match(r'\d+ · (.+)', title)
                entry(step.group(1) if step else title, 'Step' if step else 'Heading', ' › '.join(filter(None, (crumb, label))),
                      '#' + m.group('sub'), words(chunk))
        for t in TERM.finditer(doc[doc.find('<section id="glossary"'):] if 'glossary' in seen else ''):
            entry(words(t.group('term')), 'Term', where['glossary'][1], '#' + (t.group('id') or 'glossary'), words(t.group('text')))
        for sid in where:
            if sid not in seen:
                entry(where[sid][1], 'Section', where[sid][0], '#' + sid)
    return index


# ---------------------------------------------------------------- the page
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
{assets.styles(ROOT, cfg, ('base', 'bar'), assets.read(E, 'hub.css'))}
</style>
{assets.script(os.path.join(E, 'scripts', 'theme.js'), THEME_KEY=store + '-theme')}</head>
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
{assets.script(os.path.join(E, 'hub.js'), STORE=store)}</body>
</html>
'''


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
        nav.js.
    """
    manifest = dict(hub='index.html', title=cfg.TITLE, themeKey=store + '-theme', recentKey=store + '-recent',
                    guides=[{k: g[k] for k in ('folder', 'title', 'kind', 'href', 'color')} for g in guides])
    return assets.read(E, 'nav.src.js').replace('__MANIFEST__', json.dumps(manifest))


def main():
    """Write index.html and nav.js."""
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
