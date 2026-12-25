"""Shared paths and helpers for the tests."""
import glob, json, os, shutil, subprocess, sys, tempfile, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILL = os.path.join(ROOT, 'skills', 'application-explainer')
SCRIPTS = os.path.join(SKILL, 'scripts')
ENGINE = os.path.join(SKILL, 'engine')
sys.path[:0] = [SCRIPTS, ENGINE]
# By its path, since Windows would otherwise take the bash of its Linux subsystem before Git's.
BASH = shutil.which('bash')
FIXTURE = os.path.join(ROOT, 'evals', '_fixture', 'make-app.sh')


def tool(name):
    """Find one of the skill's scripts.

    Parameters
    ----------
    name : str
        Its file name, such as ``ledger.py``.

    Returns
    -------
    str
        Its path. Scripts are in folders by job.
    """
    return glob.glob(os.path.join(SCRIPTS, '*', name))[0]


def read(path):
    """Read a text file.

    Parameters
    ----------
    path : str
        The file.

    Returns
    -------
    str
        Its text.
    """
    with open(path, encoding='utf-8') as f:
        return f.read()


def write(path, text):
    """Write a text file.

    Parameters
    ----------
    path, text : str
        The file and what goes in it.
    """
    with open(path, 'w', encoding='utf-8') as f:
        f.write(text)


def run(*args, cwd=None, check=True):
    """Run a command.

    Parameters
    ----------
    *args : str
        The command.
    cwd : str, optional
        Where.
    check : bool, optional
        True to fail the test when the command fails.

    Returns
    -------
    subprocess.CompletedProcess
        What it printed and its exit code.
    """
    return subprocess.run(list(args), cwd=cwd, capture_output=True, encoding='utf-8', check=check)


class TempDirCase(unittest.TestCase):
    """Gives each test a fresh temp dir containing the Shopfront fixture app at ./app."""

    def setUp(self):
        """Create the folder and the app."""
        self.tmp = tempfile.mkdtemp(prefix='ae-test-')
        self.addCleanup(shutil.rmtree, self.tmp, True)
        run(BASH, FIXTURE, cwd=self.tmp)
        self.app = os.path.join(self.tmp, 'app')

    def scaffold(self, app='Shopfront', *extra):
        """Create a guide next to the app.

        Parameters
        ----------
        app : str, optional
            The app's name.
        *extra : str
            More of new_guide.py's command line.

        Returns
        -------
        subprocess.CompletedProcess
            What it printed and its exit code.
        """
        return run(sys.executable, tool('new_guide.py'), '--repo', self.app, '--app', app, *extra,
                   cwd=self.tmp, check=False)

    def build(self, guide, *extra):
        """Build a guide.

        Parameters
        ----------
        guide : str
            Its folder.
        *extra : str
            More of build.py's command line.

        Returns
        -------
        subprocess.CompletedProcess
            What it printed and its exit code.
        """
        return run(sys.executable, os.path.join(guide, 'build', 'build.py'), *extra, check=False)


class GuideCase(TempDirCase):
    """Gives each test the demo guide, finished, next to an app that can get commits."""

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
        run(BASH, os.path.join(ROOT, 'evals', '_fixture', 'catch-order-errors.sh'), cwd=self.tmp)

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
        return {s['id']: s for s in json.loads(read(os.path.join(self.guide, 'statements.json')))['statements'] if s.get('behind')}
