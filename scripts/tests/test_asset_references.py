"""Check real library links so future renames cannot silently drop image references."""
from __future__ import annotations

import ast
import importlib.util
from pathlib import Path
import sys
import unittest

import yaml
from render import assets

ROOT = Path(__file__).resolve().parents[2]


class AssetReferenceTests(unittest.TestCase):
    def test_window_catalog_ids_and_python_png_paths_resolve(self):
        cataloged = set()
        for catalog in [*(ROOT / '04_objects').glob('*/*.yaml'), *(ROOT / '05_masks').glob('*/*.yaml')]:
            data = yaml.safe_load(catalog.read_text())
            for entries in data.get('styles', {}).values():
                for asset_id, entry in entries.items():
                    with self.subTest(catalog=catalog, asset_id=asset_id):
                        image = ROOT / entry['image']
                        if entry['image'].startswith('05_masks/') and entry.get('generated', True) is not False and not image.is_file():
                            from render.masks import ensure
                            ensure(ROOT, image)
                        local = assets.local_record(ROOT, entry['image'])
                        self.assertTrue(assets.resolve(ROOT, image).is_file() or bool(local), str(image))
                        self.assertEqual(asset_id, image.stem)
                        cataloged.add(image)
        for image in [*(ROOT / '04_objects').rglob('P*W*-*.png'), *(ROOT / '05_masks').rglob('P*W*-*.png')]:
            with self.subTest(image=image):
                self.assertRegex(image.stem, r'^P(?:0|[1-9]\d*)W[1-9]\d*-[a-z][a-z0-9-]*$')
                self.assertIn(image, cataloged)
        from render import xml
        pages = list((ROOT / '02_pages').glob('page[0-9]*.xml'))
        if not pages:
            # A new book has a usable library before its first page is authored.
            xml.page_windows(xml.read(ROOT / 'docs/page-template.xml'))
        for page in pages:
            _, _, layers = xml.page_documents(ROOT, page)
            for layer in layers:
                obj = layer['object']
                if obj._png_path:
                    with self.subTest(page=page, layer=obj.id):
                        self.assertTrue(assets.resolve(ROOT, obj.png_path).is_file() or
                                        (obj.disabled and assets.local_record(ROOT,obj.png_path)), obj.png_path)

    def test_every_window_can_attach_its_reference_images(self):
        name = '_asset_reference_generator'
        spec = importlib.util.spec_from_file_location(name, ROOT / 'orchestrator/images.py')
        generator = importlib.util.module_from_spec(spec)
        sys.modules[name] = generator
        self.addCleanup(sys.modules.pop, name, None)
        spec.loader.exec_module(generator)
        # Local preflight only: never instantiate an API client or send a request.
        for manifest in (ROOT / '02_pages').glob('page[0-9]*.xml'):
            with self.subTest(manifest=manifest):
                for key, raw in generator.load_manifest(manifest).items():
                    entry = generator.validate_entry(manifest, key, raw)
                    expected = [(o['Name'], o['Source']) for o in raw['Objects'] if 'Source' in o]
                    # Supplemental identity references do not add scene objects.
                    # A PNG already attached through an object is not attached twice.
                    for index, source in enumerate(raw.get('References', []), start=1):
                        if source not in {path for _, path in expected}:
                            expected.append((f'podklad-{index}', source))
                    style_references = [r for r in entry.references
                                        if r.object_name.startswith(('style-primary:', 'style-interior:'))]
                    self.assertEqual([(r.object_name, r.manifest_path) for r in entry.references
                                      if r not in style_references], expected)
                    self.assertEqual([o.name for o in entry.objects], [o['Name'] for o in raw['Objects']])
                    from render.composition import path_style
                    if path_style(raw['Output']) == 'foglar':
                        from orchestrator.foglar import style_bundle
                        bundle = style_bundle(ROOT)
                        self.assertEqual([r.manifest_path for r in style_references],
                                         ['/my-red-star/'+r['source'] for r in bundle['references']])
                        self.assertEqual([r.sha256 for r in style_references],
                                         [r['sha256'] for r in bundle['references']])
                    for reference in entry.references:
                        self.assertTrue(reference.local_path.is_file())


if __name__ == '__main__':
    unittest.main()
