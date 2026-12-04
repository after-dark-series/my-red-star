"""Real layer HTTP flow and shared image converter, using a fake provider."""
import base64
import io
import json
import os
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from PIL import Image, ImageDraw
from starlette.testclient import TestClient
import yaml

from orchestrator import layer_foglar
from orchestrator.object_style import ObjectStyleService
from orchestrator.service import PlanningService
from render import xml
from render.edit import signature
from server.app import create_app


class LayerFoglarTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(); self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.source = '04_objects/astrid/storyboard/P1W1-astrid.png'
        self.path = self.root/'02_pages/page1.xml'; self.path.parent.mkdir()
        asset = self.root/self.source; asset.parent.mkdir(parents=True)
        image = Image.new('RGBA', (80, 120)); ImageDraw.Draw(image).rectangle((10, 10, 65, 110), fill='white', outline='black')
        image.save(asset)
        existing = self.root/'04_objects/astrid/foglar/P1W1-astrid.png'
        existing.parent.mkdir(); image.save(existing)
        self.catalog = self.root/'04_objects/astrid/astrid.yaml'
        self.catalog.write_text(yaml.safe_dump({'styles': {
            'storyboard': {'P1W1-astrid': {'image': self.source, 'members': ['Astrid', 'attached water'],
                'face': 'faceless', 'referenced_in': [{'page': '02_pages/page1.xml', 'window': 'P1W1', 'object': 'astrid'}]}},
            'foglar': {'P1W1-astrid': {'image': existing.relative_to(self.root).as_posix()}}}}))
        self.path.write_text(f'''<page id="page1" version="2" width="400" height="300" dpi="300">
<story format="markdown">Neměnit příběh.</story><windows>
<window id="P1W1" version="1" renderMode="layers"><geometry type="rectangle"><position x="0" y="0"/>
<size width="200" height="300"/><clip x0="0" y0="0" x1="200" y1="300"/></geometry><description>Astrid s vodou.</description><scene/>
<generation output="/my-red-star/03_composition/storyboard/001/P1W1.png"><composition/></generation></window>
<window id="P1W2" version="1"><geometry type="rectangle"><position x="200" y="0"/><size width="200" height="300"/>
<clip x0="200" y0="0" x1="400" y1="300"/></geometry><description>Jiná instance.</description><scene/>
<generation output="/my-red-star/03_composition/storyboard/001/P1W2.png"><composition/></generation></window></windows>
<render><layer key="astrid" id="astrid" window="P1W1" image="{self.source}" x="60" y="70" scale="0.75"
anchorX="30" anchorY="40" rotation="35" opacity="0.9" brightness="0.1" group="Postavy" layersDisabled="false">
<clip x0="0" y0="0" x1="200" y1="300"/></layer>
<layer key="other" id="other" window="P1W2" image="{self.source}" x="250" y="70" scale="0.75"/></render></page>''')
        self.env = {'OPENAI_API_KEY': 'fake-provider-only'}
        self.sdk = Mock(); self.sdk.images.edit.side_effect = self.respond
        self.factory = Mock(return_value=self.sdk)
        self.converter = ObjectStyleService(self.root, self.env, self.factory)
        self.service = PlanningService(self.root, self.env)
        self.client = self.enterContext(TestClient(create_app(self.root, {}, service=self.service), base_url='http://127.0.0.1:8770'))
        self.url = '/page/1/window/1/layers/foglar'
        self.child = Mock(pid=os.getpid())

    def respond(self, **args):
        stream = io.BytesIO(); Image.open(args['image'][0]).save(stream, format='PNG')
        return SimpleNamespace(data=[SimpleNamespace(b64_json=base64.b64encode(stream.getvalue()).decode())])

    def revision(self):
        return self.client.get('/page/1/window/1/layers').json()['revision']

    def start(self):
        with patch('orchestrator.layer_foglar.subprocess.Popen', return_value=self.child):
            response = self.client.post(self.url, json={'key': 'astrid', 'revision': self.revision()})
        self.assertEqual(response.status_code, 202, response.text)
        return response.json()['job']

    def finish(self):
        job = self.start()
        layer_foglar.run(self.root, job['id'], self.env, converter=self.converter)
        return self.client.get(self.url).json()['jobs'][-1]

    def decision(self, job, action='use', revision=None):
        return self.client.patch(self.url+'/'+job['id'], json={'revision': revision or self.revision(), 'action': action})

    def test_generation_is_one_attempt_creates_free_variant_and_never_selects_it(self):
        before = self.path.read_bytes(); original = (self.root/self.source).read_bytes()
        job = self.finish()
        self.assertEqual(job['status'], 'ready', job)
        self.assertEqual(job['image'], '04_objects/astrid/foglar/P1W1-astrid-02.png')
        self.assertEqual(self.path.read_bytes(), before)
        self.assertEqual((self.root/self.source).read_bytes(), original)
        self.assertFalse((self.root/'06_print/page1.png').exists())
        record = yaml.safe_load(self.catalog.read_bytes())['styles']['foglar']['P1W1-astrid-02']
        self.assertEqual(record['members'], ['Astrid', 'attached water'])
        self.assertEqual(record['face'], 'faceless')
        self.assertEqual(record['native_size'], [120, 180])
        prompt = self.sdk.images.edit.call_args.kwargs['prompt']
        self.assertIn('Preserve its placement, proportions, crop and attached content.', prompt)
        self.assertEqual(len(self.sdk.images.edit.call_args.kwargs['image']), 3)
        audit = json.loads(next((self.root/'cache/openai/object-styles/astrid').glob('*/request.json')).read_text())
        self.assertEqual([ref['role'] for ref in audit['references']],
                         ['style-primary', 'scene-context'])
        with patch('orchestrator.layer_foglar.subprocess.Popen') as spawn:
            again = self.start()
            spawn.assert_not_called()
        layer_foglar.run(self.root, job['id'], self.env, converter=self.converter)
        self.assertEqual(again['id'], job['id'])
        self.assertEqual(self.sdk.images.edit.call_count, 1)
        self.assertNotIn('fake-provider-only', (layer_foglar.directory(self.root)/job['id']/'job.json').read_text())

    def test_modified_context_is_rejected_before_provider(self):
        job = self.start()
        folder = layer_foglar.directory(self.root)/job['id']
        record = json.loads((folder/'job.json').read_text())
        (self.root/record['context_image']).write_bytes(b'changed context')
        before = self.path.read_bytes()
        layer_foglar.run(self.root, job['id'], self.env, converter=self.converter)
        self.assertIn('kontext', json.loads((folder/'result.json').read_text())['error']['message'])
        self.sdk.images.edit.assert_not_called()
        self.assertEqual(self.path.read_bytes(), before)

    def test_use_preserves_registration_clipping_other_instances_and_story(self):
        before = xml.read(self.path); job = self.finish()
        response = self.decision(job)
        self.assertEqual(response.status_code, 200, response.text)
        after = xml.read(self.path); layer = after.find("render/layer[@key='astrid']")
        self.assertEqual(layer.get('image'), job['image'])
        self.assertEqual(float(layer.get('scale')), .5)
        self.assertEqual([float(layer.get(k)) for k in ('anchorX', 'anchorY')], [45, 60])
        for key in ('x', 'y', 'rotation', 'opacity', 'brightness', 'group', 'layersDisabled'):
            self.assertEqual(layer.get(key), before.find('render/layer').get(key))
        for selector in ('story', 'windows', "render/layer[@key='other']", 'render/layer/clip'):
            self.assertEqual(signature(after.find(selector)), signature(before.find(selector)))
        self.assertEqual(after.findtext('story'), before.findtext('story'))
        self.assertTrue((self.root/'06_print/page1.png').is_file())
        uses = yaml.safe_load(self.catalog.read_bytes())['styles']['foglar']['P1W1-astrid-02']['referenced_in']
        self.assertEqual(uses[0]['object'], 'astrid')

    def test_changed_revision_or_selected_source_blocks_use_but_retains_proposal(self):
        job = self.finish(); old_revision = self.revision()
        doc = xml.read(self.path); doc.find('render/layer').set('x', '61'); self.path.write_text(xml.serialize(doc))
        before = self.path.read_bytes()
        self.assertEqual(self.decision(job, revision=old_revision).status_code, 409)
        self.assertEqual(self.decision(job).status_code, 409)
        self.assertEqual(self.path.read_bytes(), before)
        self.assertTrue((self.root/job['image']).exists())

    def test_keep_and_interrupted_job_never_generate_or_edit_xml(self):
        job = self.finish(); before = self.path.read_bytes()
        self.assertEqual(self.decision(job, 'keep').status_code, 200)
        self.assertEqual(self.path.read_bytes(), before)
        self.assertEqual(self.client.get(self.url).json()['jobs'][-1]['status'], 'resolved')
        folder = layer_foglar.directory(self.root)/job['id']
        (folder/'result.json').unlink()
        record = json.loads((folder/'job.json').read_text()); record.pop('decision')
        (folder/'job.json').write_text(json.dumps(record))
        for _ in range(2):
            self.assertEqual(self.client.get(self.url).json()['jobs'][-1]['status'], 'interrupted')
        self.assertEqual(self.sdk.images.edit.call_count, 1)

    def test_provider_failure_is_retained_without_retry_or_canonical_changes(self):
        before = self.path.read_bytes(); catalog_before = self.catalog.read_bytes()
        self.sdk.images.edit.side_effect = RuntimeError('test failure')
        job = self.finish()
        self.assertEqual(job['status'], 'failed')
        layer_foglar.run(self.root, job['id'], self.env, converter=self.converter)
        self.assertEqual(self.sdk.images.edit.call_count, 1)
        self.assertEqual(self.path.read_bytes(), before)
        self.assertEqual(self.catalog.read_bytes(), catalog_before)

    def test_foreign_layers_and_stale_requests_fail_before_worker(self):
        with patch('orchestrator.layer_foglar.subprocess.Popen') as spawn:
            for body, code in (({'key':'other','revision':self.revision()},404), ({'key':'astrid','revision':'old'},409)):
                response = self.client.post(self.url, json=body)
                self.assertEqual(response.status_code, code, response.text)
            spawn.assert_not_called()
        self.sdk.images.edit.assert_not_called()

    def test_only_storyboard_objects_offer_conversion_and_other_styles_never_start_a_worker(self):
        state = self.client.get('/page/1/window/1/layers').json()
        self.assertTrue(next(layer for layer in state['layers'] if layer['key'] == 'astrid')['foglar_conversion'])
        for style in ('watercolor', 'realistic', 'foglar'):
            with self.subTest(style=style):
                source = f'04_objects/astrid/{style}/P1W1-astrid.png'
                target = self.root/source
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes((self.root/self.source).read_bytes())
                doc = xml.read(self.path)
                doc.find('render/layer').set('image', source)
                self.path.write_text(xml.serialize(doc))
                before = self.path.read_bytes()
                state = self.client.get('/page/1/window/1/layers').json()
                layer = next(layer for layer in state['layers'] if layer['key'] == 'astrid')
                self.assertFalse(layer['foglar_conversion'])
                with patch('orchestrator.layer_foglar.subprocess.Popen') as spawn:
                    response = self.client.post(self.url, json={'key': 'astrid', 'revision': state['revision']})
                    self.assertEqual(response.status_code, 422, response.text)
                    self.assertIn('storyboard', response.json()['error']['message'])
                    spawn.assert_not_called()
                self.assertEqual(self.path.read_bytes(), before)
        self.assertEqual(self.client.get(self.url).json()['jobs'], [])
        self.factory.assert_not_called()
        self.sdk.images.edit.assert_not_called()

    def test_failed_print_publication_rolls_back_page_and_preserves_catalog(self):
        job = self.finish(); before = self.path.read_bytes(); catalog_before = self.catalog.read_bytes()
        print_path = self.root/'06_print/page1.png'; print_path.parent.mkdir(); print_path.write_bytes(b'previous print')
        publish = layer_foglar.atomic_bytes
        def fail_print(path, data):
            if path == print_path.resolve(): raise OSError('test print failure')
            return publish(path, data)
        with patch('orchestrator.layer_foglar.atomic_bytes', side_effect=fail_print):
            self.assertEqual(self.decision(job).status_code, 500)
        self.assertEqual(self.path.read_bytes(), before)
        self.assertEqual(self.catalog.read_bytes(), catalog_before)
        self.assertEqual(print_path.read_bytes(), b'previous print')
        self.assertEqual(self.client.get(self.url).json()['jobs'][-1]['status'], 'ready')

    def test_modified_proposal_is_rejected_before_any_xml_write(self):
        job = self.finish(); before = self.path.read_bytes()
        Image.new('RGBA', (120,180), 'black').save(self.root/job['image'])
        self.assertEqual(self.decision(job).status_code, 422)
        self.assertEqual(self.path.read_bytes(), before)

    def test_requested_higher_sampling_is_preserved_in_the_job(self):
        self.service.image_env['OPENAI_ASSET_PPI'] = '900'
        job = self.start()
        saved = json.loads((layer_foglar.directory(self.root)/job['id']/'job.json').read_text())
        self.assertEqual(saved['generation_ppi'], 900)
        self.factory.assert_not_called()
