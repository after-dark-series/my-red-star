"""HTTP decomposition uses real staging/publication with a fake image service."""
import base64
from contextlib import redirect_stdout
import io
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch
from PIL import Image, ImageDraw
import yaml
from starlette.testclient import TestClient
from render import xml, composition_snapshot
from render.composition import select_entry
from orchestrator import decomposition, decomposition_http, planning
from orchestrator.service import PlanningService
from orchestrator.tests.test_composition import PAGE
from server.app import create_app

pipeline = decomposition.pipeline


class DecompositionApiTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.path = self.root/'02_pages/page1.xml'
        self.path.parent.mkdir()
        page = xml.parse(PAGE)
        node = page.find('windows/window')
        scene = node.find('scene')
        scene.clear()
        plan = xml.ET.SubElement(node.find('generation'), 'decomposition', canvas='composition', background='#00FF00')
        self.outputs = []
        for name in ('back', 'front'):
            obj = xml.ET.SubElement(scene, 'object', id=name)
            xml.ET.SubElement(obj, 'box', x='0', y='0', width='64', height='48')
            xml.ET.SubElement(obj, 'description').text = name
            output = f'04_objects/{name}/storyboard/P1W1-{name}.png'
            self.outputs.append(self.root/output)
            layer = xml.ET.SubElement(plan, 'layer', id=name, output='/my-red-star/'+output)
            xml.ET.SubElement(layer, 'member', ref=name)
            xml.ET.SubElement(layer, 'instruction').text = 'Retain only '+name
        self.path.write_text(xml.serialize(page))
        self.source = self.root/'03_composition/storyboard/001/P1W1.png'
        self.source.parent.mkdir(parents=True)
        Image.new('RGB', (64, 48), 'white').save(self.source)
        self.snapshot(self.source)
        repo = Path(__file__).resolve().parents[2]
        for name in ('prompts/background.md', 'scripts/background.py'):
            target = self.root/name
            target.parent.mkdir(exist_ok=True)
            shutil.copy(repo/name, target)
        (self.root/'Makefile').write_text(f'background:\n\t@"{sys.executable}" scripts/background.py\n')
        self.service = PlanningService(self.root, {
            'OPENAI_API_KEY': 'decomposition-secret', 'OPENAI_IMAGE_MODEL': 'fake-image',
            'OPENAI_IMAGE_QUALITY': 'low', 'OPENAI_IMAGE_SIZE': '1024x1024',
            'OPENAI_PAGE': '999', 'OPENAI_WINDOW': '999', 'OPENAI_OVERWRITE': 'true'})
        self.client = self.enterContext(TestClient(create_app(self.root, {}, service=self.service),
                                                   base_url='http://127.0.0.1:8770'))
        self.url = '/page/1/window/1/decomposition'
        canvas = Image.new('RGBA', (1024, 1024), '#00FF00')
        ImageDraw.Draw(canvas).rectangle((300, 300, 500, 500), fill='white')
        stream = io.BytesIO(); canvas.save(stream, format='PNG')
        self.response = SimpleNamespace(data=[SimpleNamespace(b64_json=base64.b64encode(stream.getvalue()).decode())])
        self.sdk = Mock()
        self.sdk.images.edit.return_value = self.response
        self.factory = Mock(return_value=self.sdk)
        self.real_process = subprocess.run

    def snapshot(self, source):
        document = xml.read(self.path)
        panel = document.find('windows/window')
        raw = xml.window_manifest(panel)['P1W1']
        raw.pop('CompositionSnapshots', None)
        raw = select_entry(raw, source.parts[-3])
        composition_snapshot.record(self.root, document, 'P1W1', source, raw)
        self.path.write_text(xml.serialize(document))

    def fake_process(self, command, **kwargs):
        if command[0] == 'make':
            return self.real_process(command, **kwargs)
        self.assertEqual(command[2], 'orchestrator.decomposition_http')
        with patch.dict(os.environ, kwargs['env'], clear=True), patch.object(sys, 'argv', command[2:]), \
             patch.object(pipeline.gen, 'ROOT', self.root), \
             patch.object(pipeline.gen, 'import_openai_client', return_value=self.factory), \
             redirect_stdout(kwargs['stdout']):
            decomposition_http.main()
        return SimpleNamespace(returncode=0)

    def post(self, body=None):
        with patch('orchestrator.service.subprocess.run', side_effect=self.fake_process):
            return self.client.post(self.url, json={} if body is None else body)

    def test_watercolor_extraction_uses_watercolor_source_and_outputs(self):
        water = self.root/'03_composition/watercolor/001/P1W1.png'
        water.parent.mkdir(parents=True)
        Image.new('RGB', (64, 48), 'blue').save(water)
        self.snapshot(water)
        # Existing storyboard outputs cannot block or be overwritten by watercolor extraction.
        for output in self.outputs:
            output.parent.mkdir(parents=True, exist_ok=True)
            Image.new('RGB', (64, 48), 'red').save(output)
        before = {p: p.read_bytes() for p in [self.path, self.source, *self.outputs]}
        response = self.post({'style': 'watercolor'})
        self.assertEqual(response.status_code, 201, response.text)
        result = response.json()
        self.assertTrue(all('/watercolor/' in p for p in result['outputs']))
        request = json.loads((self.root/result['audit']/'request.json').read_text())
        self.assertEqual(request['composition'], '/my-red-star/03_composition/watercolor/001/P1W1.png')
        self.assertEqual(before, {p: p.read_bytes() for p in before})
        self.assertEqual(self.post({'style': 'watercolor'}).status_code, 409)

    def test_missing_style_source_is_not_replaced_with_another_style(self):
        with patch('orchestrator.service.subprocess.run') as worker:
            response = self.client.post(self.url, json={'style': 'watercolor', 'dry_run': True})
            self.assertEqual(response.status_code, 404, response.text)
            worker.assert_not_called()

    def assert_unpublished(self):
        for output in self.outputs:
            self.assertFalse(output.exists())
            self.assertFalse((output.parent.parent/(output.parent.parent.name+'.yaml')).exists())

    def test_creation_returns_outputs_and_audit_without_changing_scene(self):
        before = self.path.read_bytes(), self.source.read_bytes()
        response = self.post()
        self.assertEqual(response.status_code, 201, response.text)
        data = response.json()
        self.assertEqual(data['status'], 'generated-needs-visual-review')
        self.assertEqual(data['outputs'], [p.relative_to(self.root).as_posix() for p in self.outputs])
        self.assertEqual(data['integration']['status'], 'retained')
        for key in ('recomposed', 'difference', 'proposal'):
            self.assertTrue((self.root/data[key]).is_file())
        for output in self.outputs:
            with Image.open(output) as image:
                self.assertEqual(image.mode, 'RGBA')
                self.assertEqual(image.size, (64, 48))
                self.assertEqual(image.getchannel('A').getextrema(), (0, 255))
            catalog=output.parent.parent/(output.parent.parent.name+'.yaml')
            self.assertTrue(catalog.is_file())
            saved=yaml.safe_load(catalog.read_text())['styles']['storyboard'][output.stem]
            self.assertEqual(saved['provenance']['source_sha256'], hashlib.sha256(self.source.read_bytes()).hexdigest())
        self.assertEqual(before, (self.path.read_bytes(), self.source.read_bytes()))
        self.assertFalse((self.root/'06_print').exists())
        self.factory.assert_called_once_with(api_key='decomposition-secret', max_retries=0)
        self.assertEqual(self.sdk.images.edit.call_count, 2)
        self.assertEqual(self.sdk.images.edit.call_args.kwargs['quality'], 'low')
        usage = json.loads((self.root/'orchestrator/usage.json').read_text())
        self.assertEqual(sum(m['calls'] for m in usage['months'].values()), 2)
        self.factory.reset_mock()
        for body in ({}, {'dry_run': True}):
            self.assertEqual(self.post(body).status_code, 409)
        self.factory.assert_not_called()

    def test_real_subprocess_dry_run_requires_no_credentials_and_publishes_nothing(self):
        self.service.image_env.pop('OPENAI_API_KEY')
        before = self.path.read_bytes(), self.source.read_bytes()
        response = self.client.post(self.url, json={'dry_run': True})
        self.assertEqual(response.status_code, 200, response.text)
        data = response.json()
        self.assertEqual(data['status'], 'dry-run')
        request = json.loads((self.root/data['audit']/'request.json').read_text())
        self.assertEqual(request['entry'], 'P1W1')
        self.assertTrue(request['composition_present'])
        self.assertEqual(len(request['layers']), 2)
        self.assert_unpublished()
        self.assertFalse((self.root/'orchestrator/usage.json').exists())
        self.assertEqual(before, (self.path.read_bytes(), self.source.read_bytes()))

    def test_missing_inputs_and_unsupported_options_do_not_start_worker(self):
        before = self.path.read_bytes()
        with patch('orchestrator.service.subprocess.run') as worker:
            for url in ('/page/999/window/1/decomposition', '/page/1/window/2/decomposition'):
                self.assertEqual(self.client.post(url, json={}).status_code, 404)
            for body in ({'overwrite': True}, {'force': True}, {'dry_run': 'false'}, {'model': 'other'}):
                self.assertEqual(self.client.post(self.url, json=body).status_code, 400)
            node = xml.read(self.path)
            generation = node.find('windows/window/generation')
            composition = generation.find('composition')
            composition.remove(composition.find('snapshot'))
            self.path.write_text(xml.serialize(node))
            self.assertEqual(self.client.post(self.url, json={}).status_code, 422)
            self.path.write_bytes(before)
            self.source.unlink()
            for body in ({}, {'dry_run': True}):
                self.assertEqual(self.client.post(self.url, json=body).status_code, 404)
            worker.assert_not_called()

    def test_existing_partial_output_and_locks_return_conflict(self):
        with planning.locked(self.root):
            self.assertEqual(self.client.post(self.url, json={'dry_run': True}).status_code, 409)
        with self.service.creation_lock:
            self.assertEqual(self.client.post(self.url, json={}).status_code, 409)
        self.outputs[0].parent.mkdir(parents=True)
        self.outputs[0].write_bytes(b'existing output')
        with patch('orchestrator.service.subprocess.run') as worker:
            for body in ({}, {'dry_run': True}):
                response = self.client.post(self.url, json=body)
                self.assertEqual(response.status_code, 409, response.text)
            worker.assert_not_called()
        self.assertEqual(self.outputs[0].read_bytes(), b'existing output')
        self.assertFalse(self.outputs[1].exists())

    def test_explicit_object_selection_skips_other_output_regardless_of_live_visibility(self):
        document = xml.read(self.path)
        document.find("windows/window/scene/object[@id='front']").set('disabled', 'true')
        self.path.write_text(xml.serialize(document))
        self.outputs[1].parent.mkdir(parents=True)
        self.outputs[1].write_bytes(b'keep disabled output')
        response = self.post({'objects': ['back']})
        self.assertEqual(response.status_code, 201, response.text)
        self.assertEqual(len(response.json()['outputs']), 1)
        self.assertEqual(self.sdk.images.edit.call_count, 1)
        self.assertEqual(self.outputs[1].read_bytes(), b'keep disabled output')

    def test_failure_on_second_layer_does_not_publish_first_or_leak_secrets(self):
        self.sdk.images.edit.side_effect = [self.response, RuntimeError('Authorization: decomposition-secret')]
        before = self.path.read_bytes(), self.source.read_bytes()
        response = self.post()
        self.assertEqual(response.status_code, 502, response.text)
        self.assertNotIn('decomposition-secret', response.text)
        self.assertTrue((self.root/response.json()['error']['audit']).is_dir())
        self.assert_unpublished()
        self.assertEqual(before, (self.path.read_bytes(), self.source.read_bytes()))

    def test_concurrent_xml_source_catalog_and_output_changes_block_publication(self):
        original = self.path.read_bytes(), self.source.read_bytes()
        catalog = self.outputs[0].parent.parent/'back.yaml'
        for kind in ('xml', 'source', 'catalog', 'output'):
            with self.subTest(kind=kind):
                self.path.write_bytes(original[0]); self.source.write_bytes(original[1])
                catalog.unlink(missing_ok=True)
                for output in self.outputs: output.unlink(missing_ok=True)
                def during_request(**kwargs):
                    if kind == 'xml': self.path.write_bytes(original[0].replace(b'Exact story', b'Concurrent story'))
                    elif kind == 'source': Image.new('RGB', (64,48), 'blue').save(self.source)
                    elif kind == 'catalog':
                        catalog.parent.mkdir(parents=True, exist_ok=True)
                        catalog.write_text('name: back\nstyles: {}\n')
                    else:
                        self.outputs[0].parent.mkdir(parents=True, exist_ok=True)
                        self.outputs[0].write_bytes(b'concurrent output')
                    return self.response
                self.sdk.images.edit.side_effect = during_request
                response = self.post()
                self.assertEqual(response.status_code, 409, response.text)
                self.assertFalse(self.outputs[1].exists())
                if kind == 'output': self.assertEqual(self.outputs[0].read_bytes(), b'concurrent output')
                else: self.assertFalse(self.outputs[0].exists())
                if kind == 'xml': self.assertIn(b'Concurrent story', self.path.read_bytes())
                if kind == 'catalog': self.assertEqual(catalog.read_text(), 'name: back\nstyles: {}\n')

    def test_invalid_snapshot_plan_and_unknown_requested_objects_fail_before_api(self):
        original = self.path.read_bytes()
        document = xml.parse(original)
        document.find('windows/window/generation/composition/snapshot/generation/decomposition/layer/member').set('ref', 'unknown')
        self.path.write_text(xml.serialize(document))
        response = self.post()
        self.assertEqual(response.status_code, 422, response.text)
        self.factory.assert_not_called()
        document = xml.parse(original)
        self.path.write_text(xml.serialize(document))
        self.assertEqual(self.post({'objects': ['unknown']}).status_code, 422)
        self.factory.assert_not_called()
        self.assert_unpublished()

    def test_live_additions_edits_disabling_and_removals_never_change_original_members(self):
        document = xml.read(self.path)
        panel = document.find('windows/window')
        panel.find("scene/object[@id='back']/description").text = 'EDITED AFTER GENERATION'
        panel.find("scene/object[@id='front']").set('disabled', 'true')
        extra = xml.ET.SubElement(panel.find('scene'), 'object', id='phantom')
        xml.ET.SubElement(extra, 'box', x='0', y='0', width='64', height='48')
        xml.ET.SubElement(extra, 'description').text = 'ADDED AFTER GENERATION'
        panel.find('generation').remove(panel.find('generation/decomposition'))
        self.path.write_text(xml.serialize(document))
        inventory = self.client.get(self.url)
        self.assertEqual(inventory.status_code, 200, inventory.text)
        self.assertEqual([n['id'] for n in inventory.json()['objects']], ['back', 'front'])
        with patch('orchestrator.service.subprocess.run') as worker:
            response = self.client.post(self.url, json={'objects': ['phantom']})
            self.assertEqual(response.status_code, 422, response.text)
            worker.assert_not_called()
        panel.find('scene').clear()
        self.path.write_text(xml.serialize(document))
        response = self.post()
        self.assertEqual(response.status_code, 201, response.text)
        self.assertEqual([o['id'] for o in response.json()['objects']], ['back', 'front'])
        prompts = '\n'.join(call.kwargs['prompt'] for call in self.sdk.images.edit.call_args_list)
        self.assertNotIn('AFTER GENERATION', prompts)
        self.assertNotIn('phantom', prompts)
        self.assertEqual(self.sdk.images.edit.call_count, 2)

    def test_each_version_owns_its_snapshot_and_explicit_image_selects_it(self):
        newer = self.source.with_name('P1W1-02.png')
        Image.new('RGB', (64, 48), 'red').save(newer)
        document = xml.read(self.path)
        panel = document.find('windows/window')
        obj = panel.find('scene/object')
        obj.set('id', 'later')
        panel.find('scene').remove(panel.find("scene/object[@id='front']"))
        raw = xml.window_manifest(panel)['P1W1']
        frozen = composition_snapshot.capture(self.root, document, 'P1W1', raw, newer)
        composition_snapshot.record(self.root, document, 'P1W1', newer, frozen)
        panel.find('generation').set('output', '/my-red-star/'+newer.relative_to(self.root).as_posix())
        self.path.write_text(xml.serialize(document))
        current = self.client.get(self.url).json()
        old = self.client.get(self.url, params={'image': self.source.relative_to(self.root).as_posix()}).json()
        self.assertEqual([o['id'] for o in current['objects']], ['later'])
        self.assertEqual([o['id'] for o in old['objects']], ['back', 'front'])
        response = self.post({'image': self.source.relative_to(self.root).as_posix(), 'objects': ['front']})
        self.assertEqual(response.status_code, 201, response.text)
        self.assertEqual(response.json()['outputs'], [self.outputs[1].relative_to(self.root).as_posix()])
        self.assertEqual(self.sdk.images.edit.call_count, 1)

    def test_missing_or_unknown_snapshot_and_changed_png_stop_before_openai(self):
        original_page, original_png = self.path.read_bytes(), self.source.read_bytes()
        for kind in ('missing', 'unknown', 'changed-png'):
            with self.subTest(kind=kind):
                self.path.write_bytes(original_page); self.source.write_bytes(original_png)
                document = xml.read(self.path)
                snapshot = document.find('windows/window/generation/composition/snapshot')
                if kind == 'missing':
                    document.find('windows/window/generation/composition').remove(snapshot)
                elif kind == 'unknown':
                    snapshot[:] = []; snapshot.set('unknown', 'true')
                else:
                    Image.new('RGB', (64,48), 'red').save(self.source)
                self.path.write_text(xml.serialize(document))
                with patch('orchestrator.service.subprocess.run') as worker:
                    response = self.client.post(self.url, json={})
                    self.assertEqual(response.status_code, 422, response.text)
                    worker.assert_not_called()
                self.factory.assert_not_called()

    def test_snapshot_round_trip_and_schema_validation(self):
        document = xml.read(self.path); panel = document.find('windows/window')
        raw = xml.window_manifest(panel)['P1W1']
        self.assertEqual(xml.window_manifest(xml.write_window('P1W1', raw))['P1W1'], raw)
        for field, value in (('sha256', 'invalid'), ('unexpected', 'true')):
            snapshot = panel.find('generation/composition/snapshot')
            before = dict(snapshot.attrib); snapshot.set(field, value)
            with self.assertRaises(ValueError):xml.window_manifest(panel)
            snapshot.attrib = before

    def test_whole_window_update_retains_history_and_rejects_rewriting_original_objects(self):
        url = '/page/1/window/1/xml'
        state = self.client.get(url).json()
        node = xml.parse(state['xml'])
        node.find('generation/composition').remove(node.find('generation/composition/snapshot'))
        node.find("scene/object[@id='back']/description").text = 'Current scene changed'
        response = self.client.put(url, json={**state, 'xml': xml.serialize(node)})
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual([o['id'] for o in self.client.get(self.url).json()['objects']], ['back','front'])
        current = self.client.get(url).json(); node = xml.parse(current['xml'])
        node.find('generation/composition/snapshot/scene/object/description').text = 'Rewrite history'
        before = self.path.read_bytes()
        response = self.client.put(url, json={**current, 'xml': xml.serialize(node)})
        self.assertEqual(response.status_code, 422, response.text)
        self.assertEqual(self.path.read_bytes(), before)
