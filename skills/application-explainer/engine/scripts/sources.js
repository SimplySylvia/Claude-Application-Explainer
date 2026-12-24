/**
 * What a statement rests on. Point at one and press the mark beside it, or press "Sources" to mark them all and move through
 * them with the arrow keys. The lines come from the page itself, as they were at the commit the guide was built from.
 */
(function () {
  var ICONS = __ICONS__;
  var data = JSON.parse(document.getElementById('sources-data').textContent);
  var body = document.body, main = document.getElementById('main');
  var FEW = 14;       // lines of one source that show before it's expanded. The styles hide the rest
  var WIDE_KEY = 'guide-wide-source';
  var panel, toggle, mark, wider, shown = null, back = null;

  /**
   * Draw an icon.
   *
   * Parameters
   * ----------
   * name : string
   *     A key of ICONS.
   *
   * Returns
   * -------
   * string
   *     SVG markup.
   */
  function icon(name) { return '<svg viewBox="0 0 24 24" aria-hidden="true">' + ICONS[name] + '</svg>'; }
  /**
   * Make text safe to put in HTML.
   *
   * Parameters
   * ----------
   * s : string
   *     The text.
   *
   * Returns
   * -------
   * string
   *     The same, escaped.
   */
  function plain(s) { return String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/"/g, '&quot;'); }
  /**
   * Write a range of lines for people.
   *
   * Parameters
   * ----------
   * range : string
   *     Such as `4-8`.
   *
   * Returns
   * -------
   * string
   *     With an en dash.
   */
  function lines(range) { return range.replace(/-/g, '–'); }
  /**
   * Take the commit off a source that was read at an earlier one.
   *
   * Parameters
   * ----------
   * ref : string
   *     Such as `server/app.js:4-8@a4812ee`.
   *
   * Returns
   * -------
   * string
   *     Its path and lines.
   */
  function place(ref) { return ref.replace(/@[0-9a-f]{7}$/, ''); }

  /**
   * Find the statement around an element.
   *
   * Parameters
   * ----------
   * el : Element
   *     Anything on the page.
   *
   * Returns
   * -------
   * Element or null
   *     The nearest statement that has a source.
   */
  function statement(el) {
    var s = el.closest ? el.closest('[data-st]') : null;
    return s && data.of[s.getAttribute('data-st')] ? s : null;
  }

  /**
   * List the statements on show, in order.
   *
   * Returns
   * -------
   * array of Element
   *     Those with a source that aren't folded away.
   */
  function all() {
    return [].slice.call(main.querySelectorAll('.page:not([hidden]) [data-st]')).filter(function (el) {
      return statement(el) === el && el.getClientRects().length > 0;
    });
  }

  /**
   * Group sources by file.
   *
   * Parameters
   * ----------
   * rests : array of string
   *     Such as `server/app.js:4-8`.
   *
   * Returns
   * -------
   * array of object
   *     `path`, and its `ranges`, which are empty for a whole file.
   */
  function byFile(rests) {
    var out = [];
    rests.map(place).forEach(function (ref) {
      var m = /^(.+):(\d+(?:-\d+)?)$/.exec(ref), path = m ? m[1] : ref;
      var file = out.filter(function (f) { return f.path === path; })[0];
      if (!file) out.push(file = { path: path, ranges: [] });
      if (m) file.ranges.push(m[2]);
    });
    return out;
  }

  /**
   * Write one source's code.
   *
   * Parameters
   * ----------
   * ref : string
   *     Its path and lines.
   *
   * Returns
   * -------
   * string
   *     HTML, or nothing for a whole file.
   */
  function snippet(ref) {
    var code = data.code[ref];
    if (!code) return '';
    var m = /^(.+):(\d+)(?:-(\d+))?$/.exec(place(ref)), first = +m[2], last = +(m[3] || m[2]), n = last - first + 1;
    return '<figure class="code-block"><figcaption><span class="code-title">' + plain(m[1]) + '</span><span class="code-lines">' +
      (n > 1 ? 'lines ' + first + '–' + last : 'line ' + first) + '</span></figcaption><pre tabindex="0"><code>' +
      code.map(function (line, i) { return '<span class="cl" data-n="' + (first + i) + '">' + line + '\n</span>'; }).join('') + '</code></pre>' +
      (code.length > FEW ? '<button type="button" class="src-more">Show ' + (code.length - FEW) + ' more lines</button>' : '') +
      (code.length < n ? '<p class="src-more">' + (n - code.length) + ' more lines are only in the file</p>' : '') + '</figure>';
  }

  /**
   * Write what a statement rests on.
   *
   * Parameters
   * ----------
   * of : object
   *     Its entry in the page's data.
   *
   * Returns
   * -------
   * string
   *     HTML.
   */
  function contents(of) {
    var html = '', files = byFile(of.rests || []);
    if (files.length || of.absent) {
      html += of.behind ? '<p class="src-state is-behind"><b>◆ ' + (of.behind.wrong ? 'Now wrong' : 'To read again') + '</b> The code below is from <code>' + plain(of.behind.at) + '</code>. It has changed since.</p>'
        : '<p class="src-state">' + icon('check') + '<b>Checked against the code</b> at <code>' + plain(data.commit) + '</code></p>';
      html += (of.rests || []).map(snippet).join('');
    }
    if (files.length) {
      html += '<h3>What it rests on</h3><ul class="src-files">' + files.map(function (f) {
        return '<li><code>' + plain(f.path) + '</code> <span>' + (f.ranges.length ? f.ranges.map(lines).join(', ') : /\/$/.test(f.path) ? 'the folder' : 'the whole file') + '</span></li>';
      }).join('') + '</ul>';
    }
    if (of.absent) {
      html += '<h3>Something that isn’t there</h3>' + of.absent.map(function (a) {
        return '<p>Searched ' + (a['in'].join() !== '.' && a['in'].length ? a['in'].map(function (p) { return '<code>' + plain(p) + '</code>'; }).join(', ') : 'the whole repo') +
          ' for <code>' + plain(a.pattern) + '</code>. Found none.</p>';
      }).join('');
    }
    if (of.ran) html += '<h3>Tried by running it</h3><p>' + plain(of.ran) + (of.behind ? '. That was the code before it changed.' : '') + '</p>';
    if (of.said) html += '<h3>Someone said so</h3><p>' + plain(of.said) + '. The code can’t show this.</p>';
    if (of.links) {
      html += '<h3>On the web</h3><ul class="src-files">' + of.links.map(function (u) {
        return '<li><a href="' + plain(u) + '" target="_blank" rel="noopener noreferrer">' + plain(u.replace(/^https?:\/\//, '')) + '</a></li>';
      }).join('') + '</ul>';
    }
    return html;
  }

  /**
   * Read a statement's words, for the expanded panel, which covers it.
   *
   * Parameters
   * ----------
   * el : Element
   *     The statement.
   *
   * Returns
   * -------
   * string
   *     Its text, with a dot between the cells of a row or the lines of a box. Nothing for a code quote.
   */
  function words(el) {
    if (el.matches('figure')) return '';
    var parts = el.matches('tr') ? el.cells : el.matches('.node') ? el.querySelectorAll('text') : [el];
    return [].map.call(parts, function (x) { return x.textContent.trim(); }).filter(Boolean).join(' · ');
  }

  /**
   * Change something that moves the text, and keep a statement where it was, or above the panel on a phone.
   *
   * Parameters
   * ----------
   * el : Element
   *     The statement.
   * change : function
   *     What to do.
   */
  function hold(el, change) {
    var top = el.getBoundingClientRect().top;
    change();
    var at = el.getBoundingClientRect(), under = window.matchMedia('(max-width: 760px)').matches && at.bottom > panel.getBoundingClientRect().top;
    window.scrollBy({ top: under ? at.top - 150 : at.top - top, behavior: 'instant' });
  }

  /**
   * Expand the panel over the text, or put it beside it. It starts expanded, and then the way it was left.
   *
   * Parameters
   * ----------
   * on : boolean
   *     True to expand it.
   * remember : boolean
   *     Save it for the next visit.
   */
  function setWide(on, remember) {
    function change() {
      panel.classList.toggle('is-wide', on);
      body.classList.toggle('has-wide-sources', on);
      wider.innerHTML = on ? icon('zoomOut') + 'Shrink' : icon('expand') + 'Expand';
      wider.setAttribute('aria-pressed', on);
    }
    if (shown) hold(shown, change); else change();
    if (remember) { try { localStorage.setItem(WIDE_KEY, on ? 'yes' : 'no'); } catch (e) { /* storage unavailable */ } }
  }

  /**
   * Show a statement's source.
   *
   * Parameters
   * ----------
   * el : Element
   *     The statement.
   * focus : boolean
   *     Move the keyboard into the panel, and back here when it closes.
   */
  function open(el, focus) {
    var says = words(el);
    hold(el, function () {
      if (shown) shown.classList.remove('is-sourced');
      shown = el;
      el.classList.add('is-sourced');
      panel.querySelector('.src-body').innerHTML = (says ? '<p class="src-says">' + plain(says) + '</p>' : '') + contents(data.of[el.getAttribute('data-st')]);
      panel.hidden = false;
      panel.scrollTop = 0;
      body.classList.add('has-sources');
    });
    if (focus) { back = el; panel.focus(); } else back = null;
  }

  /** Close the panel, and give the keyboard back to where it was. */
  function close() {
    if (!shown) return;
    shown.classList.remove('is-sourced');
    shown = null;
    panel.hidden = true;
    body.classList.remove('has-sources');
    if (back) back.focus({ preventScroll: true });
    back = null;
  }

  /**
   * Mark every statement that has a source, or stop.
   *
   * Parameters
   * ----------
   * on : boolean
   *     True to mark them.
   */
  function setMarks(on) {
    body.classList.toggle('show-sources', on);
    toggle.setAttribute('aria-pressed', on);
    point(null);
    [].forEach.call(main.querySelectorAll('[data-st]'), function (el) {
      if (statement(el) !== el) return;
      if (on) el.setAttribute('tabindex', '-1'); else el.removeAttribute('tabindex');
    });
    if (!on) { close(); return; }
    var seen = all(), first = seen.filter(function (el) { return el.getBoundingClientRect().bottom > 120; })[0] || seen[0];
    if (first) stop(first);
  }

  /**
   * Make one statement the one that Tab reaches.
   *
   * Parameters
   * ----------
   * el : Element
   *     The statement.
   */
  function stop(el) {
    [].forEach.call(main.querySelectorAll('[data-st][tabindex="0"]'), function (x) { x.setAttribute('tabindex', '-1'); });
    el.setAttribute('tabindex', '0');
  }

  toggle = document.createElement('button');
  toggle.type = 'button';
  toggle.className = 'icon-btn src-toggle';
  toggle.title = 'Show what each statement rests on (S)';
  toggle.setAttribute('aria-label', 'Sources');
  toggle.setAttribute('aria-pressed', 'false');
  toggle.innerHTML = icon('code');
  document.getElementById('theme-toggle').before(toggle);
  toggle.addEventListener('click', function () { setMarks(toggle.getAttribute('aria-pressed') !== 'true'); });

  mark = document.createElement('button');
  mark.type = 'button';
  mark.className = 'src-mark';
  mark.hidden = true;
  mark.tabIndex = -1;
  mark.title = 'Show the code this statement rests on';
  mark.innerHTML = icon('code') + 'Source';
  body.appendChild(mark);

  panel = document.createElement('aside');
  panel.className = 'src-panel';
  panel.id = 'sources';
  panel.hidden = true;
  panel.tabIndex = -1;
  panel.setAttribute('aria-label', 'What this statement rests on');
  panel.innerHTML = '<div class="src-head"><h2>Source</h2><button type="button" class="btn src-wide"></button><button type="button" class="icon-btn src-close" aria-label="Close source">' + icon('close') + '</button></div><div class="src-body"></div>';
  body.appendChild(panel);
  panel.querySelector('.src-close').addEventListener('click', close);
  wider = panel.querySelector('.src-wide');
  wider.addEventListener('click', function () { setWide(!panel.classList.contains('is-wide'), true); });
  panel.addEventListener('click', function (e) { if (e.target.closest('button.src-more')) { setWide(true, true); wider.focus({ preventScroll: true }); } });
  var kept = null;
  try { kept = localStorage.getItem(WIDE_KEY); } catch (e) { /* storage unavailable */ }
  setWide(kept !== 'no', false);

  // With a mouse, a mark follows the statement being pointed at. It waits a moment before it leaves, so the pointer can reach it.
  var over = null, next = null, timer = null;
  /**
   * Put the mark by a statement, or take it away.
   *
   * It goes beside text that has room next to it, and otherwise on the statement's top right corner.
   *
   * Parameters
   * ----------
   * el : Element or null
   *     The statement.
   */
  function point(el) {
    clearTimeout(timer);
    timer = null;
    over = el;
    mark.hidden = !el;
    if (!el) return;
    var r = el.getBoundingClientRect(), w = mark.offsetWidth, h = mark.offsetHeight, page = document.documentElement.clientWidth;
    var beside = !el.closest('svg') && page - r.right > w + 8;
    mark.style.top = r.top + window.scrollY + (beside ? Math.min(0, (r.height - h) / 2) : -h / 2) + 'px';
    mark.style.left = (beside ? r.right : Math.min(r.right + 8, page - 8) - w) + window.scrollX + 'px';
  }
  document.addEventListener('mouseover', function (e) {
    if (body.classList.contains('show-sources') || !window.matchMedia('(hover: hover)').matches) return;
    var el = main.contains(e.target) ? statement(e.target) : null;
    if (mark.contains(e.target) || el === over) { clearTimeout(timer); timer = null; return; }
    if (!over) { point(el); return; }
    if (timer && el === next) return;
    clearTimeout(timer);
    next = el;
    timer = setTimeout(function () { point(next); }, 300);
  });
  document.addEventListener('guide:pagechange', function () { point(null); });
  mark.addEventListener('click', function () {
    var el = over;
    point(null);
    if (el) open(el, false);
  });

  main.addEventListener('click', function (e) {
    if (!body.classList.contains('show-sources') || e.target.closest('a, button, summary, input') || String(window.getSelection())) return;
    var el = statement(e.target);
    if (!el) return;
    // A diagram opens its viewer when it's pressed. Here, its boxes are statements.
    e.stopPropagation();
    stop(el);
    open(el, false);
  }, true);
  main.addEventListener('keydown', function (e) {
    var el = e.target;
    if (!body.classList.contains('show-sources') || statement(el) !== el) return;
    if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); open(el, true); }
    if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
      var seen = all(), next = seen[seen.indexOf(el) + (e.key === 'ArrowDown' ? 1 : -1)];
      e.preventDefault();
      if (next) { stop(next); next.focus({ preventScroll: true }); next.scrollIntoView({ block: 'center' }); if (shown) open(next, false); }
    }
  });
  document.addEventListener('keydown', function (e) {
    if (document.querySelector('.dg-modal:not([hidden]), .shot-modal:not([hidden])')) return;
    if (e.key === 'Escape' && shown) { e.stopPropagation(); close(); }
    if (/^s$/i.test(e.key) && !e.metaKey && !e.ctrlKey && !e.altKey && !/INPUT|TEXTAREA/.test(document.activeElement.tagName)) toggle.click();
  });
  window.addEventListener('hashchange', function () { if (shown && !shown.getClientRects().length) close(); });
})();
