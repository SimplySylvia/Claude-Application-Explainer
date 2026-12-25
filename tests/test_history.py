"""A guide's history: what each update changed, who approved it, and taking one back."""
import os, re, unittest

from helpers import GuideCase, read, write

from upkeep import history  # noqa: E402
from evidence import history as page  # noqa: E402

GOTCHA = '<li data-src="server/routes/orders.js:6-11"><b>A failed insert answers 500.</b> <code>createOrder</code> passes it to Express.</li>'


class WordingTest(unittest.TestCase):
    """What an entry keeps of a statement."""

    def test_only_words_bold_and_code_are_kept(self):
        self.assertEqual(history.wording('<li data-src="a.js:1"><strong class="x">Hi</strong> <a href="#y">there</a>,\n <code class="k">f()</code><script>1</script></li>'),
                         '<b>Hi</b> there, <code>f()</code>1')
        self.assertEqual(history.wording('<tr><td>A</td>\n<td>B</td></tr>'), 'A · B')

    def test_a_place_that_moved_twice_is_one_move_and_one_that_came_back_is_none(self):
        def moved(was, now):  # numpydoc ignore=GL08
            return dict(section='s', was=was, now=now)
        self.assertEqual(history._follow([moved('a:1', 'a:2'), moved('b:1', 'b:2')], [moved('a:2', 'a:5'), moved('b:2', 'b:1')]), [moved('a:1', 'a:5')])

    def test_every_entry_says_who_decided(self):
        self.assertEqual(page.decided(dict(by='person', who='Dana')), 'Approved by Dana')
        self.assertEqual(page.decided(dict(by='person')), 'Approved by someone in Claude Code')
        self.assertEqual(page.decided(dict(by='person', who='Dana', sections=['overview'])), 'Made by Dana')     # nobody was asked
        self.assertEqual(page.decided(dict(by='rule', who='Dana')), 'By a rule: Dana said to stop asking')
        self.assertEqual(page.decided(dict(by='script')), 'By a script')


class HistoryTest(GuideCase):
    """The demo guide, through updates."""

    def update(self, *args, stdin=None):
        """Run update.py on the guide.

        Parameters
        ----------
        *args : str
            Its command line, after the guide.
        stdin : str, optional
            What it reads.

        Returns
        -------
        str
            What it printed.
        """
        r = self.script('update.py', self.guide, *args, stdin=stdin)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        return r.stdout

    def reword(self):
        """Break createOrder's gotcha and approve new wording for it.

        Returns
        -------
        dict
            The entry that made.
        """
        self.git(self.guide, 'config', 'user.name', 'Dana')
        self.break_it()
        self.hook()
        which = next(i for i, s in self.behind().items() if s['text'].startswith('A failed query crashes'))
        self.update('draft', which, '-', stdin=GOTCHA)
        self.update('agreed', which)
        self.update('show')
        self.update('apply', which, '--title', 'Order errors go to Express')
        return history.load(self.guide)[-1]

    def page(self):
        """Read the built page.

        Returns
        -------
        str
            Its HTML.
        """
        return read(os.path.join(self.guide, 'shopfront-guide.html'))

    def test_an_update_is_one_entry_with_the_script_s_work_in_it(self):
        entry = self.reword()
        self.assertEqual([e['title'] for e in history.load(self.guide)], ['Start of this history', 'Order errors go to Express'])
        self.assertEqual((entry['by'], entry['who']), ('person', 'Dana'))
        self.assertIn(dict(section='features', was='server/routes/orders.js:10', now='server/routes/orders.js:14'), entry['fixed'])
        change, = entry['changes']
        self.assertTrue(change['before'].startswith('<b>A failed query crashes the server.</b> Every handler is <code>async</code>'))
        self.assertEqual(change['after'], '<b>A failed insert answers 500.</b> <code>createOrder</code> passes it to Express.')
        self.assertEqual(change['at'], 'Gotchas')
        self.assertIn(f'Engram-Entry: {entry["id"]}', self.git(self.guide, 'log', '-1', '--format=%B'))
        page_now = self.page()
        self.assertIn(f'id="guide-history--{entry["id"]}"', page_now)
        self.assertIn('Approved by Dana', page_now)
        self.assertIn('Start of this history', page_now)

    def test_a_script_s_entry_says_so_and_takes_the_next_one_in(self):
        for i in range(2):
            write(self.orders, '// one more line\n' + read(self.orders))
            self.commit(self.app)
            self.hook()
            last = history.load(self.guide)[-1]
            self.assertEqual((len(history.load(self.guide)), last['by']), (2, 'script'))
            self.assertIn(dict(section='features', was='server/routes/orders.js:10', now=f'server/routes/orders.js:{11 + i}'), last['fixed'])
        self.assertIn('By a script', self.page())

    def test_an_update_is_taken_back(self):
        entry = self.reword()
        path = os.path.join(self.guide, 'sections', 'express-conventions.html')
        self.assertIn(entry['id'], self.script('undo.py', self.guide).stdout)
        write(self.orders, '// one more line\n' + read(self.orders))      # its own line numbers are fixed after it
        self.commit(self.app)
        self.hook()
        self.assertIn('orders.js:7-12', read(path))
        r = self.script('undo.py', self.guide, entry['id'])
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn('A failed query crashes the server', read(path))
        self.assertNotIn('A failed insert', read(path))
        self.assertTrue(any(s['text'].startswith('A failed query crashes') for s in self.behind().values()), 'the old wording is wrong again')
        _first, update, back = history.load(self.guide)
        self.assertEqual((back['title'], update['undone']), ('Took back: Order errors go to Express', back['id']))
        self.assertEqual(self.git(self.guide, 'status', '--porcelain'), '')
        self.assertIn('Taken back later', self.page())
        self.assertIn('not an update that can be taken back', self.script('undo.py', self.guide, entry['id']).stderr)

    def test_taking_back_leaves_other_work_alone(self):
        entry = self.reword()
        path = os.path.join(self.guide, 'sections', 'express-conventions.html')
        write(path, read(path).replace('A failed insert answers 500.', 'It answers 500.'))
        self.assertIn('aren\'t committed', self.script('undo.py', self.guide, entry['id']).stderr)
        self.commit(self.guide)
        self.assertIn('changed again since', self.script('undo.py', self.guide, entry['id']).stderr)
        self.assertEqual(self.git(self.guide, 'status', '--porcelain'), '')

    def test_added_sections_are_an_entry(self):
        config = os.path.join(self.guide, 'guide_config.py')
        write(config, re.sub(r"(\('glossary', '[^']+'\))", r"\1, ('extra', 'Extra notes')", read(config)))
        write(os.path.join(self.guide, 'sections', 'extra.html'), '<section id="extra">\n<h2>Extra notes</h2>\n<p data-src="server/index.js">It starts here.</p>\n</section>\n')
        for _ in range(2):
            self.script('ledger.py', self.guide)
            self.assertEqual([e['title'] for e in history.load(self.guide)], ['Start of this history', 'Added Extra notes'])


if __name__ == '__main__':
    unittest.main()
