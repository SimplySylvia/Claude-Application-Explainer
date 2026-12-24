"""The page around the sections: header, contents, pages, and sections that fold.

``build.py`` sets the ``COLLAPSED_…`` names from guide_config.py before it wraps any section.
"""
import html
import re

from page.assets import THEME_BUTTON, icon, logo

COLLAPSED_SECTIONS = set()          # section ids that start collapsed
COLLAPSED_SUBSECTIONS = set()       # (section id, h3 title) pairs that start collapsed
COLLAPSED_GROUP_SECTIONS = set()    # sections whose table group rows start collapsed
OPEN_TABLE_GROUPS = set()           # group labels that stay open inside those sections
COLLAPSED_TABLE_GROUPS = set()      # group labels that start collapsed anywhere

CHEVRON = icon('right', 'chev')
STEP = re.compile(r'^(\d+) · (.*)$', re.S)      # "4 · The order is saved": a walkthrough step's heading


def slug(text):
    """Turn a heading into the end of an id.

    Parameters
    ----------
    text : str
        The heading, tags and all.

    Returns
    -------
    str
        Lowercase words joined with dashes.
    """
    text = html.unescape(re.sub(r'<[^>]+>', '', text))
    return re.sub(r'[^a-z0-9]+', '-', text.lower()).strip('-')


def _subsection(sid, title, content, last):
    """Wrap one subsection so it folds.

    Parameters
    ----------
    sid : str
        The section it's in.
    title : str
        Its heading.
    content : str
        What's under the heading.
    last : bool
        True for a walkthrough's last step, where its line stops.

    Returns
    -------
    str
        A ``<div class="subsec">``. A numbered heading makes it a walkthrough step.
    """
    sub_id = f'{sid}--{slug(title)}'
    step = STEP.match(title)
    cls = 'subsec' + (' step' if step else '') + (' last-step' if last else '')
    data = f' data-step="{step.group(1)}"' if step else ''
    folded = ' data-collapsed-default' if (sid, title) in COLLAPSED_SUBSECTIONS else ''
    # The heading's text stays "4 · Title", so links, search and the hub read it the way it was written.
    label = (f'<span class="step-n">{step.group(1)}</span><span class="step-sep"> · </span><span>{step.group(2)}</span>' if step else title)
    return (f'\n  <div class="{cls}" id="{sub_id}"{data}{folded}><h3 class="subsec-title"><button type="button" class="toggle" '
            f'aria-expanded="true" aria-controls="{sub_id}-body">{CHEVRON}<span class="toggle-label">{label}</span></button></h3>'
            f'<div class="subsec-body" id="{sub_id}-body">{content}</div></div>\n')


def _mark_group(row, sid):
    """Mark a table's group row if it starts collapsed.

    Parameters
    ----------
    row : str
        A ``<tr class="group">``.
    sid : str
        The section it's in.

    Returns
    -------
    str
        The row.
    """
    label = re.sub(r'<[^>]+>', '', re.sub(r'<svg.*?</svg>', '', row, flags=re.S))
    folds = sid in COLLAPSED_GROUP_SECTIONS and not any(g in label for g in OPEN_TABLE_GROUPS)
    if folds or any(g in label for g in COLLAPSED_TABLE_GROUPS):
        return row.replace('<tr class="group"', '<tr class="group" data-collapsed-default', 1)
    return row


def wrap_section(section_html, sid, note=''):
    """Make a section and its top-level ``<h3>`` subsections fold.

    Parameters
    ----------
    section_html : str
        The section's file.
    sid : str
        Its id.
    note : str, optional
        HTML to put first in the section.

    Returns
    -------
    tuple
        The new HTML, and the subsections as ``[(id, title)]`` for the contents.
    """
    m = re.match(r'(?s)(.*?<section id="[\w-]+">\s*)<h2>(.*?)</h2>(\s*<p class="sub"[^>]*>.*?</p>)?(.*)(</section>\s*)$', section_html)
    assert m, sid
    prefix, title, sub, body, suffix = m.groups()
    parts = re.split(r'(?m)^  <h3[^>]*>(.*?)</h3>\s*$', body)
    heads = parts[1::2]
    last_step = max((i for i, h in enumerate(heads) if STEP.match(h)), default=None)
    own = re.match(r'\s*<div class="behind-note">.*?</div>', parts[0], re.S)      # about the line under the title, so it stays there
    parts[0] = own.group(0) + note + parts[0][own.end():] if own and sub else note + parts[0]
    body = parts[0] + ''.join(_subsection(sid, h, content, i == last_step)
                              for i, (h, content) in enumerate(zip(heads, parts[2::2])))
    body = re.sub(r'<tr class="group"[^>]*>.*?</tr>', lambda r: _mark_group(r.group(0), sid), body, flags=re.S)
    folded = ' data-collapsed-default' if sid in COLLAPSED_SECTIONS else ''
    walk = ' walk' if sum(bool(STEP.match(h)) for h in heads) > 2 else ''
    prefix = prefix.replace(f'<section id="{sid}">', f'<section id="{sid}" class="sec{walk}"{folded}>')
    new = (f'{prefix}<h2 class="sec-title"><button type="button" class="toggle" aria-expanded="true" aria-controls="{sid}-body">'
           f'{CHEVRON}<span class="toggle-label">{title}</span></button><span class="sec-state">Collapsed</span></h2>{sub or ""}'
           f'\n  <div class="sec-body" id="{sid}-body">{body}</div>\n{suffix}')
    return new, [(f'{sid}--{slug(h)}', h) for h in heads]


def strip_step(title):
    """Drop the number from a walkthrough step's heading.

    Parameters
    ----------
    title : str
        The heading.

    Returns
    -------
    str
        ``4 · Title`` becomes ``Title``. Others stay as they are.
    """
    return STEP.sub(r'\2', title)


def is_group(item):
    """Tell a topic group from a section in a part's items.

    Parameters
    ----------
    item : tuple
        ``(id, label)``, or ``(id, title, blurb, [sections])`` for a group.

    Returns
    -------
    bool
        True for a group.
    """
    return len(item) == 4 and isinstance(item[3], (list, tuple))


def flat(items):
    """List a part's sections in order, with its topic groups opened up.

    Parameters
    ----------
    items : list of tuple
        The part's items.

    Returns
    -------
    list of tuple
        ``(id, label)`` pairs.
    """
    return [s for it in items for s in (it[3] if is_group(it) else [it])]


def topic_head(gid, title, blurb, esc):
    """Write the heading above a topic group's sections.

    Parameters
    ----------
    gid, title, blurb : str
        The group's id, name and one-line summary.
    esc : callable
        Escapes text.

    Returns
    -------
    str
        A ``<div class="topic-head">``.
    """
    return (f'<div class="topic-head" id="topic-{gid}"><span class="topic-kicker">Topic</span>'
            f'<span class="topic-title">{esc(title)}</span><span class="topic-blurb">{esc(blurb)}</span></div>')


def page_tabs(parts, esc):
    """Write the header's tabs, one for each part.

    Parameters
    ----------
    parts : list of tuple
        ``(id, number, title, blurb, items)`` for each part.
    esc : callable
        Escapes text.

    Returns
    -------
    str
        A ``<nav class="page-tabs">``.
    """
    return '<nav class="page-tabs" aria-label="Guide pages">' + ''.join(
        f'<a href="#part-{pid}" data-page="{pid}" title="Part {num} · {esc(title)}"><span class="num-ring">{num}</span>'
        f'<span class="page-tab-label">{esc(title)}</span></a>' for pid, num, title, _, _ in parts) + '</nav>'


def page(parts, i, sections, esc):
    """Write one part's page.

    Parameters
    ----------
    parts : list of tuple
        Every part.
    i : int
        Which one.
    sections : dict
        Each section's HTML, by id.
    esc : callable
        Escapes text.

    Returns
    -------
    str
        A ``<div class="page">`` with the part's heading, its sections, and links to the pages before and after it.
    """
    pid, num, title, blurb, items = parts[i]
    out = [f'\n<div class="page" id="page-{pid}" data-page="{pid}">\n<div class="part" id="part-{pid}"><span class="part-num">Part {num}</span>'
           f'<span class="part-title">{esc(title)}</span><span class="part-blurb">{esc(blurb)}</span></div>\n']
    for it in items:
        if is_group(it):
            out.append(topic_head(it[0], it[1], it[2], esc) + '\n')
        out += [sections[sid] + '\n' for sid, _ in flat([it])]
    links = []
    for j, cls, word in ((i - 1, 'prev', 'Previous'), (i + 1, 'next', 'Next')):
        if 0 <= j < len(parts):
            q = parts[j]
            links.append(f'<a class="pager-{cls}" href="#part-{q[0]}"><span class="pager-dir">{word}</span>'
                         f'<span class="pager-title">Part {q[1]} · {esc(q[2])}</span><span class="pager-blurb">{esc(q[3])}</span></a>')
        else:
            links.append('<span></span>')
    return ''.join(out) + '<nav class="pager" aria-label="More pages">' + ''.join(links) + '</nav>\n</div>\n'


def sidebar(parts, subsections, esc):
    """Write the contents: parts, then topic groups, sections and subsections.

    Parameters
    ----------
    parts : list of tuple
        Every part.
    subsections : dict
        ``[(id, title)]`` for each section.
    esc : callable
        Escapes text.

    Returns
    -------
    str
        An ``<aside class="sidebar">``.
    """
    items = []
    for pid, num, title, _blurb, part_items in parts:
        links = []
        for it in part_items:
            if is_group(it):
                gid, gtitle, _gblurb, gsecs = it
                links.append(f'<li class="tree-group" data-group="{gid}"><a class="tree-group-label" href="#topic-{gid}" '
                             f'data-target="topic-{gid}">{esc(gtitle)}</a><ul class="tree-secs">'
                             + ''.join(_sec_item(sid, label, subsections, esc) for sid, label in gsecs) + '</ul></li>')
            else:
                links.append(_sec_item(it[0], it[1], subsections, esc))
        items.append(f'<li class="tree-part" data-part="{pid}"><button type="button" class="tree-part-toggle" aria-expanded="true">'
                     f'{CHEVRON}<span class="num-ring">{num}</span>{esc(title)}</button><ul class="tree-secs">{"".join(links)}</ul></li>')
    return (
        '<aside class="sidebar" id="sidebar" aria-label="Page contents"><div class="sidebar-head"><span>Contents</span>'
        '<button type="button" class="icon-btn" id="sidebar-close" title="Hide contents ([)" aria-label="Hide contents">'
        f'{icon("left")}</button></div>'
        '<div class="sidebar-actions"><button type="button" class="chip-btn" data-all="expand">Expand all</button>'
        '<button type="button" class="chip-btn" data-all="collapse">Collapse all</button>'
        '<button type="button" class="chip-btn" data-all="reset" title="Back to the recommended open/closed sections">Reset</button></div>'
        f'<nav class="tree"><ul>{"".join(items)}</ul></nav>'
        '<div class="sidebar-foot"><span class="shortcuts"><kbd>[</kbd> contents · <kbd>/</kbd> filter · <kbd>⌘K</kbd> search</span>'
        f'<button type="button" class="btn" data-theme-toggle>{icon("sun", "icon-sun")}{icon("moon", "icon-moon")}Light or dark</button>'
        '</div></aside>')


def _sec_item(sid, label, subsections, esc):
    """Write one section's line in the contents.

    Parameters
    ----------
    sid, label : str
        Its id and name.
    subsections : dict
        ``[(id, title)]`` for each section.
    esc : callable
        Escapes text.

    Returns
    -------
    str
        An ``<li class="tree-sec">``.
    """
    subs = subsections.get(sid, [])
    sub_html, twisty = '', '<span class="tree-twisty-spacer"></span>'
    if subs:
        sub_html = '<ul class="tree-sub">' + ''.join(
            f'<li><a href="#{sub_id}" data-target="{sub_id}">{strip_step(t)}</a></li>' for sub_id, t in subs) + '</ul>'
        twisty = (f'<button type="button" class="tree-twisty" aria-label="Show {esc(label)} subsections" aria-expanded="false">'
                  f'{CHEVRON}</button>')
    return (f'<li class="tree-sec{" has-sub" if subs else ""}" data-sec="{sid}">{twisty}<a href="#{sid}" data-target="{sid}">{esc(label)}</a>'
            f'<span class="tree-dot" title="Collapsed on the page"></span>{sub_html}</li>')


def header(logo_svg, tabs, title, short_title, hub_url=None, hub_title='All guides', pill=''):
    """Write the header.

    Parameters
    ----------
    logo_svg : str or None
        The guide's own logo.
    tabs : str
        The part tabs, from ``page_tabs()``.
    title, short_title : str
        The guide's full and short names.
    hub_url : str, optional
        The hub's page. Adds a link back to it, which the hub's nav.js turns into a menu of guides.
    hub_title : str, optional
        The hub's name.
    pill : str, optional
        How much of the guide is behind the code, from ``behind.pill()``.

    Returns
    -------
    str
        A ``<header class="topbar">``.
    """
    hub_title = html.escape(hub_title)
    crumb = (f'<a class="hub-crumb" href="{hub_url}">{hub_title}</a><span class="hub-crumb-sep" aria-hidden="true">›</span>'
             if hub_url else '')
    hub = (f'<a class="hub-link icon-btn" href="{hub_url}" title="{hub_title}" aria-label="All guides">{icon("book")}'
           '<span class="hub-link-text">All guides</span></a>' if hub_url else '')
    return ('<header class="topbar"><button type="button" class="icon-btn" id="sidebar-open" title="Show contents ([)" '
            f'aria-label="Show contents" aria-controls="sidebar">{icon("menu")}</button>'
            f'<div class="logo">{logo(logo_svg)}</div><div class="topbar-title">{crumb}<h1 title="{title}">{short_title}</h1>{tabs}'
            '<nav class="topbar-crumb" id="crumb" aria-label="You are here"></nav></div><span class="topbar-spacer"></span>'
            f'{pill}{hub}{THEME_BUTTON}</header>')
