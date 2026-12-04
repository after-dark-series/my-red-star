"""Restart cannot kill a foreign process, another checkout, or active generation."""
import os
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from orchestrator.planning import locked
from server import restart


class RestartTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(); self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()

    def test_stop_owned_listener_and_start_when_absent(self):
        with patch.object(restart, 'listeners', side_effect=[[123], []]), \
             patch.object(restart, 'verify_owner') as verify, patch.object(restart.os, 'kill') as kill:
            restart.stop_server(self.root, 8770)
            kill.assert_called_once_with(123, restart.signal.SIGTERM)
            self.assertEqual(verify.call_count, 2)
        with patch.object(restart, 'listeners', return_value=[]), patch.object(restart.os, 'kill') as kill:
            restart.stop_server(self.root, 8770)
            kill.assert_not_called()

    def test_foreign_busy_and_timeout_never_force_kill(self):
        with patch.object(restart, 'listeners', return_value=[123]), \
             patch.object(restart, 'verify_owner', side_effect=RuntimeError('foreign')), \
             patch.object(restart.os, 'kill') as kill:
            with self.assertRaises(RuntimeError): restart.stop_server(self.root, 8770)
            kill.assert_not_called()
        with locked(self.root), patch.object(restart.os, 'kill') as kill:
            with self.assertRaisesRegex(RuntimeError, 'Probíhá'): restart.stop_server(self.root, 8770)
            kill.assert_not_called()
        with patch.object(restart, 'listeners', return_value=[123]), \
             patch.object(restart, 'verify_owner'), patch.object(restart.os, 'kill') as kill:
            with self.assertRaisesRegex(RuntimeError, 'ukončuje'): restart.stop_server(self.root, 8770, timeout=0)
            kill.assert_called_once_with(123, restart.signal.SIGTERM)

    def test_process_identity_checks_user_command_and_checkout(self):
        for uid, command, cwd, valid in [
            (os.getuid(), 'python -m server', self.root, True),
            (os.getuid()+1, 'python -m server', self.root, False),
            (os.getuid(), 'python -m other', self.root, False),
            (os.getuid(), 'python -m server', self.root/'other', False)]:
            with patch.object(restart.subprocess, 'run', side_effect=[
                SimpleNamespace(stdout=f'{uid} {command}\n'), SimpleNamespace(stdout=f'p123\nn{cwd}\n')]):
                if valid: restart.verify_owner(123, self.root)
                else:
                    with self.assertRaises(RuntimeError): restart.verify_owner(123, self.root)
