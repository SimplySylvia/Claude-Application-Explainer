#!/usr/bin/env python3
"""Headless checks for a built guide (needs Google Chrome).

    python3 qa_check.py path/to/guide.html [--screenshot out.png]

Reports JS errors, broken in-page links, images that failed to load, page/section counts, glossary links,
diagram count, and runs a navigation test (page tabs, sidebar link, search result, glossary jump, back button, a statement's
source).
A second pass at 1280x800 checks that diagrams too wide for a laptop window show their scroll hint. A third at phone width
checks that no page scrolls sideways, in dark and light. A fourth opens the guide in a preview frame, as chat apps do, and
moves around in it. It also prints the guide, and checks that all of it can be read
with scripts off. For a guide in its own folder, the result goes in qa/qa.json, for progress.py.
Exit code 1 if anything failed.
"""
import hashlib
import html
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from shared.console import utf8  # noqa: E402

CHROME_CANDIDATES = ['/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', 'google-chrome', 'chromium', 'chromium-browser',
                     '/opt/pw-browsers/chromium']
# On Windows neither browser is on the PATH. Edge comes with Windows and is built on Chromium, so it can run the test too.
CHROME_CANDIDATES += [os.path.join(os.environ[v], *p) for p in (('Google', 'Chrome', 'Application', 'chrome.exe'),
                                                               ('Microsoft', 'Edge', 'Application', 'msedge.exe'))
                      for v in ('PROGRAMFILES', 'PROGRAMFILES(X86)', 'LOCALAPPDATA') if v in os.environ]
# Chrome's sandbox doesn't work for root, which is who runs things in most containers.
FLAGS = ['--headless=new', '--disable-gpu'] + (['--no-sandbox'] if getattr(os, 'geteuid', lambda: 1)() == 0 else [])

PROBE = r'''<script>
(function(){
var o={errors:window.__e,fails:[]};
function fail(m){o.fails.push(m)}
var q=[];function then(f,ms){q.push([f,ms||300])}
function done(){var p=document.createElement('pre');p.id='QA_OUT';p.textContent=JSON.stringify(o);document.body.appendChild(p)}
function run(){if(!q.length){done();return}var t=q.shift();try{t[0]()}catch(err){fail('probe: '+err.message)}setTimeout(run,t[1])}
function visible(){return [].filter.call(document.querySelectorAll('main .page'),function(p){return !p.hidden}).map(function(p){return p.dataset.page})}
then(function(){
  o.pages=document.querySelectorAll('main .page').length;
  o.sections=document.querySelectorAll('section.sec').length;
  o.diagrams=document.querySelectorAll('svg.dg').length;
  o.glossaryTerms=document.querySelectorAll('#glossary tr[id^="gl-"]').length;
  o.glossaryLinks=document.querySelectorAll('a.gl-term').length;
  o.images=document.querySelectorAll('img[data-shot]').length;
  o.badImages=[].filter.call(document.querySelectorAll('img[data-shot]'),function(i){return !i.src||i.src.indexOf('data:image')!==0}).length;
  var ids={};document.querySelectorAll('[id]').forEach(function(e){ids[e.id]=1});
  o.brokenLinks=[].map.call(document.querySelectorAll('a[href^="#"]'),function(a){return a.getAttribute('href').slice(1)}).filter(function(id){return id&&!ids[decodeURIComponent(id)]}).filter(function(v,i,a){return a.indexOf(v)===i});
  o.wideCode=[].filter.call(document.querySelectorAll('main .page:not([hidden]) .code-block pre'),function(x){return x.scrollWidth>x.clientWidth+1}).length;
  if(o.wideCode)fail(o.wideCode+' code block(s) scroll sideways');
  // A TODO in code quoted from the repo is the app's own, and so is a file named TODO.md. Only a quote's caption has line numbers.
  var text=document.querySelector('main').cloneNode(true);
  text.querySelectorAll('.code-block').forEach(function(b){if(b.querySelector('.code-lines'))b.querySelector('pre').remove()});
  o.todos=(text.textContent.match(/\bTODO\b(?!\.[a-z])/g)||[]).length;
  if(o.pages<1)fail('no pages');
  if(visible().length!==1)fail('expected exactly one visible page, got '+visible().length);
});
then(function(){var tabs=document.querySelectorAll('.page-tabs a');var last=tabs[tabs.length-1];last.click()});
then(function(){var tabs=document.querySelectorAll('.page-tabs a');if(visible()[0]!==tabs[tabs.length-1].dataset.page)fail('page tab did not switch pages')});
then(function(){var a=document.querySelector('#sidebar a[data-target]');o.sidebarTarget=a&&a.getAttribute('data-target');if(a)a.click()});
then(function(){var t=document.getElementById(o.sidebarTarget);if(t&&t.closest('.page').hidden)fail('sidebar link landed on a hidden page')});
then(function(){history.back()},400);
then(function(){o.afterBack=visible()[0]});
then(function(){var i=document.querySelector('.doc-search input');var w=(document.querySelector('section.sec .sec-title .toggle-label')||{}).textContent||'the';i.focus();i.value=w.split(' ')[0];i.dispatchEvent(new Event('input'))});
then(function(){var h=document.querySelectorAll('.doc-search-hit');o.searchHits=h.length;if(!h.length)fail('search returned nothing');else h[h.length-1].click()});
then(function(){var c=document.querySelector('mark.find-current');if(o.searchHits&&!c)fail('search pick did not highlight a match');document.querySelector('.doc-search input').dispatchEvent(new KeyboardEvent('keydown',{key:'Escape',bubbles:true}))});
then(function(){var a=document.querySelector('main a.gl-term');if(a){o.glossaryJump=a._gl&&a._gl.term;a.click()}});
then(function(){if(o.glossaryJump){var f=document.querySelector('#glossary .search-flash');if(!f)fail('glossary link did not reveal its row')}});
// Sources: mark the statements, open one with the keyboard, and close it again.
then(function(){var t=document.querySelector('.src-toggle');if(t)t.click()});
then(function(){if(!document.querySelector('.src-toggle'))return;var s=document.querySelector('main [data-st][tabindex="0"]');
  if(!s){fail('Sources marked no statement that Tab can reach');return}
  s.focus();s.dispatchEvent(new KeyboardEvent('keydown',{key:'Enter',bubbles:true}));
  var p=document.getElementById('sources');if(p.hidden||p.textContent.length<30)fail('a statement did not show its source');
  var w=p.querySelector('.src-wide');[0,1].forEach(function(){if([].some.call(p.querySelectorAll('pre'),function(x){return x.scrollWidth>x.clientWidth+1}))fail('code in the source panel scrolls sideways');if(w)w.click()});
  document.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape'}));if(!p.hidden)fail('Escape did not close the source')});
setTimeout(run,1500);
})();
</script>'''


# Second pass at a laptop-sized window: every diagram that overflows its box must show the scroll hint.
NARROW = (1280, 800)
CHECKS = ['dark', 'light', 'phone width', 'preview frame', 'print', 'no scripts']      # what a pass covers, beyond links and errors
NARROW_PROBE = r'''<script>
(function(){
var o={overflowing:[],unhinted:[]};
var tabs=[].slice.call(document.querySelectorAll('.page-tabs a')),i=0;
function step(){
  document.querySelectorAll('main .page:not([hidden]) .diagram').forEach(function(d){
    var name=(d.querySelector('svg.dg')||{getAttribute:function(){return '?'}}).getAttribute('aria-label');
    if(d.scrollWidth>d.clientWidth+1){o.overflowing.push(name);if(!d.classList.contains('dg-overflow'))o.unhinted.push(name)}
  });
  if(i<tabs.length){tabs[i++].click();setTimeout(step,300)}
  else{var p=document.createElement('pre');p.id='QA_OUT';p.textContent=JSON.stringify(o);document.body.appendChild(p)}
}
setTimeout(step,1000);
})();
</script>'''


# Third pass at phone width, in both themes. The page is put in a narrow frame, because Chrome's own window stops at 500px.
# Without transitions: where the system asks for less motion they are very short, not off, and a color read right after the
# switch can still be the old one.
PHONE_PROBE = r'''<style>*,*::before,*::after{transition:none!important}</style><script>
(function(){
var o={wide:[],themes:[]};
var root=document.documentElement,tabs=[].slice.call(document.querySelectorAll('.page-tabs a')),i=0;
function look(){
  var page=document.querySelector('main .page:not([hidden])');
  if(root.scrollWidth>root.clientWidth+1)o.wide.push(page.dataset.page+' ('+root.getAttribute('data-theme')+')');
}
function step(){
  look();
  if(i===0||i===tabs.length){
    o.themes.push(getComputedStyle(document.body).backgroundColor);
    document.getElementById('theme-toggle').click();look();
    o.themes.push(getComputedStyle(document.body).backgroundColor);
  }
  if(i<tabs.length){tabs[i++].click();setTimeout(step,200)}
  else parent.postMessage(JSON.stringify(o),'*');
}
setTimeout(step,800);
})();
</script>'''


# Fourth pass in a preview frame, where the guide has no address of its own and a bare "#place" means the page around it.
FRAME_PROBE = r'''<script>
(function(){
var o={errors:window.__e,fails:[]};
var tabs=document.querySelectorAll('.page-tabs a'),last=tabs[tabs.length-1];
setTimeout(function(){last.click()},800);
setTimeout(function(){
  if(document.querySelector('main .page:not([hidden])').dataset.page!==last.dataset.page)o.fails.push('page tab did not switch pages');
  var term=document.querySelector('main a.gl-term');if(term)term.click();
},1200);
setTimeout(function(){parent.postMessage(JSON.stringify(o),'*')},1600);
})();
</script>'''


def probe(doc, src, script, size, budget):
    """Run a script in a copy of the guide, in headless Chrome.

    Parameters
    ----------
    doc : str
        The guide's HTML.
    src : str
        Its path.
    script : str
        The script. It leaves its result as JSON in ``#QA_OUT``.
    size : tuple of int
        The window's width and height.
    budget : int
        Milliseconds of page time to allow.

    Returns
    -------
    dict or None
        The result. None if there was none.
    """
    tmp = tempfile.NamedTemporaryFile('w', suffix='.html', delete=False, dir=os.path.dirname(src), prefix='.qa-', encoding='utf-8')
    try:
        with tmp:
            tmp.write(doc.replace('</body>', script + '</body>'))
        out = subprocess.run([chrome(), *FLAGS, f'--virtual-time-budget={budget}',
                              f'--window-size={size[0]},{size[1]}', '--dump-dom', pathlib.Path(tmp.name).as_uri()],
                             capture_output=True, encoding='utf-8', errors='replace', timeout=180).stdout
    finally:
        os.unlink(tmp.name)
    m = re.search(r'<pre id="QA_OUT">(.*?)</pre>', out, re.S)
    return json.loads(html.unescape(m.group(1))) if m else None


FROM_FRAME = r'''<script>
addEventListener('message',function(e){
var p=document.createElement('pre');p.id='QA_OUT';p.textContent=e.data;document.body.appendChild(p);
});
</script>'''


def phone_probe(doc, src):
    """Run the phone probe, with the guide in a frame as wide as a phone.

    Parameters
    ----------
    doc, src : str
        The guide's HTML and its path.

    Returns
    -------
    dict or None
        The result. None if there was none.
    """
    tmp = tempfile.NamedTemporaryFile('w', suffix='.html', delete=False, dir=os.path.dirname(src), prefix='.qa-phone-', encoding='utf-8')
    try:
        with tmp:
            tmp.write(doc.replace('</body>', PHONE_PROBE + '</body>'))
        return probe(f'<!DOCTYPE html><html><body style="margin:0"><iframe src="{os.path.basename(tmp.name)}" '
                     'style="width:390px;height:844px;border:0"></iframe></body></html>', src, FROM_FRAME, (600, 900), 12000)
    finally:
        os.unlink(tmp.name)


def frame_probe(doc, src):
    """Run the frame probe, with the guide written into a frame.

    Parameters
    ----------
    doc, src : str
        The guide's HTML and its path.

    Returns
    -------
    dict or None
        The result. None if there was none, such as when a link left the guide.
    """
    inside = json.dumps(doc.replace('</body>', FRAME_PROBE + '</body>')).replace('<', '\\u003c')
    return probe('<!DOCTYPE html><html><body><iframe style="width:1200px;height:800px"></iframe></body></html>', src,
                 f'{FROM_FRAME}<script>document.querySelector("iframe").srcdoc={inside}</script>', (1280, 900), 8000)


def readable_without_scripts(doc):
    """Check that no part of a guide waits for a script to show it.

    Parameters
    ----------
    doc : str
        The guide's HTML.

    Returns
    -------
    list of str
        The ids of parts and sections that start out hidden.
    """
    body = re.sub(r'<(script|style)\b.*?</\1>', '', doc, flags=re.S)
    return [m.group(1) for m in re.finditer(r'<(?:div|section)\b(?=[^>]*\shidden\b)[^>]*\b(?:data-page|id)="([^"]+)"', body)
            if 'class="page' in m.group(0) or m.group(0).startswith('<section')]


def prints(src):
    """Check that a guide can be printed.

    Parameters
    ----------
    src : str
        The guide's path.

    Returns
    -------
    bool
        True if Chrome made a PDF with pages in it.
    """
    with tempfile.TemporaryDirectory() as tmp:
        pdf = os.path.join(tmp, 'guide.pdf')
        subprocess.run([chrome(), *FLAGS, '--virtual-time-budget=4000', f'--print-to-pdf={pdf}', pathlib.Path(src).as_uri()],
                       capture_output=True, timeout=180)
        return os.path.exists(pdf) and os.path.getsize(pdf) > 5000


def record(src, doc, passed):
    """Save the result beside a guide, where progress.py looks for it.

    Parameters
    ----------
    src, doc : str
        The guide's path and its HTML.
    passed : bool
        True if nothing failed.
    """
    guide = os.path.dirname(src)
    if not os.path.exists(os.path.join(guide, 'guide_config.py')):
        return
    path = os.path.join(guide, 'qa', 'qa.json')
    seen = {}
    if os.path.exists(path):
        with open(path, encoding='utf-8') as f:
            seen = json.load(f)
    seen = {k: v for k, v in seen.items() if os.path.exists(os.path.join(guide, k))}
    seen[os.path.basename(src)] = dict(page=hashlib.sha256(doc.encode()).hexdigest()[:12], passed=passed, checks=CHECKS)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(seen, f, indent=1, sort_keys=True)


def chrome():
    """Find Chrome, Chromium or, on Windows, Edge, or stop.

    Returns
    -------
    str
        What to run.
    """
    for c in CHROME_CANDIDATES:
        if os.path.exists(c) or shutil.which(c):
            return c
    sys.exit('No browser found. The page test needs Google Chrome, Chromium or, on Windows, Edge.')


def main():
    """Check one guide and print what was found."""
    utf8()
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    src = os.path.abspath(sys.argv[1])
    with open(src, encoding='utf-8') as f:
        original = doc = f.read()
    pre = "<script>window.__e=[];window.addEventListener('error',function(e){window.__e.push(e.message+' @'+e.lineno)});try{localStorage.clear()}catch(e){}</script>"
    doc = doc.replace('<style>', pre + '<style>', 1).replace("behavior: 'smooth'", "behavior: 'auto'")
    r = probe(doc, src, PROBE, (1440, 900), 20000)
    if r is None:
        sys.exit('QA probe produced no output (page crashed or took too long)')
    narrow = probe(doc, src, NARROW_PROBE, NARROW, 8000) or {'overflowing': [], 'unhinted': ['(narrow probe produced no output)']}
    phone = phone_probe(doc, src) or {'wide': ['(phone probe produced no output)'], 'themes': []}
    framed = frame_probe(doc, src) or {'errors': [], 'fails': ['a link left the guide']}
    if '--screenshot' in sys.argv:
        shot = os.path.abspath(sys.argv[sys.argv.index('--screenshot') + 1])
        subprocess.run([chrome(), *FLAGS, '--virtual-time-budget=6000', '--window-size=1440,900',
                        f'--screenshot={shot}', pathlib.Path(src).as_uri()], capture_output=True, timeout=120)
        print('screenshot:', shot, '(headless Chrome renders blank if the page is scrolled; screenshots show the top of page 1)')
    for k in ('pages', 'sections', 'diagrams', 'images', 'badImages', 'glossaryTerms', 'glossaryLinks', 'searchHits', 'todos'):
        print(f'{k:15} {r.get(k)}')
    print(f'{"narrowOverflow":15} {len(narrow["overflowing"])} of the diagrams scroll sideways at {NARROW[0]}x{NARROW[1]}')
    problems = list(r['fails']) + [f'JS error: {e}' for e in r['errors']] + [f'broken link #{b}' for b in r['brokenLinks']]
    problems += [f'diagram {n!r} overflows at {NARROW[0]}px without the scroll hint' for n in narrow['unhinted']]
    problems += [f'the page is wider than a phone: {p}' for p in phone['wide']]
    problems += [f'in a preview frame: {p}' for p in framed['fails'] + framed['errors']]
    if len(set(phone['themes'])) < 2:
        problems.append('light and dark look the same')
    problems += [f'{p} is hidden until a script runs' for p in readable_without_scripts(original)]
    if not prints(src):
        problems.append("the guide doesn't print")
    if r.get('badImages'):
        problems.append(f'{r["badImages"]} screenshot(s) did not load')
    for p in problems:
        print('FAIL', p)
    if r.get('todos'):
        print(f'NOTE {r["todos"]} TODO placeholder(s) remain in the content')
    print('PASS' if not problems else f'{len(problems)} problem(s)')
    record(src, original, not problems and not r.get('todos'))
    sys.exit(1 if problems else 0)


if __name__ == '__main__':
    main()
