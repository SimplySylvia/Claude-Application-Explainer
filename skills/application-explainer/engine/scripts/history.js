/**
 * Guide history: shows one entry at a time, and copies the words that take one back. Without scripts every entry is on the page.
 */
(function () {
  /** Show the entry that the address names, or the newest, and listen for others. */
  function init() {
    var root = document.querySelector('#guide-history .hist');
    if (!root) return;
    var links = [].slice.call(root.querySelectorAll('nav a'));
    var entries = [].slice.call(root.querySelectorAll('.hist-entry'));

    function show(id) {
      if (!entries.some(function (e) { return e.id === id; })) return false;
      entries.forEach(function (e) { e.classList.toggle('is-picked', e.id === id); });
      links.forEach(function (a) {
        if (a.getAttribute('href') === '#' + id) a.setAttribute('aria-current', 'true');
        else a.removeAttribute('aria-current');
      });
      return true;
    }
    root.classList.add('is-live');
    show(entries[0].id);
    show(location.hash.slice(1));
    window.addEventListener('hashchange', function () { show(location.hash.slice(1)); });
    root.addEventListener('click', function (e) {
      var a = e.target.closest('a[href^="#guide-history--"]');
      if (a && show(a.getAttribute('href').slice(1))) {
        // The list stays where it is, so the page doesn't jump away from it.
        if (a.closest('nav') && root.querySelector('nav').getBoundingClientRect().right <= root.querySelector('.hist-entries').getBoundingClientRect().left) {
          e.preventDefault();
          e.stopPropagation();
          window.guideDoc.setHash(a.getAttribute('href').slice(1));
        }
        return;
      }
      var b = e.target.closest('[data-copy]');
      if (!b) return;
      navigator.clipboard.writeText(b.getAttribute('data-copy')).then(function () {
        b.textContent = 'Copied. Paste it in Claude Code';
      }, function () { b.hidden = true; });
    });
    root.querySelectorAll('[data-copy]').forEach(function (b) { b.hidden = !navigator.clipboard; });
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
  else init();
})();
