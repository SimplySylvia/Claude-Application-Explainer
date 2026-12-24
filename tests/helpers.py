"""Shared paths and helpers for the tests."""
import glob, os, shutil, subprocess, sys, tempfile, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILL = os.path.join(ROOT, 'skills', 'application-explainer')
SCRIPTS = os.path.join(SKILL, 'scripts')
ENGINE = os.path.join(SKILL, 'engine')
sys.path[:0] = [SCRIPTS, ENGINE]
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
    return subprocess.run(list(args), cwd=cwd, capture_output=True, text=True, check=check)


class TempDirCase(unittest.TestCase):
    """Gives each test a fresh temp dir containing the Shopfront fixture app at ./app."""

    def setUp(self):
        """Create the folder and the app."""
        self.tmp = tempfile.mkdtemp(prefix='ae-test-')
        self.addCleanup(shutil.rmtree, self.tmp, True)
        run('bash', FIXTURE, cwd=self.tmp)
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
