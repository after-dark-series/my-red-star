"""Registered mask persistence must preserve pixels, sampling and authored edits."""
from io import BytesIO
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from PIL import Image
import yaml

from render import xml
from render.edit import PrintQualityError
from render.masks import generate, ensure, sync_ignores
from render.resolution import read_registry, record_generated, sampling, sha256
from orchestrator.composition import render_preview
from orchestrator.layer_editor import state, thumbnail
from orchestrator.visibility_preview import state as visibility_state


class MaskTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.path = self.root/'02_pages/page12.xml'
        self.path.parent.mkdir()
        self.source = self.root/'04_objects/eli/foglar/P12W3-eli.png'
        self.source.parent.mkdir(parents=True)
        source = Image.new('RGBA', (32, 24))
        for y in range(3, 22):
            for x in range(4, 29):
                source.putpixel((x, y), (60 if x == 7 else 255, 255, 255,
                                         128 if x == 4 else 250))
        source.save(self.source, dpi=(600, 600))
        image = self.source.relative_to(self.root).as_posix()
        self.path.write_text(f'''<page id="page12" version="2" width="64" height="48" dpi="300">
<story format="markdown">Beze změny.</story><windows>
<window id="P12W3" version="1" renderMode="layers"><geometry type="rectangle">
<position x="0" y="0"/><size width="64" height="48"/><clip x0="0" y0="0" x1="64" y1="48"/>
</geometry></window></windows><render>
<layer key="background" id="background" image="{image}" scale="1"/>
<layer key="P12W3-eli-underpaint" id="P12W3-eli-underpaint" window="P12W3"
 image="{image}" x="8" y="6" rotation="7" scale="1" layersDisabled="false"
 silhouetteFill="#FFFFFF" silhouetteAlphaGain="1.02"><clip x0="9" y0="7" x1="36" y1="31"/></layer>
<layer key="ink" id="ink" window="P12W3" image="{image}" x="8" y="6" rotation="7"
 scale="1" blendMode="multiply"><clip x0="9" y0="7" x1="36" y1="31"/></layer>
</render></page>''')
        self.mask = self.root/'05_masks/eli/foglar/P12W3-eli-mask.png'
        self.catalog = self.root/'05_masks/eli/eli.yaml'

    def pixels(self, raw):
        with Image.open(BytesIO(raw)) as im:
            return im.size, im.tobytes(), im.info.get('dpi')

    def test_migration_is_pixel_exact_and_repeatable_and_keeps_source(self):
        before = self.path.read_bytes()
        source = self.source.read_bytes()
        proof = render_preview(self.root, self.path, before)
        self.assertEqual(generate(self.root, self.path), [self.mask.relative_to(self.root).as_posix()])
        self.assertEqual(self.pixels(proof), self.pixels(render_preview(self.root, self.path, self.path.read_bytes())))
        self.assertEqual(source, self.source.read_bytes())
        node = xml.read(self.path).find("render/layer[@key='P12W3-eli-underpaint']")
        self.assertEqual(node.get('image'), self.mask.relative_to(self.root).as_posix())
        self.assertNotIn('silhouetteAlphaGain', node.attrib)
        with Image.open(self.mask) as im:
            self.assertEqual(im.size, (32, 24))
            self.assertEqual(im.getpixel((5, 5)), (255, 255, 255, 255))
            self.assertEqual(im.getpixel((4, 5))[3], 131)
            self.assertEqual(im.getpixel((0, 0))[3], 0)
        saved = {p: p.read_bytes() for p in (self.path, self.mask, self.catalog)}
        generate(self.root, self.path)
        self.assertEqual(saved, {p: p.read_bytes() for p in saved})
        self.assertFalse((self.root/'orchestrator/usage.json').exists())
        self.assertFalse((self.root/'06_print').exists())

    def test_refresh_uses_recorded_source_and_refuses_to_overwrite_manual_edit(self):
        generate(self.root, self.path)
        with Image.open(self.source) as source:
            changed = source.copy()
        changed.putpixel((5, 5), (0, 0, 0, 40))
        changed.save(self.source)
        generate(self.root, self.path)
        with Image.open(self.mask) as mask:
            self.assertEqual(mask.getpixel((5, 5)), (255, 255, 255, 41))
        Image.new('RGBA', (32, 24), 'red').save(self.mask)
        before = self.path.read_bytes()
        with self.assertRaisesRegex(ValueError, 'ručně změněna'):
            generate(self.root, self.path)
        self.assertEqual(before, self.path.read_bytes())
        with Image.open(self.mask) as mask:
            self.assertEqual(mask.getpixel((0, 0)), (255, 0, 0, 255))

    def test_unknown_history_remains_unknown_and_verified_density_is_inherited(self):
        generate(self.root, self.path)
        self.assertFalse(sampling(self.root, self.mask, read_registry(self.root))['sampling_verified'])
        record_generated(self.root, self.source, (16, 12))  # Known historical 2x interpolation.
        document = xml.read(self.path)
        for node in document.findall('render/layer'):
            node.set('scale', '0.5')
        self.path.write_text(xml.serialize(document))
        generate(self.root, self.path)
        measured = sampling(self.root, self.mask, read_registry(self.root))
        self.assertTrue(measured['sampling_verified'])
        self.assertEqual(measured['samples_per_pixel'], [0.5, 0.5])
        self.assertEqual(measured['evidence']['operation'], 'alpha-mask')

    def test_quality_rejection_and_failed_xml_save_leave_originals(self):
        before = self.path.read_bytes()
        self.path.write_bytes(before.replace(b'scale="1"', b'scale="2"'))
        invalid = self.path.read_bytes()
        with self.assertRaises(PrintQualityError):
            generate(self.root, self.path)
        self.assertEqual(invalid, self.path.read_bytes())
        self.assertFalse(self.mask.exists())
        self.assertFalse(self.catalog.exists())
        self.path.write_bytes(before)
        with patch('render.masks.save_page', side_effect=OSError('write failure')):
            with self.assertRaisesRegex(OSError, 'write failure'):
                generate(self.root, self.path)
        self.assertEqual(before, self.path.read_bytes())
        self.assertFalse(self.mask.exists())
        self.assertFalse(self.catalog.exists())

    def test_identical_white_source_keeps_original_sampling_evidence(self):
        Image.new('RGBA', (32, 24), 'white').save(self.source, dpi=(600, 600))
        record_generated(self.root, self.source, (16, 12))
        original = read_registry(self.root)[sha256(self.source)]
        document = xml.read(self.path)
        for node in document.findall('render/layer'):
            node.set('scale', '0.5')
        self.path.write_text(xml.serialize(document))
        generate(self.root, self.path)
        self.assertEqual(sha256(self.source), sha256(self.mask))
        self.assertEqual(original, read_registry(self.root)[sha256(self.mask)])

    def test_layers_thumbnail_visibility_and_recipes_use_the_mask(self):
        source_catalog = self.root/'04_objects/eli/eli.yaml'
        source_catalog.write_text(yaml.safe_dump({'styles': {'foglar': {'P12W3-eli': {
            'image': self.source.relative_to(self.root).as_posix(), 'referenced_in': [{
                'page': '02_pages/page12.xml', 'object': 'P12W3-eli-underpaint', 'role': 'render-object'}]}}}}))
        generate(self.root, self.path)
        layers = state(self.root, 12, 3)['layers']
        node = next(l for l in layers if l['key'] == 'P12W3-eli-underpaint')
        self.assertTrue(node['artwork'])
        self.assertEqual(node['choices'][0]['style'], 'foglar')
        self.assertTrue(thumbnail(self.root, 12, 3, node['key']))
        preview = visibility_state(self.root, 12, 3)
        self.assertTrue(any(p['key'] == node['key'] and p['controlled'] for p in preview['passes']))
        entry = yaml.safe_load(self.catalog.read_text())['styles']['foglar']['P12W3-eli-mask']
        self.assertEqual(entry['source_image'], self.source.relative_to(self.root).as_posix())
        self.assertEqual(entry['referenced_in'][0]['object'], node['key'])
        usage = yaml.safe_load(source_catalog.read_text())['styles']['foglar']['P12W3-eli']['referenced_in']
        self.assertEqual(len(usage), 1)
        self.assertEqual(usage[0]['role'], 'mask-source')
        self.assertEqual(usage[0]['mask'], node['image'])

    def test_missing_cache_recovers_exact_bytes_without_changing_authored_inputs(self):
        generate(self.root, self.path)
        expected = self.mask.read_bytes()
        original = {p: p.read_bytes() for p in (self.path, self.catalog, self.source)}
        self.mask.unlink()
        ensure(self.root, self.mask)
        self.assertEqual(expected, self.mask.read_bytes())
        self.mask.unlink()
        generate(self.root, self.path)
        self.assertEqual(expected, self.mask.read_bytes())
        self.assertEqual(original, {p: p.read_bytes() for p in original})
        self.mask.unlink()
        self.assertTrue(thumbnail(self.root, 12, 3, 'P12W3-eli-underpaint'))
        self.assertEqual(expected, self.mask.read_bytes())
        self.mask.unlink()
        self.assertTrue(render_preview(self.root, self.path, self.path.read_bytes()))
        self.assertEqual(expected, self.mask.read_bytes())

    def test_only_generated_masks_are_ignored_and_manual_masks_stay_versioned(self):
        generate(self.root, self.path)
        sync_ignores(self.root)
        ignore = self.root/'05_masks/.gitignore'
        self.assertIn('/eli/foglar/P12W3-eli-mask.png', ignore.read_text())
        catalog = yaml.safe_load(self.catalog.read_bytes())
        catalog['styles']['foglar']['P12W3-eli-mask']['generated'] = False
        self.catalog.write_text(yaml.safe_dump(catalog))
        sync_ignores(self.root)
        self.assertNotIn('/eli/foglar/P12W3-eli-mask.png', ignore.read_text())
        self.mask.unlink()
        with self.assertRaisesRegex(ValueError, 'PNG musí být v Gitu'):
            ensure(self.root, self.mask)
