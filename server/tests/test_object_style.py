"""Real HTTP conversion contract with a fake image provider and disposable catalogs."""
import base64
import io
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from PIL import Image, ImageDraw
from starlette.testclient import TestClient
import yaml

from orchestrator.service import PlanningService
from server.app import create_app


class ObjectStyleTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.source = self.root / '04_objects/max/watercolor/P1W1-max.png'
        self.source.parent.mkdir(parents=True)
        image = Image.new('RGBA', (80, 120))
        draw = ImageDraw.Draw(image)
        draw.rectangle((20, 10, 60, 110), fill='white')
        draw.line((20, 10, 20, 110), fill='black', width=3)
        image.save(self.source)
        self.before = self.source.read_bytes()
        self.catalog = self.source.parents[1] / 'max.yaml'
        self.catalog.write_text(yaml.safe_dump({'styles': {'watercolor': {'P1W1-max': {
            'image': self.source.relative_to(self.root).as_posix(), 'face': 'faceless',
            'description': 'Standing Max'}}}}))
        self.catalog_before = self.catalog.read_bytes()
        self.output = self.source.parents[1] / 'foglar/P1W1-max.png'
        self.sdk = Mock()
        self.sdk.images.edit.side_effect = self.respond
        self.factory = Mock(return_value=self.sdk)
        self.service = PlanningService(self.root, {'OPENAI_API_KEY': 'test-only-secret'},
                                       style_client_factory=self.factory)
        self.client = self.enterContext(TestClient(create_app(self.root, {}, service=self.service),
                                                   base_url='http://127.0.0.1:8770'))
        self.url = '/object/max/foglar'
        self.body = {'type': 'watercolor', 'name': self.source.name, 'width_mm': 20}

    @staticmethod
    def response(image):
        buffer = io.BytesIO()
        image.save(buffer, format='PNG')
        return SimpleNamespace(data=[SimpleNamespace(b64_json=base64.b64encode(buffer.getvalue()).decode())])

    def respond(self, **kwargs):
        return self.response(Image.open(kwargs['image'][0]).copy())

    def assert_preserved(self):
        self.assertEqual(self.source.read_bytes(), self.before)
        self.assertEqual(self.catalog.read_bytes(), self.catalog_before)
        self.assertFalse(self.output.exists())

    def test_dry_run_prepares_prompt_without_provider_or_catalog_changes(self):
        response = self.client.post(self.url, json={**self.body, 'dry_run': True})
        self.assertEqual(response.status_code, 200, response.text)
        result = response.json()
        self.assertEqual(result['output_px'], [473, 709])
        self.assertEqual(result['generation_ppi'], 600)
        self.assertEqual(result['integration'], 'not-activated')
        prompt = (self.root / result['audit'] / 'prompt.txt').read_text()
        self.assertIn((Path(__file__).resolve().parents[2] / 'prompts/foglar.md').read_text().strip(), prompt)
        self.assertIn('CONVERSION OUTPUT CONTRACT', prompt)
        self.assertIn('flat RGB #00FF00', prompt)
        self.factory.assert_not_called()
        self.assertFalse((self.root / 'orchestrator/usage.json').exists())
        self.assert_preserved()

    def test_success_registers_new_cutout_and_native_evidence_only(self):
        response = self.client.post(self.url, json=self.body)
        self.assertEqual(response.status_code, 201, response.text)
        result = response.json()
        self.assertEqual(result['status'], 'generated')
        self.assertTrue(result['visual_review_required'])
        self.assertEqual(self.source.read_bytes(), self.before)
        with Image.open(self.output) as image:
            self.assertEqual(image.size, (473, 709))
            self.assertEqual(image.getchannel('A').getextrema(), (0, 255))
            self.assertEqual(image.getpixel((236, 350)), (255, 255, 255, 255))
        styles = yaml.safe_load(self.catalog.read_bytes())['styles']
        self.assertEqual(styles['watercolor'], yaml.safe_load(self.catalog_before)['styles']['watercolor'])
        self.assertEqual(styles['foglar']['P1W1-max']['face'], 'faceless')
        self.assertEqual(styles['foglar']['P1W1-max']['status'], 'generated')
        from render.resolution import read_registry
        self.assertEqual(read_registry(self.root)[result['sha256']]['samples_per_output_pixel'], [1, 1])
        self.assertTrue((self.root / 'orchestrator/usage.json').exists())
        self.assertFalse((self.root / '02_pages').exists())
        self.factory.assert_called_once_with(api_key='test-only-secret', max_retries=0)
        self.sdk.close.assert_called_once()
        self.assertEqual(self.client.post(self.url, json=self.body).status_code, 409)
        self.assertEqual(self.sdk.images.edit.call_count, 1)

    def test_invalid_input_and_impossible_resolution_fail_before_provider(self):
        for body in ({}, {**self.body, 'extra': 1}, {**self.body, 'type': 'unknown'},
                     {**self.body, 'name': '../x.png'}, {**self.body, 'width_mm': True},
                     {**self.body, 'width_mm': 0}, {**self.body, 'dry_run': 'true'}):
            with self.subTest(body=body):
                self.assertEqual(self.client.post(self.url, json=body).status_code, 400)
        self.assertEqual(self.client.post(self.url, json={**self.body, 'width_mm': 420}).status_code, 422)
        self.factory.assert_not_called()
        self.assert_preserved()

    def test_visual_style_and_avatar_are_real_frozen_attachments(self):
        avatar = self.root/'04_objects/max/foglar/max-standing.png'
        avatar.parent.mkdir(parents=True)
        Image.new('RGB', (36, 60), '#202020').save(avatar)
        catalog = yaml.safe_load(self.catalog.read_bytes())
        catalog['kind'] = 'character'
        catalog['identity_reference'] = avatar.relative_to(self.root).as_posix()
        self.catalog.write_text(yaml.safe_dump(catalog))
        seen = []
        def capture(**kwargs):
            for stream in kwargs['image']:
                seen.append(stream.read()); stream.seek(0)
            return self.respond(**kwargs)
        self.sdk.images.edit.side_effect = capture
        response = self.client.post(self.url, json=self.body)
        self.assertEqual(response.status_code, 201, response.text)
        result = response.json()
        audit = self.root/result['audit']
        request = json.loads((audit/'request.json').read_text())
        from orchestrator.foglar import style_bundle
        self.assertEqual(request['style_version'], style_bundle()['version'])
        self.assertEqual([ref['role'] for ref in request['references']],
                         ['style-primary', 'object-identity'])
        self.assertEqual(len(seen), 3)
        for index, raw in enumerate(seen[1:], start=2):
            self.assertEqual(raw, (audit/f'attachment-{index:02d}.png').read_bytes())
        self.assertEqual(seen[-1], avatar.read_bytes())
        prompt = self.sdk.images.edit.call_args.kwargs['prompt']
        self.assertIn('Attachment 3: object-identity', prompt)
        self.assertIn('dark hair and clothing keep their dark ink mass', prompt)
        record = yaml.safe_load(self.catalog.read_bytes())['styles']['foglar']['P1W1-max']
        self.assertEqual(record['provenance']['references'], request['references'])
        self.assertEqual(self.source.read_bytes(), self.before)
        self.assertFalse((self.root/'02_pages').exists())

    def test_character_cannot_use_another_character_or_skip_its_master(self):
        for identity, message in [('04_objects/astrid/foglar/astrid.png', 'vlastní hlavní avatar'),
                                  ('04_objects/max/storyboard/max-standing.png', 'Nejdřív převeď')]:
            with self.subTest(identity=identity):
                catalog = yaml.safe_load(self.catalog_before)
                catalog.update(kind='character', identity_reference=identity)
                self.catalog.write_text(yaml.safe_dump(catalog))
                response = self.client.post(self.url, json=self.body)
                self.assertEqual(response.status_code, 422, response.text)
                self.assertIn(message, response.text)
                self.factory.assert_not_called()
                self.assertFalse(self.output.exists())

    def test_original_own_master_can_bootstrap_before_other_poses(self):
        catalog = yaml.safe_load(self.catalog_before)
        catalog.update(kind='character', identity_reference=self.source.relative_to(self.root).as_posix())
        self.catalog.write_text(yaml.safe_dump(catalog))
        response = self.client.post(self.url, json={**self.body, 'dry_run': True})
        self.assertEqual(response.status_code, 200, response.text)
        self.factory.assert_not_called()

    def test_conflicts_and_symlinks_fail_before_provider(self):
        self.output.parent.mkdir()
        self.output.write_bytes(b'other author')
        self.assertEqual(self.client.post(self.url, json=self.body).status_code, 409)
        self.assertEqual(self.output.read_bytes(), b'other author')
        self.output.unlink()
        other = self.source.with_name('other.png')
        self.source.rename(other)
        self.source.symlink_to(other)
        self.assertEqual(self.client.post(self.url, json=self.body).status_code, 422)
        self.factory.assert_not_called()

    def test_referenced_missing_output_cannot_activate_page_indirectly(self):
        pages = self.root / '02_pages'
        pages.mkdir()
        page = pages / 'page1.xml'
        content = '<page><render><layer image="04_objects/max/foglar/P1W1-max.png"/></render></page>'
        page.write_text(content)
        self.assertEqual(self.client.post(self.url, json=self.body).status_code, 409)
        self.assertEqual(page.read_text(), content)
        self.factory.assert_not_called()
        self.assert_preserved()

    def test_undersized_response_never_upscales_or_publishes(self):
        self.sdk.images.edit.side_effect = lambda **kw: self.response(Image.new('RGB', (80, 120), 'white'))
        response = self.client.post(self.url, json=self.body)
        self.assertEqual(response.status_code, 422, response.text)
        self.assertIn('refusing to upscale', response.text)
        self.assert_preserved()
        self.assertFalse((self.root / 'orchestrator/raster_provenance.xml').exists())

    def test_provider_failure_redacts_secret_and_counts_attempt(self):
        self.sdk.images.edit.side_effect = RuntimeError('test-only-secret should never be returned')
        response = self.client.post(self.url, json=self.body)
        self.assertEqual(response.status_code, 502, response.text)
        self.assertNotIn('test-only-secret', response.text)
        audit = self.root / response.json()['error']['audit']
        self.assertNotIn('test-only-secret', (audit / 'result.json').read_text())
        self.assertTrue((self.root / 'orchestrator/usage.json').exists())
        self.assert_preserved()

    def test_concurrent_catalog_edit_survives_completed_generation(self):
        def edit(**kwargs):
            self.catalog.write_text('concurrent author edit\n')
            return self.respond(**kwargs)
        self.sdk.images.edit.side_effect = edit
        response = self.client.post(self.url, json=self.body)
        self.assertEqual(response.status_code, 409, response.text)
        self.assertEqual(self.catalog.read_text(), 'concurrent author edit\n')
        self.assertEqual(self.source.read_bytes(), self.before)
        self.assertFalse(self.output.exists())

    def test_evidence_failure_rolls_back_our_catalog_and_output(self):
        with patch('render.resolution.record_generated', side_effect=OSError('disk full')):
            with self.assertRaises(OSError):
                self.service.convert_object_style('max', self.body)
        self.assert_preserved()
