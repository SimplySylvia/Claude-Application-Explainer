/**
 * Previous and Next for a walkthrough: a section whose headings are numbered ("4 · The order is saved"). The step being
 * read is lit in the text and in the section's diagram, where boxes with the same `num=` are part of it.
 */
(function () {
  var ICONS = __ICONS__;
  var phone = window.matchMedia('(max-width: 760px)');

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
   * Add the controls to one walkthrough.
   *
   * Parameters
   * ----------
   * section : Element
   *     The section.
   */
  function setUp(section) {
    var steps = [].slice.call(section.querySelectorAll('.subsec.step'));
    var diagram = section.querySelector('.diagram');
    var parts = diagram ? [].slice.call(diagram.querySelectorAll('[data-step]')) : [];
    var at = -1;
    var nav = document.createElement('div');
    nav.className = 'walk-nav';
    nav.setAttribute('role', 'group');
    nav.setAttribute('aria-label', 'Steps');
    nav.innerHTML = '<button type="button" class="btn" data-go="-1">' + icon('left') + 'Previous</button><output></output>' +
      '<button type="button" class="btn btn-primary" data-go="1">Next' + icon('right') + '</button>';
    var buttons = nav.querySelectorAll('button');

    function place() { (phone.matches ? section : section.querySelector('h2')).appendChild(nav); }
    function show() {
      var now = at < 0 ? null : steps[at].getAttribute('data-step');
      steps.forEach(function (s, i) { s.classList.toggle('is-now', i === at); s.classList.toggle('is-done', i < at); });
      parts.forEach(function (p) {
        var n = p.getAttribute('data-step');
        p.classList.toggle('is-now', n === now);
        p.classList.toggle('is-done', now !== null && +n < +now);
      });
      section.classList.toggle('is-stepping', at >= 0);
      nav.querySelector('output').textContent = at < 0 ? steps.length + ' steps' : 'Step ' + (at + 1) + ' of ' + steps.length;
      buttons[0].disabled = at <= 0;
      buttons[1].disabled = at === steps.length - 1;
    }
    function pin() {
      var fits = diagram && !phone.matches && diagram.offsetHeight > 0 && diagram.offsetHeight < innerHeight * 0.36;
      if (diagram) diagram.classList.toggle('pins', !!fits);
      section.style.setProperty('--pinned', fits ? diagram.offsetHeight + 'px' : '0px');
    }
    nav.addEventListener('click', function (e) {
      var b = e.target.closest('[data-go]');
      if (!b) return;
      at = Math.max(0, Math.min(steps.length - 1, at + +b.getAttribute('data-go')));
      pin();
      show();
      window.guideDoc.revealElement(steps[at]);
      window.guideDoc.setHash(steps[at].id);
      var calm = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
      steps[at].scrollIntoView({ behavior: calm ? 'auto' : 'smooth', block: 'start' });
      if (b.disabled) buttons[b === buttons[0] ? 1 : 0].focus({ preventScroll: true });
    });
    phone.addEventListener('change', place);
    place();
    show();
  }

  /** Set up every walkthrough in the guide. */
  function init() { document.querySelectorAll('section.walk').forEach(setUp); }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
  else init();
})();
