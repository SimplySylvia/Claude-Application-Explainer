"""What each statement in a guide rests on, and which statements a change to the code affects."""
import json, os, re, shutil, sys, unittest

from helpers import ROOT, TempDirCase, read, run, tool, write

from upkeep import ledger  # noqa: E402
from evidence import statements  # noqa: E402

SECTION = '''<section id="s">
  <h2>Title</h2>
  <p class="sub">Intro. Sources: <code>server/index.js</code>.</p>
  <ul>
    <li data-src="server/index.js:7">Outer <a href="https://example.com/x">docs</a>
      <ul><li data-absent="try|catch in server/; mail in .">Inner</li></ul></li>
    <li><p>Wrapped</p></li>
  </ul>
  <table>
    <tr><th>A</th><th>B</th></tr>
    <tr class="group"><td colspan="2">Group</td></tr>
    <tr><td><b>One</b></td><td><p>Two</p><br>three</td></tr>
  </table>
  <p>Same words</p>
  <p>Same words</p>
  <pre class="code" data-lang="js" data-title="server/index.js:6-7"><code>const app = express();</code></pre>
  <pre class="code" data-lang="js" data-title="Example"><code>x</code></pre>
</section>'''


class StatementTest(unittest.TestCase):
    """Reading statements out of a section."""

    def test_paragraphs_bullets_rows_and_quotes_are_statements(self):
        found = statements.in_section(SECTION, 's')
        self.assertEqual([(s['kind'], s['text']) for s in found], [
            ('paragraph', 'Intro. Sources: server/index.js.'), ('bullet', 'Outer docs'), ('bullet', 'Inner'), ('bullet', 'Wrapped'),
            ('row', 'One Twothree'), ('paragraph', 'Same words'), ('paragraph', 'Same words'), ('quote', 'server/index.js:6-7')])
        self.assertEqual(found[1]['links'], ['https://example.com/x'])
        self.assertEqual(found[0]['codes'], ['server/index.js'])

    def test_an_id_follows_the_wording_not_the_position(self):
        before = {s['text']: s['id'] for s in statements.in_section(SECTION, 's')}
        after = {s['text']: s['id'] for s in statements.in_section(SECTION.replace('<ul>', '<p>New first.</p><ul>', 1), 's')}
        self.assertEqual({k: v for k, v in after.items() if k in before}, before)
        self.assertEqual(len({s['id'] for s in statements.in_section(SECTION, 's')}), 8)

    def test_the_page_gets_ids_and_not_the_sources(self):
        page = statements.mark(SECTION, 's')
        self.assertNotRegex(page, 'data-(src|absent|said)=')
        self.assertEqual(re.findall('data-st="([^"]+)"', page), [s['id'] for s in statements.in_section(SECTION, 's')])
        self.assertIn('<tr class="group"><td', page)

    def test_sources_are_read_from_their_attributes(self):
        self.assertEqual(statements.places('a/b.js:4-8,10; c.js; d/'),
                         [('a/b.js', 4, 8), ('a/b.js', 10, 10), ('c.js', None, None), ('d/', None, None)])
        self.assertEqual(statements.searches('try|catch in server/ client/; one in two in .'), [('try|catch', ['server/', 'client/']), ('one in two', ['.'])])

    def test_lines_that_may_hold_a_secret_are_known(self):
        for line in ("const password = 'hunter2hunter2'", 'API_KEY: "abcdef123456"', 'postgres://admin:hunter2@db/shop', 'ghp_' + 'a' * 20):
            self.assertTrue(ledger.SECRET.search(line), line)
        for line in ('process.env.DATABASE_URL', "const token = req.headers['x-token'];", 'postgres://localhost/shop'):
            self.assertFalse(ledger.SECRET.search(line), line)


class CheckTest(TempDirCase):
    """The demo guide, against changes to its app."""

    def setUp(self):
        super().setUp()
        self.scaffold('Shopfront', '--no-hub')
        self.guide = os.path.join(self.tmp, 'shopfront-guide')
        shutil.copytree(os.path.join(ROOT, 'docs', 'demo', 'source'), self.guide, dirs_exist_ok=True)
        r = self.script('ledger.py', self.guide)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.orders = os.path.join(self.app, 'server', 'routes', 'orders.js')

    def script(self, name, *args):
        """Run one of the skill's scripts.

        Parameters
        ----------
        name : str
            The script.
        *args : str
            Its command line.

        Returns
        -------
        subprocess.CompletedProcess
            What it printed and its exit code.
        """
        return run(sys.executable, tool(name), *args, check=False)

    def commit(self):
        """Commit everything in the app."""
        run('git', 'add', '-A', cwd=self.app)
        run('git', '-c', 'user.name=t', '-c', 'user.email=t@example.com', 'commit', '-qm', 'Change', cwd=self.app)

    def states(self):
        """Check the guide.

        Returns
        -------
        tuple
            Each link's state and new place by what it is, and the ids of the statements to read again.
        """
        got = json.loads(self.script('check_statements.py', self.guide, '--json').stdout)
        links = {x['what']: (x['state'], x.get('now')) for s in got['statements'] for x in s['links']}
        return links, [s['id'] for s in got['statements'] if s['state'] in ('changed', 'found')]

    def test_same_commit_same_bytes(self):
        path = os.path.join(self.guide, 'statements.json')
        first, check = read(path), self.script('check_statements.py', self.guide, '--json').stdout
        os.remove(path)
        self.script('ledger.py', self.guide)
        self.assertEqual(read(path), first)
        self.assertEqual(self.script('check_statements.py', self.guide, '--json').stdout, check)
        self.assertNotIn(self.tmp, first + check)
        self.assertEqual(self.states()[1], [])

    def test_every_demo_statement_has_a_source(self):
        rows = json.loads(read(os.path.join(self.guide, 'statements.json')))['statements']
        self.assertEqual([s['text'] for s in rows if s['source'] == 'unsourced'], [])
        self.assertEqual({'paragraph', 'bullet', 'row', 'quote', 'box'}, {s['kind'] for s in rows})

    def test_lines_that_only_moved_say_where_they_are(self):
        write(self.orders, '// Orders\n\n' + read(self.orders))
        run('git', 'mv', 'test/orders.test.js', 'test/create.test.js', cwd=self.app)
        self.commit()
        links, _ = self.states()
        self.assertEqual(links['server/routes/orders.js:4-8'], ('moved', 'server/routes/orders.js:6-10'))
        self.assertEqual(links['test/orders.test.js:3-5'], ('moved', 'test/create.test.js:3-5'))
        self.assertEqual(links['server/index.js:7'], ('unchanged', None))

    def test_a_line_added_inside_changes_it_and_one_beside_it_does_not(self):
        lines = read(self.orders).split('\n')
        write(self.orders, '\n'.join(lines[:3] + ['// before'] + lines[3:5] + ['  // inside'] + lines[5:8] + ['// after'] + lines[8:]))
        self.commit()
        links, again = self.states()
        self.assertEqual(links['server/routes/orders.js:4-8'], ('changed', None))
        self.assertEqual(links['server/routes/orders.js:5'], ('moved', 'server/routes/orders.js:6'))
        self.assertEqual(links['server/routes/orders.js:6'], ('moved', 'server/routes/orders.js:8'))
        self.assertTrue(again)

    def test_a_search_that_finds_something_flags_what_said_there_was_nothing(self):
        write(os.path.join(self.app, 'server', 'safe.js'), 'module.exports = p => p.catch(() => null);\n')
        self.commit()
        links, again = self.states()
        self.assertEqual(links['no catch in server/'], ('found', 'server/safe.js:1'))
        self.assertTrue(any(i.startswith('express-conventions.') for i in again))

    def test_a_deleted_file_is_a_change(self):
        os.remove(os.path.join(self.app, 'server', 'auth.js'))
        self.commit()
        self.assertEqual(self.states()[0]['server/auth.js:2-3'], ('changed', None))

    def test_a_source_that_cannot_be_right_stops_the_ledger(self):
        path = os.path.join(self.guide, 'sections', 'features.html')
        before = read(os.path.join(self.guide, 'statements.json'))
        for attr, said in (('data-src="server/index.js:90"', 'server/index.js:90 is not in the repo'), ('data-src="gone.js"', 'gone.js is not in the repo'),
                           ('data-absent="express in server/"', 'so this isn\'t true')):
            text = read(path)
            write(path, text.replace('</section>', f'<p {attr}>Wrong.</p></section>'))
            r = self.script('ledger.py', self.guide)
            write(path, text)
            self.assertEqual(r.returncode, 1)
            self.assertIn(said, r.stdout)
        self.assertEqual(read(os.path.join(self.guide, 'statements.json')), before)

    def test_lines_that_may_be_the_wrong_ones_are_pointed_out(self):
        path = os.path.join(self.guide, 'sections', 'features.html')
        text = read(path)
        for tag, words in (('data-src="server/index.js:2"', '<code>requireStaff</code> guards it.'), ('data-src="server/index.js:5"', 'It starts here.')):
            write(path, text.replace('</section>', f'<p {tag}>{words}</p></section>'))
            r = self.script('ledger.py', self.guide)
            self.assertEqual(r.returncode, 0, r.stdout)
            self.assertIn('? 1 to look at', r.stdout)
        self.assertIn('server/index.js:5 has nothing on it', r.stdout)
        write(path, text.replace('</section>', '<p data-src="server/index.js:4,10"><code>requireStaff</code> guards it.</p></section>'))
        self.assertNotIn('to look at', self.script('ledger.py', self.guide).stdout)

    def test_statements_are_shown_above_their_lines(self):
        out = self.script('ledger.py', self.guide, '--show', 'problems').stdout
        self.assertIn('server/routes/products.js:6\n      6  router.admin.post(', out)
        self.assertIn('no catch in server/', out)
        self.assertNotIn('● features', out)
        self.assertIn('Not a section of this guide: nope', self.script('ledger.py', self.guide, '--show', 'nope').stderr)

    def test_what_running_it_showed_needs_the_lines_that_ran(self):
        path = os.path.join(self.guide, 'sections', 'problems.html')
        text = read(path)
        write(path, text.replace('</section>', '<p data-ran="npm test, 14 Dec 2026: passes">Tests pass.</p></section>'))
        self.assertIn('name the lines that ran', self.script('ledger.py', self.guide).stdout)
        write(path, text.replace('</section>', '<p data-src="package.json:7" data-ran="npm test, 14 Dec 2026: passes">Tests pass.</p></section>'))
        self.assertIn('4 of them were tried by running the code', self.script('ledger.py', self.guide).stdout)
        write(os.path.join(self.app, 'package.json'), read(os.path.join(self.app, 'package.json')).replace('"jest"', '"vitest"'))
        self.commit()
        self.assertIn('tried: npm test, 14 Dec 2026: passes (before the change)', self.script('check_statements.py', self.guide).stdout)

    def test_a_question_finds_its_statements_from_the_repo(self):
        out = self.script('check_statements.py', self.app, '--about', 'empty cart').stdout
        self.assertIn('✓ True · features · Place an order', out)
        self.assertIn('server/routes/orders.js:4-9', out)
        self.assertIn('shopfront-guide.html#features', out)
        self.assertTrue(json.loads(read(os.path.join(self.guide, 'qa', 'status.json')))['answer'])
        self.assertNotIn('No statement says', out)
        out = self.script('check_statements.py', self.app, '--about', 'empty cart refunds').stdout
        self.assertIn('matched\nNo statement says anything about: refunds. Look in the code for that.', out)
        self.assertIn('The guide has nothing on this', self.script('check_statements.py', self.app, '--about', 'refunds').stdout)

    def test_the_page_has_the_lines_and_warns_when_the_ledger_is_old(self):
        r = self.build(self.guide, '--no-hub')
        self.assertTrue(r.stdout.startswith('OK'), r.stdout)
        page = read(os.path.join(self.guide, 'shopfront-guide.html'))
        data = json.loads(re.search(r'id="sources-data">(.*?)</script>', page, re.S).group(1))
        self.assertIn('server/routes/orders.js:4-8', data['code'])
        self.assertTrue(set(data['of']) <= set(re.findall('data-st="([^"]+)"', page)))
        path = os.path.join(self.guide, 'sections', 'features.html')
        write(path, read(path).replace('</section>', '<p>New.</p></section>'))
        self.assertIn('are not in statements.json', self.build(self.guide, '--no-hub').stdout)
