"""A reused proof stays pixel-exact and never conceals changed input assets."""
import io
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from PIL import Image
from orchestrator import proof_cache
from orchestrator import preview_cache, preview_images
from orchestrator.composition import render_preview


class ProofCacheTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(); self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.path = self.root / '02_pages/page1.xml'
        self.path.parent.mkdir()
        self.asset = self.root / '04_objects/test/storyboard/P1W1-test.png'
        self.asset.parent.mkdir(parents=True)
        Image.new('RGBA', (100, 100), 'red').save(self.asset)
        self.raw = b'''<page version="2" id="page1" width="100" height="100" dpi="300">
<story format="markdown">Test</story><windows/><render>
<layer key="art" id="art" image="04_objects/test/storyboard/P1W1-test.png"/>
</render></page>'''
        proof_cache._proofs.clear()

    def render(self, raw=None, **options):
        return render_preview(self.root, self.path, raw or self.raw, **options)

    def test_reuses_native_render_across_crops_formats_and_preserves_dpi(self):
        with patch.object(proof_cache.xml, 'page_documents', wraps=proof_cache.xml.page_documents) as load:
            native = self.render()
            small = self.render(crop=(20, 20, 80, 60), max_size=30, image_format='WEBP')
            self.assertEqual(self.render(), native)
            self.assertEqual(load.call_count, 1)
        with Image.open(io.BytesIO(small)) as image:
            self.assertEqual(image.size, (30, 20))
        with Image.open(io.BytesIO(native)) as image:
            self.assertAlmostEqual(image.info['dpi'][0], 300, places=1)

    def test_xml_asset_replacement_and_removal_invalidate_cache(self):
        red = self.render()
        changed = self.raw.replace(b'id="art"', b'id="art" x="10"')
        self.assertNotEqual(self.render(changed), red)
        replacement = self.asset.with_suffix('.new.png')
        Image.new('RGBA', (100, 100), 'blue').save(replacement)
        replacement.replace(self.asset)
        with Image.open(io.BytesIO(self.render())) as image:
            self.assertEqual(image.getpixel((20, 20))[:3], (0, 0, 255))
        self.asset.unlink()
        with self.assertRaisesRegex(RuntimeError, 'canonical PNG does not exist'):
            self.render()

    def test_memory_budget_evicts_old_proofs(self):
        with patch.object(proof_cache, '_limit_bytes', 45_000):
            self.render()
            self.render(self.raw.replace(b'id="art"', b'id="art" x="10"'))
            self.assertEqual(len(proof_cache._proofs), 1)

    def test_screen_cache_survives_memory_reset_without_rendering_or_encoding(self):
        first = self.render(max_size=64, image_format='WEBP')
        proof_cache._proofs.clear()
        with patch.object(proof_cache.xml, 'page_documents', side_effect=AssertionError('No render')), \
             patch.object(preview_images, 'encode', side_effect=AssertionError('No encoding')):
            self.assertEqual(self.render(max_size=64, image_format='WEBP'), first)
        self.assertTrue(list((self.root/'cache/previews').glob('*.bin')))
        self.assertFalse((self.root/'06_print').exists())

    def test_changed_pixels_and_engine_invalidate_persistent_cache(self):
        first = self.render(max_size=64)
        Image.new('RGBA', (100, 100), 'blue').save(self.asset)
        second = self.render(max_size=64)
        self.assertNotEqual(first, second)
        with Image.open(io.BytesIO(second)) as image:
            self.assertEqual(image.getpixel((20, 20))[:3], (0, 0, 255))
        proof_cache._proofs.clear()
        with patch.object(proof_cache, 'engine_revision', return_value='changed-engine'), \
             patch.object(proof_cache.xml, 'page_documents', side_effect=RuntimeError('New render required')):
            with self.assertRaisesRegex(RuntimeError, 'New render required'):
                self.render(max_size=64)

    def test_print_sized_proof_never_uses_screen_disk_cache(self):
        self.render(max_size=64); self.render()
        proof_cache._proofs.clear()
        with patch.object(proof_cache.xml, 'page_documents', side_effect=RuntimeError('Native render')):
            with self.assertRaisesRegex(RuntimeError, 'Native render'):
                self.render()

    def test_disk_budget_and_optional_unwritable_cache(self):
        with patch.object(preview_cache, '_limit_bytes', 8):
            preview_cache.write(self.root, 'one', b'12345')
            preview_cache.write(self.root, 'two', b'67890')
            files=list((self.root/'cache/previews').glob('*.bin'))
            self.assertLessEqual(sum(path.stat().st_size for path in files), 8)
        with patch.object(preview_cache, '_folder', side_effect=PermissionError('Read-only cache')):
            self.assertTrue(self.render(max_size=64))
