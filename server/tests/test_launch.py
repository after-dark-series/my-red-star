"""Background startup is idempotent, serialized and restricted to this checkout."""
from concurrent.futures import ThreadPoolExecutor
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch
from urllib.request import urlopen

from orchestrator.planning import locked
from server import launch, restart


class LaunchTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()

    def test_owned_listener_is_kept_even_during_generation(self):
        with locked(self.root), patch.object(restart, 'listeners', return_value=[123]), \
             patch.object(restart, 'verify_owner') as verify, \
             patch.object(restart, 'stop_server') as stop, patch.object(launch.subprocess, 'Popen') as spawn:
            self.assertIsNone(launch.start_server(self.root, 8770))
            verify.assert_called_once_with(123, self.root)
            stop.assert_not_called()
            spawn.assert_not_called()

    def test_foreign_listener_never_starts_or_stops_anything(self):
        with patch.object(restart, 'listeners', return_value=[123]), \
             patch.object(restart, 'verify_owner', side_effect=RuntimeError('foreign checkout')), \
             patch.object(restart.os, 'kill') as kill, patch.object(launch.subprocess, 'Popen') as spawn:
            with self.assertRaisesRegex(RuntimeError, 'foreign'):
                launch.start_server(self.root, 8770)
            spawn.assert_not_called()
            kill.assert_not_called()

    def test_detached_child_inherits_settings_and_waits_for_own_listener(self):
        process = Mock(pid=456)
        process.poll.return_value = None
        with patch.object(restart, 'listeners', side_effect=[[], [], [456]]), \
             patch.object(restart, 'verify_owner') as verify, \
             patch.object(launch.subprocess, 'Popen', return_value=process) as spawn, \
             patch.object(launch.time, 'sleep') as sleep, \
             patch.dict(os.environ, {'SERVER_PORT': '8770', 'ORCHESTRATOR_MODEL': 'chosen'}):
            self.assertIs(launch.start_server(self.root, 9876), process)
        args, options = spawn.call_args
        self.assertEqual(args[0], [sys.executable, '-m', 'server'])
        self.assertEqual(options['cwd'], self.root)
        self.assertTrue(options['start_new_session'])
        self.assertEqual(options['stdin'], subprocess.DEVNULL)
        self.assertEqual(options['stderr'], subprocess.STDOUT)
        self.assertEqual(Path(options['stdout'].name), self.root/'cache/server/server-9876.log')
        self.assertEqual(options['env']['SERVER_PORT'], '9876')
        self.assertEqual(options['env']['ORCHESTRATOR_MODEL'], 'chosen')
        verify.assert_called_once_with(456, self.root)
        sleep.assert_called_once_with(0.1)
        process.terminate.assert_not_called()

    def test_restart_requires_successful_safe_stop_before_spawning(self):
        process = Mock(pid=456)
        process.poll.return_value = None
        operations = Mock()
        with patch.object(restart, 'stop_server', operations.stop), \
             patch.object(launch.subprocess, 'Popen', operations.spawn), \
             patch.object(restart, 'listeners', return_value=[456]), \
             patch.object(restart, 'verify_owner'):
            operations.spawn.return_value = process
            self.assertIs(launch.start_server(self.root, 8770, force_restart=True), process)
        self.assertEqual([v[0] for v in operations.mock_calls[:2]], ['stop', 'spawn'])
        operations.stop.assert_called_once_with(self.root, 8770, timeout=15)
        with locked(self.root), patch.object(launch.subprocess, 'Popen') as spawn:
            with self.assertRaisesRegex(RuntimeError, 'Probíhá'):
                launch.start_server(self.root, 8770, force_restart=True)
            spawn.assert_not_called()

    def test_startup_failure_and_timeout_are_errors_with_log_location(self):
        process = Mock(pid=456)
        process.poll.return_value = 17
        with patch.object(restart, 'listeners', return_value=[]), \
             patch.object(launch.subprocess, 'Popen', return_value=process):
            with self.assertRaisesRegex(RuntimeError, r'exit 17.*server-8770\.log'):
                launch.start_server(self.root, 8770)
        process.terminate.assert_not_called()
        process.poll.return_value = None
        with patch.object(restart, 'listeners', return_value=[]), \
             patch.object(launch.subprocess, 'Popen', return_value=process):
            with self.assertRaisesRegex(RuntimeError, r'nespustil do 0 s.*server-8770\.log'):
                launch.start_server(self.root, 8770, timeout=0)
        process.terminate.assert_called_once()
        process.wait.assert_called_once_with(timeout=5)

    def test_port_taken_during_start_cleans_up_only_new_child(self):
        process = Mock(pid=456)
        process.poll.return_value = None
        with patch.object(restart, 'listeners', side_effect=[[], [789]]), \
             patch.object(restart, 'verify_owner', side_effect=RuntimeError('foreign')), \
             patch.object(restart.os, 'kill') as kill, \
             patch.object(launch.subprocess, 'Popen', return_value=process):
            with self.assertRaisesRegex(RuntimeError, 'foreign'):
                launch.start_server(self.root, 8770)
        process.terminate.assert_called_once()
        kill.assert_not_called()

    def test_invalid_port_is_rejected_before_launch(self):
        for port in (0, 65536):
            with self.subTest(port=port), patch.object(launch.subprocess, 'Popen') as spawn:
                with self.assertRaises(ValueError):
                    launch.start_server(self.root, port)
                spawn.assert_not_called()

    @unittest.skipUnless(shutil.which('lsof'), 'lsof is required for process ownership checks')
    def test_real_background_concurrent_start_and_explicit_restart(self):
        # A disposable HTTP fixture uses a free port, never the book's live API.
        package = self.root/'server'
        package.mkdir()
        (package/'__init__.py').write_text('')
        (package/'__main__.py').write_text(
            'import os\nfrom http.server import BaseHTTPRequestHandler, HTTPServer\n'
            'class Handler(BaseHTTPRequestHandler):\n'
            '    def do_GET(self):\n'
            '        self.send_response(200); self.end_headers(); self.wfile.write(b"ready")\n'
            '    def log_message(self, *args): pass\n'
            'server = HTTPServer(("127.0.0.1", int(os.environ["SERVER_PORT"])), Handler)\n'
            'print("fixture ready", flush=True)\nserver.serve_forever()\n')
        with socket.socket() as probe:
            probe.bind(('127.0.0.1', 0))
            port = probe.getsockname()[1]
        children = []

        def cleanup():
            try:
                restart.stop_server(self.root, port, timeout=5)
            finally:
                for child in children:
                    child.wait(timeout=5)

        self.addCleanup(cleanup)
        command = [sys.executable, '-c',
                   'import sys; from server.launch import start_server; '
                   'start_server(sys.argv[1], int(sys.argv[2]))', str(self.root), str(port)]
        with ThreadPoolExecutor(max_workers=2) as pool:
            # Both launchers must exit promptly while their single detached child survives.
            futures = [pool.submit(subprocess.run, command,
                                   cwd=Path(__file__).resolve().parents[2],
                                   capture_output=True, text=True, timeout=20) for _ in range(2)]
            for future in futures:
                result = future.result(timeout=25)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        pids = restart.listeners(port)
        self.assertEqual(len(pids), 1)
        first_pid = pids[0]
        self.assertEqual(os.getsid(first_pid), first_pid)
        with urlopen(f'http://127.0.0.1:{port}', timeout=2) as response:
            self.assertEqual(response.read(), b'ready')
        self.assertEqual((self.root/f'cache/server/server-{port}.log').read_text().count('fixture ready'), 1)
        replacement = launch.start_server(self.root, port, force_restart=True)
        children.append(replacement)
        self.assertNotEqual(first_pid, replacement.pid)
        self.assertIsNone(launch.start_server(self.root, port))
        self.assertEqual(restart.listeners(port), [replacement.pid])
