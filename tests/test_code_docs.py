"""The code standard: every code folder has a README that names its files, and doc comments match their functions.

``numpydoc lint`` checks the Python doc comments in CI. This needs only the standard library, so it reads the rest.
"""
import os, re, subprocess, unittest

from helpers import ROOT, read

CODE = ('.py', '.js', '.gs', '.ts', '.tsx', '.css', '.sh')
SCRIPT = ('.js', '.gs', '.ts', '.tsx')
# A guide's own files, and what was built from them.
SKIP = ('docs/demo/source', 'docs/demo/shopfront', 'skills/application-explainer/starter/', 'skills/topic-explainer/starter/')
# A function with a name, at the top of a file or of the function that wraps it.
FUNCTION = re.compile(r'^(?P<indent>(?: {2})?)(?:export )?(?:async )?function (?P<name>\w+)\((?P<takes>[^)]*)\)(?P<rest>.*)', re.M)
# Folders without a README, and the one that names what is in them.
NAMED_ABOVE = {'evals/_fixture': 'evals', 'skills/application-explainer/apps-script': 'skills/application-explainer'}


def code_files():
    """List the repo's own code files, committed or new.

    Returns
    -------
    list of str
        Paths from the repo's root, sorted.
    """
    out = subprocess.run(['git', '-C', ROOT, 'ls-files', '-co', '--exclude-standard'], capture_output=True, encoding='utf-8',
                         check=True).stdout.split('\n')
    return sorted(p for p in out if p.endswith(CODE) and not p.startswith(SKIP) and '/icons/' not in p
                  and os.path.exists(os.path.join(ROOT, p)))


def sections(comment):
    """Read a doc comment laid out like a NumPy docstring.

    Parameters
    ----------
    comment : str
        The comment, with its marks.

    Returns
    -------
    dict
        The lines of each section that aren't indented, by its title. The summary is under an empty title.
    """
    lines = [re.sub(r'^\s*/?\*+/? ?', '', x).rstrip() for x in comment.split('\n')]
    found, title = {'': []}, ''
    for i, line in enumerate(lines):
        if re.match(r'-{3,}$', line):
            continue
        if i + 1 < len(lines) and re.match(r'-{3,}$', lines[i + 1]):
            title = line
            found[title] = []
        elif line and not line.startswith(' '):
            found[title].append(line)
    return found


def problems(path):
    """Compare the doc comments in a JavaScript or TypeScript file with its functions.

    Parameters
    ----------
    path : str
        The file, from the repo's root.

    Returns
    -------
    list of str
        What is wrong. What a function returns is only looked for in its own first level.
    """
    src = read(os.path.join(ROOT, path))
    wrong = [] if src.lstrip().startswith(('/*', '//')) else [f'{path} does not open with what it holds']
    for m in FUNCTION.finditer(src):
        above = re.search(r'/\*\*(?:(?!\*/).)*\*/\s*$', src[:m.start()], re.S)
        if not above:
            wrong.append(f'{path} {m["name"]}: has no doc comment')
            continue
        doc = sections(above.group(0))
        takes = [re.split(r'[?:=]', x)[0].strip() for x in m['takes'].split(',') if x.strip()]
        named = [n.strip() for line in doc.get('Parameters', []) for n in line.split(' : ')[0].split(',')]
        if takes != named:
            wrong.append(f'{path} {m["name"]}: takes {takes} but documents {named}')
        body = src[m.end():src.find(f'\n{m["indent"]}}}', m.end())] if m['rest'].rstrip().endswith('{') else m['rest']
        gives = re.search(rf'^{m["indent"]}  (?:if .*)?return [^;\n]', body, re.M) or body is m['rest'] and re.search(r'\breturn [^;]', body)
        if gives and 'Returns' not in doc:
            wrong.append(f'{path} {m["name"]}: has no Returns')
    return wrong


class CodeDocsTest(unittest.TestCase):
    """The repo as it is now."""

    def test_every_code_folder_has_a_readme_that_names_its_files(self):
        missing = []
        for path in code_files():
            folder = NAMED_ABOVE.get(os.path.dirname(path), os.path.dirname(path))
            readme = os.path.join(ROOT, folder or '', 'README.md')
            if folder and os.path.basename(path) != 'fixture.sh' and (not os.path.exists(readme) or f'`{os.path.basename(path)}`' not in read(readme)):
                missing.append(path)
        self.assertEqual(missing, [])

    def test_doc_comments_match_their_functions(self):
        self.assertEqual([p for path in code_files() if path.endswith(SCRIPT) for p in problems(path)], [])

    def test_every_link_in_a_readme_leads_to_a_file(self):
        out = subprocess.run(['git', '-C', ROOT, 'ls-files', '-co', '--exclude-standard', '*README.md', 'CONTRIBUTING.md'], capture_output=True, encoding='utf-8', check=True).stdout
        broken = [f'{path}: {to}' for path in out.split('\n') if path and os.path.exists(os.path.join(ROOT, path))
                  for to in re.findall(r'\]\((?!https?:|#)([^)#]+)', read(os.path.join(ROOT, path)))
                  if not os.path.exists(os.path.join(ROOT, os.path.dirname(path), to))]
        self.assertEqual(broken, [])


if __name__ == '__main__':
    unittest.main()
