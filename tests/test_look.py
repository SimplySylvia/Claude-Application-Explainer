"""The 1.7 look: diagrams that stack on phones, labelled tables, walkthrough steps, examples, and older guides."""
import os
import re
import sys
import unittest

from helpers import ENGINE, TempDirCase, read, run, tool, write

from content import highlight  # noqa: E402
from content import tables  # noqa: E402
from diagram import Diagram, mid  # noqa: E402


class PartsTest(unittest.TestCase):
    """The pieces a page is made of, on their own."""

    def test_diagram_has_a_text_version_in_reading_order(self):
        """A diagram's boxes are also written as a list, with their steps."""
        d = Diagram('t', 900, 200)
        b = d.node('b', 500, 40, 200, 'data', 'db', 'Orders table', ['Postgres'], num=2)
        a = d.node('a', 40, 40, 200, 'client', 'monitor', 'Checkout page', ['React'], num=1)
        d.edge([mid(a, 'r'), mid(b, 'l')], label='POST /orders')
        out = d.stack()
        self.assertLess(out.index('Checkout page'), out.index('Orders table'))
        self.assertIn('data-step="1"', out)
        self.assertIn('data-step="2"', d.svg('Orders'))

    def test_table_cells_carry_their_heading(self):
        """Each cell names its column, so a table can become cards on a phone."""
        out = tables.label_cells('<table><tr><th>Command</th><th>What it does</th></tr><tr><td>npm test</td><td>Tests</td></tr></table>')
        self.assertIn('data-th="What it does"', out)

    def test_glossary_rows_can_be_linked(self):
        """A term's row gets an id made from its name."""
        self.assertIn('<tr id="gl-pr-pull-request"><td><b>PR / Pull request</b>',
                      tables.term_ids('<tr><td><b>PR / Pull request</b></td></tr>'))

    def test_examples_are_marked_and_quotes_keep_their_lines(self):
        """Code from the repo shows its line numbers. Code written for the guide says that it's an example."""
        quote = highlight.render_blocks(
            '<pre class="code" data-lang="js" data-title="server/x.js:7-8" data-mark="8"><code>a();\nb();</code></pre>', self.fail)
        self.assertIn('data-n="7"', quote)
        self.assertNotIn('Example', quote)
        self.assertEqual(re.findall(r'<span class="cl hot" data-n="(\d+)"', quote), ['8'])
        example = highlight.render_blocks(
            '<pre class="code" data-lang="js" data-title="Example (v6 docs)"><code>a();</code></pre>', self.fail)
        self.assertIn('code-example', example)

    def test_raw_colours_only_in_tokens(self):
        """Every colour comes from a token."""
        for folder, skip in ((os.path.join(ENGINE, 'styles'), 'tokens.css'), (os.path.join(os.path.dirname(ENGINE), 'hub'), '')):
            for name in sorted(os.listdir(folder)):
                if name.endswith('.css') and name != skip:
                    css = re.sub(r'/\*.*?\*/', '', read(os.path.join(folder, name)), flags=re.S)
                    self.assertEqual(re.findall(r'#[0-9a-fA-F]{3,8}\b(?=[^{}]*[;}])|\brgba?\(', css), [], name)


class OlderGuideTest(TempDirCase):
    """A guide made with an earlier engine, brought up to date."""

    def test_update_engine_keeps_what_the_guide_changed(self):
        """Old engine files go. The guide's own tokens and icons stay, and it builds."""
        self.scaffold()
        guide = os.path.join(self.tmp, 'shopfront-guide')
        build = os.path.join(guide, 'build')
        for name in ('styles.css', 'depth.css', 'layout.js', 'search.js'):
            write(os.path.join(build, name), 'old')
        write(os.path.join(build, 'tokens.css'), ':root { --color-bg: #123456; --color-text: #fefefe; }')
        os.remove(os.path.join(build, 'page', 'icons.py'))       # it had no folder before 2.0
        write(os.path.join(build, 'icons.py'), "ICON_FILES = dict(\n    monitor='Computer', cart='ShoppingCart',\n)\n")
        write(os.path.join(build, 'icons', 'ShoppingCart.js'), 'd: "M1 1h2"')
        write(os.path.join(build, 'icons', 'Computer.js'), 'd: "M1 1h2"')
        config = os.path.join(guide, 'guide_config.py')
        write(config, read(config) + '\nDEPTH_CSS = False\n')
        r = run(sys.executable, tool('update_engine.py'), guide, check=False)
        self.assertEqual(r.returncode, 0, r.stderr)
        for name in ('styles.css', 'depth.css', 'layout.js', 'search.js', 'icons.py', 'icons/Computer.js'):
            self.assertFalse(os.path.exists(os.path.join(build, name)), name)
        self.assertTrue(os.path.exists(os.path.join(build, 'icons', 'ShoppingCart.js')))
        self.assertIn("cart='ShoppingCart'", read(os.path.join(build, 'page', 'icons.py')))
        r = self.build(guide)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertNotIn('WARNING', r.stdout)
        self.assertIn('--color-bg: #123456', read(os.path.join(guide, 'shopfront-guide.html')))


if __name__ == '__main__':
    unittest.main()
