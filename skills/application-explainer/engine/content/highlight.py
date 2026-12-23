"""Build-time syntax highlighting for code blocks, so guides stay self-contained (no highlighter script or CDN).

Sections write:   <pre class="code" data-lang="js" data-title="server/app.js:4-8"><code>escaped code</code></pre>
The build turns that into a figure with a language label, the title, a copy button, and <span class="tk-…"> tokens. A
title that ends in line numbers marks a quote from the repo: its lines get those numbers. data-example marks code that
was written for the guide, and data-mark="5,7-8" lights lines (repo line numbers for a quote, else counted from 1).
Highlighting is a small regex tokenizer per language: good enough to read, not a parser.
"""
import html
import re

# Token classes (styled in styles/content.css): com comment · str string · kw keyword · num number · lit true/false/null ·
# fn function or command · key object key / header / YAML key · var variable · tag JSX/HTML tag · attr flag/attribute/decorator
_JS_KW = ('async await break case catch class const continue default delete do else export extends finally for from '
          'function if import in instanceof let new of return static super switch this throw try typeof var void while '
          'yield as interface type enum implements readonly')
_PY_KW = ('and as assert async await break class continue def del elif else except finally for from global if import in '
          'is lambda nonlocal not or pass raise return try while with yield match case')
_SQL_KW = ('select from where and or not insert into values update set delete create table alter drop index on join left '
           'right inner outer full group by order having limit offset as distinct union all returning primary key '
           'foreign references default null is in exists between like case when then else end begin commit rollback')
_GQL_KW = 'query mutation subscription fragment on type input enum interface schema extend scalar union directive implements'

_STR = r'"(?:\\.|[^"\\\n])*"|\'(?:\\.|[^\'\\\n])*\''
_NUM = r'\b\d[\d_]*(?:\.\d+)?(?:e[+-]?\d+)?\b'
_FN = r'\b[A-Za-z_$][\w$]*(?=\s*\()'


def _kw(words, flags=''):
    """Build a pattern for a language's keywords.

    Parameters
    ----------
    words : str
        The keywords, separated by spaces.
    flags : str, optional
        Inline regex flags, such as ``i``.

    Returns
    -------
    str
        A regular expression.
    """
    body = rf'\b(?:{"|".join(words.split())})\b'
    return f'(?{flags}:{body})' if flags else body


_LANGS = {
    'js': [('com', r'//[^\n]*|/\*[\s\S]*?\*/'), ('str', _STR + r'|`(?:\\.|[^`\\])*`'),
           ('tag', r'</?[A-Z][\w.]*(?=[\s/>])|</?(?:div|span|main|h[1-6]|p|ul|li|a|button|form|input|section|header|nav)(?=[\s/>])'),
           ('kw', _kw(_JS_KW)), ('lit', r'\b(?:true|false|null|undefined|NaN)\b'), ('num', _NUM), ('fn', _FN),
           ('key', r'\b[A-Za-z_$][\w$]*(?=\s*:(?!:))')],
    'python': [('com', r'#[^\n]*'), ('str', r'[rbfu]{0,2}(?:"""[\s\S]*?"""|\'\'\'[\s\S]*?\'\'\'|' + _STR + ')'),
               ('attr', r'@[\w.]+'), ('kw', _kw(_PY_KW)), ('lit', r'\b(?:True|False|None)\b'), ('num', _NUM), ('fn', _FN)],
    'bash': [('com', r'(?:(?<=\s)|^)#[^\n]*'), ('str', _STR), ('var', r'\$\{?[\w@#?*]+\}?'),
             ('attr', r'(?:(?<=\s)|^)--?[A-Za-z][\w-]*'), ('fn', r'(?:^|(?<=\|\s)|(?<=&&\s)|(?<=^\$\s))[A-Za-z_][\w.-]*'),
             ('num', r'(?<![\w:/.-])\d+(?![\w./:-])')],   # standalone numbers only, not ports or ids inside URLs
    'json': [('key', r'"(?:\\.|[^"\\\n])*"(?=\s*:)'), ('str', _STR), ('lit', r'\b(?:true|false|null)\b'), ('num', r'-?' + _NUM)],
    'sql': [('com', r'--[^\n]*|/\*[\s\S]*?\*/'), ('str', r"'(?:''|[^'])*'"), ('kw', _kw(_SQL_KW, 'i')),
            ('var', r'\$\d+|:\w+'), ('num', _NUM), ('fn', _FN)],
    'yaml': [('com', r'(?:(?<=\s)|^)#[^\n]*'), ('key', r'^[ \t]*-?[ \t]*[\w./-]+(?=:(?:\s|$))'), ('str', _STR),
             ('lit', r'\b(?:true|false|null|yes|no|on|off)\b'), ('num', _NUM)],
    'http': [('kw', r'^(?:GET|POST|PUT|PATCH|DELETE|HEAD|OPTIONS)\b|^HTTP/[\d.]+'), ('key', r'^[\w-]+(?=:\s)'),
             ('str', _STR), ('num', r'\b\d{3}\b'), ('lit', r'\b(?:true|false|null)\b')],
    'graphql': [('com', r'#[^\n]*'), ('str', r'"""[\s\S]*?"""|' + _STR), ('kw', _kw(_GQL_KW)), ('var', r'\$\w+'),
                ('attr', r'@\w+'), ('lit', r'\b(?:true|false|null)\b'), ('tag', r'\b[A-Z]\w*\b'), ('num', _NUM),
                ('key', r'\b\w+(?=\s*:)')],
    'text': [],
}
ALIASES = {'javascript': 'js', 'jsx': 'js', 'ts': 'js', 'tsx': 'js', 'typescript': 'js', 'mjs': 'js', 'node': 'js',
           'py': 'python', 'sh': 'bash', 'shell': 'bash', 'zsh': 'bash', 'console': 'bash', 'yml': 'yaml',
           'gql': 'graphql', 'plain': 'text', 'txt': 'text', 'psql': 'sql', 'postgres': 'sql'}
LABELS = {'js': 'JavaScript', 'jsx': 'JSX', 'ts': 'TypeScript', 'tsx': 'TSX', 'python': 'Python', 'bash': 'Shell',
          'json': 'JSON', 'sql': 'SQL', 'yaml': 'YAML', 'http': 'HTTP', 'graphql': 'GraphQL', 'text': 'Text'}
_COMPILED = {lang: re.compile('|'.join(f'(?P<{name}>{rx})' for name, rx in rules), re.M) if rules else None
             for lang, rules in _LANGS.items()}

BLOCK = re.compile(r'<pre class="code" data-lang="([\w+-]*)"([^>]*)><code>(.*?)</code></pre>', re.S)
# Titles that already say it's an example: "Example (Express 4 docs)", "server/db.js (example change)".
EXAMPLE = re.compile(r'^Example(?: \((.+)\))?$|^(.+?) \(example(?: change)?\)$')
LINES = re.compile(r'^(.+?):(\d+)(?:[-–](\d+))?$')


def known(lang):
    """Tell whether a language can be highlighted.

    Parameters
    ----------
    lang : str
        A ``data-lang`` value.

    Returns
    -------
    bool
        True for a language here, or another name for one.
    """
    return ALIASES.get(lang, lang) in _LANGS


def tokens(code, lang):
    """Split code into tokens.

    Parameters
    ----------
    code : str
        Plain text.
    lang : str
        A ``data-lang`` value.

    Yields
    ------
    tuple
        ``(kind, text)``. The kind is None for text that isn't coloured.
    """
    rx, pos = _COMPILED.get(ALIASES.get(lang, lang)), 0
    for m in rx.finditer(code) if rx else ():
        if m.start() == m.end():
            continue
        yield None, code[pos:m.start()]
        yield m.lastgroup, m.group()
        pos = m.end()
    yield None, code[pos:]


def highlight(code, lang):
    """Colour code. A token that runs over several lines is closed and opened again on each.

    Parameters
    ----------
    code : str
        Plain text.
    lang : str
        A ``data-lang`` value.

    Returns
    -------
    str
        Escaped HTML with token spans.
    """
    out = []
    for kind, text in tokens(code, lang):
        text = html.escape(text, quote=False)
        out.append('\n'.join(f'<span class="tk-{kind}">{t}</span>' if t else '' for t in text.split('\n')) if kind else text)
    return ''.join(out)


def _marked(spec):
    """Read a ``data-mark`` value.

    Parameters
    ----------
    spec : str or None
        Line numbers and ranges, such as ``5,7-8``.

    Returns
    -------
    set of int
        The lines.
    """
    out = set()
    for a, b in re.findall(r'(\d+)(?:-(\d+))?', spec or ''):
        out.update(range(int(a), int(b or a) + 1))
    return out


def _figure(lang, attrs, body, warn):
    """Render one code block.

    Parameters
    ----------
    lang : str
        Its language.
    attrs : str
        The rest of the ``<pre>`` tag's attributes.
    body : str
        The escaped code.
    warn : callable
        Called with a message for each problem.

    Returns
    -------
    str
        A ``<figure class="code-block">``.
    """
    if not known(lang):
        warn(f'unknown code language {lang!r}: use one of {", ".join(sorted(set(_LANGS) | set(ALIASES)))}')
    get = dict(re.findall(r'data-(\w+)="([^"]*)"', attrs)).get
    title, example = get('title'), 'data-example' in attrs
    said = EXAMPLE.match(title or '')
    if said:
        title, example = said.group(1) or said.group(2), True
    code = html.unescape(body).strip('\n')
    code = re.sub(r'(?m)^' + re.escape(min(re.findall(r'(?m)^[ \t]*(?=\S)', code) or [''], key=len)), '', code)
    quote = None if example else LINES.match(title or '')
    first = int(quote.group(2)) if quote else 1
    lines, mark = highlight(code, lang).split('\n'), _marked(get('mark'))
    # If lines were left out of the quote, numbering what's left would be wrong.
    numbered = quote and int(quote.group(3) or first) - first + 1 == len(lines)

    def number(n):  # numpydoc ignore=GL08
        return f' data-n="{n}"' if numbered else ''

    rows = ''.join(f'<span class="cl{" hot" if first + i in mark else ""}"{number(first + i)}>{t}'
                   + ('\n' if i < len(lines) - 1 else '') + '</span>' for i, t in enumerate(lines))
    where = ''
    if quote:
        last = quote.group(3)
        where = (f'<span class="code-title">{quote.group(1)}</span>'
                 f'<span class="code-lines">{"lines " + str(first) + "–" + last if last else "line " + str(first)}</span>')
    elif title:
        where = f'<span class="code-title">{title}</span>'
    if example:
        where += '<span class="code-example">Example</span>'
    label = LABELS.get(lang) or LABELS.get(ALIASES.get(lang, lang), lang or 'Code')
    st = f' data-st="{get("st")}"' if get('st') else ''
    st += f' data-behind="{get("behind")}"' if get('behind') else ''
    return (f'<figure class="code-block{" example" if example else ""}"{st}><figcaption><span class="code-lang">{label}</span>{where}'
            f'<button type="button" class="code-copy" aria-label="Copy code">Copy</button></figcaption>'
            f'<pre><code class="lang-{ALIASES.get(lang, lang)}">{rows}</code></pre></figure>')


def render_blocks(section_html, warn):
    """Replace every ``<pre class="code">`` block in a section with its highlighted figure.

    Parameters
    ----------
    section_html : str
        The section.
    warn : callable
        Called with a message for each problem.

    Returns
    -------
    str
        The section with its code blocks rendered.
    """
    return BLOCK.sub(lambda m: _figure(m.group(1).lower(), m.group(2), m.group(3), warn), section_html)
