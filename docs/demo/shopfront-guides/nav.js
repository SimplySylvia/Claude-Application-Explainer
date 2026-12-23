/**
 * Shared navigation for every guide connected to a hub. The hub's build.py writes nav.js from this file, with the list of
 * guides filled in. Each guide loads <hub>/nav.js (from HUB_URL); without it the guide keeps its plain "All guides" link.
 *
 * Guides built with an earlier engine load this too, so its styles only use names that both have.
 */
(function () {
  var MANIFEST = {"hub": "index.html", "title": "Shopfront guides", "themeKey": "shopfront-guides-theme", "recentKey": "shopfront-guides-recent", "guides": [{"folder": "shopfront-guide", "title": "Shopfront Guide", "kind": "app", "href": "../shopfront-guide/shopfront-guide.html", "color": "#1f6feb"}, {"folder": "shopfront-postgresql-guide", "title": "PostgreSQL in Shopfront", "kind": "topic", "href": "../shopfront-postgresql-guide/shopfront-postgresql-guide.html", "color": "#f78c6c"}]};
  var RECENT_KEY = MANIFEST.recentKey, THEME_KEY = MANIFEST.themeKey, MAX_RECENT = 8;
  var script = document.currentScript;
  var hubBase = script ? script.src.replace(/[^/]*$/, '') : '';
  var hubUrl = hubBase + MANIFEST.hub;

  var path = decodeURIComponent(location.pathname);
  var here = MANIFEST.guides.filter(function (g) { return path.indexOf('/' + g.folder + '/') >= 0; })[0];
  var file = path.split('/').pop();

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
   * Save something in this browser.
   *
   * Parameters
   * ----------
   * key : string
   *     Its name.
   * value : object
   *     What to save, as JSON.
   */
  function store(key, value) { try { localStorage.setItem(key, JSON.stringify(value)); } catch (e) { /* storage unavailable */ } }
  /**
   * Read something back.
   *
   * Parameters
   * ----------
   * key : string
   *     Its name.
   *
   * Returns
   * -------
   * object[]
   *     What was saved, or an empty list.
   */
  function load(key) { try { return JSON.parse(localStorage.getItem(key)) || []; } catch (e) { return []; } }

  var css = document.createElement('style');
  css.textContent =
    '.gnav { position: relative; flex: none; }' +
    '.gnav-btn { display: inline-grid; place-items: center; width: 32px; height: 32px; padding: 0; cursor: pointer; color: var(--color-text); background: var(--color-button-default);' +
    'border: 1px solid var(--color-button-default-border); border-radius: var(--border-radius-md); }' +
    '.gnav-btn:hover, .gnav-btn[aria-expanded="true"] { background: var(--color-button-default-hover); }' +
    '.gnav-btn svg { width: 16px; height: 16px; }' +
    '.gnav-menu { position: absolute; right: 0; top: calc(100% + 8px); z-index: 1000; min-width: 288px; max-width: calc(100vw - 32px); max-height: 70vh; overflow: auto; padding: 6px; border-radius: var(--border-radius-lg);' +
    'border: 1px solid var(--color-border); background: var(--color-bg-light); box-shadow: var(--shadow-lv3); font-size: 14px; line-height: 20px; }' +
    '.gnav-menu[hidden] { display: none; }' +
    '.gnav-menu ul { list-style: none; margin: 0; padding: 0; }' +
    '.gnav-menu a { display: flex; align-items: center; gap: 10px; min-height: 36px; padding: 6px 12px; border-radius: var(--border-radius-md); color: var(--color-text); text-decoration: none; }' +
    '.gnav-menu a:hover { background: var(--color-menu-item-hover); }' +
    '.gnav-menu a[aria-current="page"] { font-weight: 600; background: var(--color-menu-item-hover); }' +
    '.gnav-menu a[aria-current="page"]::after { content: "You are here"; margin-left: auto; padding-left: 12px; font-size: 12.5px; font-weight: 400; white-space: nowrap; color: var(--color-text-light); }' +
    '.gnav-dot { flex: none; width: 10px; height: 10px; border-radius: 3px; }' +
    '.gnav-label { padding: 8px 12px 4px; font-size: 11px; line-height: 16px; font-weight: 650; text-transform: uppercase; letter-spacing: .14em; color: var(--color-text-light); }' +
    '.gnav-menu hr { border: 0; border-top: 1px solid var(--color-border-light); margin: 6px 0; }' +
    '.doc-search-all { display: block; padding: 12px 16px; border-top: 1px solid var(--color-border-light); color: var(--color-link); font-size: 14px; line-height: 20px; font-weight: 600; text-decoration: none; }' +
    '.doc-search-all:hover { background: var(--color-menu-item-hover); }' +
    '@media (max-width: 760px) { .gnav-btn { width: 44px; height: 44px; } .gnav-menu { position: fixed; top: 80px; left: 16px; right: 16px; } .gnav-menu a { min-height: 44px; } }';
  document.head.appendChild(css);

  // ---------------------------------------------------------------- guide switcher (disclosure pattern)
  /** Turn the "All guides" link into a menu of guides. */
  function switcher() {
    var link = document.querySelector('header .hub-link');
    if (!link) return;
    var wrap = document.createElement('div');
    wrap.className = 'gnav';
    var group = function (label, kind) {
      var gs = MANIFEST.guides.filter(function (g) { return g.kind === kind; });
      return gs.length ? '<div class="gnav-label">' + label + '</div><ul>' + gs.map(item).join('') + '</ul>' : '';
    };
    var item = function (g) {
      return '<li><a href="' + new URL(g.href, hubBase).href + '"' + (g === here ? ' aria-current="page"' : '') + '><span class="gnav-dot" style="background:' + plain(g.color) + '"></span>' + plain(g.title) + '</a></li>';
    };
    wrap.innerHTML =
      '<button type="button" class="gnav-btn" aria-expanded="false" aria-controls="gnav-menu" aria-label="Guides" title="Guides">' + link.querySelector('svg').outerHTML + '</button>' +
      '<nav class="gnav-menu" id="gnav-menu" aria-label="' + plain(MANIFEST.title) + '" hidden>' +
      '<ul><li><a href="' + hubUrl + '">All guides and search</a></li></ul><hr>' +
      group('Main guide', 'app') + group('Topic guides', 'topic') + '</nav>';
    link.replaceWith(wrap);
    var btn = wrap.querySelector('button'), menu = wrap.querySelector('nav');
    function set(open, refocus) {
      btn.setAttribute('aria-expanded', open);
      menu.hidden = !open;
      if (!open && refocus) btn.focus();
    }
    btn.addEventListener('click', function () { set(menu.hidden); });
    wrap.addEventListener('keydown', function (e) {
      if (e.key === 'Escape' && !menu.hidden) { e.stopPropagation(); set(false, true); }
      if ((e.key === 'ArrowDown' || e.key === 'ArrowUp') && !menu.hidden) {
        var links = Array.prototype.slice.call(menu.querySelectorAll('a')), i = links.indexOf(document.activeElement);
        e.preventDefault();
        links[(i + (e.key === 'ArrowDown' ? 1 : -1) + links.length) % links.length].focus();
      }
    });
    wrap.addEventListener('focusout', function (e) { if (!wrap.contains(e.relatedTarget)) set(false); });
    document.addEventListener('click', function (e) { if (!wrap.contains(e.target)) set(false); });
  }

  // ---------------------------------------------------------------- reading position (one entry per guide, newest first)
  /** Keep track of what's being read, for the hub's Continue reading list. Each guide has one entry. */
  function remember() {
    if (!here) return;
    var crumb = document.getElementById('crumb');
    var timer = null;
    function save() {
      var links = crumb ? crumb.querySelectorAll('a') : [];
      var last = links[links.length - 1];
      var hash = last ? last.getAttribute('href') : '';
      var entry = { g: here.folder, title: here.title, trail: Array.prototype.map.call(links, function (a) { return a.textContent; }),
                    href: '../' + here.folder + '/' + file + hash, t: Date.now() };
      var list = load(RECENT_KEY).filter(function (r) { return r.g !== here.folder; });
      list.unshift(entry);
      store(RECENT_KEY, list.slice(0, MAX_RECENT));
    }
    save();
    if (crumb) new MutationObserver(function () { clearTimeout(timer); timer = setTimeout(save, 1200); })
      .observe(crumb, { attributes: true, attributeFilter: ['data-key'] });
    addEventListener('pagehide', save);
  }

  // ---------------------------------------------------------------- hand a guide search over to the hub's search
  /** Offer to search every guide, at the end of this guide's results. */
  function searchHandoff() {
    var panel = document.getElementById('doc-search-results');
    var input = panel && panel.parentElement.querySelector('input[type="search"]');
    if (!panel || !input) return;
    new MutationObserver(function () {
      if (panel.hidden || !input.value.trim() || panel.querySelector('.doc-search-all')) return;
      var a = document.createElement('a');
      a.className = 'doc-search-all';
      a.href = hubUrl + '?q=' + encodeURIComponent(input.value.trim());
      a.textContent = 'Search all ' + MANIFEST.title + ' for “' + input.value.trim() + '”';
      panel.appendChild(a);
    }).observe(panel, { childList: true, attributes: true, attributeFilter: ['hidden'] });
  }

  // ---------------------------------------------------------------- keep the theme in step with other open guides
  addEventListener('storage', function (e) {
    if (e.key !== THEME_KEY || !e.newValue) return;
    document.documentElement.setAttribute('data-theme', e.newValue);
    var t = document.getElementById('theme-toggle');
    if (t && !t.querySelector('svg')) t.textContent = e.newValue === 'dark' ? '☀ Light' : '☾ Dark';
  });

  /** Make the logo a link to the hub. */
  function homeLogo() {
    var logo = document.querySelector('header.topbar .logo');
    if (!logo || logo.closest('a')) return;
    var a = document.createElement('a');
    a.href = hubUrl;
    a.title = MANIFEST.title;
    a.setAttribute('aria-label', MANIFEST.title);
    a.style.display = 'contents';
    logo.replaceWith(a);
    a.appendChild(logo);
  }

  // A deferred script runs before DOMContentLoaded, so the guide's own scripts (search box, breadcrumb) aren't set up yet.
  var started = false;
  /** Start everything, once. */
  function init() { if (started) return; started = true; homeLogo(); switcher(); remember(); searchHandoff(); }
  if (document.readyState === 'complete') init();
  else { document.addEventListener('DOMContentLoaded', function () { setTimeout(init, 0); }); addEventListener('load', init); }
})();
