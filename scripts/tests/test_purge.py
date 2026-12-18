"""Cleanup has a fixed scope, protects dependencies and reaches a repeatable end."""
import fcntl
import gzip
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import zipfile

from scripts import purge


class PurgeTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.write('AGENTS.md', b'Book instructions')
        (self.root / '02_pages').mkdir()
        (self.root / '04_objects').mkdir()

    def write(self, name, data=b'file'):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        import os
        os.utime(path, (1, 1))
        return path

    def test_one_run_cleans_full_scope_and_second_run_is_noop(self):
        native = self.write('04_objects/daniel/foglar/native.png', b'original image bytes')
        self.write('cache/codex/old/copy.png', native.read_bytes())
        self.write('exports/old/copy.png', native.read_bytes())
        self.write('cache/previews/old.bin', b'rendered preview')
        original = b'<page>historic metadata</page>\n' * 2000
        source = self.write('00_draft/archive/old/before-page.xml', original)
        first = purge.run(self.root)
        self.assertEqual((first['deleted'], first['compressed'], first['remaining_eligible']), (3, 1, 0))
        self.assertFalse(source.exists())
        self.assertEqual(gzip.decompress(source.with_suffix('.xml.gz').read_bytes()), original)
        self.assertEqual(native.read_bytes(), b'original image bytes')
        second = purge.run(self.root)
        self.assertEqual((second['deleted'], second['compressed'], second['remaining_eligible']), (0, 0, 0))
        self.assertTrue(second['complete_under_policy'])
        self.assertEqual(len(list((self.root / purge.REPORT / 'runs').glob('*.json'))), 1)
        purge.save_report(self.root, purge.scan(self.root))
        status = json.loads((self.root / purge.REPORT / 'status.json').read_text())
        self.assertEqual(status['last_result'], second)

    def test_plan_is_deterministic_and_changed_plan_is_rejected(self):
        self.write('cache/codex/old/a.png', b'same')
        source = self.write('cache/codex/old/b.png', b'same')
        with purge.locked(self.root):
            first = purge.scan(self.root, as_of=100000)
            second = purge.scan(self.root, as_of=100000)
        self.assertEqual(first['inventory_id'], second['inventory_id'])
        self.assertEqual(first['operations'], second['operations'])
        source.write_bytes(b'changed unique drawing')
        with self.assertRaisesRegex(ValueError, 'changed'):
            purge.apply(self.root, first)
        self.assertTrue(source.exists())
        self.assertTrue((self.root / 'cache/codex/old/a.png').exists())

    def test_same_bytes_do_not_override_live_reference_or_art_decision(self):
        native = self.write('04_objects/petra/foglar/unused.png', b'same')
        self.write('04_objects/petra/petra.yaml', b'name: Petra\n')
        copy = self.write('cache/codex/work/live.png', b'same')
        self.write('docs/reference.json', json.dumps({'image': 'cache/codex/work/live.png'}).encode())
        plan = purge.scan(self.root)
        self.assertFalse(plan['operations'])
        states = {row['path']: row['state'] for row in plan['entries']}
        self.assertEqual(states[str(native.relative_to(self.root))], 'review')
        self.assertEqual(states[str(copy.relative_to(self.root))], 'keep')
        self.assertEqual(states['04_objects/petra/petra.yaml'], 'keep')

    def test_later_cleanup_preserves_the_restore_paths_in_earlier_receipts(self):
        retained = self.write('cache/codex/old/a.png', b'same')
        self.write('cache/codex/old/b.png', b'same')
        self.assertEqual(purge.run(self.root)['deleted'], 1)
        self.write('exports/new-preferred-copy.png', b'same')
        self.assertEqual(purge.run(self.root)['deleted'], 1)
        self.assertEqual(retained.read_bytes(), b'same')

    def test_published_relative_image_links_remain_valid(self):
        self.write('04_objects/daniel/foglar/native.png', b'same')
        copy = self.write('exports/proof/image.png', b'same')
        self.write('exports/proof/README.md', b'![Author proof](image.png)\n')
        self.assertEqual(purge.run(self.root)['deleted'], 0)
        self.assertTrue(copy.exists())

    def test_invalid_dependencies_and_external_state_symlinks_stop_safely(self):
        copy = self.write('cache/previews/old.bin', b'cache')
        self.write('04_objects/petra/petra.yaml', b'styles: [invalid yaml')
        plan = purge.scan(self.root)
        self.assertTrue(plan['errors'])
        self.assertFalse(plan['operations'])
        with self.assertRaises(ValueError):
            purge.run(self.root)
        self.assertTrue(copy.exists())
        import shutil
        shutil.rmtree(self.root / purge.STATE)
        (self.root / purge.STATE).symlink_to(self.root.parent, target_is_directory=True)
        with self.assertRaisesRegex(ValueError, 'escapes'):
            purge.scan(self.root)

    def test_archive_member_is_verified_and_editable_archive_is_retained(self):
        copy = self.write('cache/codex/old/render.png', b'encoded PNG bytes')
        archive = self.root / 'exports/editable.ora'
        archive.parent.mkdir(parents=True)
        with zipfile.ZipFile(archive, 'w') as z:
            z.writestr('data/layer.png', copy.read_bytes())
        result = purge.run(self.root)
        self.assertEqual(result['deleted'], 1)
        self.assertTrue(archive.exists())
        with zipfile.ZipFile(archive) as z:
            self.assertEqual(z.read('data/layer.png'), b'encoded PNG bytes')

    def test_rebuild_sources_and_previous_external_original_copies_are_pinned(self):
        source = self.write('cache/codex/old/source.png', b'same')
        copy = self.write('exports/original.png', b'same')
        self.write('00_draft/archive/rebuild/reproducible-preview-recipes.json', json.dumps({
            'matches': [{'recipe': {'xml': 'cache/codex/layout.xml.gz',
                                     'sources': [{'path': 'cache/codex/old/source.png'}]}}]}).encode())
        self.write('00_draft/archive/external/verification-external.json', json.dumps({
            'status': 'completed', 'removed_files': [{'project_copy': 'exports/original.png'}]}).encode())
        result = purge.run(self.root)
        self.assertEqual(result['deleted'], 0)
        self.assertTrue(source.exists() and copy.exists())

    def test_busy_worker_and_tampered_plan_never_remove_files(self):
        copy = self.write('cache/previews/old.bin', b'cache')
        with purge.locked(self.root):
            plan = purge.scan(self.root)
        tampered = dict(plan)
        tampered['operations'] = [dict(plan['operations'][0], path='AGENTS.md')]
        with self.assertRaises(ValueError):
            purge.apply(self.root, tampered)
        with patch.object(purge, 'worker_running', return_value=True):
            with self.assertRaisesRegex(ValueError, 'running'):
                purge.apply(self.root, plan)
        self.assertTrue(copy.exists())

    def test_validation_failure_rolls_back_all_files_and_compression(self):
        copy = self.write('cache/previews/old.bin', b'cache')
        raw = b'<xml>unchanged original</xml>\n' * 2000
        metadata = self.write('00_draft/archive/old/before.xml', raw)
        with purge.locked(self.root):
            plan = purge.scan(self.root)
        original_verify = purge.verify_proof
        count = 0

        def fail_final(root, op):
            nonlocal count
            count += 1
            return count <= len(plan['operations']) and original_verify(root, op)

        with patch.object(purge, 'verify_proof', side_effect=fail_final):
            with self.assertRaisesRegex(ValueError, 'verification'):
                purge.apply(self.root, plan)
        self.assertEqual(copy.read_bytes(), b'cache')
        self.assertEqual(metadata.read_bytes(), raw)
        self.assertFalse(metadata.with_suffix('.xml.gz').exists())
        self.assertFalse((self.root / purge.STATE / 'transaction.json').exists())

    def test_interrupted_staging_is_recovered_without_overwriting_other_work(self):
        staged = self.write(purge.STATE + '/rollback/cache/previews/old.bin', b'old')
        journal = {'phase': 'staging', 'moves': [{'path': 'cache/previews/old.bin',
                    'staged': str(staged.relative_to(self.root))}], 'created': []}
        self.write(purge.STATE + '/transaction.json', purge.encoded(journal))
        purge.recover(self.root)
        self.assertEqual((self.root / 'cache/previews/old.bin').read_bytes(), b'old')
        self.assertFalse(staged.exists())

    def test_interrupted_validated_commit_retains_a_durable_receipt(self):
        staged = self.write(purge.STATE + '/rollback/cache/previews/old.bin', b'old')
        journal = {'phase': 'committing', 'inventory_id': 'verified-plan', 'moves': [],
                   'created': [], 'receipt': {'result': {'validated': True, 'deleted': 1}}}
        self.write(purge.STATE + '/transaction.json', purge.encoded(journal))
        purge.recover(self.root)
        receipt = self.root / purge.REPORT / 'runs/verified-plan.json'
        self.assertTrue(json.loads(receipt.read_text())['result']['validated'])
        self.assertFalse(staged.exists())

    def test_different_existing_gzip_is_not_overwritten(self):
        source = self.write('00_draft/archive/old/before.xml', b'<old/>\n' * 10000)
        target = self.write('00_draft/archive/old/before.xml.gz', b'other existing archive')
        result = purge.run(self.root)
        self.assertEqual(result['compressed'], 0)
        self.assertEqual(target.read_bytes(), b'other existing archive')
        self.assertTrue(source.exists())


if __name__ == '__main__':
    unittest.main()
