"""Screenshots: read shots.py, add Screen columns to tables, and write the gallery."""
import json
import os
import re

from page.assets import data_uri, icon
from diagram import esc


class Shots:
    """A guide's screenshots, or an empty set when it has none.

    Parameters
    ----------
    root : str or None
        The guide's folder, or None to leave screenshots out. ``shots.py`` and ``screenshots/`` are both optional.
    warn : callable
        Called with a message for each problem.
    """

    def __init__(self, root, warn):
        self.data, self.module = {}, None
        if not root or not os.path.exists(os.path.join(root, 'shots.py')):
            return
        import shots
        self.module = shots
        for name, (area, title, route, note) in shots.SHOTS.items():
            path = os.path.join(root, 'screenshots', name + '.jpg')
            if os.path.exists(path):
                self.data[name] = {'src': data_uri(path, 'image/jpeg'), 'title': title, 'route': route, 'note': note, 'area': area}
            else:
                warn(f'missing screenshot {name}.jpg')

    def __bool__(self):
        """Tell whether there are any screenshots.

        Returns
        -------
        bool
            True when there are.
        """
        return bool(self.data)

    def payload(self):
        """Write the pictures for the viewer script.

        Returns
        -------
        str
            JSON.
        """
        return json.dumps({n: {k: d[k] for k in ('src', 'title', 'route', 'note')} for n, d in self.data.items()})

    def _cell(self, name):
        """Write one cell of a Screen column.

        Parameters
        ----------
        name : str
            The row's name, a key of ``FEATURE_SHOTS``.

        Returns
        -------
        str
            A ``<td>`` with a thumbnail, or the reason there's none.
        """
        value = self.module.FEATURE_SHOTS.get(name)
        if isinstance(value, list) and all(x in self.data for x in value):
            more = f'<span class="shot-more">+{len(value) - 1}</span>' if len(value) > 1 else ''
            return (f'<td><button type="button" class="shot-thumb" data-shots="{",".join(value)}" title="Open screenshot">'
                    f'<img data-shot="{value[0]}" alt="" loading="lazy">{more}</button></td>')
        return f'<td class="shot-none">{value or "—"}</td>'

    def add_columns(self, section_html):
        """Give each table marked ``data-screens`` a Screen column.

        Parameters
        ----------
        section_html : str
            The section.

        Returns
        -------
        str
            The section. Each row's picture is found by its first bold text.
        """
        def add(m):  # numpydoc ignore=GL08
            table = m.group(0).replace(' data-screens', '', 1)
            if not self:
                return table
            table = table.replace('</colgroup>', '<col style="width:12%"></colgroup>', 1)
            table = re.sub(r'(<tr>\s*<th.*?)</tr>', lambda r: r.group(1) + '<th>Screen</th></tr>', table, count=1, flags=re.S)
            table = re.sub(r'colspan="(\d+)"', lambda c: f'colspan="{int(c.group(1)) + 1}"', table)
            return re.sub(r'(<tr[^>]*><td><b>(.*?)</b></td>.*?)</tr>', lambda r: r.group(1) + self._cell(r.group(2)) + '</tr>',
                          table, flags=re.S)
        return re.sub(r'<table[^>]*\sdata-screens[^>]*>.*?</table>', add, section_html, flags=re.S)

    def gallery(self):
        """Write the gallery: jump links, then each area's screens, then what wasn't captured.

        Returns
        -------
        str
            HTML, or nothing without screenshots.
        """
        if not self:
            return ''
        names = {}
        for name, shot in self.data.items():
            names.setdefault(shot['area'], []).append(name)
        areas = [a for a in getattr(self.module, 'AREAS', []) if a[0] in names]
        missing = sorted(set(names) - {a[0] for a in areas})
        assert not missing, f'add AREAS entries in shots.py for: {missing}'
        order = ','.join(n for a in areas for n in names[a[0]])
        jump = ''.join(f'<a class="c-{color}" href="#{_area_id(area)}">{icon(key)}{esc(area)}<b>{len(names[area])}</b></a>'
                       for area, key, color, _ in areas)
        out = ['\n  <h3 style="margin-top:24px">Screen gallery</h3>\n',
               f'  <p class="caption">{getattr(self.module, "GALLERY_CAPTION", "")} Select a screen to open it full size. The left and '
               'right arrow keys move between screens.</p>\n',
               f'  <nav class="gallery-jump" aria-label="Gallery areas">{jump}</nav>\n']
        for area, key, color, blurb in areas:
            cards = ''.join(self._card(n, order) for n in names[area])
            count = len(names[area])
            out.append(f'  <div class="gallery-group c-{color}" id="{_area_id(area)}"><div class="gallery-head"><span class="gallery-icon">'
                       f'{icon(key)}</span><div class="gallery-head-text"><h4>{esc(area)}</h4><p>{esc(blurb)}</p></div>'
                       f'<span class="gallery-count">{count} screen{"" if count == 1 else "s"}</span></div>\n'
                       f'    <div class="gallery">{cards}</div></div>\n')
        left_out = getattr(self.module, 'NOT_CAPTURED', None)
        if left_out:
            rows = ''.join(f'    <tr><td><code>{esc(r)}</code></td><td>{esc(w)}</td><td>{esc(y)}</td></tr>\n' for r, w, y in left_out)
            out.append('\n  <h3 style="margin-top:24px">Not captured</h3>\n  <table>\n    <tr><th style="width:30%">Route</th>'
                       f'<th style="width:24%">What the app showed</th><th>Why</th></tr>\n{rows}  </table>\n')
        return ''.join(out)

    def _card(self, name, order):
        """Write one screen of the gallery.

        Parameters
        ----------
        name : str
            The screenshot.
        order : str
            Every name in the gallery, so the viewer can move through them.

        Returns
        -------
        str
            A ``<figure>``.
        """
        shot = self.data[name]
        note = f'<span class="shot-note-line">{esc(shot["note"])}</span>' if shot['note'] else ''
        return (f'<figure class="shot-card"><button type="button" data-shots="{order}" data-start="{name}" title="Open full size">'
                f'<img data-shot="{name}" alt="" loading="lazy"><code class="shot-route-chip">{esc(shot["route"])}</code></button>'
                f'<figcaption><b>{esc(shot["title"])}</b>{note}</figcaption></figure>')


def _area_id(area):
    """Make the id of an area's heading.

    Parameters
    ----------
    area : str
        Its name.

    Returns
    -------
    str
        The id.
    """
    return 'gallery-' + re.sub(r'[^a-z0-9]+', '-', area.lower()).strip('-')
