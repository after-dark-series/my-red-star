"""Exercise real cleanup, canvas registration and publication with a fake image API."""
import base64
from contextlib import redirect_stdout
import copy
import importlib.util
from io import BytesIO, StringIO
import json
import os
from pathlib import Path
import shutil
from types import SimpleNamespace
import tempfile
import unittest
from unittest.mock import Mock, patch

from PIL import Image, ImageDraw
import yaml

spec = importlib.util.spec_from_file_location('comic_pipeline_tests', Path(__file__).parents[1] / 'pipeline.py')
pipeline = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pipeline)
gen = pipeline.gen
REPO = gen.ROOT


class PipelineTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve()
        self.addCleanup(patch.stopall)
        patch.object(gen, 'ROOT', self.root).start()
        patch.dict(os.environ, {'OPENAI_PAGE': '1', 'OPENAI_WINDOW': '1', 'OPENAI_API_KEY': 'test-only',
                               'OPENAI_IMAGE_MODEL': 'fake', 'OPENAI_IMAGE_SIZE': '1024x1024'}, clear=True).start()
        self.name = 'P1W1'
        self.manifest = self.root / '03_windows/001/P1W1.yaml'
        self.manifest.parent.mkdir(parents=True)
        self.output = self.root / '03_composition/storyboard/001/P1W1.png'
        self.output.parent.mkdir(parents=True)
        self.data = {'Output': '/my-red-star/03_composition/storyboard/001/P1W1.png',
                     'Window': {'Type': 'S', 'Position': {'X': 10, 'Y': 20},
                                'Size': {'Width': 64, 'Height': 48}, 'Anchor': 'top_left',
                                'Clip': [10, 20, 74, 68]},
                     'Objects': [{'Name': n, 'Box': {'X': 0, 'Y': 0, 'Width': 64, 'Height': 48},
                                  'Description': n} for n in ['Back', 'Front']],
                     'Composition': ['Two overlapping rectangular objects.'],
                     'Decomposition': {'Canvas': 'composition', 'Background': '#00FF00',
                        'Layers': [{'Id': name, 'Members': [member], 'Instruction': f'Only {member}',
                                   'Output': f'/my-red-star/04_objects/{name}/storyboard/P1W1-{name}.png'}
                                  for name, member in [('back', 'Back'), ('front', 'Front')]]}}
        self.save()
        (self.root / 'prompts').mkdir()
        shutil.copy(REPO / 'prompts/background.md', self.root / 'prompts/background.md')
        (self.root / 'scripts').mkdir()
        shutil.copy(REPO / 'scripts/background.py', self.root / 'scripts/background.py')
        (self.root / 'Makefile').write_text(f'background:\n\t@{REPO}/.venv/bin/python scripts/background.py\n')
        self.images = []
        for rect, color in [((8, 8, 38, 38), '#555555'), ((25, 20, 55, 43), 'white')]:
            image = Image.new('RGBA', (64, 48))
            ImageDraw.Draw(image).rectangle(rect, fill=color)
            self.images.append(image)
        source = Image.new('RGBA', (64, 48), 'white')
        for layer in self.images:
            source.alpha_composite(layer)
        source.save(self.output)

    def save(self):
        self.manifest.write_text(yaml.safe_dump({self.name: self.data}, sort_keys=False))

    def response(self, layer):
        box = pipeline.canvas_geometry((64, 48), (1024, 1024))
        canvas = Image.new('RGBA', (1024, 1024), '#00FF00')
        scaled = layer.resize((box[2] - box[0], box[3] - box[1]), Image.Resampling.NEAREST)
        canvas.alpha_composite(scaled, tuple(box[:2]))
        stream = BytesIO()
        canvas.save(stream, format='PNG')
        return SimpleNamespace(data=[SimpleNamespace(b64_json=base64.b64encode(stream.getvalue()).decode())])

    def run_decompose(self, dry=False, side_effect=None):
        client = Mock()
        client.images.edit.side_effect = side_effect or [self.response(image) for image in self.images]
        with patch.object(gen, 'import_openai_client', return_value=Mock(return_value=client)) as factory, \
             redirect_stdout(StringIO()):
            run = pipeline.decompose(SimpleNamespace(dry_run=dry, overwrite=False))
        return run, client, factory

    def test_selected_layer_extracts_only_requested_group(self):
        original = self.output.read_bytes()
        other = gen.resolve_project_path(self.data['Decomposition']['Layers'][0]['Output'], 'Output')
        other.parent.mkdir(parents=True); other.write_bytes(b'existing unrelated output')
        with patch.dict(os.environ, {'OPENAI_DECOMPOSITION_LAYER':'front'}):
            run, client, _ = self.run_decompose(side_effect=[self.response(self.images[1])])
        self.assertEqual(client.images.edit.call_count, 1)
        request = json.loads((run/'request.json').read_text())
        self.assertEqual([layer['Id'] for layer in request['layers']], ['front'])
        self.assertEqual(other.read_bytes(), b'existing unrelated output')
        self.assertEqual(self.output.read_bytes(), original)
        self.assertEqual(json.loads((run/'comparison.json').read_text())['scope'], 'selected-layer-only')
        self.assertTrue(gen.resolve_project_path(self.data['Decomposition']['Layers'][1]['Output'], 'Output').exists())

    def test_unknown_selected_layer_fails_before_api(self):
        with patch.dict(os.environ, {'OPENAI_DECOMPOSITION_LAYER':'typo'}), \
             patch.object(gen, 'import_openai_client') as factory:
            with self.assertRaisesRegex(gen.AppError, 'exactly one'):
                pipeline.decompose(SimpleNamespace(dry_run=False, overwrite=False))
            factory.assert_not_called()

    def test_end_to_end_retains_canvas_comparison_catalogs_and_source(self):
        original = self.output.read_bytes()
        # Decomposition is independent of original avatar availability.
        self.data['Objects'][0]['Source'] = '/my-red-star/04_objects/back/storyboard/missing-avatar.png'
        self.save()
        run, client, _ = self.run_decompose()
        self.assertEqual(client.images.edit.call_count, 2)
        usage=json.loads((self.root/'orchestrator/usage.json').read_text())
        self.assertEqual(sum(m['calls'] for m in usage['months'].values()),2)
        self.assertEqual(sum(m['input_images'] for m in usage['months'].values()),2)
        self.assertEqual(original, self.output.read_bytes())
        for subject in ['back', 'front']:
            output = self.root / f'04_objects/{subject}/storyboard/P1W1-{subject}.png'
            with Image.open(output) as image:
                self.assertEqual(image.size, (64, 48))
                self.assertEqual(image.getpixel((0, 0)), (0, 0, 0, 0))
                self.assertEqual(image.mode, 'RGBA')
                if subject == 'front':
                    self.assertEqual(image.getpixel((40, 30)), (255, 255, 255, 255))
            data = yaml.safe_load((output.parent.parent / f'{subject}.yaml').read_text())
            self.assertEqual(data['styles']['storyboard'][output.stem]['sha256'], gen.sha256_file(output))
        comparison = json.loads((run / 'comparison.json').read_text())
        self.assertTrue(comparison['advisory_only'])
        self.assertLess(comparison['changed_fraction'], 0.08)
        self.assertTrue((run / 'difference.png').exists())
        proposal = (run / 'P1W1.py').read_text()
        self.assertEqual(proposal.count('.set_position(10, 20)'), 2)
        self.assertFalse((self.root / 'render').exists())
        client.close.assert_called_once()

    def test_cover_xml_decomposition_and_invalid_selection(self):
        import xml.etree.ElementTree as ET
        from render.xml import write_window
        data = json.loads(json.dumps(self.data).replace('P1W1', 'P0W1'))
        data['Output'] = '/my-red-star/03_composition/watercolor/000/P0W1-rock.png'
        source = self.root / '03_composition/watercolor/000/P0W1-rock.png'
        source.parent.mkdir(parents=True)
        shutil.copy(self.output, source)
        page = ET.Element('page', id='page0', version='2', width='64', height='48', dpi='300')
        ET.SubElement(page, 'story', format='markdown')
        ET.SubElement(page, 'windows').append(write_window('P0W1', data))
        ET.SubElement(page, 'render')
        from render.composition_snapshot import record
        record(self.root, page, 'P0W1', source, data)
        manifest = self.root / '02_pages/page0.xml'
        manifest.parent.mkdir()
        ET.ElementTree(page).write(manifest, encoding='utf-8')
        original = manifest.read_bytes()
        with patch.dict(os.environ, OPENAI_PAGE='0'):
            run, client, _ = self.run_decompose()
        self.assertEqual(client.images.edit.call_count, 2)
        self.assertEqual(json.loads((run / 'request.json').read_text())['entry'], 'P0W1')
        self.assertEqual(manifest.read_bytes(), original)
        self.assertTrue((self.root / '04_objects/back/watercolor/P0W1-back.png').exists())
        for page_number, window in [('-1', '1'), ('0', '0')]:
            with patch.dict(os.environ, OPENAI_PAGE=page_number, OPENAI_WINDOW=window):
                with self.assertRaises(gen.AppError):
                    pipeline.selected_entry(references=False)

    def test_failed_second_extraction_does_not_publish_first(self):
        with self.assertRaisesRegex(gen.ImageAPIError, 'OpenAI request failed'):
            self.run_decompose(side_effect=[self.response(self.images[0]), RuntimeError('fake outage')])
        self.assertFalse((self.root / '04_objects').exists())
        self.assertTrue(self.output.exists())

    def test_existing_output_fails_before_api(self):
        output = gen.resolve_project_path(self.data['Decomposition']['Layers'][0]['Output'], 'Output')
        output.parent.mkdir(parents=True)
        output.write_bytes(b'approved')
        with patch.object(gen, 'import_openai_client') as factory:
            with self.assertRaisesRegex(gen.AppError, 'Refusing to overwrite'):
                pipeline.decompose(SimpleNamespace(dry_run=False, overwrite=False))
        factory.assert_not_called()
        self.assertEqual(output.read_bytes(), b'approved')

    def test_full_canvas_background_and_explicit_empty_layer(self):
        self.data['Decomposition']['Layers'][1]['AllowEmpty'] = True
        self.save()
        self.images = [Image.new('RGBA', (64, 48), '#888888'), Image.new('RGBA', (64, 48))]
        run, _, _ = self.run_decompose()
        with Image.open(run / 'back.png') as back, Image.open(run / 'front.png') as front:
            self.assertEqual(back.getchannel('A').getextrema()[1], 255)
            self.assertEqual(front.getchannel('A').getextrema(), (0, 0))
            self.assertEqual(back.size, (64, 48))

    def test_actual_composition_canvas_wins_over_stale_yaml(self):
        Image.new('RGBA', (80, 60), 'white').save(self.output)
        run, _, _ = self.run_decompose(dry=True)
        request = json.loads((run / 'request.json').read_text())
        self.assertEqual(request['canvas'], [80, 60])
        entry = gen.validate_entry(self.manifest, self.name, self.data)
        report, _ = pipeline.compare_images(Image.new('RGBA', (80, 60), 'white'),
                                             Image.new('RGBA', (80, 60), 'white'), entry, {})
        self.assertTrue(report['geometry_warning'])

    def test_wrapper_preserves_explicit_settings_and_needs_no_env_file(self):
        import subprocess
        wrapper = self.root / 'scripts/image-pipeline.sh'
        shutil.copy(REPO / 'scripts/image-pipeline.sh', wrapper)
        interpreter = self.root / '.venv/bin/python'
        interpreter.parent.mkdir(parents=True)
        interpreter.write_text('#!/bin/bash\nprintf "%s %s %s\\n" "$OPENAI_PAGE" "$OPENAI_WINDOW" "$OPENAI_DRY_RUN"\n')
        interpreter.chmod(0o755)
        env = dict(os.environ, OPENAI_PAGE='7', OPENAI_WINDOW='2', OPENAI_DRY_RUN='true')
        self.assertEqual(subprocess.check_output(['bash', str(wrapper), 'composition'], env=env, text=True).strip(), '7 2 true')
        (self.root / 'artifacts').mkdir()
        (self.root / 'artifacts/.env').write_text('OPENAI_PAGE=1\nOPENAI_WINDOW=1\nOPENAI_DRY_RUN=false\n')
        self.assertEqual(subprocess.check_output(['bash', str(wrapper), 'decomposition'], env=env, text=True).strip(), '7 2 true')

    def test_plan_dry_run_without_source_or_credentials(self):
        self.output.unlink()
        os.environ.pop('OPENAI_API_KEY')
        run, client, factory = self.run_decompose(dry=True)
        factory.assert_not_called()
        self.assertFalse((self.root / '04_objects').exists())
        self.assertFalse(json.loads((run / 'request.json').read_text())['composition_present'])
        self.assertIn('Return an image, not coordinates', (run / 'back.prompt.txt').read_text())

    def test_validation_rejects_missing_duplicate_unknown_and_input_overwrite(self):
        cases=[]
        data=copy.deepcopy(self.data); data['Decomposition']['Layers'].pop(); cases.append(data)
        data=copy.deepcopy(self.data); data['Decomposition']['Layers'][1]['Members']=['Back']; cases.append(data)
        data=copy.deepcopy(self.data); data['Decomposition']['Layers'][1]['Members']=['Unknown']; cases.append(data)
        data=copy.deepcopy(self.data); data['Objects'][0]['Source']=data['Decomposition']['Layers'][0]['Output']; cases.append(data)
        data=copy.deepcopy(self.data); data['Decomposition']['Layers'][0]['Output']='/my-red-star/04_objects/../../bad.png'; cases.append(data)
        for data in cases:
            with self.subTest(data=data), self.assertRaises(gen.AppError):
                gen.validate_entry(self.manifest, self.name, data, resolve_sources=False)

    def test_grouped_members_are_valid(self):
        layers=self.data['Decomposition']['Layers']
        layers[0]['Members']=['Back','Front']; layers.pop()
        gen.validate_entry(self.manifest, self.name, self.data)

    def test_incompatible_api_canvas_is_not_silently_cropped(self):
        image=Image.new('RGB',(100,200),'green'); buffer=BytesIO(); image.save(buffer,format='PNG')
        with self.assertRaisesRegex(gen.AppError, 'incompatible canvas'):
            pipeline.restore_canvas(buffer.getvalue(), (1024,1024), [0,128,1024,896], (64,48))

    def test_same_canvas_geometry_and_advisory_large_difference(self):
        self.assertEqual(pipeline.canvas_geometry((64,48),(1024,1024)),[16,140,1008,884])
        entry=gen.validate_entry(self.manifest,self.name,self.data)
        report,_=pipeline.compare_images(Image.new('RGBA',(64,48),'white'),Image.new('RGBA',(64,48),'black'),entry,{})
        self.assertTrue(report['warning'])
        self.assertEqual(report['changed_fraction'],1)


class RepositoryPlanTests(unittest.TestCase):
    def test_all_plans_cover_members_and_have_unique_nonexistent_destinations(self):
        destinations=set()
        for path in (REPO/'02_pages').glob('page[0-9]*.xml'):
            for name,data in gen.load_manifest(path).items():
                with self.subTest(manifest=path), patch.object(gen,'ROOT',REPO):
                    if data.get('Creation') and not data['Creation']['storyboard'].get('image'):
                        # The former geometric backfill is layout metadata, not an illustrated storyboard.
                        with self.assertRaisesRegex(ValueError,'Chybí obrazový storyboard|chybí vlastní kanonický avatar'):
                            gen.validate_entry(path,name,data)
                        continue
                    if data.get('Creation'):
                        from orchestrator.creation_inputs import subjects
                        try: subjects(REPO,data['Creation'])
                        except ValueError as exc:
                            # Missing own canon is an explicit new preflight block, not a borrowed identity.
                            self.assertIn('chybí vlastní kanonický avatar',str(exc))
                            with self.assertRaisesRegex(ValueError,'chybí vlastní kanonický avatar'):
                                gen.validate_entry(path,name,data)
                            continue
                    entry=gen.validate_entry(path,name,data)
                    plan=(gen.validate_decomposition(name,entry.raw) if 'Description' not in entry.raw
                          or 'Decomposition' in entry.raw else {'Layers':[]})
                    for layer in plan['Layers']:
                        target=gen.resolve_project_path(layer['Output'],'Output')
                        self.assertNotIn(target,destinations)
                        destinations.add(target)


if __name__=='__main__':
    unittest.main()
