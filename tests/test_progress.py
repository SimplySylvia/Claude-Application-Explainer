"""Where a guide stands: the first look at a repo, quoted code, and what counts as written, checked and finished."""
import hashlib, json, os, shutil, sys, tempfile

from helpers import ROOT, TempDirCase, read, run, tool, write


class ProgressTest(TempDirCase):
    """Follows the demo guide from its outline to its receipt."""

    def setUp(self):
        super().setUp()
        self.assertEqual(self.scaffold('Shopfront', '--no-hub').returncode, 0)
        self.guide = os.path.join(self.tmp, 'shopfront-guide')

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

    def progress(self, *args):
        """Run progress.py on the guide.

        Parameters
        ----------
        *args : str
            The step and its words.

        Returns
        -------
        tuple
            The exit code, what it printed, and the status file.
        """
        r = self.script('progress.py', self.guide, *args)
        self.assertEqual(r.stderr, '')
        return r.returncode, r.stdout, json.loads(read(os.path.join(self.guide, 'qa', 'status.json')))

    def finish(self):
        """Put the demo's finished sections in the guide, build it, and record a page test for what was built."""
        shutil.copytree(os.path.join(ROOT, 'docs', 'demo', 'source'), self.guide, dirs_exist_ok=True)
        self.assertEqual(self.script('ledger.py', self.guide).returncode, 0)
        self.assertEqual(self.build(self.guide, '--no-hub').returncode, 0)
        page = hashlib.sha256(read(os.path.join(self.guide, 'shopfront-guide.html')).encode()).hexdigest()[:12]
        write(os.path.join(self.guide, 'qa', 'qa.json'),
              json.dumps({'shopfront-guide.html': {'page': page, 'passed': True, 'checks': ['dark', 'light']}}))

    def ids(self):
        """List the guide's sections.

        Returns
        -------
        list of str
            Their ids.
        """
        return [s['id'] for p in self.progress()[2]['parts'] for s in p['sections']]

    def test_first_look_proposes_a_scope_and_names_its_status_file(self):
        out = self.script('scan_repo.py', self.app).stdout
        self.assertIn('Express 4', out)
        self.assertIn('PostgreSQL', out)
        path = out.split('explainer-status: ')[1].split('\n')[0]
        self.addCleanup(shutil.rmtree, os.path.dirname(path), True)
        self.assertEqual(json.loads(read(path))['stage'], 'scope')
        self.assertEqual(run('git', 'status', '--porcelain', cwd=self.app).stdout, '')

    def test_first_look_says_when_the_project_is_over(self):
        for line, said in (('> ### ⚠️ DEPRECATED: Shopfront is No Longer Supported', True), ('**This project is no longer maintained.**', True),
                           ('This repository has been archived.', True), ('Node 16 is no longer supported.', False),
                           ('Deprecated routes still answer until March.', False), ('A shop front.', False)):
            with self.subTest(line=line):
                write(os.path.join(self.app, 'README.md'), f'# Shopfront\n\n{line}\n')
                out = self.script('scan_repo.py', self.app).stdout
                self.addCleanup(shutil.rmtree, os.path.dirname(out.split('explainer-status: ')[1].split('\n')[0]), True)
                self.assertEqual('README says' in out, said, out)

    def look(self, files):
        """Take a first look at a repo made of the given files.

        Parameters
        ----------
        files : dict
            Each file's text by its path. A dict is written as JSON.

        Returns
        -------
        tuple
            What was found by label, and how many things there are to deploy.
        """
        repo = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, repo, True)
        for path, text in files.items():
            os.makedirs(os.path.dirname(os.path.join(repo, path)), exist_ok=True)
            write(os.path.join(repo, path), text if isinstance(text, str) else json.dumps(text))
        run('git', 'init', '-q', cwd=repo)
        run('git', 'add', '-A', cwd=repo)
        path = self.script('scan_repo.py', repo).stdout.split('explainer-status: ')[1].split('\n')[0]
        self.addCleanup(shutil.rmtree, os.path.dirname(path), True)
        status = json.loads(read(path))
        return dict(status['found']), status['deploys']

    def test_first_look_names_the_database_behind_an_orm(self):
        schema = 'generator client {\n  provider = "prisma-client-js"\n}\n\ndatasource db {\n  // provider = "sqlite"\n  provider = "%s"\n}\n'
        orm = {'package.json': {'dependencies': {'@prisma/client': '5', 'ioredis': '5'}}}
        compose = 'services:\n  db:\n    image: %s\n'
        for files, said in (({'prisma/schema.prisma': schema % 'postgresql'}, 'PostgreSQL, Redis, Prisma'),
                            ({'prisma/schema.prisma': schema % 'mysql'}, 'MySQL, Redis, Prisma'),
                            ({'drizzle.config.ts': "export default {\n  dialect: 'sqlite',\n}\n"}, 'SQLite, Redis, Prisma'),
                            ({'docker-compose.yml': compose % 'postgres:15'}, 'PostgreSQL, Redis, Prisma'),
                            ({'compose.dev.yaml': compose % '"ghcr.io/acme/mariadb"'}, 'MariaDB, Redis, Prisma'),
                            ({'compose.yml': compose % 'acme/postgres-exporter:1'}, 'Redis, Prisma'),
                            ({'tests/docker-compose.yml': compose % 'mysql:8'}, 'Redis, Prisma')):
            with self.subTest(files=files):
                self.assertEqual(self.look({**orm, **files})[0]['Data'], said)

    def test_first_look_counts_what_runs(self):
        def scripts(*names, **more):  # numpydoc ignore=GL08
            return dict(scripts={n: 'node x.js' for n in names}, **more)
        site = scripts('dev', 'build', 'start', 'worker', 'dev:worker', 'build:worker', 'worker:dev')
        for files, count, said in (
                ({'package.json': site}, 2, 'npm start, npm run worker '),
                ({'package.json': scripts('start:worker', 'worker', 'email-worker')}, 2, 'npm run start:worker, npm run email-worker '),
                ({'package.json': scripts('build', 'test')}, 0, None),
                ({'package.json': dict(scripts=dict(start='tsdx watch'))}, 0, None),
                ({'package.json': scripts('start', workspaces=['apps/*']), 'apps/web/package.json': scripts('start'),
                  'examples/a/package.json': scripts('start')}, 1, 'npm start in apps/web '),
                # A file for deploying says it better than the scripts, but a site's host doesn't run the worker.
                ({'package.json': site, 'Dockerfile': 'FROM node\n'}, 1, None),
                ({'package.json': site, 'vercel.json': '{}'}, 2, 'npm run worker '),
                ({'package.json': site, 'Procfile': 'web: npm start\nworker: npm run worker\nrelease: npm run migrate\n'}, 2, None),
                ({'render.yaml': 'services:\n  - type: web\n    name: a\n  - type: worker\n    name: b\n'}, 2, None)):
            with self.subTest(files=files):
                found, deploys = self.look(files)
                self.assertEqual(deploys, count)
                self.assertEqual(found.get('Runs as', '').split('(')[0], said or '')

    def test_a_todo_in_quoted_code_is_the_apps_own(self):
        self.finish()
        path = os.path.join(self.guide, 'sections', 'features.html')
        clean = read(path)

        def state(block):  # numpydoc ignore=GL08
            write(path, clean.replace('</section>', block + '</section>'))
            return next(s['state'] for p in self.progress()[2]['parts'] for s in p['sections'] if s['id'] == 'features')
        code = '<pre class="code" data-lang="js" data-title="%s"><code>// TODO: test this</code></pre>'
        self.assertEqual(state(code % 'server/index.js:3'), 'written')
        for title in ('TODO/path.js:1-10', 'Example', 'From a fresh clone'):
            self.assertEqual(state(code % title), 'waiting', title)
        self.assertEqual(state(code % 'server/index.js:3' + '<p>TODO</p>'), 'waiting')
        self.assertEqual(state('<p data-src="TODO.md:1">The plans are in <code>TODO.md</code>.</p>'), 'written')
        self.assertEqual(state('<p data-src="TODO.md:1">TODO: say it.</p>'), 'waiting')

    def test_new_guide_is_an_outline_with_nothing_written(self):
        code, out, status = self.progress('outline')
        self.assertEqual((code, status['stage']), (0, 'outline'))
        self.assertIn('What is it? Who uses it?', out)
        self.assertEqual({s['state'] for p in status['parts'] for s in p['sections']}, {'waiting'})
        code, out, _ = self.progress('checked', 'overview')
        self.assertEqual(code, 1)
        self.assertIn('overview is not written yet', out)

    def test_an_edit_takes_the_check_away(self):
        self.finish()
        self.progress('writing')
        self.assertIn('4 written, 3 checked', self.progress('checked', 'overview', 'features', 'sitemap')[1])
        path = os.path.join(self.guide, 'sections', 'features.html')
        write(path, read(path).replace('</section>', '<p>One more.</p></section>'))
        self.assertIn('4 written, 2 checked', self.progress()[1])

    def test_receipt_waits_until_everything_holds(self):
        self.finish()
        code, out, status = self.progress('receipt')
        self.assertEqual((code, status['stage']), (1, 'outline'))
        self.assertIn('not checked since it was last changed: overview', out)
        self.progress('checked', *self.ids())
        self.progress('dropped', 'Orders are emailed', 'the README says so, no code does it')
        code, out, status = self.progress('receipt')
        self.assertEqual((code, status['stage']), (0, 'ready'), out)
        self.assertIn('checked by someone other than the writer', out)
        self.assertIn('“Orders are emailed” the README says so', out)
        self.assertTrue(out.rstrip().endswith('ask me anything about Shopfront'))

    def test_a_finished_guide_that_changed_says_what_to_do_again(self):
        self.finish()
        self.progress('checked', *self.ids())
        self.assertIn('✓ Guide ready', self.progress('receipt')[1])
        path = os.path.join(self.guide, 'sections', 'overview.html')
        write(path, read(path).replace('</section>', '<p data-src="README.md:1">One more.</p></section>'))
        page = os.path.join(self.guide, 'shopfront-guide.html')
        write(page, read(page) + '\n')
        out = self.progress()[1]
        self.assertNotIn('✓ Guide ready', out)
        self.assertIn('◆ Changed since it was finished', out)
        self.assertRegex(out, r'to check again: \S')
        self.assertIn('the page test has to run again', out)

    def test_receipt_needs_a_page_test_of_this_page(self):
        self.finish()
        self.progress('checked', *self.ids())
        page = os.path.join(self.guide, 'shopfront-guide.html')
        write(page, read(page) + '\n')
        code, out, _ = self.progress('receipt')
        self.assertEqual(code, 1)
        self.assertIn('qa_check.py has not passed on the page as it is built now', out)

    def test_receipt_needs_a_source_for_every_statement(self):
        self.finish()
        path = os.path.join(self.guide, 'sections', 'features.html')
        write(path, read(path).replace('</section>', '<p>Orders are always emailed.</p></section>'))
        self.progress('checked', *self.ids())
        code, out, _ = self.progress('receipt')
        self.assertEqual(code, 1)
        self.assertIn('1 statement with no source', out)
        self.assertIn('Orders are always emailed', out)
        self.assertIn('statements.json is older than the sections', out)

    def test_receipt_says_who_checked(self):
        self.finish()
        self.progress('adopt')
        self.progress('checked', '--by-writer', 'overview')
        code, out, _ = self.progress('receipt')
        self.assertEqual(code, 0, out)
        self.assertIn('1 checked by the writer, 19 unchanged since before checks were recorded', out)
        self.assertNotIn('someone other', out)

    def test_a_quote_that_differs_from_the_repo_is_reported(self):
        self.finish()
        self.assertEqual(self.script('quotes.py', self.guide).returncode, 0)
        path = os.path.join(self.app, 'server', 'routes', 'orders.js')
        write(path, read(path).replace('empty cart', 'no items'))
        self.assertEqual(self.script('quotes.py', self.guide).returncode, 0)    # it's the commit that counts
        run('git', '-c', 'user.name=t', '-c', 'user.email=t@example.com', 'commit', '-qam', 'Reword', cwd=self.app)
        config = os.path.join(self.guide, 'guide_config.py')
        write(config, read(config) + "\nSOURCE_COMMIT = ''\n")
        r = self.script('quotes.py', self.guide)
        self.assertEqual(r.returncode, 1)
        self.assertIn('orders.js', r.stdout)

    def test_a_name_with_quotes_keeps_the_outline_readable(self):
        self.assertEqual(self.scaffold('Shop', '--topic', 'The "new" API', '--no-hub').returncode, 0)
        folder = next(d for d in os.listdir(self.tmp) if d.startswith('shop-the'))
        self.assertIn('What is The "new" API?', json.loads(read(os.path.join(self.tmp, folder, 'outline.json')))['questions']['concept'])

    def test_a_deep_dive_adds_its_question(self):
        r = self.script('new_guide.py', '--app', 'Shopfront', '--topic', 'Vite', '--into', self.guide)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.progress('outline')[2]['parts'][-2]['questions'], ['What is Vite, and how does Shopfront use it?'])
