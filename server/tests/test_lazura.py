"""AI wash transport and durable generation; paid calls use a fake SDK only."""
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

from orchestrator import lazura
from orchestrator import lazura_python
from orchestrator.lazura_store import write, read, wash_path, exists
from orchestrator.service import PlanningService
from server.app import create_app
from server.tests.test_window_views import PAGE


class LazuraTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.page = self.root / '02_pages/page1.xml'
        self.page.parent.mkdir()
        self.source = self.root / '03_composition/storyboard/001/P1W1.png'
        self.source.parent.mkdir(parents=True)
        image = Image.new('RGBA', (100, 100), 'white')
        ImageDraw.Draw(image).line((50, 0, 50, 99), fill='black', width=2)
        image.save(self.source)
        self.page.write_text(PAGE)
        self.env = {'OPENAI_API_KEY': 'test-secret', 'OPENAI_IMAGE_MODEL': 'gpt-image-2', 'ORCHESTRATOR_MODEL': 'test-text-model'}
        service = PlanningService(self.root, self.env)
        self.client = self.enterContext(TestClient(create_app(self.root, self.env, service=service),
                                                  base_url='http://127.0.0.1:8770'))
        self.url = '/page/1/window/1/lazura'
        self.body = {'revision': lazura.revision(self.page.read_bytes()),
                     'image': self.source.relative_to(self.root).as_posix(), 'pythonMethod':'xml-plan'}
        self.original = self.page.read_bytes(), self.source.read_bytes()

    def launch(self):
        with patch.object(lazura.subprocess, 'Popen', return_value=SimpleNamespace(pid=os.getpid(), wait=lambda: 0)) as spawn:
            response = self.client.post(self.url, json=self.body)
        self.assertEqual(response.status_code, 202, response.text)
        spawn.assert_called_once()
        self.assertTrue(spawn.call_args.kwargs['start_new_session'])
        return lazura.job_folder(self.root, response.json()['job']['id'])

    def generate(self, folder, *, small=False, plan_xml=None, text_status='completed'):
        request = read(folder / 'inputs/manifest.json')
        size = (64, 64) if small else tuple(map(int, request['api_size'].split('x')))
        image = Image.new('RGB', size, 'white')
        ImageDraw.Draw(image).rectangle(request['source_box'], fill=(180, 180, 180))
        stream = io.BytesIO(); image.save(stream, format='PNG')
        sdk = Mock()
        sdk.images.edit.return_value = SimpleNamespace(data=[SimpleNamespace(b64_json=base64.b64encode(stream.getvalue()).decode())])
        width, height = request['output_px']
        plan = f'''<lazura version="1" id="{request['plan_id']}" width="{width}" height="{height}" rasterScale="1" textureMode="diffuse">
<reference image="{request['source']}" sha256="{request['source_sha256']}"/>
<shape id="cloth"><path d="M 10 10 L {width-10} 10 L {width-10} {height-10} L 10 {height-10} Z"/></shape>
<wash id="base" label="Základ" gray="110" opacity="0.2" feather="1" texture="0.38" pooling="0.1" seed="1201"><include ref="cloth"/></wash>
</lazura>'''
        sdk.responses.create.return_value = SimpleNamespace(output_text=plan if plan_xml is None else plan_xml, status=text_status)
        factory = Mock(return_value=sdk)
        result = lazura.generate(self.root, folder, self.env, factory)
        plans = request.get('python_method', 'xml-plan') == 'xml-plan'
        self.assertEqual(factory.call_count, 2 if plans else 1)
        self.assertEqual(factory.call_args.kwargs, {'api_key':'test-secret', 'max_retries':0})
        sdk.images.edit.assert_called_once()
        if plans:
            sdk.responses.create.assert_called_once()
            self.assertEqual(sdk.responses.create.call_args.kwargs['model'], 'test-text-model')
        else:
            sdk.responses.create.assert_not_called()
        self.assertEqual(sdk.close.call_count, 2 if plans else 1)
        return result

    def test_get_and_button_are_read_only(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json(), {'revision': self.body['revision'], 'jobs': []})
        self.assertFalse(lazura.directory(self.root).exists())
        html = self.client.get('/mac/page/1/window/1/composition').text
        self.assertIn('data-component-generate="lazura-ai" disabled', html)
        self.assertIn('Lazura · OpenAI', html)
        self.assertNotIn('data-component-generate="lazura-python"', html)
        self.assertIn('>Vytvořit lazuru</button>', html)
        self.assertIn('data-component-visible="lazura-python"', html)
        self.assertIn('Lazura · Python', html)
        self.assertNotIn('data-lazura-open', html)
        self.assertIn('data-components-url=', html)
        self.assertEqual(self.client.get('/assets/composition.js').status_code, 200)
        self.assertEqual(self.original, (self.page.read_bytes(), self.source.read_bytes()))

    def test_rejects_stale_revision_foreign_source_and_small_canvas_before_call(self):
        with patch.object(lazura.subprocess, 'Popen') as spawn:
            for body, expected in (({**self.body, 'revision': '0' * 64}, 409),
                                   ({**self.body, 'image': '../../outside.png'}, 422),
                                   ({**self.body, 'image': '03_composition/storyboard/001/P2W1.png'}, 422)):
                response = self.client.post(self.url, json=body)
                self.assertEqual(response.status_code, expected, response.text)
            with self.assertRaisesRegex(ValueError, 'Unsupported OPENAI_IMAGE_SIZE'):
                lazura.start(self.root, {**self.env, 'OPENAI_IMAGE_SIZE': '16x16'}, 1, 1, self.body)
            spawn.assert_not_called()
        self.assertFalse(lazura.directory(self.root).exists())

    def test_reconnect_reuses_running_job_and_archives_actual_inputs(self):
        folder = self.launch()
        with patch.object(lazura.subprocess, 'Popen') as spawn:
            repeated = self.client.post(self.url, json=self.body)
            self.assertEqual(repeated.status_code, 202, repeated.text)
            spawn.assert_not_called()
        jobs = self.client.get(self.url).json()['jobs']
        self.assertEqual(len(jobs), 1)
        self.assertEqual(jobs[0]['id'], repeated.json()['job']['id'])
        self.assertEqual(jobs[0]['status'], 'running')
        self.assertEqual((folder / 'inputs/linework.png').read_bytes(), self.original[1])
        self.assertEqual((folder / 'inputs/page.xml').read_bytes(), self.original[0])
        manifest = read(folder / 'inputs/manifest.json')
        self.assertNotIn('test-secret', str(manifest))
        self.assertEqual(manifest['generation_ppi'], 600)
        self.assertEqual(manifest['output_px'], [200, 200])

    def test_generated_wash_is_separate_native_raster_with_confined_preview(self):
        folder = self.launch()
        result = self.generate(folder)
        write(folder / 'result.json', {'result': result})
        wash = Image.open(wash_path(self.root, folder))
        self.assertEqual(wash.mode, 'RGBA')
        self.assertEqual(wash.size, (200, 200))
        self.assertEqual(wash.getpixel((50, 50)), (0, 0, 0, 75))
        preview = Image.open(folder / 'preview.png')
        self.assertLess(preview.getpixel((102, 50))[0], 20)
        self.assertEqual(self.original, (self.page.read_bytes(), self.source.read_bytes()))
        self.assertFalse((self.root / '06_print').exists())
        self.assertTrue((self.root / 'orchestrator/usage.json').exists())
        self.assertFalse((self.root / 'orchestrator/raster_provenance.xml').exists())
        self.assertEqual(result['sampling']['samples_per_output_pixel'], [1, 1])
        self.assertEqual(result['sampling']['sha256'], lazura.revision(wash_path(self.root, folder).read_bytes()))
        job = self.client.get(self.url).json()['jobs'][0]
        self.assertEqual(job['status'], 'ready')
        self.assertTrue(job['python_plan']['available'])
        self.assertEqual(self.client.get(job['plan_url']).content, (folder / 'inputs/plan-python.xml').read_bytes())
        self.assertEqual(self.client.get(job['wash_url']).content, wash_path(self.root, folder).read_bytes())
        self.assertEqual(self.client.get(job['preview_url']).status_code, 200)
        record = read(folder / 'job.json')
        record['window'] = 2; write(folder / 'job.json', record)
        self.assertEqual(self.client.get(job['wash_url']).status_code, 404)

    def test_small_response_is_never_upscaled_or_published(self):
        folder = self.launch()
        with self.assertRaisesRegex(ValueError, 'refusing to upscale'):
            self.generate(folder, small=True)
        self.assertFalse((folder / 'response.raw.png').exists())
        self.assertFalse(list((self.root/'03_composition/lazura').glob('**/*.png')))
        self.assertFalse(wash_path(self.root, folder).exists())
        self.assertEqual(self.original, (self.page.read_bytes(), self.source.read_bytes()))

    def test_failed_api_worker_keeps_safe_diagnostics_after_cache_cleanup_without_retry(self):
        class UpstreamFailure(Exception):
            status_code = 429
            request_id = 'request-test-429'
            body = {'error': {'message': 'Capacity reached sk-private-key', 'code': 'rate_limit_exceeded', 'param': 'model'}}

        self.body.pop('pythonMethod')  # normal disposable bitmap worker
        folder = self.launch()
        sdk = Mock()
        sdk.images.edit.side_effect = UpstreamFailure('Authorization: Bearer sk-private-key')
        factory = Mock(return_value=sdk)
        generate = lazura.generate
        with patch.object(lazura, 'generate', side_effect=lambda root, work, env: generate(root, work, env, factory)), \
                patch.dict(os.environ, self.env), \
                patch('sys.argv', ['lazura', str(self.root), folder.name.removeprefix('ai-')]):
            lazura.main()
        sdk.images.edit.assert_called_once()
        sdk.close.assert_called_once()
        self.assertFalse(folder.exists())
        error = read(folder/'result.json')['error']
        self.assertEqual(error['upstream_status'], 429)
        self.assertEqual(error['code'], 'rate_limit_exceeded')
        self.assertEqual(error['request_id'], 'request-test-429')
        self.assertIn('[redacted]', error['message'])
        self.assertNotIn('sk-private-key', str(error))
        with patch.object(lazura, 'openai_request', side_effect=AssertionError('No retry')):
            job = self.client.get(self.url).json()['jobs'][0]
        self.assertEqual(job['status'], 'failed')
        self.assertIn('Capacity reached', job['error'])
        self.assertFalse(list((self.root/'03_composition/lazura').glob('**/*.png')))
        self.assertEqual(self.original, (self.page.read_bytes(), self.source.read_bytes()))

    def finished_ai(self, **kwargs):
        folder = self.launch()
        result = self.generate(folder, **kwargs)
        write(folder / 'result.json', {'result':result})
        job = next(j for j in self.client.get(self.url).json()['jobs'] if j['style'] == 'lazura')
        return folder, result, job

    def test_pigment_thumbnails_are_read_only_cached_and_keep_the_source_canvas(self):
        folder, result, job = self.finished_ai()
        before = self.page.read_bytes(), self.source.read_bytes(), wash_path(self.root, folder).read_bytes()
        params={'job':job['id'],'kind':'wash','format':'webp','max_size':64}
        response=self.client.get(self.url+'/image',params=params)
        self.assertEqual(response.status_code,200,response.text[:100] if response.status_code!=200 else '')
        self.assertIn('image/webp',response.headers['content-type'])
        with Image.open(io.BytesIO(response.content)) as image:
            self.assertEqual(image.size,(64,64))
        cached=self.client.get(self.url+'/image',params=params,headers={'If-None-Match':response.headers['etag']})
        self.assertEqual(cached.status_code,304)
        self.assertEqual(cached.content,b'')
        self.assertEqual(self.client.get(self.url+'/image',params={**params,'max_size':63}).status_code,422)
        self.assertEqual(before,(self.page.read_bytes(),self.source.read_bytes(),wash_path(self.root, folder).read_bytes()))

    def test_python_consumes_saved_ai_xml_without_ai_calls_and_keeps_each_variant(self):
        folder, result, job = self.finished_ai()
        usage = (self.root / 'orchestrator/usage.json').read_bytes()
        body = {'revision':self.body['revision'], 'job':job['id'], 'plan_sha256':job['python_plan']['sha256']}
        with patch.object(lazura_python, 'openai_request', side_effect=AssertionError('Python must not call AI')):
            first = self.client.post(self.url + '/python', json=body)
            second = self.client.post(self.url + '/python', json=body)
        self.assertEqual(first.status_code, 201, first.text)
        self.assertEqual(second.status_code, 201, second.text)
        self.assertNotEqual(first.json()['output'], second.json()['output'])
        self.assertEqual((self.root / 'orchestrator/usage.json').read_bytes(), usage)
        self.assertEqual(self.original, (self.page.read_bytes(), self.source.read_bytes()))
        self.assertEqual((folder / 'inputs/plan-python.xml').read_bytes(), (folder / 'inputs/plan.response.xml').read_bytes())
        self.assertEqual((folder / 'inputs/plan-python.xml').read_bytes(),
            (self.root / f'cache/lazura/python-{first.json()["job"]["id"]}/inputs/plan-python.xml').read_bytes())
        for result in (first.json(), second.json()):
            for name in result['maps']:
                self.assertTrue((self.root / name).is_file())
        jobs = self.client.get(self.url).json()['jobs']
        self.assertEqual([j['style'] for j in jobs].count('lazura-python'), 2)
        python = next(j for j in jobs if j['style'] == 'lazura-python')
        self.assertEqual(self.client.get(python['wash_url']).status_code, 200)

    def test_missing_or_malformed_ai_plan_keeps_image_but_blocks_python(self):
        folder, result, job = self.finished_ai(plan_xml='<lazura><notes>Jen slovní popis.</notes></lazura>')
        self.assertTrue(wash_path(self.root, folder).exists())
        self.assertTrue((folder / 'inputs/plan.response.xml').exists())
        self.assertFalse((folder / 'inputs/plan-python.xml').exists())
        self.assertFalse(job['python_plan']['available'])
        response = self.client.post(self.url + '/python', json={
            'revision':self.body['revision'], 'job':job['id'], 'plan_sha256':'0'*64})
        self.assertEqual(response.status_code, 422, response.text)
        self.assertFalse((self.root / 'exports').exists())

    def test_plan_tampering_source_changes_and_registration_changes_block_python(self):
        folder, result, job = self.finished_ai()
        body = {'revision':self.body['revision'], 'job':job['id'], 'plan_sha256':job['python_plan']['sha256']}
        plan = folder / 'inputs/plan-python.xml'; raw = plan.read_bytes()
        plan.write_bytes(raw.replace(b'opacity="0.2"', b'opacity="0.7"'))
        self.assertEqual(self.client.post(self.url + '/python', json=body).status_code, 422)
        plan.write_bytes(raw)
        Image.new('RGBA', (100,100), 'gray').save(self.source)
        self.assertFalse(self.client.get(self.url).json()['jobs'][0]['python_plan']['available'])
        self.assertEqual(self.client.post(self.url + '/python', json=body).status_code, 422)
        self.source.write_bytes(self.original[1])
        self.page.write_text(PAGE.replace('<render/>', '<render><layer key="composition" id="composition" window="P1W1" image="'+self.body['image']+'" x="10" y="0" scale="1"/></render>'))
        response = self.client.post(self.url + '/python', json={**body, 'revision':lazura.revision(self.page.read_bytes())})
        self.assertEqual(response.status_code, 422, response.text)
        self.assertFalse((self.root / 'exports').exists())

    def test_missing_text_model_does_not_spend_image_call(self):
        with patch.object(lazura.subprocess, 'Popen') as spawn:
            with self.assertRaisesRegex(ValueError, 'ORCHESTRATOR_MODEL'):
                lazura.start(self.root, {k:v for k,v in self.env.items() if k != 'ORCHESTRATOR_MODEL'}, 1,1,self.body)
            spawn.assert_not_called()
        self.assertFalse(lazura.directory(self.root).exists())


if __name__ == '__main__':
    unittest.main()
