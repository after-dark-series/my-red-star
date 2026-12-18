"""Ownership moves must preserve old snapshots and storage ancestry."""
import json
from pathlib import Path
import tempfile
import unittest

from PIL import Image

from render import assets
from orchestrator import asset_storage, object_library


class AssetRelocationTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        (self.root / 'orchestrator').mkdir()
        self.old = '04_objects/workday-refs/foglar/own-head.png'
        self.new = '04_objects/adela/foglar/own-head.png'

    def index(self, mapping):
        (self.root / assets.RELOCATIONS).write_text(json.dumps({'version': 1, 'assets': mapping}))

    def test_historical_reader_and_local_record_follow_the_same_native(self):
        self.index({self.old: {'target': self.new}})
        target = self.root / assets.LOCAL / self.new
        target.parent.mkdir(parents=True)
        Image.new('RGBA', (7, 9), (12, 34, 56, 78)).save(target)
        (self.root / assets.INDEX).write_text(json.dumps({'version': 1, 'assets': {self.new: {'sha256': 'native'}}}))
        self.assertEqual(assets.resolve(self.root, self.old), target)
        self.assertEqual(assets.local_record(self.root, self.old), {'sha256': 'native'})
        self.assertEqual(object_library.confined(self.root, self.old, image=True), target)
        self.assertEqual(assets.logical(self.root, self.old).as_posix(), self.old)
        self.assertFalse((self.root / '04_objects/workday-refs').exists())

    def test_invalid_destination_and_cycles_cannot_escape_the_library(self):
        self.index({self.old: {'target': '../outside.png'}})
        with self.assertRaises(ValueError):
            assets.resolve(self.root, self.old)
        self.index({self.old: {'target': self.new}, self.new: {'target': self.old}})
        with self.assertRaisesRegex(ValueError, 'Cyclic'):
            assets.resolve(self.root, self.old)

    def test_lowercase_vector_and_photo_aliases_preserve_native_bytes(self):
        mapping = {}
        for suffix, data in [('svg', b'<svg/>'), ('jpg', b'original-photo-bytes')]:
            old = f'04_objects/backgrounds/source/Reference.{suffix}'
            new = old.lower()
            target = self.root/new
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
            mapping[old] = {'target':new}
        self.index(mapping)
        for old, record in mapping.items():
            self.assertEqual(assets.resolve(self.root, old), self.root/record['target'])
            self.assertEqual(assets.resolve(self.root, old).read_bytes(),
                             (self.root/record['target']).read_bytes())
            self.assertFalse(assets.eligible(record['target']))

    def test_native_parent_in_unchanged_old_graph_remains_required(self):
        self.index({self.old: {'target': self.new}})
        catalog = self.root / '04_objects/adela/adela.yaml'
        catalog.parent.mkdir(parents=True)
        catalog.write_text('styles:\n  foglar:\n    head:\n      image: '+self.new+'\n      canonical: true\n')
        (catalog.parent / 'lineage.xml').write_text(
            '<lineage><nodes><image id="head" source="'+self.old+'"/>'
            '<image id="parent" source="04_objects/adela/foglar/parent.png"/></nodes>'
            '<edges><edge from="parent" to="head"/></edges></lineage>')
        required = asset_storage.required(self.root)
        self.assertIn(self.new, required)
        self.assertIn('04_objects/adela/foglar/parent.png', required)
        self.assertNotIn(self.old, required)

    def test_publication_of_old_name_reuses_current_owner(self):
        self.index({self.old: {'target': self.new}})
        target = self.root / self.new
        target.parent.mkdir(parents=True)
        Image.new('RGB', (3, 5), 'white').save(target)
        self.assertEqual(asset_storage.publish(self.root, self.old, target.read_bytes()), self.new)
        self.assertFalse((self.root / '04_objects/workday-refs').exists())


if __name__ == '__main__':
    unittest.main()
