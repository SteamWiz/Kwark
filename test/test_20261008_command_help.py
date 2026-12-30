import os
import tempfile
import unittest
from unittest.mock import Mock, patch

from wizlib.test_case import WizLibTestCase

from kwark import KwarkApp
from kwark.command import KwarkCommand


class TestCommandHelp(WizLibTestCase):
    """Every command's --help works through KwarkApp.start, as the CLI runs
    it, and missing required inputs give a clear error or a prompt (issues
    #24, #39)"""

    def setUp(self):
        super().setUp()  # No person at the terminal unless patched
        self._tmp = tempfile.TemporaryDirectory()
        self.config = os.path.join(self._tmp.name, 'kwark.yml')
        with open(self.config, 'w') as f:
            f.write('kwark: {}\n')

    def tearDown(self):
        self._tmp.cleanup()
        super().tearDown()

    def _start(self, *args, text=''):
        """Run through KwarkApp.start; return the exit code (None if it
        didn't exit), stdout and stderr"""
        code = None
        with \
                patch.dict(os.environ, {'KWARK_CONFIG': self.config}), \
                patch('sys.stdin.isatty', return_value=True), \
                self.patch_stream(text), \
                self.patchout() as out, \
                self.patcherr() as err:
            try:
                KwarkApp.start(*args)
            except SystemExit as exit:
                code = exit.code
        return code, out.getvalue(), err.getvalue()

    def _names(self):
        KwarkApp.initialize()
        return [c.name for c in KwarkCommand.family_members('name')]

    def test_all_commands_present(self):
        names = self._names()
        for name in ['extract', 'chat', 'journal']:
            self.assertIn(name, names)

    def test_transcribe_command_removed(self):
        # The CLI command moved to 'filez4eva transcribe' (issue #26); the
        # kwark.ai.transcribe library function remains
        self.assertNotIn('transcribe', self._names())

    def test_help_for_every_command(self):
        for name in self._names():
            for option in ['--help', '-h']:
                with self.subTest(command=name, option=option):
                    code, out, err = self._start(name, option)
                    self.assertIsNone(code)
                    self.assertIn(f"usage: kwark {name}", out)
                    self.assertNotIn('unrecognized arguments', out + err)
                    self.assertEqual('', err)

    def test_extract_help_shows_arguments(self):
        _, out, _ = self._start('extract', '--help')
        self.assertIn('--schema', out)
        self.assertIn('--instructions', out)

    def test_extract_missing_schema(self):
        # WizLib 5: with no person at the terminal, a missing required input
        # is reported on stderr with exit status 2 (it was status 1 with
        # Kwark's own '--schema/-S is required' error)
        m = Mock()
        with patch('kwark.ai.extract', m):
            code, out, err = self._start('extract', text='Some text')
        self.assertEqual(2, code)
        self.assertIn('missing schema: Schema file', err)
        self.assertNotIn('unrecognized arguments', err)
        self.assertEqual('', out)
        m.assert_not_called()

    def test_extract_missing_schema_prompts_at_terminal(self):
        # WizLib 5: with a person at the terminal, the CLI asks for it
        m = Mock(return_value={'name': 'X'})
        schema = os.path.join(self._tmp.name, 's.yaml')
        with open(schema, 'w') as f:
            f.write('type: object\n')
        with \
                patch('kwark.ai.extract', m), \
                self.patch_terminal(), \
                self.patch_ttyin(schema + '\n'):
            code, out, err = self._start('extract', text='Some text')
        self.assertIsNone(code)
        self.assertEqual('name: X\n', out)
        self.assertEqual({'type': 'object'}, m.call_args[0][1])

    def test_no_command_is_a_usage_error_in_run(self):
        # WizLib 5 has no default command: run() with no command prints the
        # usage and returns 2 (KwarkApp.start serves protocol mode instead)
        KwarkApp.initialize()
        with patch('sys.stdin.isatty', return_value=True):
            app = KwarkApp()
        with self.patcherr() as err:
            self.assertEqual(2, app.parse_run())
        self.assertIn('a command is required', err.getvalue())


if __name__ == '__main__':
    unittest.main()
