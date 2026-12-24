"""The code standard: each code folder's README names its files, and new code has doc comments."""
import ast, os, re, subprocess, unittest

from helpers import ROOT, read

CODE = ('.py', '.js', '.css', '.sh')
SKIP = ('docs/demo/', 'evals/', 'skills/application-explainer/starter/', 'skills/topic-explainer/starter/')
# Written before the standard. Take a file off this list when you bring it up to it; never add one.
OLDER = {
    'skills/application-explainer/engine/build.py', 'skills/application-explainer/engine/diagram.py',
    'skills/application-explainer/engine/highlight.py', 'skills/application-explainer/engine/layout.py',
    'skills/application-explainer/engine/code.js', 'skills/application-explainer/engine/diagram-viewer.js',
    'skills/application-explainer/engine/glossary.js', 'skills/application-explainer/engine/layout.js',
    'skills/application-explainer/engine/search.js', 'skills/application-explainer/engine/shots-viewer.js',
    'skills/application-explainer/hub/build.py', 'skills/application-explainer/hub/nav.src.js',
    'skills/application-explainer/scripts/changed_since.py', 'skills/application-explainer/scripts/extract_text.py',
    'skills/application-explainer/scripts/fetch_icons.py', 'skills/application-explainer/scripts/merge_glossary.py',
    'skills/application-explainer/scripts/new_guide.py', 'skills/application-explainer/scripts/new_hub.py',
    'skills/application-explainer/scripts/qa_check.py', 'tests/helpers.py',
    'tests/test_changed_since.py', 'tests/test_diagram.py', 'tests/test_glossary.py', 'tests/test_highlight.py',
    'tests/test_hub.py', 'tests/test_scaffold_build.py', 'tests/test_topic.py',
}


def code_files():
    """List the repo's own code files, committed or new.

    Returns
    -------
    list of str
        Paths from the repo's root, sorted.
    """
    out = subprocess.run(['git', '-C', ROOT, 'ls-files', '-co', '--exclude-standard'], capture_output=True, text=True,
                         check=True).stdout.split('\n')
    return sorted(p for p in out if p.endswith(CODE) and not p.startswith(SKIP) and '/icons/' not in p
                  and os.path.exists(os.path.join(ROOT, p)))


def undocumented(path):
    """Find the functions and classes in a file that have no doc comment.

    Parameters
    ----------
    path : str
        A Python or JavaScript file, from the repo's root.

    Returns
    -------
    list of str
        Their names. Test functions, nested Python functions and unnamed JavaScript ones are left out.
    """
    src = read(os.path.join(ROOT, path))
    if path.endswith('.py'):
        tree = ast.parse(src)
        missing = [] if ast.get_docstring(tree) else ['(the file)']
        defs = [n for n in tree.body if isinstance(n, (ast.FunctionDef, ast.ClassDef))]
        defs += [n for c in defs if isinstance(c, ast.ClassDef) for n in c.body if isinstance(n, ast.FunctionDef)]
        return missing + [n.name for n in defs if not ast.get_docstring(n)
                          and not re.match(r'(test|setUp|__|Test)|.*Test$', n.name)]
    missing = [] if src.lstrip().startswith(('/*', '//')) else ['(the file)']
    lines = src.split('\n')
    for i, line in enumerate(lines):
        m = re.match(r'(?: {2})?function (\w+)', line)
        if m and not lines[i - 1].rstrip().endswith('*/'):
            missing.append(m.group(1))
    return missing


class CodeDocsTest(unittest.TestCase):
    def test_readmes_name_every_file(self):
        for path in code_files():
            readme = os.path.join(ROOT, os.path.dirname(path), 'README.md')
            if os.path.dirname(path) and os.path.exists(readme):
                self.assertIn(f'`{os.path.basename(path)}`', read(readme), f'{path} is not in its README')

    def test_new_code_has_doc_comments(self):
        for path in code_files():
            if path.endswith(('.py', '.js')) and path not in OLDER:
                self.assertEqual(undocumented(path), [], path)


if __name__ == '__main__':
    unittest.main()
