"""Protocol conformance (WizLib 5 app protocol, issue #39)"""
import os
import tempfile
import unittest
from unittest.mock import Mock, patch

import yaml
from wizlib.test_case import WizLibTestCase

from kwark import KwarkApp

SCHEMA = {'type': 'object', 'properties': {'name': {'type': 'string'}}}


def describe(id=1):
    return {'jsonrpc': '2.0', 'id': id, 'method': 'describe'}


def run(id, command, inputs=None, stream=None):
    params = {'command': command, 'inputs': inputs or {}}
    if stream is not None:
        params['stream'] = stream
    return {'jsonrpc': '2.0', 'id': id, 'method': 'run', 'params': params}


class TestProtocol(WizLibTestCase):

    def setUp(self):
        super().setUp()
        self._tmp = tempfile.TemporaryDirectory()
        self.schema = os.path.join(self._tmp.name, 'schema.yaml')
        with open(self.schema, 'w') as f:
            f.write(yaml.safe_dump(SCHEMA))

    def tearDown(self):
        self._tmp.cleanup()
        super().tearDown()

    def _protocol(self, *requests, config=None):
        return self.protocol(
            KwarkApp, *requests,
            options={'config': {'kwark': config or {}}})

    def _commands(self):
        [response] = self._protocol(describe())
        result = response['result']
        self.assertEqual(1, result['protocol'])
        return {c['name']: c for c in result['commands']}

    def test_describe_lists_commands(self):
        commands = self._commands()
        self.assertEqual(
            {'activate', 'branch', 'chat', 'commit', 'doc', 'extract',
             'journal', 'models'},
            set(commands))
        self.assertNotIn('null', commands)

    def test_describe_every_command_has_description(self):
        for name, command in self._commands().items():
            with self.subTest(command=name):
                self.assertTrue(command.get('description'))
                for input, schema in \
                        command['inputs']['properties'].items():
                    self.assertTrue(schema.get('description'), input)

    def test_describe_extract_inputs(self):
        extract = self._commands()['extract']
        properties = extract['inputs']['properties']
        self.assertEqual(
            {'api-key', 'model', 'schema', 'instructions'}, set(properties))
        self.assertEqual(['schema'], extract['inputs']['required'])

    def test_describe_interactive_commands(self):
        commands = self._commands()
        self.assertTrue(commands['chat']['interactive'])
        self.assertTrue(commands['journal']['interactive'])
        for name in ['activate', 'branch', 'commit', 'doc', 'extract',
                     'models']:
            self.assertFalse(commands[name]['interactive'], name)

    def test_extract_needs_schema(self):
        m = Mock()
        with patch('kwark.ai.extract', m):
            [response] = self._protocol(
                run(1, 'extract', stream='Some text'))
        result = response['result']
        self.assertEqual('needs', result['outcome'])
        [issue] = result['issues']
        self.assertEqual(('schema', 'missing', 'Schema file'),
                         (issue['input'], issue['problem'],
                          issue['message']))
        m.assert_not_called()

    def test_extract_ok(self):
        m = Mock(return_value={'name': 'Zoë'})
        with patch('kwark.ai.extract', m):
            [response] = self._protocol(
                run(1, 'extract',
                    {'schema': self.schema, 'instructions': 'Get it'},
                    stream='Note from Zoë'),
                config={'extract': {'model': 'from-config'},
                        'model': 'general'})
        result = response['result']
        self.assertEqual('ok', result['outcome'])
        self.assertEqual({'name': 'Zoë'}, yaml.safe_load(result['result']))
        self.assertEqual('Note from Zoë', m.call_args[0][0])
        self.assertEqual(SCHEMA, m.call_args[0][1])
        self.assertEqual('Get it', m.call_args[1]['instructions'])
        self.assertEqual('from-config', m.call_args[1]['model'])

    def test_extract_error_is_failed(self):
        with patch('kwark.ai.extract', Mock()):
            [response] = self._protocol(
                run(1, 'extract', {'schema': 'nope.yaml'}, stream='text'))
        self.assertIn('error', response)
        self.assertIn("Can't read schema file", response['error']['message'])

    def test_interactive_commands_refused(self):
        for name in ['chat', 'journal']:
            with self.subTest(command=name):
                [response] = self._protocol(run(1, name))
                self.assertIn('error', response)
                self.assertNotIn('result', response)


class TestPrepareHasNoSideEffects(WizLibTestCase):
    """WizLib 5 may run prepare() more than once, so activate and chat
    start their MCP clients in execute(), not prepare()"""

    def test_prepare_starts_no_mcp_clients(self):
        from wizlib.config_handler import ConfigHandler
        from kwark.command.activate_command import ActivateCommand
        from kwark.command.chat_command import ChatCommand
        stream = 'prompt: Hi\nmcp:\n  - python server.py\n'
        for ccls in [ActivateCommand, ChatCommand]:
            with self.subTest(command=ccls.name), \
                    patch('sys.stdin.isatty', return_value=True), \
                    self.patch_stream(stream), \
                    patch('kwark.ai_services.mcp_client.MCPClientWrapper') \
                    as wrapper:
                app = KwarkApp()
                app.config = ConfigHandler.fake(
                    kwark_mcp=['python other.py'])
                command = ccls(app)
                command.prepare()
                command.prepare()
                wrapper.assert_not_called()
                self.assertFalse(getattr(command, 'toolset', None))
                self.assertEqual(
                    [{'command': 'python', 'args': ['other.py']},
                     {'command': 'python', 'args': ['server.py']}],
                    command.mcp_servers)


if __name__ == '__main__':
    unittest.main()
