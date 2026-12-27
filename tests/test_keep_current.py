"""A guide after a commit: what a script fixes, what it marks, and how new wording gets in."""
import json, os, py_compile, random, re, shutil, sys, unittest

from helpers import GuideCase, ROOT, TempDirCase, read, run, tool, write

from upkeep import anchors, ledger, loose_ends, update  # noqa: E402
from upkeep.check_statements import fitted, key_of_line  # noqa: E402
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


class LineNameTest(unittest.TestCase):
    """What a line is known by when it moves."""

    def test_a_line_is_known_by_the_name_it_gives_a_value_to(self):
        for line, name in (('    "test:backend": "jest",', 'test:backend'), ("  'Content-Type': json,", 'Content-Type'), ('export const limit = 5;', 'limit'),
                           ('  "@scope/pkg": "^1.0.0"', '@scope/pkg'), ('PORT=3000', 'PORT'), ('if (a == b) {', 'if (a == b) {'), ('});', '')):
            self.assertEqual(key_of_line(line), name)


class GuessTest(unittest.TestCase):
    """Where the lines that took the place of some end."""

    def test_a_guess_does_not_run_on_into_the_next_function(self):
        have = ['def place(blob):', '    return folder() / OWN / blob', '', '', 'def forget():', '    for old in folder():', '        old.remove()', '']
        self.assertEqual(fitted(['    return folder() / blob'], have, 2, 7), 2)
        self.assertEqual(fitted(['    return folder() / blob'], have, 2, 2), 2)
        have = ['function add(a, b) {', '  return a + b + 1;', '}', '', 'function log(line) {', '  print(line);', '}']
        self.assertEqual(fitted(['function add(a, b) {', '  return a + b;', '}'], have, 1, 7), 3)
        self.assertEqual(fitted(['  return a + b;'], have, 2, 7), 3)

    def test_a_guess_keeps_what_was_added_to_the_code_itself(self):
        have = ['def stop(db):', '    save(db)', '', '    if db.old:', '        warn(db)', '    db.close()']
        self.assertEqual(fitted(['def stop(db):', '    save(db)'], have, 1, 6), 6)

    def test_a_guess_that_would_lose_the_old_code_is_left_alone(self):
        have = ['    close(db)', '', 'def start(db, name, place):', '    read(name, place)']
        self.assertEqual(fitted(['def start(db, name, place):', '    close(db)'], have, 1, 4), 4)

    def test_a_guess_goes_on_to_the_bracket_that_closes_it(self):
        have = ['TOOLS = tuple(', '    module.TOOL for module in (callers, impact, draw)', ')', 'OTHER = 1']
        self.assertEqual(fitted(['TOOLS = tuple(module.TOOL for module in (callers, impact))'], have, 1, 1), 3)
        self.assertEqual(fitted(['TOOLS = tuple('], have, 1, 1), 1)      # the old lines stopped in the middle too
        self.assertEqual(fitted(['x = 1'], ['x = (1', '', 'y = 2'], 1, 1), 1)


class HeadingTest(unittest.TestCase):
    """Which headings to read again when what is under them gets new wording."""

    TEXT = """<h2>Background jobs</h2>
<p>Jobs run in Redis.</p>
<h3>1 · Two ways to stop</h3>
<ul><li>Close it.</li><li>Kill it.</li></ul>
<h3>When it fails</h3>
<table><tr class="group"><td>Never tried again</td></tr><tr><td>Mail is lost.</td></tr>
<tr class="group wide"><td>Tried twice</td></tr><tr><td>Orders wait.</td></tr></table>
<p>It logs the error.</p>
"""

    def over(self, before, after, becomes=1):
        """Give one statement new wording.

        Parameters
        ----------
        before, after : str
            The wording.
        becomes : int, optional
            How many statements it becomes.

        Returns
        -------
        list of tuple
            Each heading to read again, with its counts.
        """
        found = loose_ends.over(self.TEXT, 'jobs', [(self.TEXT.index(before), before, after, becomes)])
        return [(h['heading'], h['counts']) for h in found]

    def test_the_heading_right_above_a_change_is_listed(self):
        self.assertEqual(self.over('Mail is lost.', 'Mail is sent again.'), [('Never tried again', None)])
        self.assertEqual(self.over('It logs the error.', 'It mails the error.'), [('When it fails', None)])

    def test_a_title_is_listed_only_for_a_word_that_went(self):
        self.assertEqual(self.over('Jobs run in Redis.', 'Jobs run in Postgres.'), [])
        self.assertEqual(self.over('Jobs run in Redis.', 'Nothing runs in Redis.'), [('Background jobs', None)])

    def test_a_number_in_a_heading_is_checked_when_statements_come_or_go(self):
        self.assertEqual(self.over('Kill it.', 'Stop it.'), [('1 · Two ways to stop', None)])
        self.assertEqual(self.over('Kill it.', '', 0), [('1 · Two ways to stop', (2, 1))])


class KeepTest(GuideCase):
    """The demo guide, next to an app that gets commits."""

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

    def add(self, section, block):
        """Add something to the end of a section, and finish the guide again.

        Parameters
        ----------
        section : str
            The section's id.
        block : str
            Its HTML.
        """
        path = os.path.join(self.guide, 'sections', section + '.html')
        write(path, read(path).replace('</section>', block + '\n</section>'))
        self.assertEqual(self.script('ledger.py', self.guide).returncode, 0)
        self.commit(self.guide)

    def test_a_renamed_file_is_followed_and_what_named_its_folder_is_read_again(self):
        self.add('testing', '<h3>Orders: server/routes/orders.js</h3>\n'
                 '<p data-src="server/index.js:1" data-absent="zebra in client/ server/routes/orders.js">No stripes.</p>\n'
                 '<p data-src="server/routes/orders.js">All in <code>server/routes/</code>.</p>\n<p data-src="server/routes/orders.js">Orders.</p>')
        self.git(self.app, 'mv', 'server/routes/orders.js', 'server/orders.js')
        self.commit(self.app)
        self.hook()
        text = read(os.path.join(self.guide, 'sections', 'testing.html'))
        self.assertIn('data-absent="zebra in client/ server/orders.js"', text)
        self.assertIn('<p data-src="server/orders.js">Orders.</p>', text)
        late = [s['text'] for s in self.behind().values() if s['section'] == 'testing']
        self.assertIn('All in server/routes/.', late)
        self.assertFalse({'Orders.', 'No stripes.'} & set(late), late)
        self.assertRegex(self.script('update.py', self.guide).stdout, r'sections/testing\.html:\d+ names server/routes/orders\.js')
        # The search is a real one in the new file, and a file that is gone can't pass it.
        write(os.path.join(self.app, 'server', 'orders.js'), read(os.path.join(self.app, 'server', 'orders.js')) + '// zebra\n')
        self.commit(self.app)
        self.hook()
        self.assertIn('No stripes.', [s['text'] for s in self.behind().values()])

    def test_code_that_moves_to_another_file_is_followed(self):
        block = ''.join(f'const step{n} = run({n});\n' for n in range(8))
        old, new = (os.path.join(self.app, 'server', name) for name in ('steps.js', 'later.js'))
        write(old, "const keep = 'the first line stays';\n" + block + "const limitOfOrders = 'thirty in a day';\n")
        self.commit(self.app)
        self.hook()
        self.add('testing', '<p data-src="server/steps.js:4-5">Two run.</p>\n<p data-src="server/steps.js:6">See <code>server/steps.js:6</code>.</p>\n'
                 '<p data-src="server/steps.js:4-5">All in <code>steps.js</code>.</p>\n<p data-src="server/steps.js:10">A limit.</p>\n'
                 '<pre class="code" data-lang="js" data-title="server/steps.js:7-8" data-mark="8"><code>const step5 = run(5);\nconst step6 = run(6);</code></pre>')
        write(old, "const keep = 'the first line stays';\n")
        write(new, '// Later\n\n' + block)
        write(os.path.join(self.app, 'server', 'other.js'), "// Not the same thing\nconst limitOfOrders = 'thirty in a day';\n")
        self.commit(self.app)
        self.hook()
        text = read(os.path.join(self.guide, 'sections', 'testing.html'))
        self.assertIn('<p data-src="server/later.js:5-6">Two run.</p>', text)
        self.assertIn('<p data-src="server/later.js:7">See <code>server/later.js:7</code>.</p>', text)
        self.assertIn('data-title="server/later.js:8-9" data-mark="9"', text)
        # What talks about the file itself is read again, and so is a line that another file has by chance.
        self.assertEqual({s['text'] for s in self.behind().values() if s['section'] == 'testing'}, {'All in steps.js.', 'A limit.'})
        out = self.script('update.py', self.guide).stdout
        self.assertIn('now server/later.js:5-6', out)
        self.assertIn('the same lines, in server/later.js now', out)

    def test_code_that_was_copied_is_not_followed(self):
        block = ''.join(f'const step{n} = run({n});\n' for n in range(8))
        write(os.path.join(self.app, 'server', 'steps.js'), block)
        self.commit(self.app)
        self.hook()
        self.add('testing', '<p data-src="server/steps.js:4-5">Two run.</p>')
        write(os.path.join(self.app, 'server', 'steps.js'), '// Split in two\n')
        for name in ('one.js', 'two.js'):
            write(os.path.join(self.app, 'server', name), f'// {name}\n' * 9 + block)
        self.commit(self.app)
        self.hook()
        self.assertIn('Two run.', [s['text'] for s in self.behind().values()])

    def test_code_that_changed_on_its_way_to_another_file_is_found(self):
        send = ['async function sendReceipt(order, mailer) {', '  const lines = order.items.map((item) => item.title);', "  const subject = `Receipt for order ${order.id}`;",
                '  await mailer.deliver(order.email, subject, lines);', '  return { sent: true, subject };', '}']
        old, new = (os.path.join(self.app, 'server', name) for name in ('receipts.js', 'mail.js'))
        write(old, "const keep = 'the first line stays';\n" + '\n'.join(send) + '\n')
        write(new, "const hello = 'another file';\n")
        self.commit(self.app)
        self.hook()
        self.add('testing', '<p data-src="server/receipts.js:2-7">A receipt is mailed.</p>\n<p data-src="server/receipts.js:1">It stays.</p>\n'
                 '<pre class="code" data-lang="js" data-title="server/receipts.js:4-6"><code>' + '\n'.join(send[2:5]) + '</code></pre>')
        os.remove(old)
        send[3:4] = ['  if (!order.email) return { sent: false };', '  await mailer.deliver(order.email, subject, lines, { retry: 2 });']
        write(new, "const hello = 'another file';\n\n" + '\n'.join(send) + '\n')
        self.commit(self.app)
        self.hook()
        late = {s['text']: i for i, s in self.behind().items() if s['section'] == 'testing'}
        out = self.script('update.py', self.guide).stdout
        self.assertIn('was server/receipts.js:2-7', out)
        self.assertIn('now server/mail.js:3-9\n', out)
        self.assertIn('  if (!order.email) return { sent: false };', out)
        self.assertRegex(out, r'was server/receipts\.js:1 at \w{7}, now gone')
        # The quote is copied from there, and someone has to look at it, because it isn't the same code.
        draft = json.loads(read(os.path.join(self.guide, 'update.json')))[late['server/receipts.js:4-6']]
        self.assertIn('data-title="server/mail.js:5-8"', draft['after'])
        self.assertFalse(draft['agreed'])
        self.assertEqual(self.script('update.py', self.guide, 'true', late['A receipt is mailed.']).returncode, 0)
        self.assertIn('<p data-src="server/mail.js:3-9">A receipt is mailed.</p>', read(os.path.join(self.guide, 'sections', 'testing.html')))

    def test_code_in_two_new_files_is_not_guessed(self):
        code = ''.join(f'const total{n} = price{n} * amount{n} + shipping;\n' for n in 'abcdefgh')
        old, one, two = (os.path.join(self.app, 'server', name) for name in ('sums.js', 'left.js', 'right.js'))
        write(old, code)
        self.commit(self.app)
        self.hook()
        self.add('testing', '<p data-src="server/sums.js:2-7">Six sums.</p>')
        write(old, '// Moved\n')
        write(one, code.replace('amountc', 'countc'))
        write(two, code.replace('amountd', 'countd'))
        self.commit(self.app)
        self.hook()
        self.assertRegex(self.script('update.py', self.guide).stdout, r'was server/sums\.js:2-7 at \w{7}, now server/sums\.js:1, which has little of the old code')

    def test_a_search_in_a_deleted_file_is_read_again(self):
        self.add('testing', '<p data-absent="zebra in server/auth.js">No stripes.</p>')
        os.remove(os.path.join(self.app, 'server', 'auth.js'))
        self.commit(self.app)
        self.hook()
        which = next(i for i, s in self.behind().items() if s['text'] == 'No stripes.')
        self.assertIn('searched server/auth.js for zebra, which is gone', self.script('update.py', self.guide).stdout)
        self.assertIn('with --absent', self.script('update.py', self.guide, 'true', which).stderr)
        self.assertEqual(self.script('update.py', self.guide, 'true', which, '--absent', 'zebra in server/').returncode, 0)
        self.assertNotIn(which, self.behind())

    def test_a_general_term_only_says_where_to_look(self):
        self.break_it()
        self.hook()
        late = ' '.join(s['text'] for s in self.behind().values() if s['section'] == 'glossary')
        self.assertIn('createOrder', late)          # it says what the code does
        self.add('glossary', '<table><tr><td><b>Order</b></td><td>What a shopper sends.</td><td><code>server/routes/orders.js</code></td></tr></table>')
        write(self.orders, read(self.orders) + '// more\n')
        self.commit(self.app)
        self.hook()
        self.assertNotIn('What a shopper sends', ' '.join(s['text'] for s in self.behind().values()))

    def test_a_problem_on_the_receipt_is_followed(self):
        self.break_it()
        told = self.hook().stdout
        self.assertIn('1 listed problem to look at again', told)
        self.assertIn('The code of a problem that the guide lists has changed', told)
        look = {p['what'][:12]: p for p in json.loads(read(os.path.join(self.guide, 'outline.json')))['look']}
        self.assertIn('changed', look['A failed dat'])
        self.assertEqual((look['An order tha'].get('changed'), look['An order tha']['where']), (None, 'server/routes/orders.js:14'))
        self.assertNotIn('changed', look['requireStaff'])
        self.assertIn('A failed database query stops', self.script('update.py', self.guide).stdout.split('Problems on the receipt')[1])
        self.assertEqual(self.git(self.guide, 'status', '--porcelain'), '')
        # It's told once, and a search of the whole repo is never one of something that is gone.
        self.assertNotIn('which is gone', self.script('update.py', self.guide).stdout)
        write(os.path.join(self.app, 'NOTES.md'), 'Another commit.\n')
        self.commit(self.app)
        self.assertNotIn('listed problem', self.hook().stdout)

    def test_true_takes_all_of_them_or_none_and_an_empty_draft_is_refused(self):
        self.add('testing', '<p data-src="server/routes/orders.js:4-8">Fine.</p>\n<p data-src="server/auth.js">Gone.</p>')
        self.break_it()
        os.remove(os.path.join(self.app, 'server', 'auth.js'))
        self.commit(self.app)
        self.hook()
        ids = {s['text']: i for i, s in self.behind().items() if s['section'] == 'testing'}
        def refused(*args, stdin=None):  # numpydoc ignore=GL08
            r = self.script('update.py', self.guide, *args, stdin=stdin)
            self.assertEqual((r.returncode, self.git(self.guide, 'status', '--porcelain')), (1, ''))
            return r.stderr
        self.assertIn('server/auth.js is gone', refused('true', ids['Fine.'], ids['Gone.']))
        self.assertIn('nope.js:1 is not in the repo', refused('true', ids['Gone.'], '--src', 'nope.js:1'))
        self.assertIn('use drop', refused('draft', ids['Fine.'], '-', stdin=' \n'))
        self.assertRegex(self.script('update.py', self.guide, 'true', ids['Fine.']).stdout, r'is still true, and rests on server/routes/orders\.js:4-\d+ now')

    def test_the_list_shows_what_changed_and_not_the_rest(self):
        write(os.path.join(self.app, 'server', 'notes.md'), '# one two\n# three\n' + ''.join(f'row {n}\n' for n in range(12)))
        self.commit(self.app)
        self.hook()
        self.add('testing', '<p data-src="server/notes.md:1-2">Wrapped.</p>\n<p data-src="server/routes/">Routes.</p>\n'
                 '<p data-src="server/notes.md:3-14">Long.</p>')
        write(os.path.join(self.app, 'server', 'notes.md'), '# one\n# two three\n' + ''.join('new\n' if n == 6 else f'row {n}\n' for n in range(12)))
        write(os.path.join(self.app, 'server', 'routes', 'returns.js'), '// new\n')
        self.commit(self.app)
        self.hook()
        out = self.script('update.py', self.guide).stdout
        blocks = {b.split('\n')[1].strip(): b for b in out.split('\n\n') if b.startswith('◆')}
        self.assertIn('only the spacing or the line breaks changed', blocks['Wrapped.'])
        self.assertIn('    + server/routes/returns.js\n', out)
        self.assertIn('-        row 6\n    +     9  new', blocks['Long.'])
        self.assertIn('row 5', blocks['Long.'])
        self.assertNotIn('row 0', blocks['Long.'])

    def test_a_list_too_long_to_print_goes_in_files(self):
        self.break_it()
        self.hook()
        ids, long = self.behind(), update.LONG
        self.addCleanup(setattr, update, 'LONG', long)
        update.LONG = 100
        out = '\n'.join(update.Update(self.guide).listing())
        self.assertIn('too much to print', out)
        folder = os.path.join(self.guide, 'qa', 'to-read')
        self.assertEqual({f[:-4] for f in os.listdir(folder)}, {s['section'] for s in ids.values()})
        text = ''.join(read(os.path.join(folder, f)) for f in os.listdir(folder))
        self.assertEqual([i for i in ids if i not in text], [])
        self.assertEqual(self.git(self.guide, 'status', '--porcelain'), '')
        update.LONG = long
        update.Update(self.guide).listing()
        self.assertFalse(os.path.exists(folder), 'an old list was left behind')

    def test_a_quote_that_would_grow_a_lot_is_pointed_out(self):
        self.break_it()
        path = self.orders
        rows = read(path).split('\n')
        write(path, '\n'.join(rows[:6] + [f'  step({n});' for n in range(40)] + rows[6:]))
        self.commit(self.app)
        self.hook()
        self.script('update.py', self.guide)
        self.assertRegex(self.script('update.py', self.guide, 'show').stdout, r'! The quote had \d+ lines and would have \d+\. Draft a shorter one')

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
        self.assertRegex(shown, r'Headings over this[^¶]+sections/express-conventions.html:17 “Gotchas” \(over 1 change\)')
        self.assertNotIn('A failed insert', read(os.path.join(self.guide, 'sections', 'express-conventions.html')))
        self.assertIn('“Gotchas” (over 1 change)', update('apply').stdout)
        self.assertEqual(update('show').stdout.count('Gotchas'), 0)
        section = read(os.path.join(self.guide, 'sections', 'express-conventions.html'))
        self.assertIn(GOTCHA, section)
        self.assertNotIn('A failed query crashes', section)
        self.assertNotIn(which, self.behind())
        self.assertIn('Engram-By: person', self.git(self.guide, 'log', '-1', '--format=%B'))
        self.assertIn('server/routes/orders.js:4-12" data-mark="5"><code>async function createOrder(req, res, next)', read(os.path.join(self.guide, 'sections', 'express-walkthrough.html')))

    def test_what_a_reader_found_wrong_stays_marked_until_it_is_reworded(self):
        which = next(s['id'] for s in json.loads(read(os.path.join(self.guide, 'statements.json')))['statements'] if s['text'].startswith('The admin endpoint is a stub'))
        self.assertIn('not a statement of this guide', self.script('update.py', self.guide, 'wrong', which, 'testing.000000').stderr)
        self.assertEqual(self.behind(), {})
        self.script('update.py', self.guide, 'wrong', which)
        self.assertIn('Someone found that while reading', read(os.path.join(self.guide, 'shopfront-guide.html')))
        self.break_it()
        self.hook()
        self.assertTrue(self.behind()[which]['behind']['found'])
        self.script('update.py', self.guide, 'true', which)
        self.assertNotIn(which, self.behind())

    def test_what_is_still_true_gets_its_new_lines(self):
        self.break_it()
        self.hook()
        rows = self.behind()
        box = next(i for i, s in rows.items() if s['kind'] == 'box' and s['text'].startswith('createOrder'))
        row = next(i for i, s in rows.items() if s['section'] == 'features')
        said = self.script('update.py', self.guide, 'true', box, '--src', 'server/routes/orders.js:4-12').stderr
        self.assertIn(f'draft the same words with it: update.py <guide> draft {box} - --src', said)
        r = self.script('update.py', self.guide, 'true', box, row)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("'orders.js:4-12'], ", read(os.path.join(self.guide, 'diagrams.py')))
        self.assertIn('server/routes/orders.js:4-13', read(os.path.join(self.guide, 'sections', 'features.html')))
        self.assertFalse({box, row} & set(self.behind()))
        absent = next(i for i, s in rows.items() if s.get('absent'))
        self.assertIn('say what it rests on now', self.script('update.py', self.guide, 'true', absent).stderr)

    def test_true_does_not_guess_lines_that_are_about_something_else(self):
        path = os.path.join(self.app, 'server', 'cart.js')
        total = 'function cartTotal(items, discount) {\n  const sum = items.reduce(addPrice, 0);\n  return sum - discount;\n}\n'
        spare = ''.join(f'const spare{n} = {n};\n' for n in range(6))
        write(path, 'const first = 1;\n' + total + spare + 'function emptyCart(user) {\n  return database.remove(user.cart);\n}\n')
        self.commit(self.app)
        self.hook()
        self.add('testing', '<p data-src="server/cart.js:2-5">A total.</p>\n<p data-src="server/cart.js:12-14">An empty cart.</p>\n'
                 '<pre class="code" data-lang="js" data-title="server/cart.js:13"><code>return database.remove(user.cart);</code></pre>')
        # The total went further down and changed on the way. Emptying is gone, and logging took its place.
        write(path, 'const first = 1;\n' + spare + 'function log(line) {\n  console.info(new Date(), line);\n}\n' + total.replace('discount;', 'discount - voucher;'))
        self.commit(self.app)
        self.hook()
        late = {s['text']: i for i, s in self.behind().items() if s['section'] == 'testing'}
        out = self.script('update.py', self.guide).stdout
        self.assertIn('was server/cart.js:2-5', out)
        self.assertIn('now server/cart.js:11-14', out)
        self.assertIn('which has little of the old code', out)
        refused = self.script('update.py', self.guide, 'true', late['An empty cart.'])
        self.assertRegex(refused.stderr, r'server/cart\.js:12-14 went to \S+, but that has little of the old code')
        self.assertIn('Draft the whole <pre>', self.script('update.py', self.guide, 'true', late['server/cart.js:13']).stderr)
        self.assertEqual(self.script('update.py', self.guide, 'true', late['A total.']).returncode, 0)
        self.assertEqual(self.script('update.py', self.guide, 'true', late['An empty cart.'], '--src', 'server/cart.js:8-10').returncode, 0)
        text = read(os.path.join(self.guide, 'sections', 'testing.html'))
        self.assertIn('<p data-src="server/cart.js:11-14">A total.</p>', text)
        self.assertIn('<p data-src="server/cart.js:8-10">An empty cart.</p>', text)

    def test_true_takes_the_lines_of_the_code_and_not_those_after_it(self):
        path = os.path.join(self.app, 'tools.py')
        write(path, 'import os\n\nTOOLS = tuple([callers, impact])\n\n\ndef place(blob):\n    return os.path.join(blob, "facts")\n')
        self.commit(self.app)
        self.hook()
        self.add('testing', '<p data-src="tools.py:3">Some tools.</p>\n<p data-src="tools.py:7">A place.</p>')
        write(path, 'import os\n\nTOOLS = tuple([\n    callers,\n    impact, draw,\n])\n\n\ndef place(blob):\n    return os.path.join(blob, OWN, "facts")\n'
              '\n\ndef forget(folder):\n    for old in folder:\n        os.remove(old)\n')
        self.commit(self.app)
        self.hook()
        late = [i for i, s in self.behind().items() if s['section'] == 'testing']
        self.assertIn('impact, draw,', self.script('update.py', self.guide).stdout)
        self.assertEqual(self.script('update.py', self.guide, 'true', *late).returncode, 0)
        text = read(os.path.join(self.guide, 'sections', 'testing.html'))
        self.assertIn('<p data-src="tools.py:3-6">Some tools.</p>', text)
        self.assertIn('<p data-src="tools.py:10">A place.</p>', text)

    def test_a_source_that_keeps_changing_for_nothing_is_asked_to_be_smaller(self):
        path = os.path.join(self.app, 'tools.py')
        def edit(limit):  # numpydoc ignore=GL08
            write(path, f'def ask(limit={limit}):\n    """Ask the map."""\n    return limit\n')
            self.commit(self.app)
            self.hook()
            return self.script('update.py', self.guide).stdout
        edit(1)
        self.add('testing', '<p data-src="tools.py:1-3">It asks the map.</p>')
        self.assertNotIn('changed before', edit(2))
        which = next(i for i, s in self.behind().items() if s['section'] == 'testing')
        self.script('update.py', self.guide, 'true', which)
        self.assertIn('! tools.py:1-3 changed before, and this stayed true (1 time). If it\'s still true', edit(3))
        self.script('update.py', self.guide, 'true', which)
        self.assertIn('(2 times). If', edit(4))
        self.script('update.py', self.guide, 'true', which, '--src', 'tools.py:2-3')
        self.assertNotIn(which, edit(5))
        self.assertEqual(json.loads(read(os.path.join(self.guide, 'progress.json')))['stayed'], {})

    def test_a_statement_that_counts_keeps_the_lines_around_what_it_counts(self):
        path = os.path.join(self.app, 'web.py')
        def edit(limit, *routes):  # numpydoc ignore=GL08
            write(path, f'app = make(limit={limit})\n\n# routes\n' + ''.join(f'app.use({r})\n' for r in routes) + 'app.listen()\n')
            self.commit(self.app)
            self.hook()
            return self.script('update.py', self.guide).stdout
        edit(1, 'a', 'b')
        self.add('testing', '<p data-src="web.py">Two routes.</p>')
        edit(2, 'a', 'b')
        which = next(i for i, s in self.behind().items() if s['section'] == 'testing')
        self.script('update.py', self.guide, 'true', which)
        self.assertIn('It says “Two”, so something added can make it false too', edit(3, 'a', 'b'))
        self.assertIn('check that one more', self.script('update.py', self.guide, 'true', which, '--src', 'web.py:3-6').stdout)
        edit(4, 'a', 'b')
        self.assertNotIn(which, self.behind())
        edit(4, 'a', 'b', 'c')
        self.assertIn(which, self.behind())

    def test_true_does_not_lose_the_line_that_matters(self):
        path = os.path.join(self.app, 'web.json')
        rows = [f'  "{name}": "^{n}.1.0",\n' for n, name in enumerate(('axios', 'bull', 'lodash', 'next', 'pino', 'react', 'redis', 'zod'), 1)]
        write(path, '{\n' + ''.join(rows) + '  "last": "1"\n}\n')
        self.commit(self.app)
        self.hook()
        self.add('testing', '<p data-src="web.json:3-8">The app is built with Next.js.</p>\n<p data-src="web.json:3-8">Six libraries.</p>\n'
                 '<p data-src="web.json:5">One line.</p>')
        # A new group takes the place of the old one, and next goes to the end of the file.
        write(path, '{\n' + ''.join(rows[:3]) + '  "newer": "2",\n' + ''.join(rows[4:]) + '  "last": "1",\n  "next": "^5.0.0"\n}\n')
        self.commit(self.app)
        self.hook()
        late = {s['text']: i for i, s in self.behind().items() if s['section'] == 'testing'}
        self.assertIn('leaves out what is on line 11 now', self.script('update.py', self.guide).stdout)
        self.assertIn('leaves out what is on line 11 now', self.script('update.py', self.guide, 'true', late['The app is built with Next.js.']).stderr)
        self.assertEqual(self.script('update.py', self.guide, 'true', late['Six libraries.'], late['One line.']).returncode, 0)
        text = read(os.path.join(self.guide, 'sections', 'testing.html'))
        self.assertIn('<p data-src="web.json:11">One line.</p>', text)
        self.assertIn('<p data-src="web.json:3-8">Six libraries.</p>', text)
        # Lines that turn out to be the wrong ones can be corrected afterwards.
        settled = next(s['id'] for s in json.loads(read(os.path.join(self.guide, 'statements.json')))['statements'] if s['text'] == 'Six libraries.')
        self.assertIn('is not in the repo', self.script('update.py', self.guide, 'true', settled, '--src', 'web.json:90').stderr)
        self.assertIn('rests on web.json:2-9 now', self.script('update.py', self.guide, 'true', settled, '--src', 'web.json:2-9').stdout)
        out = self.script('update.py', self.guide, 'true', settled, '--src', 'web.json:2-9; server/db.js').stdout
        self.assertNotIn('no longer rests', out)
        out = self.script('update.py', self.guide, 'true', settled, '--src', 'web.json:2-9').stdout
        self.assertIn('It no longer rests on server/db.js', out)
        self.assertIn('<p data-src="web.json:2-9">Six libraries.</p>', read(os.path.join(self.guide, 'sections', 'testing.html')))
        self.assertEqual(self.git(self.guide, 'status', '--porcelain'), '')

    def test_other_line_endings_are_not_someone_elses_changes(self):
        self.git(self.guide, 'config', 'core.autocrlf', 'true')
        path = os.path.join(self.guide, 'outline.json')
        os.remove(path)
        self.git(self.guide, 'checkout', '--', 'outline.json')
        with open(path, 'rb') as f:
            self.assertIn(b'\r\n', f.read())
        text = read(path)
        # Git compares a file's text when it was written at the same moment as the index, and only its size later on.
        os.utime(path, (1_700_000_000, 1_700_000_000))
        self.git(self.guide, 'status')
        with open(path, 'w', encoding='utf-8', newline='\n') as f:      # as the scripts write
            f.write(text)
        self.assertIn('outline.json', self.git(self.guide, 'status', '--porcelain'))
        self.break_it()
        self.hook()
        self.assertIn('Follow the code to', self.git(self.guide, 'log', '-1', '--format=%s'))

    def read_again(self, *args):
        """Say that a statement someone once ran is still true, after its code changed.

        Parameters
        ----------
        *args : str
            More for ``update.py true``.

        Returns
        -------
        str
            Its section afterwards.
        """
        path = os.path.join(self.guide, 'sections', 'features.html')
        write(path, read(path).replace('data-src="server/routes/orders.js:4-9"', 'data-src="server/routes/orders.js:4-9" data-ran="Sent an empty cart, 14 Dec 2026: refused"'))
        self.script('ledger.py', self.guide)
        self.commit(self.guide)
        self.break_it()
        self.hook()
        row = next(i for i, s in self.behind().items() if s.get('ran'))
        self.assertEqual(self.script('update.py', self.guide, 'true', row, *args).returncode, 0)
        return read(path)

    def test_an_earlier_run_comes_off_when_its_code_changed(self):
        self.assertNotIn('data-ran', self.read_again())

    def test_a_new_run_takes_the_place_of_the_old_one(self):
        text = self.read_again('--ran', 'Sent again, 15 Dec 2026: refused')
        self.assertEqual(re.findall('data-ran="([^"]*)"', text), ['Sent again, 15 Dec 2026: refused'])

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
