/**
 * How the page behaves: one part shown at a time, sections and table groups that fold, the contents panel and its filter,
 * and keeping track of what's being read. Other scripts reach it through `window.guideDoc`.
 */
(function () {
  var STATE_KEY = '__GUIDE_KEY__-collapse';
  var SIDEBAR_KEY = '__GUIDE_KEY__-sidebar';
  var ICONS = __ICONS__;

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
   * Read which sections and groups the reader folded.
   *
   * Returns
   * -------
   * object
   *     `{id: collapsed}`. Empty when nothing is saved.
   */
  function readState() {
    try { return JSON.parse(localStorage.getItem(STATE_KEY)) || {}; } catch (e) { return {}; }
  }
  var saved = readState();
  /** Save `saved`. */
  function persist() {
    try { localStorage.setItem(STATE_KEY, JSON.stringify(saved)); } catch (e) { /* storage unavailable */ }
  }

  // ---------------------------------------------------------------- collapsible sections & subsections
  var collapsibles = [];
  /**
   * Fold or open a section or subsection.
   *
   * Parameters
   * ----------
   * el : Element
   *     The section.
   * collapsed : boolean
   *     True to fold it.
   * remember : boolean
   *     Save it for the next visit.
   */
  function setCollapsed(el, collapsed, remember) {
    el.classList.toggle('collapsed', collapsed);
    var btn = el.querySelector(':scope > h2 .toggle, :scope > h3 .toggle');
    if (btn) btn.setAttribute('aria-expanded', String(!collapsed));
    if (remember) { saved[el.id] = collapsed; persist(); }
    syncTree();
  }
  /** Fold sections as the reader left them, or as the guide recommends, and listen to their headings. */
  function initCollapsibles() {
    document.querySelectorAll('section.sec, .subsec').forEach(function (el) {
      var isDefault = el.hasAttribute('data-collapsed-default');
      collapsibles.push({ el: el, def: isDefault });
      setCollapsed(el, el.id in saved ? saved[el.id] : isDefault, false);
      var btn = el.querySelector(':scope > h2 .toggle, :scope > h3 .toggle');
      btn.addEventListener('click', function () { setCollapsed(el, !el.classList.contains('collapsed'), true); });
    });
  }

  // ---------------------------------------------------------------- collapsible table groups
  var groups = [];
  /**
   * Fold or open a table's group of rows.
   *
   * Parameters
   * ----------
   * g : object
   *     An entry of `groups`.
   * collapsed : boolean
   *     True to fold it.
   * remember : boolean
   *     Save it for the next visit.
   */
  function setGroup(g, collapsed, remember) {
    g.row.classList.toggle('collapsed', collapsed);
    g.row.setAttribute('aria-expanded', String(!collapsed));
    g.rows.forEach(function (r) { r.classList.toggle('row-hidden', collapsed); });
    if (remember) { saved[g.id] = collapsed; persist(); }
  }
  /** Turn each group row into a button with a count, and a preview of what's inside for when it's folded. */
  function initGroups() {
    document.querySelectorAll('table').forEach(function (table, ti) {
      table.querySelectorAll('tr.group').forEach(function (row, gi) {
        var rows = [];
        var next = row.nextElementSibling;
        while (next && !next.classList.contains('group')) { rows.push(next); next = next.nextElementSibling; }
        var g = { id: 'grp-' + (table.closest('section') || {}).id + '-' + ti + '-' + gi, row: row, rows: rows, def: row.hasAttribute('data-collapsed-default') };
        var cell = row.querySelector('td');
        var names = rows.map(function (r) {
          var first = r.querySelector('td');
          return first ? first.textContent.replace(/\s+/g, ' ').trim() : '';
        }).filter(Boolean);
        var preview = document.createElement('span');
        preview.className = 'group-preview';
        preview.textContent = names.join(' · ');
        var count = document.createElement('span');
        count.className = 'group-count';
        count.textContent = rows.length + (rows.length === 1 ? ' item' : ' items');
        var line = document.createElement('div');
        line.className = 'group-line';
        var label = document.createElement('span');
        label.className = 'group-label';
        while (cell.firstChild) label.appendChild(cell.firstChild);
        line.append(label, preview, count);
        line.insertAdjacentHTML('beforeend', icon('right').replace('<svg', '<svg class="group-chev"'));
        cell.appendChild(line);
        row.setAttribute('data-toggleable', '');
        row.setAttribute('tabindex', '0');
        row.setAttribute('role', 'button');
        var toggle = function () { setGroup(g, !row.classList.contains('collapsed'), true); };
        row.addEventListener('click', toggle);
        row.addEventListener('keydown', function (e) { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); toggle(); } });
        setGroup(g, g.id in saved ? saved[g.id] : g.def, false);
        groups.push(g);
      });
    });
  }

  /**
   * Fold or open everything.
   *
   * Parameters
   * ----------
   * mode : 'expand', 'collapse' or 'reset'
   *     Reset goes back to what the guide recommends.
   */
  function setAll(mode) {
    collapsibles.forEach(function (c) { setCollapsed(c.el, mode === 'reset' ? c.def : mode === 'collapse', false); });
    groups.forEach(function (g) { setGroup(g, mode === 'reset' ? g.def : mode === 'collapse', false); });
    saved = {};
    if (mode !== 'reset') {
      collapsibles.forEach(function (c) { saved[c.el.id] = mode === 'collapse'; });
      groups.forEach(function (g) { saved[g.id] = mode === 'collapse'; });
    }
    persist();
  }

  // ---------------------------------------------------------------- pages (one part visible at a time)
  var pages = [];
  var currentPage = null;
  /**
   * Fit the part tabs into the header. If there are too many, only the current one keeps its name, and as a last
   * resort they scroll.
   */
  function fitTabs() {
    var bar = document.querySelector('.page-tabs'), a = bar && bar.querySelector('a[aria-current]');
    if (!bar) return;
    var head = bar.closest('header'), over = function () { return bar.scrollWidth > bar.clientWidth + 1; };
    head.classList.remove('tabs-tight');
    bar.classList.remove('compact');
    if (over()) head.classList.add('tabs-tight');
    if (over()) bar.classList.add('compact');
    if (a && (a.offsetLeft < bar.scrollLeft || a.offsetLeft + a.offsetWidth > bar.scrollLeft + bar.clientWidth)) bar.scrollLeft = a.offsetLeft - 8;
  }
  window.addEventListener('resize', fitTabs);
  document.fonts && document.fonts.ready.then(fitTabs);

  /**
   * Show one part and hide the rest. The contents open at that part.
   *
   * Parameters
   * ----------
   * page : Element
   *     Its `.page`.
   */
  function showPage(page) {
    if (!page || page === currentPage) return;
    currentPage = page;
    pages.forEach(function (p) { p.hidden = p !== page; });
    var pid = page.getAttribute('data-page');
    document.querySelectorAll('.page-tabs a').forEach(function (a) {
      if (a.getAttribute('data-page') !== pid) { a.removeAttribute('aria-current'); return; }
      a.setAttribute('aria-current', 'page');
    });
    fitTabs();
    document.querySelectorAll('.tree-part').forEach(function (li) { 
      var now = li.getAttribute('data-part') === pid;
      li.classList.toggle('current', now);
      li.querySelector('.tree-part-toggle').setAttribute('aria-expanded', String(now));
    });
    document.dispatchEvent(new CustomEvent('guide:pagechange', { detail: { page: pid } }));
  }
  /** Show the part the address points into, or the first one. */
  function initPages() {
    pages = Array.prototype.slice.call(document.querySelectorAll('main .page'));
    if (!pages.length) return;
    var target = location.hash.length > 1 && document.getElementById(decodeURIComponent(location.hash.slice(1)));
    showPage((target && target.closest('.page')) || pages[0]);
  }
  /**
   * Scroll something into view.
   *
   * Parameters
   * ----------
   * target : Element
   *     What to show.
   * smooth : boolean
   *     Glide there, for a move within the page.
   */
  function scrollToTarget(target, smooth) {
    if (target.classList.contains('part')) window.scrollTo({ top: 0, behavior: smooth ? 'smooth' : 'auto' });
    else target.scrollIntoView({ behavior: smooth ? 'smooth' : 'auto', block: 'start' });
  }

  /**
   * Show an element's part and open everything it's folded inside: sections, table groups and details.
   *
   * Parameters
   * ----------
   * el : Element
   *     The element.
   */
  function openAround(el) {
    showPage(el.closest('.page'));
    for (var node = el; node && node !== document.body; node = node.parentElement) {
      if (node.tagName === 'DETAILS') node.open = true;
      if (node.matches('section.sec, .subsec') && node.classList.contains('collapsed')) setCollapsed(node, false, true);
    }
    var row = el.closest('tr');
    groups.forEach(function (g) { if (g.rows.indexOf(row) >= 0 && g.row.classList.contains('collapsed')) setGroup(g, false, true); });
  }

  /**
   * Open the way to an element, so links always land on something visible.
   *
   * Parameters
   * ----------
   * id : string
   *     The element's id.
   *
   * Returns
   * -------
   * Element or null
   *     The element.
   */
  function reveal(id) {
    var target = document.getElementById(id);
    if (!target) return null;
    openAround(target);
    return target;
  }
  /**
   * Put a place in the address bar. A move to another part adds to the history, so Back returns from it.
   *
   * The address is written in full: in a preview frame, a bare `#place` counts from the page around the guide, which the
   * browser refuses.
   *
   * Parameters
   * ----------
   * id : string
   *     The place.
   * pageChanged : boolean
   *     True after a move to another part.
   */
  function setHash(id, pageChanged) {
    var address = location.href.split('#')[0] + '#' + id;
    try {
      if (pageChanged) history.pushState(null, '', address); else history.replaceState(null, '', address);
    } catch (e) { /* the guide works without an address */ }
  }
  /**
   * Like `reveal()`, for an element that may have no id. Also puts a new part in the address bar.
   *
   * Parameters
   * ----------
   * el : Element
   *     The element.
   */
  function revealElement(el) {
    var before = currentPage;
    showPage(el.closest('.page'));
    if (currentPage !== before) setHash(el.id || ('part-' + currentPage.getAttribute('data-page')), true);
    openAround(el);
  }
  window.guideDoc = { revealElement: revealElement, setHash: function (id) { setHash(id, false); } };

  /**
   * Keep links between sections inside the guide when it's shown in a preview frame, where they'd open the page around it.
   */
  function initFramedLinks() {
    if (document.baseURI.split('#')[0] === location.href.split('#')[0]) return;
    document.addEventListener('click', function (e) {
      var a = e.target.closest && e.target.closest('a[href^="#"]');
      if (!a || e.defaultPrevented) return;
      e.preventDefault();
      var hash = a.getAttribute('href');
      if (location.hash !== hash) { location.hash = hash; return; }
      var target = reveal(decodeURIComponent(hash.slice(1)));
      if (target) scrollToTarget(target, true);
    });
  }

  // ---------------------------------------------------------------- sidebar tree
  var body = document.body;
  var sidebar = document.getElementById('sidebar');
  var wide = window.matchMedia('(min-width: 1180px)');
  /**
   * Open or close the contents.
   *
   * Parameters
   * ----------
   * open : boolean
   *     True to open.
   * remember : boolean
   *     Save it for the next visit.
   */
  function setSidebar(open, remember) {
    body.classList.toggle('sidebar-open', open);
    document.getElementById('sidebar-open').setAttribute('aria-expanded', String(open));
    sidebar.setAttribute('aria-hidden', String(!open));
    sidebar.inert = !open;
    if (remember) { try { localStorage.setItem(SIDEBAR_KEY, open ? 'open' : 'closed'); } catch (e) { /* ignore */ } }
  }
  /** Set up the contents: its buttons, links, filter and keyboard shortcuts. */
  function initSidebar() {
    var pref = null;
    try { pref = localStorage.getItem(SIDEBAR_KEY); } catch (e) { /* ignore */ }
    setSidebar(wide.matches ? pref !== 'closed' : false, false);
    document.getElementById('sidebar-open').addEventListener('click', function () { setSidebar(true, wide.matches); });
    document.getElementById('sidebar-close').addEventListener('click', function () { setSidebar(false, wide.matches); });
    body.addEventListener('click', function (e) {
      if (!wide.matches && body.classList.contains('sidebar-open') && !sidebar.contains(e.target) && !e.target.closest('#sidebar-open')) setSidebar(false, false);
    });
    wide.addEventListener('change', function () {
      try { pref = localStorage.getItem(SIDEBAR_KEY); } catch (e) { /* ignore */ }
      setSidebar(wide.matches && pref !== 'closed', false);
    });

    sidebar.querySelectorAll('.tree-part-toggle').forEach(function (btn) {
      btn.addEventListener('click', function () { btn.setAttribute('aria-expanded', String(btn.getAttribute('aria-expanded') !== 'true')); });
    });
    sidebar.querySelectorAll('.tree-twisty').forEach(function (btn) {
      btn.addEventListener('click', function () {
        var li = btn.closest('.tree-sec');
        var open = !li.classList.contains('open');
        li.classList.toggle('open', open);
        btn.setAttribute('aria-expanded', String(open));
      });
    });
    sidebar.querySelectorAll('a[data-target]').forEach(function (a) {
      a.addEventListener('click', function (e) {
        e.preventDefault();
        var id = a.getAttribute('data-target');
        var wasPage = currentPage;
        var target = reveal(id);
        if (!target) return;
        scrollToTarget(target, wasPage === currentPage);
        setHash(id, wasPage !== currentPage);
        if (!wide.matches) setSidebar(false, false);
      });
    });
    sidebar.querySelector('.sidebar-actions').addEventListener('click', function (e) {
      var b = e.target.closest('[data-all]');
      if (b) setAll(b.getAttribute('data-all'));
    });

    // Filter box
    var filter = document.createElement('div');
    filter.className = 'tree-filter';
    filter.innerHTML = '<input type="search" placeholder="Filter sections…" aria-label="Filter sections">';
    sidebar.querySelector('.sidebar-actions').after(filter);
    var input = filter.querySelector('input');
    var links = Array.prototype.slice.call(sidebar.querySelectorAll('.tree a'));
    links.forEach(function (a) { a.setAttribute('data-label', a.textContent); });
    input.addEventListener('input', function () {
      var q = input.value.trim().toLowerCase();
      sidebar.querySelectorAll('.tree li').forEach(function (li) { li.classList.remove('filtered-out'); });
      links.forEach(function (a) { a.textContent = a.getAttribute('data-label'); });
      if (!q) return;
      sidebar.querySelectorAll('.tree-sec').forEach(function (sec) {
        var subMatch = false;
        sec.querySelectorAll('.tree-sub li').forEach(function (li) {
          var a = li.querySelector('a');
          var hit = highlight(a, q);
          li.classList.toggle('filtered-out', !hit);
          subMatch = subMatch || hit;
        });
        var selfHit = highlight(sec.querySelector(':scope > a'), q);
        if (selfHit && !subMatch) sec.querySelectorAll('.tree-sub li').forEach(function (li) { li.classList.remove('filtered-out'); });
        sec.classList.toggle('filtered-out', !selfHit && !subMatch);
        sec.classList.toggle('open', subMatch);
      });
      sidebar.querySelectorAll('.tree-group').forEach(function (group) {
        group.classList.toggle('filtered-out', !group.querySelector('.tree-sec:not(.filtered-out)'));
      });
      sidebar.querySelectorAll('.tree-part').forEach(function (part) {
        var any = part.querySelector('.tree-sec:not(.filtered-out)');
        part.classList.toggle('filtered-out', !any);
        part.querySelector('.tree-part-toggle').setAttribute('aria-expanded', 'true');
      });
    });
    input.addEventListener('keydown', function (e) {
      if (e.key === 'Enter') { var first = sidebar.querySelector('.tree-sec:not(.filtered-out) a'); if (first) first.click(); }
      if (e.key === 'Escape') { input.value = ''; input.dispatchEvent(new Event('input')); input.blur(); }
    });

    document.addEventListener('keydown', function (e) {
      if (document.querySelector('.dg-modal:not([hidden])')) return;
      var typing = /INPUT|TEXTAREA/.test(document.activeElement.tagName);
      if (e.key === '[' && !typing) { setSidebar(!body.classList.contains('sidebar-open'), wide.matches); }
      if (e.key === '/' && !typing) { e.preventDefault(); setSidebar(true, wide.matches); input.focus(); }
    });
  }
  /**
   * Mark what the filter found in one link of the contents.
   *
   * Parameters
   * ----------
   * a : Element
   *     The link.
   * q : string
   *     Lowercase text to find.
   *
   * Returns
   * -------
   * boolean
   *     False if it isn't there.
   */
  function highlight(a, q) {
    var label = a.getAttribute('data-label');
    var i = label.toLowerCase().indexOf(q);
    if (i < 0) return false;
    a.innerHTML = '';
    a.append(label.slice(0, i));
    var m = document.createElement('mark');
    m.textContent = label.slice(i, i + q.length);
    a.append(m, label.slice(i + q.length));
    return true;
  }

  /** Put a dot in the contents beside each section that's folded on the page. */
  function syncTree() {
    if (!sidebar) return;
    sidebar.querySelectorAll('.tree-sec').forEach(function (li) {
      var sec = document.getElementById(li.getAttribute('data-sec'));
      li.classList.toggle('is-collapsed', !!(sec && sec.classList.contains('collapsed')));
    });
  }

  // ---------------------------------------------------------------- scroll-spy + breadcrumb
  /** Follow what's being read: light it in the contents, and keep its trail for the hub's Continue reading list. */
  function initScrollSpy() {
    var crumb = document.getElementById('crumb');
    var targets = Array.prototype.slice.call(document.querySelectorAll('section.sec, .subsec'));
    var visible = new Set();
    function update() {
      var current = null;
      targets.forEach(function (t) { if (visible.has(t) && (!current || t.compareDocumentPosition(current) & Node.DOCUMENT_POSITION_PRECEDING)) current = t; });
      if (!current) {
        // Nothing in the band, e.g. a page whose banners push its first section down, or inside a long section:
        // use the last section on the current page that starts above the band's bottom, else its first section.
        var page = document.querySelector('main .page:not([hidden])');
        var secs = page ? page.querySelectorAll('section.sec') : [];
        Array.prototype.forEach.call(secs, function (s) { if (!current || s.getBoundingClientRect().top <= innerHeight * 0.4) current = s; });
        if (!current) return;
      }
      var sec = current.closest('section.sec');
      sidebar.querySelectorAll('.tree a.active, .has-active-sub').forEach(function (el) { el.classList.remove('active', 'has-active-sub'); });
      var secLink = sidebar.querySelector('.tree-sec[data-sec="' + sec.id + '"] > a');
      if (secLink) {
        secLink.classList.add('active');
        var li = secLink.closest('.tree-sec');
        if (li.classList.contains('has-sub') && !document.querySelector('.tree-filter input').value) {
          sidebar.querySelectorAll('.tree-sec.open').forEach(function (o) { if (o !== li && !o.dataset.pinned) o.classList.remove('open'); });
          li.classList.add('open');
          var tw = li.querySelector('.tree-twisty');
          if (tw) tw.setAttribute('aria-expanded', 'true');
        }
        var partBtn = li.closest('.tree-part').querySelector('.tree-part-toggle');
        partBtn.setAttribute('aria-expanded', 'true');
      }
      if (current !== sec) {
        var subLink = sidebar.querySelector('.tree a[data-target="' + current.id + '"]');
        if (subLink) { subLink.classList.add('active'); subLink.closest('.tree-sec').classList.add('has-active-sub'); }
      }
      var trail = [];
      trail.push({ id: sec.id, label: sec.querySelector('.sec-title .toggle-label').textContent });
      if (current !== sec) trail.push({ id: current.id, label: current.querySelector('.subsec-title .toggle-label').textContent.replace(/^\d+ · /, '') });
      var key = trail.map(function (t) { return t.id; }).join('>');
      if (crumb.getAttribute('data-key') !== key) {
        crumb.setAttribute('data-key', key);
        crumb.innerHTML = '';
        trail.forEach(function (t, i) {
          if (i) { var sep = document.createElement('span'); sep.className = 'sep'; sep.textContent = '›'; crumb.appendChild(sep); }
          var a = document.createElement('a');
          a.href = '#' + t.id;
          a.textContent = t.label;
          a.addEventListener('click', function (e) { e.preventDefault(); var el = reveal(t.id); if (el) el.scrollIntoView({ behavior: 'smooth' }); setHash(t.id, false); });
          crumb.appendChild(a);
        });
      }
    }
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (e) { if (e.isIntersecting) visible.add(e.target); else visible.delete(e.target); });
      update();
    }, { rootMargin: '-64px 0px -60% 0px' });
    targets.forEach(function (t) { io.observe(t); });
    document.addEventListener('guide:pagechange', function () { requestAnimationFrame(update); });
  }

  /** Give a heading a background while it's stuck under the header. */
  function initStickyShadows() {
    var heads = document.querySelectorAll('h2.sec-title, h3.subsec-title');
    function update() {
      heads.forEach(function (h) {
        var top = parseFloat(getComputedStyle(h).top) || 0;
        var stuck = getComputedStyle(h).position === 'sticky' && Math.abs(h.getBoundingClientRect().top - top) < 1 && window.scrollY > 0;
        h.classList.toggle('stuck', stuck);
      });
    }
    var ticking = false;
    window.addEventListener('scroll', function () {
      if (ticking) return;
      ticking = true;
      requestAnimationFrame(function () { ticking = false; update(); });
    }, { passive: true });
    update();
  }

  /** Start everything. */
  function init() {
    initPages();
    initCollapsibles();
    initGroups();
    initSidebar();
    syncTree();
    initScrollSpy();
    initStickyShadows();
    initFramedLinks();
    if (location.hash.length > 1) {
      var target = reveal(decodeURIComponent(location.hash.slice(1)));
      if (target) requestAnimationFrame(function () { scrollToTarget(target, false); });
    }
    window.addEventListener('hashchange', function () {
      var wasPage = currentPage;
      var target = reveal(decodeURIComponent(location.hash.slice(1)));
      if (target) scrollToTarget(target, wasPage === currentPage);
    });
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
  else init();
})();
