"""A style reference cannot silently change under an existing version."""
import hashlib
from pathlib import Path
import tempfile
import unittest

from PIL import Image
import yaml

from orchestrator.foglar import style_bundle, attach_style_references


class FoglarReferenceTests(unittest.TestCase):
    def test_project_primary_reference_is_uploaded_once_and_frozen_without_adding_people(self):
        from orchestrator.images import ValidatedEntry, inspect_reference
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            image = root/'04_objects/style/unclassified/reference.png'
            image.parent.mkdir(parents=True)
            Image.new('RGB', (8, 8), '#f4e8d2').save(image)
            manifest = root/'prompts/foglar.yaml'
            manifest.parent.mkdir()
            manifest.write_text(yaml.safe_dump(dict(schema_version=1,style='foglar',version='test-v1',references=[dict(
                source=image.relative_to(root).as_posix(),role='style-primary',
                sha256=hashlib.sha256(image.read_bytes()).hexdigest(),instruction='Drawing only; no additional people')])))
            raw = {'Output':'/my-red-star/03_composition/foglar/001/P1W1.png','Objects':[]}
            entry = ValidatedEntry('P1W1',raw,root/'02_pages/page1.xml',root/'03_composition/foglar/001/P1W1.png',
                758,713,(0,0),None,None,0,[],[],['Scene'],composition_inputs={'Objects':[{'Name':'Daniel'}]})
            attached = attach_style_references(entry,inspect_reference,root)
            repeated = attach_style_references(attached,inspect_reference,root)
            self.assertEqual(len(repeated.references),1)
            self.assertEqual(repeated.references[0].local_path.read_bytes(),image.read_bytes())
            self.assertTrue(repeated.references[0].object_name.startswith('style-primary:'))
            self.assertEqual(repeated.raw['References'],['/my-red-star/04_objects/style/unclassified/reference.png'])
            self.assertEqual(repeated.composition_inputs['Objects'],[{'Name':'Daniel'}])
            self.assertEqual(repeated.composition_inputs['References'],repeated.raw['References'])
            self.assertNotIn('References',entry.raw)
            self.assertEqual(repeated.objects,[])
            Image.new('RGB',(8,8),'black').save(image)
            with self.assertRaisesRegex(ValueError,'změnil bez nové verze'):
                attach_style_references(entry,inspect_reference,root)

    def test_changed_reference_is_refused_until_manifest_is_updated(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            refs = root/'prompts/references/foglar/v1'
            refs.mkdir(parents=True)
            entries = []
            for name, role in [('P7W1.png', 'style-primary'), ('P12W1.png', 'style-interior')]:
                path = refs/name
                Image.new('RGB', (8, 8), 'white').save(path)
                entries.append(dict(source=path.relative_to(root).as_posix(), role=role,
                                    sha256=hashlib.sha256(path.read_bytes()).hexdigest(), instruction='Style only'))
            (root/'prompts/foglar.yaml').write_text(yaml.safe_dump(dict(
                schema_version=1, style='foglar', version='test-v1', references=entries)))
            frozen = style_bundle(root)
            Image.new('RGB', (8, 8), 'black').save(refs/'P7W1.png')
            with self.assertRaisesRegex(ValueError, 'změnil bez nové verze'):
                style_bundle(root)
            self.assertNotEqual(frozen['references'][0]['data'], (refs/'P7W1.png').read_bytes())
