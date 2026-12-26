"""A guide and a pull request: what the branch would change, the Docs section, and the wording going in after the merge."""
import json, os, re, unittest

from helpers import GuideCase, read, run, write

from upkeep import history, pr_docs, waiting  # noqa: E402

GOTCHA = '<li data-src="server/routes/orders.js:6-11"><b>A failed insert answers 500.</b> <code>createOrder</code> passes it to Express | @dana.</li>'


class MarkdownTest(unittest.TestCase):
    """The guide's words in a table on GitHub."""

    def test_words_stay_words(self):
        self.assertEqual(pr_docs.markdown('<b>Bold</b> and <code>a | b</code>'), '**Bold** and `a \\| b`')
        self.assertEqual(pr_docs.markdown('Ask @dana about #12, *now* &lt;b&gt;'), 'Ask @<!-- -->dana about #<!-- -->12, \\*now\\* \\<b\\>')
        self.assertEqual(pr_docs.markdown('<code>a `b`</code>'), '`` a `b` ``')


class PullRequestTest(GuideCase):
    """The demo guide, next to an app with a branch."""

    def setUp(self):
        super().setUp()
        self.git(self.app, 'branch', '-M', 'main')
        run('git', 'init', '-q', '--bare', os.path.join(self.tmp, 'origin.git'))
        self.git(self.app, 'remote', 'add', 'origin', os.path.join(self.tmp, 'origin.git'))
        self.git(self.app, 'push', '-q', 'origin', 'main')
        self.git(self.guide, 'config', 'user.name', 'Dana')
        self.git(self.app, 'checkout', '-q', '-b', 'order-errors')
        self.copy = os.path.join(self.guide, 'qa', 'pr', 'order-errors')

    def docs(self, *args):
        """Run pr_docs.py on the guide.

        Parameters
        ----------
        *args : str
            Its command line, after the guide.

        Returns
        -------
        subprocess.CompletedProcess
            What it printed and its exit code.
        """
        return self.script('pr_docs.py', self.guide, *args)

    def review(self, yes=True):
        """Go through what the branch left behind: one statement gets new wording, the rest goes in as it's drafted or still holds.

        Parameters
        ----------
        yes : bool, optional
            False to stop before anyone says yes.
        """
        def update(*args, stdin=None):  # numpydoc ignore=GL08
            r = self.script('update.py', self.copy, *args, stdin=stdin)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        late = [s for s in json.loads(read(os.path.join(self.copy, 'statements.json')))['statements'] if s.get('behind')]
        which = next(s['id'] for s in late if s['text'].startswith('A failed query crashes'))
        update('draft', which, '-', stdin=GOTCHA)
        update('agreed', which)
        gone = [s['id'] for s in late if s.get('absent') and s['id'] != which and any(b.startswith('no ') for b in s['behind']['broke'])]
        for s in gone:
            update('true', s, '--src', 'server/routes/orders.js:14', '--absent', 'catch in server/routes/products.js')
        update('true', *[s['id'] for s in late if s['kind'] != 'quote' and s['id'] != which and s['id'] not in gone and not s['behind'].get('found')])
        update('show')
        if yes:
            update('apply', '--title', 'Order errors go to Express')

    def test_a_branch_leaves_the_guide_alone_and_is_told_about_once(self):
        self.break_it()
        said = json.loads(self.hook().stdout)['hookSpecificOutput']['additionalContext']
        self.assertRegex(said, r'\d+ statements to read again if the branch order-errors is merged')
        self.assertIn('docs-in-pr', said)
        self.assertEqual(self.hook().stdout, '')
        self.assertEqual(self.behind(), {})
        self.assertEqual(self.git(self.guide, 'status', '--porcelain'), '')
        self.assertIn('follows main, and order-errors is checked out', self.script('keep_current.py', self.guide).stdout)
        self.git(self.guide, 'config', 'engram.branch', 'order-errors')
        self.assertIn('to read again', self.script('keep_current.py', self.guide).stdout)

    def test_a_branch_that_breaks_nothing_gets_no_docs_heading(self):
        write(os.path.join(self.app, 'NOTES.md'), 'Nothing the guide is about.\n')
        self.commit(self.app)
        self.assertEqual(self.hook().stdout, '')
        self.assertIn('Leave Docs out', self.docs('start').stdout)
        self.assertFalse(os.path.exists(self.copy))

    def test_from_a_branch_to_the_guide_through_a_squash_merge(self):
        self.break_it()
        self.assertIn('to read again on order-errors', self.docs('start').stdout)
        self.assertIn('still to read again or to approve', self.docs('text', '--private').stderr)
        self.review()
        self.assertIn('ask before you quote it', self.docs('text').stderr)
        text = self.docs('text', '--private').stdout
        self.assertTrue(text.startswith('<!-- engram:docs -->\n## Docs\n\nOne statement in the Shopfront guide changes when this merges. The check found nothing else in it that this changes.\n'), text)
        rows = [x for x in text.split('\n') if x.startswith('| ')][2:]
        self.assertEqual(len(rows), 1)
        self.assertIn('| Patterns & gotchas | **A failed query crashes the server.** Every handler is `async`', rows[0])
        self.assertIn('passes it to Express \\| @<!-- -->dana. |', rows[0])
        self.assertIn('Also a new code quote in Guided walkthrough and 8 line numbers.', text)
        self.assertNotIn('failed', self.docs('text', '--counts').stdout)
        self.assertEqual(self.behind(), {})
        self.assertEqual(self.git(self.guide, 'status', '--porcelain'), '')

        # Something else lands first, so the lines are elsewhere. Then the pull request, as one new commit.
        self.git(self.app, 'checkout', '-q', 'main')
        write(self.orders, '// first\n' + read(self.orders))
        self.commit(self.app)
        self.hook()
        self.assertTrue(waiting.load(self.guide))
        self.git(self.app, 'merge', '-q', '--squash', 'order-errors')
        self.commit(self.app)
        said = self.hook().stdout
        self.assertIn('settled in a pull request', said)
        # What cites the whole file is read again, because the file isn't the one that was read on the branch.
        self.assertFalse(any('failed' in s['text'].lower() for s in self.behind().values()))
        self.assertIn(GOTCHA.replace('6-11', '7-12'), read(os.path.join(self.guide, 'sections', 'express-conventions.html')))
        entry = history.load(self.guide)[-1]
        self.assertEqual((entry['title'], entry['by'], entry['who'], entry['branch']), ('Order errors go to Express', 'person', 'Dana', 'order-errors'))
        self.assertIn('Approved by Dana in the pull request for <code>order-errors</code>', read(os.path.join(self.guide, 'shopfront-guide.html')))
        self.assertEqual(waiting.load(self.guide), {})
        self.assertEqual(self.git(self.guide, 'status', '--porcelain'), '')

    def test_the_section_can_be_seen_before_the_yes(self):
        self.break_it()
        self.docs('start')
        self.assertIn('still to read again or to be agreed', self.docs('text', '--private', '--draft').stderr)
        self.review(yes=False)
        self.assertIn('still to read again or to approve', self.docs('text', '--private').stderr)
        seen = self.docs('text', '--private', '--draft')
        self.assertIn('A failed insert answers 500', seen.stdout)
        self.assertIn('A draft', seen.stderr)
        self.assertEqual(waiting.load(self.guide), {})
        self.script('update.py', self.copy, 'apply', '--title', 'Order errors go to Express')
        self.assertEqual(self.docs('text', '--private').stdout, seen.stdout)
        self.assertTrue(waiting.load(self.guide))

    def test_a_statement_that_a_reader_found_wrong_goes_the_same_way(self):
        self.break_it()
        self.docs('start')
        rows = json.loads(read(os.path.join(self.copy, 'statements.json')))['statements']
        found = next(s for s in rows if s['text'].startswith('The admin endpoint is a stub'))
        new = '<li data-src="server/routes/products.js:6"><b>The admin endpoint only answers.</b></li>'
        self.assertIn(f'"wrong {found["id"]}" first', self.script('update.py', self.copy, 'draft', found['id'], '-', stdin=new).stderr)
        self.assertEqual(self.script('update.py', self.copy, 'wrong', found['id']).returncode, 0)
        self.assertIn('a reader found it wrong', self.script('update.py', self.copy).stdout)
        self.script('update.py', self.copy, 'draft', found['id'], '-', stdin=new)
        self.script('update.py', self.copy, 'agreed', found['id'])
        self.review()
        self.assertIn('Two statements in', self.docs('text', '--private').stdout)
        # Its lines are on main already, but it waits for the merge.
        section = os.path.join(self.guide, 'sections', 'express-conventions.html')
        self.git(self.app, 'checkout', '-q', 'main')
        write(os.path.join(self.app, 'NOTES.md'), 'Something else.\n')
        self.commit(self.app)
        self.hook()
        self.assertNotIn(new, read(section))
        self.assertIn(found['id'], json.dumps(waiting.load(self.guide)))
        self.git(self.app, 'merge', '-q', '--squash', 'order-errors')
        self.commit(self.app)
        self.hook()
        self.assertIn(new, read(section))
        self.assertEqual(waiting.load(self.guide), {})

    def test_wording_waits_when_other_code_was_merged(self):
        self.break_it()
        self.docs('start')
        self.review()
        self.docs('text', '--private')
        self.git(self.app, 'checkout', '-q', 'main')
        self.break_it()
        write(self.orders, read(self.orders).replace('next(err)', 'next()'))
        self.git(self.app, 'commit', '-qa', '--amend', '--no-edit')
        self.hook()
        self.assertNotIn('A failed insert', read(os.path.join(self.guide, 'sections', 'express-conventions.html')))
        self.assertTrue(any(s['text'].startswith('A failed query crashes') for s in self.behind().values()))

    def test_what_was_approved_stays_when_the_branch_moves_on(self):
        self.break_it()
        self.docs('start')
        self.review()
        self.docs('text', '--private')
        write(self.orders, read(self.orders) + '// the end\n')
        self.commit(self.app)
        self.assertIn('has moved on', self.docs('text', '--private').stderr)
        left = re.findall(r'[\w-]+\.[0-9a-f]{6}', self.docs('start').stdout)
        self.assertLess(len(left), 10)       # only what cites the whole file
        self.script('update.py', self.copy, 'true', *left)
        self.assertIn('A failed insert answers 500', self.docs('text', '--private').stdout)


if __name__ == '__main__':
    unittest.main()
