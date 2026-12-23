"""A guide after a commit: what a script fixes, what it marks, and how new wording gets in."""
import json, os, py_compile, random, re, shutil, sys, unittest

from helpers import ROOT, TempDirCase, read, run, tool, write

from upkeep import anchors, ledger  # noqa: E402
import replay  # noqa: E402
from shared.guide_files import settings  # noqa: E402

GOTCHA = '<li data-src="server/routes/orders.js:6-11"><b>A failed insert answers 500.</b> createOrder passes it to Express.</li>'


class AnchorTest(unittest.TestCase):
    """Writing new places into sources."""

    def test_only_what_moved_changes_and_the_way_it_was_written_stays(self):
        moves = {'server/routes/orders.js:10': 'server/routes/orders.js:14'}
        self.assertEqual(anchors.respec('server/index.js:9; server/routes/orders.js:4-8, 10', moves), 'server/index.js:9; server/routes/orders.js:4-8, 14')
        self.assertEqual(anchors.respec('orders.js:10', moves), 'orders.js:14')
        self.assertEqual(anchors.respec('orders.js:4–8', {'server/routes/orders.js:4-8': 'server/routes/orders.js:5-9'}), 'orders.js:5–9')
        self.assertEqual(anchors.respec('a.js:1,3', {'a.js:1': 'b.js:1'}), 'b.js:1; a.js:3')
        self.assertEqual(anchors.respec('npm test', moves), 'npm test')

    def test_the_lit_lines_of_a_quote_move_with_it(self):
        source = '<section id="s"><pre class="code" data-title="a.js:4-8" data-mark="5,7-8"><code>x</code></pre></section>'
        self.assertIn('data-title="a.js:14-18" data-mark="15,17-18"', anchors.in_text(source, 's', {anchors.in_section(source, 's')[0]['id']: {'a.js:4-8': 'a.js:14-18'}}))
        self.assertEqual(anchors.relight('<pre data-mark="5,7-8">', {5: 5, 8: 9}.get), '<pre data-mark="5,9">')
        self.assertEqual(anchors.relight('<pre data-mark="5">', {}.get), '<pre>')

    def test_a_box_changes_only_in_its_own_call(self):
        code = ("@diagram('d')\ndef d():\n    a = d.node('a', 1, 2, 3, 'run', 'code', 'Né', ['x.js:4', 'at x.js:4 only'], src='x.js:4')\n"
                "    b = d.node('b', 1, 2, 3, 'run', 'code', 'B', ['x.js:4'], num=1, src='x.js:4')\n")
        new = anchors.in_boxes(code, {('d', 'a'): {'lib/x.js:4': 'lib/x.js:9'}})
        self.assertIn("['x.js:9', 'at x.js:9 only'], src='x.js:9')", new)
        self.assertEqual(new.split('\n')[3], code.split('\n')[3])


class KeepTest(TempDirCase):
    """The demo guide, next to an app that gets commits."""

    def setUp(self):
        super().setUp()
        self.scaffold('Shopfront', '--no-hub')
        self.guide = os.path.join(self.tmp, 'shopfront-guide')
        shutil.copytree(os.path.join(ROOT, 'docs', 'demo', 'source'), self.guide, dirs_exist_ok=True)
        self.script('ledger.py', self.guide)
        self.git(self.guide, 'config', 'engram.check', 'true')
        self.commit(self.guide)
        self.orders = os.path.join(self.app, 'server', 'routes', 'orders.js')

    def script(self, name, *args, stdin=None):
        """Run one of the skill's scripts.

        Parameters
        ----------
        name : str
            The script.
        *args : str
            Its command line.
        stdin : str, optional
            What it reads.

        Returns
        -------
        subprocess.CompletedProcess
            What it printed and its exit code.
        """
        import subprocess
        return subprocess.run([sys.executable, tool(name), *args], input=stdin, capture_output=True, text=True, encoding='utf-8')

    def git(self, folder, *args):
        """Run git.

        Parameters
        ----------
        folder : str
            Where.
        *args : str
            The command.

        Returns
        -------
        str
            What it printed.
        """
        return run('git', '-C', folder, '-c', 'user.name=t', '-c', 'user.email=t@example.com', *args).stdout

    def commit(self, folder):
        """Commit everything in a folder.

        Parameters
        ----------
        folder : str
            The repo.
        """
        self.git(folder, 'add', '-A')
        self.git(folder, 'commit', '-qm', 'Change')

    def break_it(self):
        """Commit the change that the boards show: createOrder passes its errors on."""
        run('bash', os.path.join(ROOT, 'evals', '_fixture', 'catch-order-errors.sh'), cwd=self.tmp)

    def hook(self, **call):
        """Do what Claude Code does after a command.

        Parameters
        ----------
        **call : object
            What differs from ``git commit`` in the app.

        Returns
        -------
        subprocess.CompletedProcess
            What the hook printed.
        """
        call = {'hook_event_name': 'PostToolUse', 'cwd': self.app, 'tool_input': {'command': 'cd server && git commit -qm x'}, **call}
        return self.script('keep_current.py', '--hook', stdin=json.dumps(call))

    def behind(self):
        """List what is behind.

        Returns
        -------
        dict
            The statements, by id.
        """
        return {s['id']: s for s in ledger.load(self.guide)['statements'] if s.get('behind')}

    def test_a_commit_fixes_what_moved_and_marks_what_changed(self):
        before = {s: read(os.path.join(self.guide, 'sections', s)) for s in os.listdir(os.path.join(self.guide, 'sections'))}
        self.break_it()
        head = self.git(self.app, 'rev-parse', 'HEAD').strip()
        said = json.loads(self.hook().stdout)['hookSpecificOutput']['additionalContext']
        self.assertRegex(said, r'\d+ sources moved and fixed\. \d+ statements to read again')
        self.assertIn('server/routes/orders.js:14', read(os.path.join(self.guide, 'sections', 'express-recipes.html')))
        def words(text):  # numpydoc ignore=GL08
            return re.sub(r'\.js:[\d,-]+', '', text)
        for name, text in before.items():
            self.assertEqual(words(read(os.path.join(self.guide, 'sections', name))), words(text), 'the script changed wording')
        page = read(os.path.join(self.guide, 'shopfront-guide.html'))
        marked = set(re.findall(r'data-st="([^"]+)" data-behind=|data-behind="\w+" data-st="([^"]+)"', page))
        self.assertEqual({a or b for a, b in marked}, set(self.behind()))
        self.assertIn('class="behind-pill"', page)
        self.assertEqual(ledger.load(self.guide)['commit'], head)
        self.assertEqual(self.git(self.app, 'status', '--porcelain'), '')
        self.assertEqual(self.git(self.guide, 'status', '--porcelain'), '')
        self.assertIn('Engram-By: script', self.git(self.guide, 'log', '-1', '--format=%B'))
        self.assertEqual(self.hook().stdout, '')        # the same commit again: nothing to say

    def test_lines_that_come_back_are_true_again(self):
        was = read(self.orders)
        self.break_it()
        self.hook()
        self.assertTrue(self.behind())
        write(self.orders, was)
        self.commit(self.app)
        self.hook()
        self.assertEqual(self.behind(), {})
        self.assertNotIn('data-behind=', read(os.path.join(self.guide, 'shopfront-guide.html')))
        self.assertIn('Matches the code', read(os.path.join(self.guide, 'shopfront-guide.html')))

    def test_settings_that_change_twice_in_a_second_are_read_again(self):
        path = os.path.join(self.guide, 'guide_config.py')
        text, first, second = read(path), 'a' * 40, 'b' * 40
        write(path, f"{text}\nSOURCE_COMMIT = '{first}'\n")
        py_compile.compile(path)
        then = os.stat(path).st_mtime
        write(path, f"{text}\nSOURCE_COMMIT = '{second}'\n")
        os.utime(path, (then, then))
        self.assertEqual(settings(self.guide).SOURCE_COMMIT, second)

    def test_the_hook_leaves_alone_what_it_should(self):
        self.break_it()
        for call in ({'tool_input': {'command': 'git status'}}, {'tool_input': {'command': 'git checkout main'}}, {'tool_input': {}}, {'cwd': self.tmp}):
            self.assertEqual((self.hook(**call).stdout, self.hook(**call).returncode), ('', 0))
        self.git(self.guide, 'config', '--unset', 'engram.check')
        self.assertEqual(self.hook().stdout, '')
        self.git(self.guide, 'config', 'engram.check', 'true')
        write(os.path.join(self.guide, 'progress.json'), '{"stage": "writing"}')
        self.assertEqual(self.hook().stdout, '')
        os.remove(os.path.join(self.guide, 'progress.json'))
        write(os.path.join(self.guide, 'statements.json'), 'not json')
        self.assertEqual((self.hook().stdout, self.hook().returncode), ('', 0))
        self.assertEqual(self.script('keep_current.py', '--hook', stdin='').returncode, 0)

    def test_someone_elses_changes_in_the_guide_are_not_committed(self):
        write(os.path.join(self.guide, 'PROGRESS.md'), 'mine')
        self.break_it()
        self.hook()
        self.assertTrue(self.behind())
        self.assertIn('PROGRESS.md', self.git(self.guide, 'status', '--porcelain'))

    def test_a_session_on_another_branch_does_not_move_the_guide(self):
        self.break_it()
        self.hook()
        at = ledger.load(self.guide)['commit']
        self.git(self.app, 'checkout', '-q', '-b', 'other', 'HEAD~1')
        self.assertEqual(self.hook(hook_event_name='SessionStart').stdout, '')
        self.assertEqual(ledger.load(self.guide)['commit'], at)

    def test_new_wording_waits_for_a_second_reader_and_a_yes(self):
        self.break_it()
        self.hook()
        def update(*args, stdin=None):  # numpydoc ignore=GL08
            return self.script('update.py', self.guide, *args, stdin=stdin)
        listing = update().stdout
        self.assertIn('+    10      next(err);', listing)
        which = next(i for i, s in self.behind().items() if s['text'].startswith('A failed query crashes'))
        self.assertIn('is not in the repo', update('draft', which, '-', stdin='<li data-src="gone.js:4">No.</li>').stderr)
        self.assertIn('one whole <li>', update('draft', which, '-', stdin='<p data-src="server/index.js:4">No.</p>').stderr)
        self.assertIn('no source', update('draft', which, '-', stdin='<li>No.</li>').stderr)
        self.assertEqual(update('draft', which, '-', stdin=GOTCHA).returncode, 0)
        self.assertIn('This isn’t true any more', read(os.path.join(self.guide, 'shopfront-guide.html')))
        self.assertIn('No second reader', update('apply', which).stderr)
        update('agreed', which)
        self.assertIn('Nobody has seen', update('apply', which).stderr)
        self.assertIn('Nobody said to stop asking', update('apply', '--by-rule').stderr)
        shown = update('show').stdout
        self.assertRegex(shown, r'Before · \w{7}\n    A failed query crashes[^¶]+After · server/routes/orders.js:6-11\n    A failed insert answers 500')
        self.assertNotIn('A failed insert', read(os.path.join(self.guide, 'sections', 'express-conventions.html')))
        self.assertEqual(update('apply').returncode, 0)
        section = read(os.path.join(self.guide, 'sections', 'express-conventions.html'))
        self.assertIn(GOTCHA, section)
        self.assertNotIn('A failed query crashes', section)
        self.assertNotIn(which, self.behind())
        self.assertIn('Engram-By: person', self.git(self.guide, 'log', '-1', '--format=%B'))
        self.assertIn('server/routes/orders.js:4-12" data-mark="5"><code>async function createOrder(req, res, next)', read(os.path.join(self.guide, 'sections', 'express-walkthrough.html')))

    def test_what_is_still_true_gets_its_new_lines(self):
        self.break_it()
        self.hook()
        rows = self.behind()
        box = next(i for i, s in rows.items() if s['kind'] == 'box' and s['text'].startswith('createOrder'))
        row = next(i for i, s in rows.items() if s['section'] == 'features')
        r = self.script('update.py', self.guide, 'true', box, row)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("'orders.js:4-12'], ", read(os.path.join(self.guide, 'diagrams.py')))
        self.assertIn('server/routes/orders.js:4-13', read(os.path.join(self.guide, 'sections', 'features.html')))
        self.assertFalse({box, row} & set(self.behind()))
        absent = next(i for i, s in rows.items() if s.get('absent'))
        self.assertIn('say what it rests on now', self.script('update.py', self.guide, 'true', absent).stderr)

    def test_sections_stay_checked_through_a_whole_update(self):
        self.script('progress.py', self.guide, 'adopt')
        self.script('progress.py', self.guide, 'checked', 'features')
        path = os.path.join(self.guide, 'progress.json')
        write(path, json.dumps(dict(json.loads(read(path)), stage='ready')))
        self.commit(self.guide)
        self.break_it()
        self.hook()
        self.script('update.py', self.guide, 'true', next(i for i, s in self.behind().items() if s['section'] == 'features'))
        self.script('update.py', self.guide, 'show')
        self.script('update.py', self.guide, 'apply')
        self.assertIn('orders.js:4-12', read(os.path.join(self.guide, 'sections', 'express-walkthrough.html')))
        said = self.script('progress.py', self.guide, 'receipt').stdout
        self.assertNotIn('not checked since', said)
        self.assertNotIn('no source', said)

    def test_a_draft_is_read_again_when_the_code_moves_on(self):
        self.break_it()
        self.hook()
        which = next(i for i, s in self.behind().items() if s['text'].startswith('A failed query crashes'))
        self.script('update.py', self.guide, 'draft', which, '-', stdin=GOTCHA)
        self.script('update.py', self.guide, 'agreed', which)
        write(self.orders, read(self.orders).replace('next(err);', 'next();'))
        self.commit(self.app)
        self.hook()
        self.script('update.py', self.guide, 'show')
        self.assertIn('No second reader', self.script('update.py', self.guide, 'apply', which).stderr)


class ReplayTest(TempDirCase):
    """Many small edits, judged by code that shares nothing with the check."""

    def test_nothing_that_broke_is_missed(self):
        rng, git = random.Random(3), ['git', '-C', self.app, '-c', 'user.name=t', '-c', 'user.email=t@example.com']
        files = [p for p in run(*git, 'ls-files').stdout.split() if p.endswith(('.js', '.jsx', '.json', '.yml'))]
        for i in range(6):
            for path in rng.sample(files, 3):
                full = os.path.join(self.app, path)
                lines = read(full).split('\n')
                at = rng.randrange(len(lines))
                rng.choice([lambda: lines.insert(at, f'// {i}'), lambda: lines.insert(at, lines[at]), lambda: lines.pop(at),
                            lambda: lines.__setitem__(at, lines[at] + ' //'), lambda: lines.insert(0, lines.pop(at))])()
                write(full, '\n'.join(lines))
            if i == 3:
                run(*git, 'mv', 'server/db.js', 'server/pool.js')
                files[files.index('server/db.js')] = 'server/pool.js'
            run(*git, 'add', '-A')
            run(*git, 'commit', '-qm', str(i))
        got = replay.replay(self.app, 6)
        self.assertEqual(got['missed'], 0)
        self.assertGreater(min(got['moved'], got['behind']), 20)

    def test_the_judge_notices_a_guide_that_was_not_checked(self):
        guide = os.path.join(self.tmp, 'g')
        first = run('git', '-C', self.app, 'rev-parse', 'HEAD').stdout.strip()
        truth = replay.write_guide(guide, self.app, first, random.Random(1))
        write(os.path.join(self.app, 'server', 'index.js'), 'gone\n')
        run('git', '-C', self.app, '-c', 'user.name=t', '-c', 'user.email=t@example.com', 'commit', '-qam', 'x')
        self.assertTrue(replay.judge(guide, self.app, 'HEAD', truth)[0])
