"""Composition HTTP contract through the real pipeline, with a fake image API."""
import base64
import copy
from contextlib import redirect_stdout
import io
import json
import os
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
import xml.etree.ElementTree as ET
from unittest.mock import Mock, patch

from PIL import Image
import httpx
import yaml
from openai import BadRequestError
from starlette.testclient import TestClient
from orchestrator import composition, composition_http, planning
from orchestrator.service import PlanningService
from orchestrator.tests.test_composition import PAGE
from server.app import create_app


class CompositionApiTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        home = tempfile.TemporaryDirectory()
        self.addCleanup(home.cleanup)
        self.home = Path(home.name).resolve()
        self.enterContext(patch.object(Path, 'home', return_value=self.home))
        self.path = self.root/'02_pages/page1.xml'
        self.path.parent.mkdir()
        self.path.write_text(PAGE)
        self.output = self.root/'03_composition/storyboard/001/P1W1.png'
        frame = self.root/'04_objects/frames/storyboard/frame.png'
        frame.parent.mkdir(parents=True)
        Image.new('RGBA', (64, 48)).save(frame)
        self.service = PlanningService(self.root, {
            'OPENAI_API_KEY': 'test-secret', 'OPENAI_IMAGE_MODEL': 'fake-image',
            'OPENAI_IMAGE_QUALITY': 'low', 'OPENAI_PAGE': '999',
            'OPENAI_WINDOW': '999', 'OPENAI_OVERWRITE': 'true', 'OPENAI_DRY_RUN': 'true'})
        self.client = self.enterContext(TestClient(create_app(self.root, {}, service=self.service),
                                                   base_url='http://127.0.0.1:8770'))
        self.url = '/page/1/window/1/composition'
        image = io.BytesIO()
        Image.new('RGB', (128, 96), (90, 100, 110)).save(image, format='PNG')
        self.response = SimpleNamespace(data=[SimpleNamespace(b64_json=base64.b64encode(image.getvalue()).decode())])
        self.sdk = Mock()
        self.sdk.images.generate.return_value = self.response
        self.factory = Mock(return_value=self.sdk)

    def fake_process(self, command, *, env, stdout, stderr, cwd):
        # Exercise the worker's actual error/result protocol and image integration.
        with patch.dict(os.environ, env, clear=True), patch.object(sys, 'argv', command[2:]), \
             patch.object(composition.pipeline.gen, 'ROOT', self.root), \
             patch.object(composition.pipeline.gen, 'import_openai_client', return_value=self.factory), \
             redirect_stdout(stdout):
            composition_http.main()
        return SimpleNamespace(returncode=0)

    def post(self, body=None):
        with patch('orchestrator.service.subprocess.run', side_effect=self.fake_process):
            return self.client.post(self.url, json={} if body is None else body)

    def seed_composition(self):
        # Existing artwork fixture produced by the separately supported CLI pipeline.
        env = dict(self.service.image_env, OPENAI_PAGE='1', OPENAI_WINDOW='1',
                   OPENAI_DRY_RUN='false', OPENAI_OVERWRITE='false')
        with patch.dict(os.environ, env, clear=True), \
             patch.object(composition.pipeline.gen, 'ROOT', self.root), \
             patch.object(composition.pipeline.gen, 'import_openai_client', return_value=self.factory), \
             redirect_stdout(io.StringIO()):
            composition.generate(SimpleNamespace(dry_run=False, overwrite=False))

    def object_body(self):
        avatar = self.root/'04_objects/water/storyboard/reference.png'
        avatar.parent.mkdir(parents=True, exist_ok=True)
        Image.new('RGB', (128,96), 'blue').save(avatar)
        doc = ET.fromstring(self.path.read_bytes())
        doc.find('windows/window/scene/object').set('source', '/my-red-star/' + avatar.relative_to(self.root).as_posix())
        self.path.write_bytes(ET.tostring(doc))
        state = self.client.get(self.url+'?format=json').json()
        self.sdk.images.edit.return_value = self.response
        return {'carousel': {'revision':state['revision'], 'layers':[
            {'key':r['key'], 'image':r['image']} for r in state['references']]}}

    def carousel_body(self):
        self.seed_composition()
        # Saved render variants remain independent of generation references.
        doc = ET.fromstring(self.path.read_bytes())
        original = doc.find('render/layer')
        other = self.output.with_name('P1W1-old.png')
        Image.new('RGB', (128, 96), 'red').save(other)
        for key, image in [('disabled', other), ('duplicate', self.output)]:
            layer = copy.deepcopy(original)
            layer.set('key', key); layer.set('id', key); layer.set('disabled', 'true')
            layer.set('image', image.relative_to(self.root).as_posix())
            doc.find('render').insert(1, layer)
        obj = doc.find('windows/window/scene/object')
        for name, color in [('Water', 'blue'), ('Foam', 'white')]:
            source = self.root/f'04_objects/{name.lower()}/storyboard/reference.png'
            source.parent.mkdir(parents=True, exist_ok=True)
            Image.new('RGB', (128,96), color).save(source)
            target = obj if name == 'Water' else copy.deepcopy(obj)
            target.set('id', name)
            target.set('source', '/my-red-star/' + source.relative_to(self.root).as_posix())
            if target is not obj:
                doc.find('windows/window/scene').append(target)
        duplicate = copy.deepcopy(obj); duplicate.set('id', 'RepeatedWater')
        doc.find('windows/window/scene').append(duplicate)
        missing = copy.deepcopy(obj); missing.set('id', 'Missing')
        missing.set('source', '/my-red-star/04_objects/missing.png')
        doc.find('windows/window/scene').append(missing)
        ET.indent(doc, space='  ')
        self.path.write_bytes(ET.tostring(doc))
        state = self.client.get(self.url+'?format=json').json()
        self.factory.reset_mock(); self.sdk.reset_mock()
        self.sdk.images.edit.return_value = self.response
        return {'style': 'storyboard', 'carousel': {'revision': state['revision'],
                'layers': [{'key': r['key'], 'image': r['image']} for r in state['references']]}}

    def test_carousel_dry_run_uses_only_distinct_scene_references_never_render_layers(self):
        body = self.carousel_body(); before = self.path.read_bytes()
        response = self.post({**body, 'dry_run': True})
        self.assertEqual(response.status_code, 200, response.text)
        result = response.json()
        record = json.loads(next((self.root/result['audit']).glob('*.request.json')).read_text())
        self.assertEqual(record['endpoint'], 'images.edit')
        self.assertEqual({r['source_path'] for r in record['attachments']},
                         {r['image'] for r in body['carousel']['layers']})
        self.assertEqual(len(record['attachments']), 2)
        self.assertIn('Description:', (self.root/record['prompt_path']).read_text())
        self.assertEqual(self.path.read_bytes(), before)
        self.assertFalse((self.root/result['output']).exists())
        self.factory.assert_not_called()

    def test_carousel_keeps_exact_object_source_bindings_with_reordered_shared_and_extra_references(self):
        body = self.carousel_body()
        extra = self.root/'04_objects/water/storyboard/extra.png'
        Image.new('RGB', (128, 96), 'green').save(extra)
        doc = ET.fromstring(self.path.read_bytes())
        ET.SubElement(doc.find('windows/window/generation/composition'), 'reference',
                      source='/my-red-star/'+extra.relative_to(self.root).as_posix())
        self.path.write_bytes(ET.tostring(doc))
        state = self.client.get(self.url+'?format=json').json()
        body['carousel'] = {'revision':state['revision'], 'layers':[
            {'key':r['key'], 'image':r['image']} for r in reversed(state['references'])]}
        before = self.path.read_bytes()
        response = self.post({**body, 'dry_run':True})
        self.assertEqual(response.status_code, 200, response.text)
        result = response.json()
        record = json.loads(next((self.root/result['audit']).glob('*.request.json')).read_text())
        prompt = (self.root/record['prompt_path']).read_text()
        contract = yaml.safe_load(prompt.split('```yaml\n', 1)[1].split('```', 1)[0])
        objects = {obj['Name']:obj for obj in contract['Objects']}
        attachments = {a['source_path']:a for a in record['attachments']}
        self.assertEqual(len(attachments), 3)
        for name, subject in [('Water', 'water'), ('RepeatedWater', 'water'), ('Foam', 'foam')]:
            attachment = attachments[f'04_objects/{subject}/storyboard/reference.png']
            self.assertEqual(objects[name]['Source'],
                {'Attachment':attachment['index'], 'File':'reference.png'})
            self.assertEqual((self.root/attachment['audit_copy']).read_bytes(),
                             (self.root/attachment['source_path']).read_bytes())
        self.assertNotIn('Source', objects['Missing'])
        self.assertNotIn('extra', objects)
        water_index = attachments['04_objects/water/storyboard/reference.png']['index']
        self.assertIn(f'Attachment {water_index}: Source pro objekt Water, RepeatedWater', prompt)
        self.assertIn('povinný doplňkový podklad', prompt)
        self.assertIn('nikoli samotný objekt', prompt)
        self.assertEqual(self.path.read_bytes(), before)
        self.factory.assert_not_called()

    def test_carousel_explicit_scene_avatar_is_sent_and_foreign_source_rejected(self):
        self.carousel_body()
        doc = ET.fromstring(self.path.read_bytes())
        obj = doc.find('windows/window/scene/object')
        avatar = self.root/'04_objects/avatar/storyboard/reference.png'
        avatar.parent.mkdir(parents=True)
        Image.new('RGB', (128,96), 'blue').save(avatar)
        obj.set('source', '/my-red-star/' + avatar.relative_to(self.root).as_posix())
        self.path.write_bytes(ET.tostring(doc))
        state = self.client.get(self.url+'?format=json').json()
        ref = next(r for r in state['references'] if r['key'].startswith('scene:'))
        body = {'style':'storyboard', 'carousel':{'revision':state['revision'],
                'layers':[{'key':ref['key'], 'image':ref['image']}]}}
        before = self.path.read_bytes()
        invalid = copy.deepcopy(body)
        invalid['carousel']['layers'][0]['image'] = self.output.relative_to(self.root).as_posix()
        self.assertEqual(self.post(invalid).status_code, 422)
        self.assertEqual(self.path.read_bytes(), before)
        self.factory.assert_not_called()
        response = self.post(body)
        self.assertEqual(response.status_code, 201, response.text)
        self.assertEqual(response.json()['references'], ['/my-red-star/'+ref['image']])
        self.sdk.images.edit.assert_called_once()
        self.assertIn(obj.get('id'), self.sdk.images.edit.call_args.kwargs['prompt'])

    def test_empty_reference_list_generates_from_text_without_hidden_attachments(self):
        body = self.carousel_body()
        body['carousel']['layers'] = []
        response = self.post(body)
        self.assertEqual(response.status_code, 201, response.text)
        self.assertEqual(response.json()['references'], [])
        self.sdk.images.edit.assert_not_called()
        self.sdk.images.generate.assert_called_once()
        prompt = self.sdk.images.generate.call_args.kwargs['prompt']
        contract = yaml.safe_load(prompt.split('```yaml\n', 1)[1].split('```', 1)[0])
        self.assertTrue(all('Source' not in obj for obj in contract['Objects']))

    def test_saved_description_is_the_only_scene_input_sent_to_image_api(self):
        body = self.object_body()
        doc = ET.fromstring(self.path.read_bytes())
        doc.find('windows/window/camera').set('position', 'OLD_KNEE camera')
        actor = doc.find('windows/window/scene/object')
        actor.find('description').text = 'OLD_KNEE pose'
        ET.SubElement(actor, 'orientation', movement='OLD_KNEE movement')
        self.path.write_bytes(ET.tostring(doc))
        proposal = self.client.get(self.url+'/proposal').json()
        description = 'Daniel zezadu, obě nohy ve vodě, ruce na nízkém skalním plácku.'
        saved = self.client.put(self.url+'/proposal', json={**proposal, 'text': description})
        self.assertEqual(saved.status_code, 200, saved.text)
        state = self.client.get(self.url+'?format=json').json()
        body['carousel']['revision'] = state['revision']
        response = self.post(body)
        self.assertEqual(response.status_code, 201, response.text)
        prompt = self.sdk.images.edit.call_args.kwargs['prompt']
        self.assertNotIn('OLD_KNEE', prompt)
        contract = yaml.safe_load(prompt.split('```yaml\n', 1)[1].split('```', 1)[0])
        self.assertEqual(contract['Description'], description)
        self.assertNotIn('Camera', contract); self.assertNotIn('Composition', contract)
        self.assertTrue(all(set(obj) <= {'Name','Type','Source'} for obj in contract['Objects']))
        request = json.loads(next((self.root/response.json()['audit']).glob('*.request.json')).read_text())
        for attachment in request['attachments']:
            self.assertEqual((self.root/attachment['source_path']).read_bytes(),
                             (self.root/attachment['audit_copy']).read_bytes())

    def test_carousel_generation_appends_inactive_variant_preserving_originals(self):
        body = self.carousel_body(); before = ET.fromstring(self.path.read_bytes())
        png = self.output.read_bytes()
        printed = (self.root/'06_print/page1.png').read_bytes()
        response = self.post(body)
        self.assertEqual(response.status_code, 201, response.text)
        result = response.json(); after = ET.fromstring(self.path.read_bytes())
        self.assertEqual(result['output'], '03_composition/storyboard/001/P1W1-02.png')
        from render import xml, composition_snapshot
        snapshot = composition_snapshot.find(after.find('windows/window'), result['output'])
        self.assertEqual([o['Name'] for o in snapshot['Entry']['Objects']],
                         [o.get('id') for o in before.findall('windows/window/scene/object')])
        unchanged = copy.deepcopy(after.find('windows'))
        composition_node = unchanged.find('window/generation/composition')
        composition_node.remove(next(n for n in composition_node.findall('snapshot')
                                    if n.get('source') == '/my-red-star/'+result['output']))
        from render.scene_description import simplify
        simplify(before.find('windows/window'))
        self.assertEqual(xml.serialize(before.find('windows')), xml.serialize(unchanged))
        for old in before.findall('render/layer'):
            new = after.find(f"render/layer[@key='{old.get('key')}']")
            self.assertEqual(old.attrib, new.attrib)
        layer = after.find(f"render/layer[@key='{result['integration']['key']}']")
        self.assertEqual(layer.get('disabled'), 'true')
        self.assertEqual(layer.get('scale'), '0.5')
        self.assertIsNotNone(after.find(f"printQuality/asset[@image='{result['output']}']"))
        self.assertEqual(self.output.read_bytes(), png)
        self.assertEqual((self.root/'06_print/page1.png').read_bytes(), printed)
        self.assertEqual(len(self.sdk.images.edit.call_args.kwargs['image']), 2)
        self.assertEqual(len(result['state']['layers']), 5)
        # A second request creates another variant, never overwriting the first.
        body['carousel']['revision'] = result['state']['revision']
        second = self.post(body)
        self.assertEqual(second.status_code, 201, second.text)
        self.assertTrue(second.json()['output'].endswith('P1W1-03.png'))

    def test_carousel_rejects_stale_page_and_foreign_references_before_api(self):
        body = self.carousel_body()
        invalid = copy.deepcopy(body); invalid['carousel']['revision'] = '0' * 64
        self.assertEqual(self.post(invalid).status_code, 409)
        for key, image in [('frame', '04_objects/frames/storyboard/frame.png'),
                           ('slot', '../../secret.png'), ('foreign', body['carousel']['layers'][0]['image'])]:
            invalid = copy.deepcopy(body); invalid['carousel']['layers'] = [{'key': key, 'image': image}]
            response = self.post(invalid)
            self.assertEqual(response.status_code, 422, response.text)
        self.factory.assert_not_called()

    def test_current_preview_ignores_style_and_explicit_history_reads_saved_version(self):
        self.seed_composition()
        before = self.path.read_bytes()
        state = self.client.get(self.url+'?format=json&style=watercolor').json()
        group = next(g for g in state['variants'] if g['style'] == 'watercolor')
        self.assertIsNone(group['current'])
        current=self.client.get(self.url)
        self.assertEqual(current.status_code,200)
        self.assertEqual(self.client.get(self.url+'?style=watercolor').content,current.content)
        self.assertEqual(state['references'], [])
        target = self.root/'03_composition/watercolor/001/P1W1-07.png'
        target.parent.mkdir(parents=True); Image.new('RGB', (128,96), 'blue').save(target)
        self.assertEqual(self.client.get(self.url+'?style=watercolor').content,current.content)
        response = self.client.get(self.url,params={'style':'watercolor','image':target.relative_to(self.root).as_posix()})
        self.assertEqual(response.status_code, 200, response.text if response.status_code != 200 else '')
        self.assertEqual(Image.open(io.BytesIO(response.content)).getpixel((10,10)), (0,0,255,255))
        for source in ('../../secret.png', '03_composition/watercolor/001/P9W1.png', target.relative_to(self.root).as_posix()):
            self.assertEqual(self.client.get(self.url, params={'style':'storyboard','image':source}).status_code, 422)
        self.assertEqual(self.path.read_bytes(), before)

    def test_watercolor_uses_explicit_references_and_scene_without_implicit_storyboard(self):
        self.carousel_body()
        state = self.client.get(self.url+'?format=json&style=watercolor').json()
        before = self.path.read_bytes()
        response = self.post({'dry_run':True, 'style':'watercolor', 'carousel':{
            'revision':state['revision'], 'layers':[{'key':r['key'],'image':r['image']} for r in state['references']]}})
        self.assertEqual(response.status_code, 200, response.text)
        result = response.json()
        request = json.loads(next((self.root/result['audit']).glob('*.request.json')).read_text())
        self.assertEqual([r['source_path'] for r in request['attachments']], [r['image'] for r in state['references']])
        prompt = (self.root/request['prompt_path']).read_text()
        self.assertIn('Description:', prompt)
        self.assertIn('Cílový styl kompozice je watercolor', prompt)
        self.assertEqual(self.path.read_bytes(), before)
        self.factory.assert_not_called()

    def test_new_proposal_activation_is_explicit_preserves_old_png_and_rejects_stale_or_foreign(self):
        body = self.carousel_body()
        original = self.output.read_bytes()
        response = self.post(body)
        self.assertEqual(response.status_code, 201, response.text)
        result = response.json(); before = self.path.read_bytes()
        key = result['integration']['key']
        self.assertEqual(ET.fromstring(before).find(f"render/layer[@key='{key}']").get('disabled'), 'true')
        state = self.client.get(self.url+'?format=json&style=storyboard').json()
        group = next(g for g in state['variants'] if g['style'] == 'storyboard')
        self.assertEqual(group['current'], self.output.relative_to(self.root).as_posix())
        self.assertIn(result['output'], [v['image'] for v in group['items']])
        for payload, expected in [({'revision':'0'*64,'image':result['output']},409),
                                  ({'revision':state['revision'],'image':'04_objects/eli/private.png'},422)]:
            self.assertEqual(self.client.patch(self.url,json=payload).status_code, expected)
            self.assertEqual(self.path.read_bytes(), before)
        payload = {'revision':state['revision'],'image':result['output']}
        activated = self.client.patch(self.url,json=payload)
        self.assertEqual(activated.status_code,200,activated.text)
        doc=ET.fromstring(self.path.read_bytes())
        from orchestrator.layer_editor import artwork
        active=[n.get('key') for n in doc.findall('render/layer') if artwork(n) and n.get('disabled')!='true']
        self.assertEqual(active,[key])
        self.assertEqual(doc.find('windows/window/generation').get('output'), '/my-red-star/'+result['output'])
        self.assertEqual(self.output.read_bytes(),original)
        self.assertEqual(doc.findtext('story'),ET.fromstring(before).findtext('story'))
        self.assertEqual(self.client.patch(self.url,json=payload).status_code,409)

    def test_discard_inactive_proposal_keeps_current_composition(self):
        generated=self.post(self.carousel_body()).json()
        before=self.output.read_bytes()
        state=self.client.get(self.url+'?format=json').json()
        deleted=self.client.delete('/page/1/window/1/layers/image',params={
            'key':generated['integration']['key'],'revision':state['revision']})
        self.assertEqual(deleted.status_code,200,deleted.text)
        self.assertTrue((self.root/generated['output']).exists())
        self.assertEqual(self.output.read_bytes(),before)
        self.assertEqual(self.client.get(self.url).status_code,200)

    def test_switching_medium_remembers_selected_storyboard_despite_newer_unused_variant(self):
        self.seed_composition()
        before = self.output.read_bytes()
        unused = self.output.with_name('P1W1-99.png')
        Image.new('RGB',(128,96),'red').save(unused)
        watercolor=self.root/'03_composition/watercolor/001/P1W1-07.png'
        watercolor.parent.mkdir(parents=True); Image.new('RGB',(128,96),'blue').save(watercolor)
        state=self.client.get(self.url+'?format=json').json()
        result=self.client.patch(self.url,json={'revision':state['revision'],'image':watercolor.relative_to(self.root).as_posix()})
        self.assertEqual(result.status_code,200,result.text)
        refs=self.client.get(self.url+'?format=json&style=watercolor').json()
        self.assertEqual(refs['references'], [])
        doc=ET.fromstring(self.path.read_bytes())
        chosen=doc.find("windows/window/generation/composition/selected[@style='storyboard']")
        self.assertEqual(chosen.get('source'),'/my-red-star/'+self.output.relative_to(self.root).as_posix())
        self.assertEqual(self.output.read_bytes(),before)

    def test_activation_rejects_insufficient_native_resolution_without_changing_xml_or_print(self):
        self.seed_composition()
        small=self.output.with_name('P1W1-small.png')
        Image.new('RGB',(16,12),'red').save(small)
        before=self.path.read_bytes(); printed=(self.root/'06_print/page1.png').read_bytes()
        state=self.client.get(self.url+'?format=json').json()
        result=self.client.patch(self.url,json={'revision':state['revision'],'image':small.relative_to(self.root).as_posix()})
        self.assertEqual(result.status_code,422,result.text)
        self.assertEqual(self.path.read_bytes(),before)
        self.assertEqual((self.root/'06_print/page1.png').read_bytes(),printed)

    def test_carousel_concurrent_xml_edit_is_retained(self):
        body = self.carousel_body(); before = self.path.read_bytes()
        changed = before.replace(b'Exact story', b'New story')
        def api(**kwargs):
            self.path.write_bytes(changed)
            return self.response
        self.sdk.images.edit.side_effect = api
        response = self.post(body)
        self.assertEqual(response.status_code, 409, response.text)
        self.assertEqual(self.path.read_bytes(), changed)
        self.assertTrue(self.output.with_name('P1W1-02.png').exists())

    def test_carousel_api_failure_preserves_xml_and_existing_png(self):
        body = self.carousel_body(); before = self.path.read_bytes(); png = self.output.read_bytes()
        self.sdk.images.edit.side_effect = RuntimeError('upstream failed')
        response = self.post(body)
        self.assertEqual(response.status_code, 502, response.text)
        self.assertEqual(self.path.read_bytes(), before)
        self.assertEqual(self.output.read_bytes(), png)
        self.assertFalse(self.output.with_name('P1W1-02.png').exists())

    def test_carousel_rejects_undersized_api_image_without_xml_change(self):
        body = self.carousel_body(); before = self.path.read_bytes()
        buffer = io.BytesIO(); Image.new('RGB', (32, 24)).save(buffer, format='PNG')
        self.sdk.images.edit.return_value = SimpleNamespace(data=[SimpleNamespace(
            b64_json=base64.b64encode(buffer.getvalue()).decode())])
        response = self.post(body)
        self.assertEqual(response.status_code, 422, response.text)
        self.assertEqual(self.path.read_bytes(), before)
        self.assertFalse(self.output.with_name('P1W1-02.png').exists())

    def test_carousel_rejects_render_variant_even_if_layer_editor_allows_it(self):
        body = self.carousel_body(); before = self.path.read_bytes()
        alternate = self.output.with_name('P1W1-alternate.png')
        Image.new('RGB', (128, 96), 'blue').save(alternate)
        body['carousel']['layers'] = [{'key': 'slot', 'image': alternate.relative_to(self.root).as_posix()}]
        response = self.post({**body, 'dry_run': True})
        self.assertEqual(response.status_code, 422, response.text)
        self.factory.assert_not_called()
        self.assertEqual(self.path.read_bytes(), before)

    def test_styles_generate_independently_and_preserve_active_storyboard(self):
        body = self.carousel_body(); original = self.output.read_bytes()
        for style in ('storyboard', 'watercolor', 'foglar'):
            body['carousel']['revision'] = self.client.get(self.url+'?format=json').json()['revision']
            response = self.post({**body, 'style': style})
            self.assertEqual(response.status_code, 201, response.text)
            self.assertIn('/'+style+'/', response.json()['output'])
            self.assertEqual(response.json()['integration']['status'], 'added-disabled')
        self.assertEqual(self.output.read_bytes(), original)
        self.assertEqual(self.sdk.images.edit.call_count, 3)

    def test_current_composition_is_one_and_prompt_can_describe_generation_style(self):
        self.output.parent.mkdir(parents=True)
        Image.new('RGB', (20, 20), 'red').save(self.output)
        self.assertEqual(self.client.get(self.url+'?style=watercolor').status_code, 200)
        water = self.root/'03_composition/watercolor/001/P1W1.png'
        water.parent.mkdir(parents=True)
        Image.new('RGB', (20, 20), 'blue').save(water)
        before = self.path.read_bytes()
        for style in ('storyboard','watercolor'):
            response = self.client.get(self.url+'?style='+style)
            self.assertEqual(response.status_code, 200)
            self.assertEqual(Image.open(io.BytesIO(response.content)).getpixel((0, 0))[:3], (255,0,0))
            prompt = self.client.get(self.url+'/prompt?style='+style)
            self.assertEqual(prompt.status_code, 200, prompt.text)
            self.assertIn('Cílový styl kompozice je '+style, prompt.text)
        self.assertEqual(self.path.read_bytes(), before)
        self.factory.assert_not_called()
        for style in ('realistic', '../watercolor', ''):
            self.assertEqual(self.client.get(self.url, params={'style': style}).status_code, 400)
            self.assertEqual(self.post({'style': style}).status_code, 400)

    def test_foglar_is_separate_variant_with_its_own_prompt(self):
        body = self.object_body()
        response = self.post({**body, 'style':'foglar'})
        self.assertEqual(response.status_code, 201, response.text)
        self.assertIn('/foglar/', response.json()['output'])
        prompt = self.sdk.images.edit.call_args.kwargs['prompt']
        from render.composition import style_instruction
        self.assertIn(style_instruction(response.json()['output']), prompt)
        self.assertNotIn('BACKGROUND / CHROMA KEY:', prompt)
        self.assertNotIn('RGB (0, 255, 0)', prompt)
        self.assertIn('Dodrž cílové médium z úvodu', prompt.split('```')[-1])

    def test_legacy_request_and_worker_without_selection_are_rejected(self):
        before = self.path.read_bytes()
        with patch('orchestrator.service.subprocess.run') as worker:
            for body in ({}, {'dry_run': True}, {'style':'storyboard'}):
                response = self.client.post(self.url, json=body)
                self.assertEqual(response.status_code, 400, response.text)
            worker.assert_not_called()
        with patch.dict(os.environ, {}, clear=True), patch.object(composition.pipeline.gen, 'ROOT', self.root):
            with self.assertRaisesRegex(ValueError, 'carousel'):
                composition_http.run(self.root,1,1,False)
        self.assertEqual(self.path.read_bytes(), before)
        self.factory.assert_not_called()

    def test_first_carousel_creation_stays_inactive_and_counts_usage(self):
        body = self.object_body(); before = ET.fromstring(self.path.read_bytes())
        response = self.post(body)
        self.assertEqual(response.status_code, 201, response.text)
        result = response.json()
        self.assertEqual(result['integration']['status'], 'added-disabled')
        self.assertTrue((self.root/result['output']).exists())
        after = ET.fromstring(self.path.read_bytes())
        self.assertEqual(before.find('render/layer').attrib, after.find('render/layer').attrib)
        added = after.find("render/layer[@key='%s']" % result['integration']['key'])
        self.assertEqual(added.get('disabled'), 'true')
        self.factory.assert_called_once_with(api_key='test-secret', max_retries=0)
        self.assertEqual(self.sdk.images.edit.call_args.kwargs['model'], 'fake-image')
        self.assertEqual(self.sdk.images.edit.call_args.kwargs['quality'], 'low')
        usage = json.loads((self.root/'orchestrator/usage.json').read_text())
        self.assertEqual(sum(m['calls'] for m in usage['months'].values()), 1)

    def test_dry_run_in_real_subprocess_without_credentials_or_canon_writes(self):
        body = self.object_body()
        self.service.image_env.pop('OPENAI_API_KEY')
        before = self.path.read_bytes()
        response = self.client.post(self.url, json={**body, 'dry_run': True})
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json()['status'], 'dry-run')
        self.assertTrue((self.root/response.json()['audit']/'P1W1.request.json').is_file())
        self.assertEqual(before, self.path.read_bytes())
        for path in (self.output, self.root/'06_print/page1.png', self.root/'orchestrator/usage.json'):
            self.assertFalse(path.exists())

    def test_missing_inputs_and_unknown_options_are_rejected(self):
        body = self.object_body()
        for url in ('/page/999/window/1/composition', '/page/1/window/2/composition'):
            self.assertEqual(self.client.post(url, json=body).status_code, 404)
        with patch('orchestrator.service.subprocess.run') as worker:
            for invalid in ({'overwrite': True}, {'force': True}, {'dry_run': 'false'}, {'model': 'other'}):
                self.assertEqual(self.client.post(self.url, json={**body, **invalid}).status_code, 400)
            worker.assert_not_called()

    def test_shared_planning_lock_returns_conflict(self):
        body = self.object_body()
        with planning.locked(self.root):
            response = self.client.post(self.url, json={**body, 'dry_run': True})
        self.assertEqual(response.status_code, 409, response.text)
        self.assertEqual(response.json()['error']['code'], 'planning_busy')
        self.assertFalse(self.output.exists())

    def test_concurrent_output_is_never_overwritten(self):
        body = self.object_body()
        self.output = self.output.with_name('P1W1-02.png')
        def during_request(**kwargs):
            self.output.parent.mkdir(parents=True)
            self.output.write_bytes(b'concurrent output')
            return self.response
        self.sdk.images.edit.side_effect = during_request
        before = self.path.read_bytes()
        response = self.post(body)
        self.assertEqual(response.status_code, 409, response.text)
        self.assertEqual(response.json()['error']['code'], 'composition_exists')
        self.assertEqual(self.output.read_bytes(), b'concurrent output')
        self.assertEqual(self.path.read_bytes(), before)

    def test_api_failure_sanitizes_response_and_keeps_xml(self):
        body = self.object_body()
        before = self.path.read_bytes()
        self.sdk.images.edit.side_effect = RuntimeError('Authorization: test-secret')
        response = self.post(body)
        self.assertEqual(response.status_code, 502, response.text)
        self.assertNotIn('test-secret', response.text)
        self.assertNotIn('Authorization', response.text)
        self.assertEqual(before, self.path.read_bytes())
        self.assertFalse(self.output.exists())
        self.assertFalse((self.root/'06_print/page1.png').exists())

    def test_upstream_reason_and_request_id_survive_without_secrets(self):
        body = self.object_body()
        upstream = httpx.Response(400, request=httpx.Request('POST', 'https://api.openai.com/v1/images/edits'),
                                  headers={'x-request-id': 'req-example'})
        self.sdk.images.edit.side_effect = BadRequestError('raw SDK exception test-secret',
            response=upstream, body={'message': 'Unsupported quality; test-secret\nAuthorization: Bearer hidden-token',
                                     'code': 'invalid_value', 'param': 'quality'})
        response = self.post(body)
        self.assertEqual(response.status_code, 502, response.text)
        error = response.json()['error']
        self.assertIn('Unsupported quality', error['message'])
        self.assertEqual(error['upstream_status'], 400)
        self.assertEqual(error['code'], 'invalid_value')
        self.assertEqual(error['param'], 'quality')
        self.assertEqual(error['request_id'], 'req-example')
        audit = (self.root/error['audit']/'result.json').read_text()
        for secret in ('test-secret', 'hidden-token', 'raw SDK exception'):
            self.assertNotIn(secret, response.text + audit)

    def test_manifest_validation_returns_specific_reason(self):
        body = self.object_body()
        page = planning.xml.read(self.path)
        composition_node = page.find('windows/window/generation/composition')
        for node in composition_node.findall('instruction'): composition_node.remove(node)
        self.path.write_text(planning.xml.serialize(page))
        body['carousel']['revision'] = __import__('hashlib').sha256(self.path.read_bytes()).hexdigest()
        response = self.post(body)
        self.assertEqual(response.status_code, 422, response.text)
        self.assertIn('popis okna', response.json()['error']['message'])
        self.factory.assert_not_called()


    def snapshot(self):
        return {p.relative_to(self.root): (p.read_bytes(), p.stat().st_mtime_ns)
                for p in self.root.rglob('*') if p.is_file()}

    def test_prompt_is_plain_text_before_and_after_generation(self):
        before = self.snapshot()
        global_root = composition.pipeline.gen.ROOT
        response = self.client.get(self.url+'/prompt', headers={'Accept': 'text/plain'})
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.headers['content-type'], 'text/plain; charset=utf-8')
        self.assertIn('128 × 96 px', response.text)
        self.assertIn('White water.', response.text)
        self.assertFalse(response.text.startswith('{'))
        self.assertNotIn('export_directory', response.text)
        self.assertEqual(before, self.snapshot())
        self.factory.assert_not_called()
        self.assertEqual(global_root, composition.pipeline.gen.ROOT)
        self.seed_composition()
        self.assertIn('White water.', self.sdk.images.generate.call_args.kwargs['prompt'])
        again = self.client.get(self.url+'/prompt')
        self.assertEqual(again.text, response.text)
        self.assertEqual(again.headers['x-reference-directory'], response.headers['x-reference-directory'])
        self.assertTrue(again.headers['x-reference-directory'].endswith('/P1W1'))
        self.assertTrue((self.home/'Downloads/P1W1').is_dir())

    def test_prompt_orders_active_attachments_and_uses_server_size_without_environment_mutation(self):
        page = planning.xml.read(self.path)
        scene = page.find('windows/window/scene')
        import copy
        first = scene.find('object')
        for name, color in [('Water', 'blue'), ('Boat', 'red')]:
            obj = first if name == 'Water' else copy.deepcopy(first)
            obj.set('id', name)
            obj.set('source', f'/my-red-star/04_objects/{name.lower()}/reference.png')
            ref = self.root/f'04_objects/{name.lower()}/reference.png'
            ref.parent.mkdir(parents=True)
            Image.new('RGB', (17, 23), color).save(ref)
            if obj is not first:
                scene.append(obj)
        disabled = copy.deepcopy(first)
        disabled.set('id', 'Disabled'); disabled.set('disabled', 'true')
        disabled.set('source', '/my-red-star/04_objects/missing.png')
        scene.append(disabled)
        self.path.write_text(planning.xml.serialize(page))
        self.service.image_env['OPENAI_IMAGE_SIZE'] = '1024x1536'
        before = self.snapshot()
        with patch.dict(os.environ, {'OPENAI_IMAGE_SIZE': '1536x1024'}):
            data = composition.prompt_bundle(self.root, 1, 1, self.service.image_env)
            self.assertEqual(os.environ['OPENAI_IMAGE_SIZE'], '1536x1024')
        self.assertEqual([r['object'] for r in data['attachments']], ['Water', 'Boat'])
        self.assertEqual([r['file'] for r in data['attachments']], ['reference.png', 'reference-02.png'])
        self.assertEqual(Path(data['export_directory']), self.home/'Downloads/P1W1')
        self.assertNotIn('Attachment', data['prompt'])
        self.assertEqual(data['api_size'], '1024x1536')
        self.assertNotIn('Disabled', data['prompt'])
        for ref in data['attachments']:
            self.assertEqual((ref['width'], ref['height']), (17, 23))
            self.assertEqual(len(ref['sha256']), 64)
            self.assertIn(f'Soubor "{ref["file"]}"', data['prompt'])
            exported = Path(data['export_directory'])/ref['file']
            source = self.root/ref['path'].removeprefix('/my-red-star/')
            self.assertEqual(exported.read_bytes(), source.read_bytes())
        self.assertNotIn('test-secret', json.dumps(data))
        response = self.client.get(self.url+'/prompt')
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.text, data['prompt'])
        self.assertEqual(before, self.snapshot())
        self.sdk.images.edit.return_value = self.response
        self.seed_composition()
        self.assertIn('Attachment 1: Source pro objekt Water', self.sdk.images.edit.call_args.kwargs['prompt'])
        self.assertNotIn('reference-02.png', self.sdk.images.edit.call_args.kwargs['prompt'])
        self.assertEqual(data['api_size'], self.sdk.images.edit.call_args.kwargs['size'])

    def test_prompt_rejects_missing_invalid_and_disabled_inputs_without_writes(self):
        for url in ('/page/999/window/1/composition/prompt', '/page/1/window/999/composition/prompt'):
            self.assertEqual(self.client.get(url).status_code, 404)
        for attribute in ('source="/my-red-star/04_objects/missing.png"',
                          'source="/my-red-star/../../outside.png"', 'disabled="true"'):
            self.path.write_text(PAGE.replace('id="Water"', f'id="Water" {attribute}'))
            before = self.snapshot()
            response = self.client.get(self.url+'/prompt')
            self.assertEqual(response.status_code, 422, response.text)
            self.assertEqual(before, self.snapshot())
        self.factory.assert_not_called()


    def test_export_preserves_existing_folder_and_cleans_failed_copy(self):
        folder = self.home/'Downloads/P1W1'
        folder.mkdir(parents=True); (folder/'keep.txt').write_text('user file')
        response = self.client.get(self.url+'/prompt')
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(Path(response.headers['x-reference-directory']).name, 'P1W1')
        self.assertEqual((folder/'keep.txt').read_text(), 'user file')
        ref = self.root/'04_objects/water/reference.png'
        ref.parent.mkdir(parents=True); Image.new('RGB', (10, 10)).save(ref)
        self.path.write_text(PAGE.replace('id="Water"', 'id="Water" source="/my-red-star/04_objects/water/reference.png"'))
        (folder/'reference.png').write_bytes(b'previous reference')
        original_open = Path.open
        def fail_copy(path, *args, **kwargs):
            if args and args[0] == 'xb': raise OSError('disk full')
            return original_open(path, *args, **kwargs)
        with patch.object(Path, 'open', fail_copy):
            response = self.client.get(self.url+'/prompt')
        self.assertEqual(response.status_code, 500, response.text)
        self.assertEqual(sorted(p.name for p in folder.parent.iterdir()), ['P1W1'])
        self.assertEqual((folder/'reference.png').read_bytes(), b'previous reference')
        self.factory.assert_not_called()

    def test_invalid_prompt_does_not_create_downloads(self):
        self.path.write_text(PAGE.replace('id="Water"', 'id="Water" source="/my-red-star/04_objects/missing.png"'))
        response = self.client.get(self.url+'/prompt')
        self.assertEqual(response.status_code, 422, response.text)
        self.assertFalse((self.home/'Downloads').exists())


    def test_export_refreshes_same_folder_and_keeps_unrelated_files(self):
        ref = self.root/'04_objects/water/reference.png'
        ref.parent.mkdir(parents=True); Image.new('RGB', (10, 10), 'blue').save(ref)
        self.path.write_text(PAGE.replace('id="Water"', 'id="Water" source="/my-red-star/04_objects/water/reference.png"'))
        first = self.client.get(self.url+'/prompt')
        self.assertEqual(first.status_code, 200, first.text)
        folder = self.home/'Downloads/P1W1'
        (folder/'notes.txt').write_text('keep')
        Image.new('RGB', (10, 10), 'red').save(ref)
        second = self.client.get(self.url+'/prompt')
        self.assertEqual(second.status_code, 200, second.text)
        self.assertEqual(first.headers['x-reference-directory'], second.headers['x-reference-directory'])
        self.assertEqual((folder/'reference.png').read_bytes(), ref.read_bytes())
        self.assertEqual((folder/'notes.txt').read_text(), 'keep')
        self.assertEqual([p.name for p in folder.parent.iterdir()], ['P1W1'])
        self.factory.assert_not_called()
