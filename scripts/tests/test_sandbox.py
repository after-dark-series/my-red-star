"""Round trips, scope enforcement and conflict-safe page ZIP imports."""
import importlib.util
import json
import os
from pathlib import Path
import stat
import tempfile
import unittest
from unittest.mock import patch
import zipfile

from PIL import Image
import yaml

REPO = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('page_sandbox', REPO / 'scripts/sandbox.py')
sb = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sb)

OWN = '04_objects/actor/storyboard/P7W1-actor.png'
REF = '04_objects/actor/storyboard/actor-front.png'
CAT = '04_objects/actor/actor.yaml'
PAGE = 'render/page7.py'
WINDOW = '03_windows/006_007/P7W1.yaml'
SOURCE = f'''from importlib import import_module
RenderObject = import_module("render").RenderObject
PAGE_SIZE = (100, 100)
def draw():
    RenderObject("P7W1-actor").set_png("{OWN}").set_position(1, 2).render()
'''


class SandboxTests(unittest.TestCase):
    def test_mask_assets_and_catalogs_round_trip_in_their_own_stage(self):
        image = '05_masks/actor/storyboard/P7W1-actor-mask.png'
        catalog_path = '05_masks/actor/actor.yaml'
        self.png(image, 'white')
        self.write(PAGE, SOURCE.replace(OWN, image))
        self.write(catalog_path, yaml.safe_dump({'version': 1, 'subject': 'actor', 'styles': {
            'storyboard': {'P7W1-actor-mask': {'image': image, 'source_image': OWN, 'generated': False}}}}))
        self.export()
        self.assertEqual(self.manifest['files'][image]['role'], 'asset')
        self.assertEqual(self.manifest['files'][catalog_path]['role'], 'catalog')
        self.png(image, 'gray', self.remote)
        self.write('05_masks/.gitignore', '# Derived masks only\n', self.remote)
        result = sb.import_bundle(self.root, self.returned())
        self.assertIn(image, result['changed'])
        self.assertIn(catalog_path, result['changed'])
        self.assertEqual(sb.import_bundle(self.root, self.returned())['changed'], [])
        self.assertIn(b'RENDER_OUTPUT=06_print', sb.clean_env(7))

    def test_nested_object_paths_are_read_only_references(self):
        image = '04_objects/actor/watercolor/p7w1/P7W1-actor.png'
        self.png(image, 'green')
        self.write(PAGE, SOURCE.replace(OWN, image))
        catalog = yaml.safe_load((self.root / CAT).read_text())
        catalog['styles']['watercolor'] = {Path(image).stem: {'image': image, 'description': 'Base'}}
        self.write(CAT, yaml.safe_dump(catalog))
        self.export()
        self.assertEqual(self.manifest['files'][image]['role'], 'reference')
        before = {name: (self.root / name).read_bytes() for name in (PAGE, CAT, image)}
        self.png(image, 'yellow', self.remote)
        with self.assertRaisesRegex(sb.SandboxError, 'read-only'):
            sb.import_bundle(self.root, self.returned())
        for name, data in before.items():
            self.assertEqual((self.root / name).read_bytes(), data)
        self.assertFalse(sb.owned_asset(image, 7))

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve() / 'origin'
        self.remote = Path(tmp.name).resolve() / 'remote'
        self.root.mkdir(); self.remote.mkdir()
        self.write(PAGE, SOURCE)
        self.write(WINDOW, yaml.safe_dump({'P7W1': {'Output': '/my-red-star/03_composition/storyboard/006_007/P7W1.png',
                                                  'Objects': [{'Name': 'Actor', 'Source': '/my-red-star/' + REF}]}}))
        self.png(OWN, 'red'); self.png(REF, 'blue')
        self.write(CAT, yaml.safe_dump({'version': 2, 'name': 'Actor', 'styles': {'storyboard': {
            'P7W1-actor': {'image': OWN, 'description': 'A pose'},
            'actor-front': {'image': REF, 'description': 'General identity reference'}}}}))
        self.write('02_pages/page7.md', 'Page seven story.\n')
        self.write('02_pages/page8.md', 'Neighbor story.\n')
        self.write('artifacts/.env', 'OPENAI_API_KEY=secret-sentinel\nSANDBOX_PAGE=7\n')
        self.write('render/object.py', '# shared renderer\n')
        self.write('scripts/render.sh', '#!/bin/sh\n')
        self.write('docs/sandbox-agent.md', (REPO / 'docs/sandbox-agent.md').read_text())

    def write(self, name, text, root=None):
        path = (root or self.root) / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)

    def png(self, name, color, root=None):
        path = (root or self.root) / name
        path.parent.mkdir(parents=True, exist_ok=True)
        Image.new('RGBA', (20, 30), color).save(path)

    def export(self):
        path, self.manifest = sb.export_bundle(self.root, 7)
        with zipfile.ZipFile(path) as archive: archive.extractall(self.remote)
        return path

    def returned(self):
        return sb.export_bundle(self.remote)[0]

    def test_export_is_self_contained_scoped_and_does_not_copy_credentials(self):
        self.write('render/page8.py', SOURCE.replace('P7W1-actor', 'P8W1-actor').replace(OWN, REF))
        archive = self.export()
        files = sb.read_archive(archive)
        self.assertIn(OWN, files); self.assertIn(REF, files)
        self.assertIn('02_pages/page8.md', files)
        self.assertIn('SANDBOX.md', files)
        self.assertNotIn('render/page8.py', files)
        self.assertNotIn(b'secret-sentinel', files['artifacts/.env'])
        self.assertNotIn(b'OPENAI_API_KEY', files['artifacts/.env'])
        self.assertEqual(self.manifest['files'][REF]['role'], 'reference')
        self.assertEqual(self.manifest['files'][OWN]['role'], 'asset')
        with zipfile.ZipFile(archive) as zipped:
            self.assertTrue(zipped.getinfo('scripts/render.sh').external_attr >> 16 & 0o111)
        self.assertTrue((self.root / f"exports/sandbox/{self.manifest['id']}/origin.json").is_file())

    def test_round_trip_preserves_baseline_dry_run_backup_and_idempotence(self):
        self.export()
        updated = SOURCE.replace('(1, 2)', '(5, 6)')
        self.write(PAGE, updated, self.remote)
        self.write('render/object.py', 'raise Exception("never execute me")', self.remote)
        self.write('artifacts/.env', 'OPENAI_API_KEY=remote-secret\n', self.remote)
        returned = self.returned()
        self.assertEqual(json.loads(sb.read_archive(returned)[sb.MANIFEST]), self.manifest)
        self.assertNotIn(b'remote-secret', sb.read_archive(returned)['artifacts/.env'])
        plan = sb.import_bundle(self.root, returned, dry_run=True)
        self.assertEqual(plan['changed'], [PAGE])
        self.assertIn('render/object.py', plan['ignored'])
        self.assertEqual((self.root / PAGE).read_text(), SOURCE)
        result = sb.import_bundle(self.root, returned)
        self.assertEqual((self.root / PAGE).read_text(), updated)
        self.assertTrue((self.root / result['backup']).is_file())
        self.assertEqual((self.root / 'render/object.py').read_text(), '# shared renderer\n')
        self.assertEqual(sb.import_bundle(self.root, returned)['changed'], [])

    def test_conflict_rejects_entire_import_and_unchanged_remote_preserves_local(self):
        self.export()
        self.write(PAGE, SOURCE.replace('(1, 2)', '(9, 9)'))
        # An untouched remote source does not undo local work.
        self.assertEqual(sb.import_bundle(self.root, self.returned())['changed'], [])
        self.write(PAGE, SOURCE.replace('(1, 2)', '(5, 6)'), self.remote)
        self.write(WINDOW, (self.remote / WINDOW).read_text() + '\n# edited\n', self.remote)
        original_yaml = (self.root / WINDOW).read_bytes()
        with self.assertRaisesRegex(sb.SandboxError, 'Local conflict'):
            sb.import_bundle(self.root, self.returned())
        self.assertEqual((self.root / WINDOW).read_bytes(), original_yaml)

    def test_shared_images_and_later_new_users_are_protected(self):
        self.export()
        self.png(REF, 'green', self.remote)
        with self.assertRaisesRegex(sb.SandboxError, 'Shared image'):
            sb.import_bundle(self.root, self.returned())
        (self.remote / REF).write_bytes((self.root / REF).read_bytes())
        self.png(OWN, 'green', self.remote)
        self.write('render/page8.py', SOURCE)
        with self.assertRaisesRegex(sb.SandboxError, 'another page|shared or unrelated'):
            sb.import_bundle(self.root, self.returned())

    def test_catalog_entry_merge_new_asset_and_unrelated_local_change(self):
        self.export()
        new = '04_objects/actor/storyboard/P7W2-actor.png'
        self.png(new, 'green', self.remote)
        remote = yaml.safe_load((self.remote / CAT).read_text())
        remote['styles']['storyboard']['P7W2-actor'] = {'image': new, 'description': 'New pose'}
        self.write(CAT, yaml.safe_dump(remote), self.remote)
        local = yaml.safe_load((self.root / CAT).read_text())
        local['styles']['storyboard']['actor-front']['description'] = 'Local reference note'
        self.write(CAT, yaml.safe_dump(local))
        returned = self.returned()
        sb.import_bundle(self.root, returned)
        merged = yaml.safe_load((self.root / CAT).read_text())['styles']['storyboard']
        self.assertEqual(merged['actor-front']['description'], 'Local reference note')
        self.assertEqual(merged['P7W2-actor']['native_size'], [20, 30])
        self.assertEqual(merged['P7W2-actor']['sha256'], sb.digest((self.root / new).read_bytes()))
        self.assertEqual(sb.import_bundle(self.root, returned)['changed'], [])

    def test_missing_new_catalog_entry_fails_and_png_change_refreshes_metadata(self):
        self.export()
        self.png(OWN, 'green', self.remote)
        returned = self.returned()
        sb.import_bundle(self.root, returned)
        entry = yaml.safe_load((self.root / CAT).read_text())['styles']['storyboard']['P7W1-actor']
        self.assertEqual(entry['sha256'], sb.digest((self.root / OWN).read_bytes()))
        self.assertEqual(sb.import_bundle(self.root, returned)['changed'], [])
        self.png('04_objects/actor/storyboard/P7W2-actor.png', 'yellow', self.remote)
        with self.assertRaisesRegex(sb.SandboxError, 'catalog entry'):
            sb.import_bundle(self.root, self.returned())

    def test_new_subject_catalog_and_new_window_round_trip(self):
        self.export()
        image = '04_objects/prop/storyboard/P7W2-prop.png'
        self.png(image, 'green', self.remote)
        self.write('04_objects/prop/prop.yaml', yaml.safe_dump({'name': 'Prop', 'styles': {
            'storyboard': {'P7W2-prop': {'image': image, 'description': 'New prop'}}}}), self.remote)
        self.write('03_windows/006_007/P7W2.yaml', yaml.safe_dump({'P7W2': {
            'Output': '/my-red-star/03_composition/storyboard/006_007/P7W2.png',
            'Objects': [{'Source': '/my-red-star/' + image}]}}), self.remote)
        returned = self.returned()
        result = sb.import_bundle(self.root, returned)
        self.assertIn('03_windows/006_007/P7W2.yaml', result['changed'])
        self.assertTrue((self.root / image).is_file())
        self.assertEqual(sb.import_bundle(self.root, returned)['changed'], [])

    def test_returned_window_cannot_redirect_generation_to_another_page(self):
        self.export()
        self.write(WINDOW, (self.remote / WINDOW).read_text().replace('P7W1.png', 'P6W1.png'), self.remote)
        with self.assertRaisesRegex(sb.SandboxError, 'output must belong'):
            sb.import_bundle(self.root, self.returned())

    def test_deletion_requires_removing_dependencies_and_catalog_entry(self):
        self.export()
        (self.remote / OWN).unlink()
        with self.assertRaisesRegex(sb.SandboxError, 'Missing dependency'):
            self.returned()
        self.write(PAGE, SOURCE.replace(OWN, REF), self.remote)
        returned = self.returned()
        with self.assertRaisesRegex(sb.SandboxError, 'catalog entry'):
            sb.import_bundle(self.root, returned)
        catalog = yaml.safe_load((self.remote / CAT).read_text())
        del catalog['styles']['storyboard']['P7W1-actor']
        self.write(CAT, yaml.safe_dump(catalog), self.remote)
        sb.import_bundle(self.root, self.returned())
        self.assertFalse((self.root / OWN).exists())

    def bad_zip(self, changes=None, extras=None):
        files = sb.read_archive(self.returned())
        files.update(changes or {})
        path = self.remote / 'bad.zip'
        with zipfile.ZipFile(path, 'w') as archive:
            for name, data in files.items(): archive.writestr(name, data)
            for name, data in extras or []: archive.writestr(name, data)
        return path

    def test_scope_manifest_symlink_and_traversal_rejected_without_writes(self):
        self.export()
        original = (self.root / PAGE).read_bytes()
        bad_manifest = {**self.manifest, 'page': 8}
        symlink = zipfile.ZipInfo('04_objects/link.png')
        symlink.external_attr = (stat.S_IFLNK | 0o777) << 16
        cases = [self.bad_zip({sb.MANIFEST: json.dumps(bad_manifest).encode()})]
        with self.assertRaises(sb.SandboxError): sb.import_bundle(self.root, cases[0])
        for name in ('../outside.txt', '/absolute.txt', 'render/page8.py', '04_objects/actor/storyboard/foreign.png'):
            with self.subTest(name=name), self.assertRaises(sb.SandboxError):
                sb.import_bundle(self.root, self.bad_zip(extras=[(name, b'bad')]))
        with self.assertRaisesRegex(sb.SandboxError, 'Links'):
            sb.import_bundle(self.root, self.bad_zip(extras=[(symlink, b'../../elsewhere')]))
        with self.assertRaisesRegex(sb.SandboxError, 'Duplicate'):
            sb.import_bundle(self.root, self.bad_zip(extras=[(PAGE.upper(), b'bad')]))
        self.assertEqual((self.root / PAGE).read_bytes(), original)

    def test_import_never_executes_returned_python_and_rolls_back_write_failure(self):
        self.export()
        sentinel = self.root / 'executed.txt'
        self.write(PAGE, f'from pathlib import Path\nPath({str(sentinel)!r}).write_text("bad")\n' + SOURCE, self.remote)
        self.write(WINDOW, (self.remote / WINDOW).read_text() + '\n# updated\n', self.remote)
        returned = self.returned()
        original = {name: (self.root / name).read_bytes() for name in (PAGE, WINDOW)}
        real = sb.atomic_write
        writes = []
        def fail_once(path, data, mode=None):
            if path.relative_to(self.root).as_posix() in (PAGE, WINDOW):
                writes.append(path)
                if len(writes) == 2: raise OSError('simulated write failure')
            return real(path, data, mode)
        with patch.object(sb, 'atomic_write', side_effect=fail_once), self.assertRaisesRegex(OSError, 'simulated'):
            sb.import_bundle(self.root, returned)
        for name, data in original.items(): self.assertEqual((self.root / name).read_bytes(), data)
        sb.import_bundle(self.root, returned)
        self.assertFalse(sentinel.exists())

    def test_symlinked_target_and_dynamic_png_path_fail(self):
        self.export()
        self.write(PAGE, SOURCE.replace('(1, 2)', '(3, 4)'), self.remote)
        returned = self.returned()
        outside = self.root.parent / 'outside.py'
        outside.write_text(SOURCE)
        (self.root / PAGE).unlink(); (self.root / PAGE).symlink_to(outside)
        with self.assertRaisesRegex(sb.SandboxError, 'Symlink'):
            sb.import_bundle(self.root, returned)
        self.assertEqual(outside.read_text(), SOURCE)
        self.write(PAGE, SOURCE.replace(f'"{OWN}"', 'computed_path'), self.remote)
        with self.assertRaisesRegex(sb.SandboxError, 'literal set_png'):
            self.returned()

    def test_env_precedence_does_not_source_shell(self):
        self.write('artifacts/.env', 'SANDBOX_PAGE=7\nOPENAI_API_KEY=secret\n$(touch do-not-run)\n')
        with patch.dict(os.environ, {'SANDBOX_PAGE': 'page8'}):
            self.assertEqual(sb.settings(self.root), {'SANDBOX_PAGE': 'page8'})
        self.assertFalse((self.root / 'do-not-run').exists())


if __name__ == '__main__':
    unittest.main()
