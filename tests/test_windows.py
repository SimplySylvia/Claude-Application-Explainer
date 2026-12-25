"""What Windows does differently, tried on every system: its older text encoding, and where its browsers are."""
import json
import os
import subprocess
import sys
import unittest
from unittest import mock

import helpers
from helpers import ROOT, SCRIPTS, GuideCase, read, tool

sys.path.insert(0, os.path.join(SCRIPTS, 'checks'))
import qa_check  # noqa: E402


class Encoding(GuideCase):
    """Runs the scripts with the encoding Windows gives them."""

    def test_no_script_or_build_fails_on_a_character_windows_does_not_have(self):
        env = dict(os.environ, PYTHONIOENCODING='cp1252', PYTHONUTF8='0')
        page = os.path.join(self.guide, 'sections', 'overview.html')
        helpers.write(page, read(page).replace('</section>', '<ul><li>Orders go ✗ → ✓ with no source.</li></ul></section>'))
        for command in ([tool('ledger.py'), self.guide, '--list'], [os.path.join(self.guide, 'build', 'build.py')], [tool('progress.py'), self.guide],
                        [tool('scan_repo.py'), 'app']):
            r = subprocess.run([sys.executable, *command], cwd=self.tmp, env=env, capture_output=True, encoding='utf-8')
            self.assertNotIn('Traceback', r.stderr, command)
            self.assertNotIn('\ufffd', r.stdout)

    def test_each_script_sets_its_encoding(self):
        for folder, _, names in os.walk(os.path.dirname(SCRIPTS)):
            for name in names:
                text = read(os.path.join(folder, name)) if name.endswith('.py') else ''
                if "__name__ == '__main__'" in text:
                    self.assertTrue("utf8()" in text or "reconfigure(encoding=" in text, os.path.join(folder, name))


class Hook(unittest.TestCase):
    """Reads the plugin's hooks."""

    def test_a_commit_in_bash_or_powershell_starts_the_check(self):
        entry, = json.loads(read(os.path.join(ROOT, 'hooks', 'hooks.json')))['hooks']['PostToolUse']
        self.assertEqual(entry['matcher'], 'Bash|PowerShell')
        self.assertEqual([h['if'] for h in entry['hooks']], ['Bash(git *)', 'PowerShell(git *)'])
        self.assertEqual(len({h['command'] for h in entry['hooks']}), 1)


class Browser(unittest.TestCase):
    """Looks for a browser as the page test does."""

    def test_it_says_which_browsers_will_do_when_there_is_none(self):
        with mock.patch.object(qa_check, 'CHROME_CANDIDATES', ['no-such-browser']), self.assertRaises(SystemExit) as stop:
            qa_check.chrome()
        self.assertIn('Edge', str(stop.exception))

    def test_it_looks_where_windows_keeps_chrome_and_edge(self):
        code = 'import qa_check; print("\\n".join(qa_check.CHROME_CANDIDATES))'
        env = dict(os.environ, PROGRAMFILES='C:/Program Files', PYTHONPATH=os.path.join(SCRIPTS, 'checks'))
        out = subprocess.run([sys.executable, '-c', code], env=env, capture_output=True, encoding='utf-8', check=True).stdout.replace('\\', '/')
        self.assertIn('C:/Program Files/Google/Chrome/Application/chrome.exe', out)
        self.assertIn('C:/Program Files/Microsoft/Edge/Application/msedge.exe', out)


if __name__ == '__main__':
    unittest.main()
