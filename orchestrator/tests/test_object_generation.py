"""Single-object selection, real alpha cleanup, API routing and safe publication."""
import base64
from contextlib import redirect_stdout
from io import BytesIO, StringIO
import json
import os
from pathlib import Path
import subprocess
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from PIL import Image, ImageDraw
import yaml

import test_pipeline as fixtures

pipeline, gen, REPO = fixtures.pipeline, fixtures.gen, fixtures.REPO


class ObjectGenerationTests(unittest.TestCase):
    setUp = fixtures.PipelineTests.setUp
    save = fixtures.PipelineTests.save

    def configure(self):
        os.environ.update(OPENAI_OBJECT='Back',
                          OPENAI_OBJECT_OUTPUT='04_objects/back/storyboard/P1W1-back.png')

    def run_object(self, dry=False, failure=None):
        image = Image.new('RGB', (128, 96), '#00FF00')
        ImageDraw.Draw(image).rectangle((32, 24, 96, 72), fill='white')
        buffer = BytesIO()
        image.save(buffer, format='PNG')
        response = SimpleNamespace(data=[SimpleNamespace(b64_json=base64.b64encode(buffer.getvalue()).decode())])
        client = Mock()
        client.images.generate.return_value = response
        client.images.edit.return_value = response
        if failure:
            client.images.generate.side_effect = failure
        with patch.object(gen, 'import_openai_client', return_value=Mock(return_value=client)) as factory, \
             redirect_stdout(StringIO()):
            run = pipeline.generate_object(SimpleNamespace(dry_run=dry, overwrite=False))
        return run, client, factory

    def test_single_object_no_scene_or_other_reference_and_real_cleanup(self):
        self.configure()
        self.data['Objects'][1]['Source'] = '/my-red-star/04_objects/missing.png'
        self.data['Composition'] = ['Include a giant pineapple with Front.']
        self.save()
        original = self.manifest.read_bytes(), self.output.read_bytes()
        run, client, _ = self.run_object()
        client.images.generate.assert_called_once()
        usage=json.loads((self.root/'orchestrator/usage.json').read_text())
        self.assertEqual(sum(m['calls'] for m in usage['months'].values()),1)
        client.images.edit.assert_not_called()
        prompt = client.images.generate.call_args.kwargs['prompt']
        self.assertNotIn('pineapple', prompt)
        self.assertNotIn('Name: Front', prompt)
        output = self.root / os.environ['OPENAI_OBJECT_OUTPUT']
        with Image.open(output) as im:
            self.assertEqual(im.size, (128, 96))
            self.assertEqual(im.getpixel((0, 0)), (0, 0, 0, 0))
            self.assertEqual(im.getpixel((60, 40)), (255, 255, 255, 255))
        catalog = yaml.safe_load((output.parent.parent / 'back.yaml').read_text())
        self.assertEqual(catalog['styles']['storyboard']['P1W1-back']['sha256'], gen.sha256_file(output))
        self.assertEqual(original, (self.manifest.read_bytes(), self.output.read_bytes()))
        self.assertFalse((self.root / 'render').exists())
        client.close.assert_called_once()
        self.assertTrue((run / 'selected.yaml').exists())

    def test_selected_source_uses_edit_and_immutable_attachment(self):
        self.configure()
        self.data['Objects'][0]['Source'] = '/my-red-star/03_composition/storyboard/001/P1W1.png'
        self.save()
        run, client, _ = self.run_object()
        client.images.edit.assert_called_once()
        client.images.generate.assert_not_called()
        self.assertEqual((run / 'attachment-1.png').read_bytes(), self.output.read_bytes())

    def test_scene_context_is_second_attachment_with_separate_role(self):
        self.configure()
        self.data['Objects'][0]['Source'] = '/my-red-star/03_composition/storyboard/001/P1W1.png'
        self.save()
        os.environ['OPENAI_OBJECT_CONTEXT_IMAGE'] = '03_composition/storyboard/001/P1W1.png'
        run, client, _ = self.run_object()
        args = client.images.edit.call_args.kwargs
        self.assertEqual(len(args['image']), 2)
        self.assertIn('Attachment 2 is SCENE CONTEXT ONLY', args['prompt'])
        roles = [a['role'] for a in json.loads((run / 'request.json').read_text())['attachments']]
        self.assertEqual(roles, ['object-identity', 'scene-context'])
        self.assertEqual((run / 'attachment-2.png').read_bytes(), self.output.read_bytes())

    def test_context_without_identity_source_still_uses_edit(self):
        self.configure()
        os.environ.update(OPENAI_OBJECT_CONTEXT_IMAGE='03_composition/storyboard/001/P1W1.png',
                          OPENAI_OBJECT_USE_SOURCE='false')
        _, client, _ = self.run_object()
        self.assertEqual(len(client.images.edit.call_args.kwargs['image']), 1)
        client.images.generate.assert_not_called()

    def test_text_only_and_dry_run_do_not_need_sources_or_key(self):
        self.configure()
        os.environ['OPENAI_OBJECT_USE_SOURCE'] = 'false'
        os.environ.pop('OPENAI_API_KEY')
        self.data['Objects'][0]['Source'] = '/my-red-star/missing.png'
        self.save()
        run, _, factory = self.run_object(dry=True)
        factory.assert_not_called()
        self.assertEqual(json.loads((run / 'request.json').read_text())['attachments'], [])
        self.assertFalse((self.root / '04_objects').exists())

    def test_invalid_selection_and_destination_fail_before_api(self):
        self.configure()
        cases = [('OPENAI_OBJECT', ''), ('OPENAI_OBJECT', 'back'),
                 ('OPENAI_OBJECT_OUTPUT', ''), ('OPENAI_OBJECT_OUTPUT', '03_composition/wrong.png'),
                 ('OPENAI_OBJECT_OUTPUT', '04_objects/back/storyboard/avatar.png'),
                 ('OPENAI_OBJECT_OUTPUT', '04_objects/../../../outside.png')]
        for key, value in cases:
            with self.subTest(key=key, value=value), patch.dict(os.environ, {key: value}), \
                 patch.object(gen, 'import_openai_client') as factory:
                with self.assertRaises(gen.AppError):
                    pipeline.generate_object(SimpleNamespace(dry_run=False, overwrite=False))
                factory.assert_not_called()

    def test_existing_output_requires_explicit_overwrite(self):
        self.configure()
        output = self.root / os.environ['OPENAI_OBJECT_OUTPUT']
        output.parent.mkdir(parents=True)
        output.write_bytes(b'approved')
        with patch.object(gen, 'import_openai_client') as factory:
            with self.assertRaisesRegex(gen.AppError, 'Refusing to overwrite'):
                pipeline.generate_object(SimpleNamespace(dry_run=False, overwrite=False))
            factory.assert_not_called()
        self.assertEqual(output.read_bytes(), b'approved')

    def test_overwrite_preserves_metadata_and_backs_up_previous(self):
        self.configure()
        output = self.root / os.environ['OPENAI_OBJECT_OUTPUT']
        output.parent.mkdir(parents=True)
        output.write_bytes(b'previous')
        catalog = output.parent.parent / 'back.yaml'
        catalog.write_text(yaml.safe_dump({'styles': {'storyboard': {'P1W1-back': {
            'face': 'faceless', 'referenced_in': [{'page': 'render/page1.py'}]}}}}))
        os.environ['OPENAI_OVERWRITE'] = 'true'
        run, _, _ = self.run_object()
        self.assertEqual((run / 'before.png').read_bytes(), b'previous')
        self.assertEqual(yaml.safe_load(catalog.read_text())['styles']['storyboard']['P1W1-back']['face'], 'faceless')

    def test_api_failure_leaves_canon_unchanged(self):
        self.configure()
        with self.assertRaisesRegex(RuntimeError, 'outage'):
            self.run_object(failure=RuntimeError('outage'))
        self.assertFalse((self.root / '04_objects').exists())

    def test_canvas_fit_preserves_foreground_near_bottom_edge(self):
        raw = Image.new('RGBA', (100, 100), '#00FF00')
        ImageDraw.Draw(raw).rectangle((70, 80, 89, 94), fill='white')
        stream = BytesIO()
        raw.save(stream, format='PNG')
        fitted = pipeline.fit_object_canvas(stream.getvalue(), (200, 100))
        self.assertEqual(fitted.size, (200, 100))
        self.assertEqual(fitted.getpixel((125, 90)), (255, 255, 255, 255))
        self.assertEqual(fitted.getpixel((0, 90)), (0, 255, 0, 255))

    def test_concurrent_catalog_change_is_not_overwritten(self):
        self.configure()
        catalog = self.root / '04_objects/back/back.yaml'
        original_run = subprocess.run

        def cleanup_then_edit(*args, **kwargs):
            result = original_run(*args, **kwargs)
            catalog.parent.mkdir(parents=True, exist_ok=True)
            catalog.write_text('concurrent: authoring\n')
            return result

        with patch.object(pipeline.subprocess, 'run', side_effect=cleanup_then_edit):
            with self.assertRaisesRegex(gen.AppError, 'changed during generation'):
                self.run_object()
        self.assertEqual(catalog.read_text(), 'concurrent: authoring\n')
        self.assertFalse((self.root / os.environ['OPENAI_OBJECT_OUTPUT']).exists())

    def test_failed_catalog_publication_rolls_back_png(self):
        self.configure()
        original_copy = gen.copy_atomic

        def fail_catalog(source, destination):
            if destination.name == 'back.yaml':
                raise OSError('disk failure')
            return original_copy(source, destination)

        with patch.object(gen, 'copy_atomic', side_effect=fail_catalog):
            with self.assertRaisesRegex(OSError, 'disk failure'):
                self.run_object()
        self.assertFalse((self.root / os.environ['OPENAI_OBJECT_OUTPUT']).exists())
        self.assertFalse((self.root / '04_objects/back/back.yaml').exists())

    def test_make_aliases_and_env_override(self):
        for target, stage in [('yaml-to-composition', 'composition'), ('yaml-to-object', 'object')]:
            command = subprocess.check_output(['make', '-n', target], cwd=REPO, text=True)
            self.assertIn(f'./scripts/{stage}.sh', command)
        import shutil
        wrapper = self.root / 'scripts/image-pipeline.sh'
        shutil.copy(REPO / 'scripts/image-pipeline.sh', wrapper)
        interpreter = self.root / '.venv/bin/python'
        interpreter.parent.mkdir(parents=True)
        interpreter.write_text('#!/bin/bash\nprintf "%s|%s|%s|%s\\n" "$OPENAI_OBJECT" "$OPENAI_OBJECT_OUTPUT" "$OPENAI_OBJECT_USE_SOURCE" "$OPENAI_OBJECT_CONTEXT_IMAGE"\n')
        interpreter.chmod(0o755)
        (self.root / 'artifacts').mkdir()
        (self.root / 'artifacts/.env').write_text('OPENAI_OBJECT=wrong\nOPENAI_OBJECT_OUTPUT=wrong\nOPENAI_OBJECT_USE_SOURCE=true\nOPENAI_OBJECT_CONTEXT_IMAGE=wrong\n')
        env = dict(os.environ, OPENAI_OBJECT='Fat Swimmer', OPENAI_OBJECT_OUTPUT='chosen.png', OPENAI_OBJECT_USE_SOURCE='false', OPENAI_OBJECT_CONTEXT_IMAGE='panel.png')
        result = subprocess.check_output(['bash', str(wrapper), 'object'], env=env, text=True)
        self.assertEqual(result.strip(), 'Fat Swimmer|chosen.png|false|panel.png')
