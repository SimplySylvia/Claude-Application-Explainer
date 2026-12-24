/**
 * The hub's page: one search over every guide, the "Continue reading" list, and the table of topic guides. All of it is
 * worked out from what the build put in the page and what this browser remembers. Nothing is sent anywhere.
 */
(function () {
  var INDEX = JSON.parse(document.getElementById('search-index').textContent);
  var GUIDES = JSON.parse(document.getElementById('guide-names').textContent);
  var RECENT_KEY = '__STORE__-recent';
  var PER_GUIDE = 6;
  var input = document.getElementById('q');
  var list = document.getElementById('results');
  var status = document.getElementById('status');
  var browse = document.getElementById('browse');
  var options = [];
  var active = -1;

  INDEX.forEach(function (e) { e.low = [e.t, e.c, e.x].join(' ').toLowerCase(); });

  /**
   * Escape text for HTML.
   *
   * Parameters
   * ----------
   * s : string
   *     The text.
   *
   * Returns
   * -------
   * string
   *     The text, escaped.
   */
  function plain(s) { return String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/"/g, '&quot;'); }

  /**
   * Write text with the words found marked.
   *
   * Parameters
   * ----------
   * s : string
   *     The text.
   * words : string[]
   *     Lowercase words.
   *
   * Returns
   * -------
   * string
   *     HTML.
   */
  function marked(s, words) {
    var re = new RegExp('(' + words.map(function (w) { return w.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'); }).join('|') + ')', 'gi');
    return s.split(re).map(function (t, i) { return i % 2 ? '<mark>' + plain(t) + '</mark>' : plain(t); }).join('');
  }

  /**
   * Cut the part of a text around the first word found.
   *
   * Parameters
   * ----------
   * text : string
   *     The text.
   * words : string[]
   *     Lowercase words.
   *
   * Returns
   * -------
   * string
   *     At most about 130 characters.
   */
  function snippet(text, words) {
    var at = Math.max(0, text.toLowerCase().indexOf(words[0]));
    var start = at < 60 ? 0 : text.lastIndexOf(' ', at - 40) + 1;
    return (start ? '…' : '') + text.slice(start, start + 130).trim() + (text.length > start + 130 ? '…' : '');
  }

  /**
   * Find a guide's marker colour.
   *
   * Parameters
   * ----------
   * folder : string
   *     The guide's folder.
   *
   * Returns
   * -------
   * string
   *     A `style` attribute.
   */
  function hue(folder) {
    var g = GUIDES.filter(function (x) { return x.folder === folder; })[0];
    return g ? ' style="--h: ' + plain(g.color) + '"' : '';
  }

  /**
   * Read where this browser was last reading.
   *
   * Returns
   * -------
   * object[]
   *     One entry for each guide, newest first. nav.js writes them.
   */
  function recent() { try { return JSON.parse(localStorage.getItem(RECENT_KEY)) || []; } catch (e) { return []; } }

  /**
   * Say how long ago something was.
   *
   * Parameters
   * ----------
   * t : number
   *     When, in milliseconds.
   *
   * Returns
   * -------
   * string
   *     Such as `12 min ago`.
   */
  function ago(t) {
    var m = Math.round((Date.now() - t) / 60000);
    return m < 1 ? 'just now' : m < 60 ? m + ' min ago' : m < 1440 ? Math.round(m / 60) + ' h ago' : Math.round(m / 1440) + ' d ago';
  }

  /**
   * Light one result.
   *
   * Parameters
   * ----------
   * i : number
   *     Which one, or -1 for none.
   */
  function select(i) {
    active = i;
    options.forEach(function (o, j) { o.setAttribute('aria-selected', String(j === i)); });
    if (i < 0) { input.removeAttribute('aria-activedescendant'); return; }
    input.setAttribute('aria-activedescendant', options[i].id);
    options[i].scrollIntoView({ block: 'nearest' });
  }

  /**
   * Rate how well an entry matches.
   *
   * Parameters
   * ----------
   * e : object
   *     An entry of the index.
   * q : string
   *     What was typed, in lowercase.
   * words : string[]
   *     Its words.
   *
   * Returns
   * -------
   * number
   *     Lower is better. -1 when a word is missing.
   */
  function rank(e, q, words) {
    if (!words.every(function (w) { return e.low.indexOf(w) >= 0; })) return -1;
    var t = e.t.toLowerCase();
    return t.indexOf(q) === 0 ? 0 : t.indexOf(q) > 0 ? 1 : words.every(function (w) { return t.indexOf(w) >= 0; }) ? 2 : 3;
  }

  /** Search for what's in the box, and show the results in place of the guides. */
  function run() {
    var raw = input.value.trim(), q = raw.toLowerCase(), words = q.split(/\s+/);
    browse.hidden = !!q;
    list.hidden = !q;
    input.setAttribute('aria-expanded', String(!!q));
    options = [];
    if (!q) { list.innerHTML = ''; status.textContent = ''; select(-1); return; }
    var byGuide = {};
    INDEX.forEach(function (e) {
      var r = rank(e, q, words);
      if (r >= 0) (byGuide[e.u] = byGuide[e.u] || []).push({ r: r, e: e });
    });
    var found = GUIDES.filter(function (g) { return byGuide[g.folder]; });
    var without = GUIDES.filter(function (g) { return !byGuide[g.folder]; }).map(function (g) { return g.title; });
    found.forEach(function (g) { byGuide[g.folder].sort(function (a, b) { return a.r - b.r; }); });
    found.sort(function (a, b) { return byGuide[a.folder][0].r - byGuide[b.folder][0].r; });
    var total = 0, id = 0;
    var html = found.map(function (g) {
      var hits = byGuide[g.folder];
      total += hits.length;
      return '<li role="presentation"' + hue(g.folder) + '><div class="r-guide" id="rg-' + plain(g.folder) + '"><i class="dot"></i>' + plain(g.title) + '<span>' + hits.length +
        (hits.length === 1 ? ' result' : ' results') + '</span></div><ul role="group" aria-labelledby="rg-' + plain(g.folder) + '">' +
        hits.slice(0, PER_GUIDE).map(function (h) {
          var e = h.e, cut = e.h.indexOf('#');
          var href = (cut < 0 ? e.h : e.h.slice(0, cut)) + '?find=' + encodeURIComponent(raw) + (cut < 0 ? '' : e.h.slice(cut));
          return '<li role="option" id="ro-' + (id++) + '" data-href="' + plain(href) + '" aria-selected="false"><span class="r-kind">' + e.k + '</span><span class="r-title">' +
            marked(e.t, words) + '</span><span class="r-where">' + plain(e.c) + '</span><span class="r-text">' + marked(snippet(e.x, words), words) + '</span></li>';
        }).join('') + '</ul>' +
        (hits.length > PER_GUIDE ? '<div class="r-note">' + (hits.length - PER_GUIDE) + ' more in this guide. Add a word to narrow it down.</div>' : '') + '</li>';
    }).join('');
    if (!found.length) html = '<li role="presentation" class="r-none">Nothing matches “' + plain(raw) + '”. Try a shorter word.</li>';
    else if (without.length) html += '<li role="presentation" class="r-note">No matches in ' + plain(without.join(', ')) + '</li>';
    list.innerHTML = html;
    options = [].slice.call(list.querySelectorAll('[role="option"]'));
    select(options.length ? 0 : -1);
    status.textContent = total ? total + (total === 1 ? ' result' : ' results') + ' in ' + found.length + (found.length === 1 ? ' guide.' : ' guides.') : 'No results.';
  }

  /**
   * Open a result. The guide marks the words searched for.
   *
   * Parameters
   * ----------
   * o : Element or undefined
   *     The result.
   */
  function open(o) { if (o) location.href = o.dataset.href; }

  /** Show where this browser was last reading. */
  function showRecent() {
    var r = recent().slice(0, 4);
    document.getElementById('continue').hidden = !r.length;
    document.getElementById('continue-list').innerHTML = r.map(function (e) {
      return '<li' + hue(e.g) + '><a class="cont" href="' + plain(e.href) + '"><span class="cont-guide"><i class="dot"></i>' + plain(e.title) + '</span><b>' +
        plain(e.trail.length ? e.trail[e.trail.length - 1] : 'Start of guide') + '</b><span class="cont-when">' + ago(e.t) + '</span></a></li>';
    }).join('');
  }

  /**
   * Set up the table of topic guides: previews, sorting and the filter.
   *
   * Parameters
   * ----------
   * table : Element
   *     The table.
   */
  function setUpTable(table) {
    var groups = [].slice.call(table.tBodies), filter = document.getElementById('tf');
    table.addEventListener('click', function (e) {
      var b = e.target.closest('.preview-btn');
      if (!b) return;
      var show = b.getAttribute('aria-expanded') !== 'true';
      b.setAttribute('aria-expanded', String(show));
      document.getElementById(b.getAttribute('aria-controls')).hidden = !show;
    });
    table.querySelectorAll('button[data-sort]').forEach(function (b) {
      b.addEventListener('click', function () {
        var th = b.parentElement, key = b.dataset.sort, was = th.getAttribute('aria-sort');
        var up = was === 'none' ? key === 'name' : was === 'descending';
        table.querySelectorAll('th[aria-sort]').forEach(function (x) { x.setAttribute('aria-sort', 'none'); });
        th.setAttribute('aria-sort', up ? 'ascending' : 'descending');
        var value = function (g) { return key === 'sections' ? +g.dataset.sections : g.dataset[key]; };
        groups.sort(function (a, c) { return (value(a) < value(c) ? -1 : value(a) > value(c) ? 1 : 0) * (up ? 1 : -1); })
          .forEach(function (g) { table.appendChild(g); });
      });
    });
    if (!filter) return;
    filter.addEventListener('input', function () {
      var words = filter.value.trim().toLowerCase().split(/\s+/), shown = 0;
      groups.forEach(function (g) {
        g.hidden = !words.every(function (w) { return g.dataset.words.indexOf(w) >= 0; });
        if (!g.hidden) shown++;
      });
      document.getElementById('tf-count').textContent = shown + ' of ' + groups.length + ' guides';
      document.getElementById('tf-empty').hidden = shown > 0;
    });
  }

  input.addEventListener('input', run);
  input.addEventListener('keydown', function (e) {
    if (e.key === 'ArrowDown') select(Math.min(active + 1, options.length - 1));
    else if (e.key === 'ArrowUp') select(Math.max(active - 1, options.length ? 0 : -1));
    else if (e.key === 'Enter') open(options[active]);
    else if (e.key === 'Escape') { input.value = ''; run(); }
    else return;
    e.preventDefault();
  });
  list.addEventListener('click', function (e) { open(e.target.closest('[role="option"]')); });
  list.addEventListener('mousemove', function (e) {
    var i = options.indexOf(e.target.closest('[role="option"]'));
    if (i >= 0 && i !== active) { active = i; options.forEach(function (o, j) { o.setAttribute('aria-selected', String(j === i)); }); }
  });
  document.addEventListener('keydown', function (e) {
    var typing = /INPUT|TEXTAREA/.test(document.activeElement.tagName);
    if ((e.key === '/' && !typing) || (e.key === 'k' && (e.metaKey || e.ctrlKey))) { e.preventDefault(); input.focus(); input.select(); }
  });
  document.getElementById('continue-clear').addEventListener('click', function () {
    try { localStorage.removeItem(RECENT_KEY); } catch (e) { /* storage unavailable */ }
    showRecent();
    input.focus();
  });
  addEventListener('pageshow', showRecent);
  showRecent();
  if (document.getElementById('guides')) setUpTable(document.getElementById('guides'));
  var asked = new URLSearchParams(location.search).get('q');
  if (asked) { input.value = asked; input.focus(); run(); }
})();
