/**
 * Light and dark. Runs in the page's head, before anything is drawn. Every guide and the hub it's connected to share one
 * choice; until a reader makes one, pages are dark.
 */
(function () {
  var root = document.documentElement;
  var stored = null;
  try { stored = localStorage.getItem('__THEME_KEY__'); } catch (e) { /* storage unavailable */ }
  root.setAttribute('data-theme', stored === 'light' ? 'light' : 'dark');
  document.addEventListener('click', function (e) {
    if (!e.target.closest('[data-theme-toggle]')) return;
    var next = root.getAttribute('data-theme') === 'dark' ? 'light' : 'dark';
    root.setAttribute('data-theme', next);
    try { localStorage.setItem('__THEME_KEY__', next); } catch (err) { /* storage unavailable */ }
  });
})();
