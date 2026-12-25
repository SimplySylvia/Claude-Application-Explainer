"""Every eval's fixture still runs, so a script that moves doesn't leave an eval without its folder."""
import os, subprocess, tempfile, unittest

from helpers import BASH, ROOT

EVALS = os.path.join(ROOT, 'evals')


class Fixtures(unittest.TestCase):
    """The folder each eval starts in, made in a folder of its own."""

    def test_every_fixture_runs(self):
        names = [n for n in sorted(os.listdir(EVALS)) if os.path.exists(os.path.join(EVALS, n, 'fixture.sh'))]
        self.assertTrue(names)
        for name in names:
            with self.subTest(name), tempfile.TemporaryDirectory() as folder:
                out = subprocess.run([BASH, os.path.join(EVALS, name, 'fixture.sh')], cwd=folder, capture_output=True, encoding='utf-8')
                self.assertEqual(out.returncode, 0, out.stdout + out.stderr)


if __name__ == '__main__':
    unittest.main()
