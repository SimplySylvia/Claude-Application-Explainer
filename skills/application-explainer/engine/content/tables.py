"""Finishing touches for the tables in a section."""
import html
import re

TABLE = re.compile(r'<table\b.*?</table>', re.S)
ROW = re.compile(r'<tr\b[^>]*>.*?</tr>', re.S)
HEAD = re.compile(r'<th\b[^>]*>(.*?)</th>', re.S)


def _label_cells(row, names):
    """Write the column names on one row's cells.

    Parameters
    ----------
    row : str
        A ``<tr>``.
    names : list of str
        The table's column names.

    Returns
    -------
    str
        The row. A cell's content is wrapped, so it stays together beside its label.
    """
    left = iter(names)

    def cell(m):  # numpydoc ignore=GL08
        name = next(left, '')
        if not name or 'colspan' in m.group(1):
            return m.group(0)
        return f'<td{m.group(1)} data-th="{html.escape(name)}"><div class="cell">{m.group(2)}</div></td>'
    first, rest = re.match(r'(?s)(.*?</td>)(.*)', row).groups()
    next(left, None)
    return first + re.sub(r'(?s)<td\b([^>]*)>(.*?)</td>', cell, rest)


def term_ids(section_html):
    """Give each glossary row an id, so a term can be linked to.

    Parameters
    ----------
    section_html : str
        The glossary section.

    Returns
    -------
    str
        The section. ``<b>PR / Pull request</b>`` gets ``gl-pr-pull-request``.
    """
    def row(m):  # numpydoc ignore=GL08
        term = html.unescape(re.sub(r'<[^>]+>', '', m.group(2)))
        return f'<tr id="gl-{re.sub(r"[^a-z0-9]+", "-", term.lower()).strip("-")}"{m.group(1)}><td><b>{m.group(2)}</b>'
    return re.sub(r'<tr((?: data-[^>]*)?)><td><b>(.*?)</b>', row, section_html)


def label_cells(section_html):
    """Write each table's column names on its cells, so a phone can show a row as a small card.

    Parameters
    ----------
    section_html : str
        The section.

    Returns
    -------
    str
        The section. A table with no header row, or with no more than one column, is left as it was.
    """
    def table(m):  # numpydoc ignore=GL08
        names = [html.unescape(re.sub(r'<[^>]+>', '', n)).strip() for n in HEAD.findall(m.group(0))]
        if len(names) < 2:
            return m.group(0)
        return ROW.sub(lambda r: _label_cells(r.group(0), names)
                       if '<td' in r.group(0) and 'class="group"' not in r.group(0) else r.group(0), m.group(0))
    return TABLE.sub(table, section_html)
