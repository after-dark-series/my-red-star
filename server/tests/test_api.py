import io
import json
from pathlib import Path
import tempfile
import threading
from types import SimpleNamespace
import unittest
from unittest.mock import Mock
from PIL import Image
import yaml
from starlette.testclient import TestClient
from orchestrator import planning
from orchestrator.service import PlanningService
from server.app import create_app, DEFINITION

FRAME='04_objects/frames/storyboard/rectangle.png'
PLAN=f'''<plan><windows><window id="P1W1" version="1">
<geometry type="rectangle" anchor="top_left"><position x="76" y="85"/><size width="1596" height="2285"/><clip x0="76" y0="85" x1="1672" y1="2370"/></geometry>
<camera view="zepředu"/><scene><object id="Eli"><box x="0" y="0" width="100" height="170"/><description>Eli čeká.</description></object></scene>
<generation output="/my-red-star/03_composition/storyboard/001/P1W1.png"><composition><instruction>Eli čeká u stolu.</instruction></composition><decomposition canvas="composition" background="#00FF00"><layer id="eli" output="/my-red-star/04_objects/eli/storyboard/P1W1-eli.png"><member ref="Eli"/><instruction>Ponechat Eli.</instruction></layer></decomposition></generation>
</window></windows><render><layer key="frame" id="P1W1-frame" window="P1W1" image="{FRAME}" x="66" y="75"><nineSlice width="1616" height="2305" left="10" top="10" right="10" bottom="10"/></layer></render></plan>'''


class ApiTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        for name in ('01_chapters', '02_pages', '04_objects/frames/storyboard'):
            (self.root/name).mkdir(parents=True)
        (self.root/'01_chapters/chapter1.md').write_text('První věta.')
        Image.new('RGBA', (200, 200)).save(self.root/FRAME)
        (self.root/'04_objects/frames/frames.yaml').write_text(yaml.safe_dump({'styles': {'storyboard': {'rectangle': {'image': FRAME, 'native_size': [200, 200], 'insets': [10, 10, 10, 10], 'resizing': 'nine-slice'}}}}))
        self.model = Mock()
        self.factory = Mock(return_value=self.model)
        self.answer('<pages><page number="1"><story>První věta.</story></page></pages>')
        self.service = PlanningService(self.root, {'OPENAI_API_KEY': 'secret-sentinel',
            'ORCHESTRATOR_MODEL': 'fake', 'ORCHESTRATOR_FORCE': 'true',
            'ORCHESTRATOR_PAGE': '999'}, self.factory)
        self.client = self.enterContext(TestClient(create_app(self.root, {}, service=self.service),
                                                   base_url='http://127.0.0.1:8770'))

    def answer(self, text):
        self.model.responses.create.return_value = SimpleNamespace(status='completed', output=[], output_text=text)

    def split(self):
        response = self.client.post('/chapter/1/pages', json={'page_count': 1})
        self.assertEqual(response.status_code, 201, response.text)
        return response

    def windows(self):
        self.answer(PLAN)
        response = self.client.post('/page/1/windows', json={})
        self.assertEqual(response.status_code, 201, response.text[:400])
        return response

    def test_sync_split_then_windows_return_png_and_existing_conflicts(self):
        result = self.split().json()
        self.assertEqual(result['status'], 'generated')
        self.assertEqual(result['pages'][0]['url'], '/page/1')
        self.assertNotIn('id', result)
        response = self.windows()
        self.assertEqual(response.headers['content-type'], 'image/png')
        with Image.open(io.BytesIO(response.content)) as image:
            self.assertEqual(image.size, (705, 1000))
        self.factory.reset_mock()
        for path in ('/chapter/1/pages', '/page/1/windows'):
            self.assertEqual(self.client.post(path, json={}).status_code, 409)
        self.factory.assert_not_called()
        self.assertFalse((self.root/'artifacts/server/jobs').exists())

    def test_dry_run_and_layout_policy(self):
        r = self.client.post('/chapter/1/pages', json={'page_count': 1, 'dry_run': True})
        self.assertEqual(r.status_code, 200, r.text)
        self.assertEqual(r.json()['status'], 'dry-run')
        self.factory.assert_not_called()
        self.assertFalse((self.root/'02_pages/page1.xml').exists())
        self.split()
        r = self.client.post('/page/1/windows', json={'dry_run': True})
        request = json.loads((self.root/r.json()['results'][0]['audit']/'request.json').read_text())
        self.assertEqual(json.loads(request['input'])['layoutPolicy']['rows'], [3])

    def test_yaml_owns_routes_and_validation(self):
        spec = yaml.safe_load(DEFINITION.read_text())
        spec['paths']['/chapter/{chapter}/split'] = spec['paths'].pop('/chapter/{chapter}/pages')
        spec['components']['schemas']['CreatePages']['properties']['page_count']['maximum'] = 2
        definition = self.root/'custom.yaml'
        definition.write_text(yaml.safe_dump(spec))
        with TestClient(create_app(self.root, {}, service=self.service, definition=definition),
                        base_url='http://127.0.0.1:8770') as client:
            self.assertEqual(client.post('/chapter/1/split', json={'dry_run': True}).status_code, 200)
            # The broad read-only artwork route still matches this three-part path.
            self.assertEqual(client.post('/chapter/1/pages', json={}).status_code, 405)
            self.assertEqual(client.post('/chapter/1/split', json={'page_count': 3}).status_code, 400)
        self.factory.assert_not_called()

    def test_api_contains_documented_operations(self):
        spec = yaml.safe_load(DEFINITION.read_text())
        operations = {(method, path) for path, item in spec['paths'].items()
                      for method in item if method != 'parameters'}
        base = '/page/{page}/window/{window}'
        style_operations = {(method, base+'/'+style+suffix)
            for style in ('storyboard','watercolor','foglar')
            for method,suffix in (('get',''),('post',''),('patch',''),
                ('get','/image'),('delete','/image'),('post','/preview'),
                ('get','/preview-stack'),('get','/preview-stack/image'),('patch','/visibility'))}
        self.assertEqual(operations, style_operations | {
            ('get', '/paper-filter'), ('patch', '/paper-filter'),
            ('get', base+'/creation'), ('put', base+'/creation'),
            ('post', base+'/creation/preview'), ('get', base+'/creation/inputs'),
            ('get', '/{style}/{object_id}/{variant}'),
            ('get', '/{style}/{object_id}'),
            ('get', '/{style}/{object_id}/page/{page}/window/{window}'),
            ('get', '/export'), ('get', '/{profile}/export'),
            ('get', '/export/index'), ('post', '/export/txt/download'),
            ('post', '/export/pdf/download'),
            ('get', '/export/pdf/jobs'), ('post', '/export/pdf/jobs'),
            ('get', '/export/pdf/jobs/{job_id}'), ('get', '/export/pdf/jobs/{job_id}/download'),
            ('get', base+'/decomposition'),
            ('get', base+'/preview-stack'), ('get', base+'/preview-stack/image'),
            ('patch', base+'/visibility'),
            ('get', base+'/xml'), ('post', base+'/xml'), ('put', base+'/xml'), ('delete', base+'/xml'),
            ('get', '/git'), ('get', '/git/state'), ('get', '/git/diff'),
            ('post', '/git/commit'), ('post', '/git/push'),
            ('get', '/'), ('get', '/assets/{name}'), ('get', base),
            ('get', '/objects/library'), ('get', '/objects/library/image'),
            ('get', '/objects'), ('get', '/{profile}/objects'),
            ('get', '/objects/library/info'), ('get', '/objects/library/source'),
            ('post', '/objects/library/background'), ('get', '/objects/library/background/image'),
            ('post', '/objects/library/background/save'),
            ('get', '/{profile}'), ('get', '/{profile}/page/{page}'),
            ('get', '/{profile}'+base), ('get', '/{profile}'+base+'/{workspace}'),
            ('get', base+'/layers'), ('patch', base+'/layers'), ('post', base+'/layers/preview'),
            ('get', base+'/composition/transforms'), ('patch', base+'/composition/transforms'),
            ('post', base+'/composition/transforms/preview'),
            ('get', '/objects/lineage'), ('get', '/objects/lineage/image'),
            ('post', '/objects/lineage/recommend'), ('get', '/objects/genealogy'),
            ('get', '/{profile}/objects/genealogy'),
            ('get', base+'/layers/foglar'), ('post', base+'/layers/foglar'),
            ('patch', base+'/layers/foglar/{job}'),
            ('get', base+'/render-source'), ('patch', base+'/render-source'), ('post', base+'/render-source/preview'),
            ('get', base+'/layers/image'), ('delete', base+'/layers/image'),
            ('delete', base+'/composition/references'),
            ('post', base+'/composition/references'), ('post', base+'/layers'),
            ('get', base+'/lazura'), ('post', base+'/lazura'), ('get', base+'/lazura/image'),
            ('post', base+'/lazura/python'), ('get', base+'/lazura/plan'),
            ('get', base+'/composition/components'), ('post', base+'/composition/components'),
            ('patch', base+'/composition/components'), ('get', base+'/composition/components/preview'),
            ('get', base+'/annotations'), ('post', base+'/annotations'), ('get', base+'/annotations/source'),
            ('post', '/chapter/{chapter}/pages'), ('post', '/page/{page}/windows'),
            ('post', base+'/composition'), ('patch', base+'/composition'), ('post', base+'/decomposition'), ('get', '/page/{page}'),
            ('get', base+'/object/{object_id}'), ('patch', base+'/object/{object_id}'), ('get', base+'/missing-objects'),
            ('get', base+'/composition'), ('get', base+'/composition/prompt'), ('post', base+'/object/{object_id}'),
            ('get', base+'/composition/proposal'), ('put', base+'/composition/proposal'),
            ('delete', base+'/object/{object_id}'),
            ('post', '/object/{object_id}/remove-background'),
            ('post', '/object/{object_id}/foglar'),
            ('delete', base+'/composition/delete'), ('delete', base+'/composition/backup'),
            ('get', '/page/{page}/print-quality')})
        self.split(); self.windows()
        for path in ('/health', '/layout', '/chapters', '/pages', '/openapi.yaml',
                     '/openapi.json', '/ui/', '/page/1/window/1/collage', '/page/1/window/1/objects', '/page/1/window/1/object', '/page/1/window/1/png'):
            # Unknown one-segment paths now fail the profile enum validation.
            self.assertEqual(self.client.get(path).status_code, 400 if path.rstrip('/').count('/') == 1 else 404, path)
        self.assertEqual(self.client.get('/chapter/1/pages').status_code, 400)
        self.assertEqual(self.client.post('/page/1/window/1/object/eli', json={}).status_code, 400)

    def test_invalid_inputs_are_rejected_before_client(self):
        for body in ({'force': True}, {'regenerate': True}, {'page_count': 0},
                     {'chapter': 2}, {'dry_run': 'false'}, {'api_key': 'x'}, []):
            self.assertEqual(self.client.post('/chapter/1/pages', json=body).status_code, 400, body)
        self.factory.assert_not_called()

    def test_transport_boundaries(self):
        self.assertEqual(self.client.get('/page/1', headers={'Host': 'evil.test'}).status_code, 403)
        self.assertEqual(self.client.post('/chapter/1/pages', json={}, headers={'Origin': 'https://evil.test'}).status_code, 403)
        for raw in ('{"dry_run":true,"dry_run":false}', '{"page_count":NaN}'):
            self.assertEqual(self.client.post('/chapter/1/pages', content=raw, headers={'Content-Type': 'application/json'}).status_code, 400)
        self.assertEqual(self.client.post('/chapter/1/pages', content='{}').status_code, 415)
        self.assertEqual(self.client.post('/chapter/1/pages', content=' '*32769, headers={'Content-Type': 'application/json'}).status_code, 413)
        self.assertEqual(self.client.post('/chapter/1/pages?force=true', json={}).status_code, 400)
        self.factory.assert_not_called()

    def test_portless_proxy_preserves_host_and_origin(self):
        for host in ('my-red-star.localhost', 'my-red-star.localhost:80'):
            response = self.client.post('/chapter/1/pages', json={'dry_run': True},
                headers={'Host': host, 'Origin': 'http://' + host})
            self.assertEqual(response.status_code, 200, response.text)
        for origin in ('http://antoni-winter.localhost', 'http://evil.test',
                       'http://my-red-star.localhost.evil.test'):
            response = self.client.post('/chapter/1/pages', json={'dry_run': True},
                headers={'Host': 'my-red-star.localhost', 'Origin': origin})
            self.assertEqual(response.status_code, 403)
        self.assertEqual(self.client.get('/', headers={
            'Host': 'evil.test', 'X-Forwarded-Host': 'my-red-star.localhost'}).status_code, 403)
        self.factory.assert_not_called()

    def test_explicit_private_proxy_origin(self):
        origin = 'http://my-mac.example.ts.net'
        with TestClient(create_app(self.root, {'SERVER_EXTERNAL_ORIGIN': origin},
                                  service=self.service), base_url=origin) as client:
            response = client.post('/chapter/1/pages', json={'dry_run': True},
                                   headers={'Origin': origin})
            self.assertEqual(response.status_code, 200, response.text)
            for bad in ('https://my-mac.example.ts.net', origin + '.evil.test', 'null'):
                self.assertEqual(client.get('/', headers={'Origin': bad}).status_code, 403)
            self.assertEqual(client.get('/', headers={'Host': 'evil.test',
                'X-Forwarded-Host': 'my-mac.example.ts.net'}).status_code, 403)
        self.assertEqual(self.client.get('/', headers={'Host': 'my-mac.example.ts.net'}).status_code, 403)
        for invalid in ('*', origin + '/page/1', 'http://user@my-mac.example.ts.net'):
            with self.assertRaises(ValueError):
                create_app(self.root, {'SERVER_EXTERNAL_ORIGIN': invalid}, service=self.service)
        self.factory.assert_not_called()

    def test_running_request_conflicts_and_does_not_queue(self):
        started, release = threading.Event(), threading.Event()
        answer = self.model.responses.create.return_value
        def blocking(**kwargs):
            started.set()
            if not release.wait(5): raise RuntimeError('Test timeout')
            return answer
        self.model.responses.create.side_effect = blocking
        responses = []
        thread = threading.Thread(target=lambda: responses.append(self.client.post('/chapter/1/pages', json={})))
        thread.start()
        try:
            self.assertTrue(started.wait(2))
            r = self.client.post('/chapter/1/pages', json={})
            self.assertEqual(r.status_code, 409)
            self.assertEqual(r.json()['error']['code'], 'planning_busy')
        finally:
            release.set(); thread.join(5)
        self.assertEqual(responses[0].status_code, 201)
        self.assertEqual(self.factory.call_count, 1)

    def test_failure_sanitizes_error_and_keeps_xml(self):
        self.model.responses.create.side_effect = RuntimeError('secret-sentinel response header')
        r = self.client.post('/chapter/1/pages', json={})
        self.assertEqual(r.status_code, 422)
        self.assertNotIn('secret-sentinel', r.text)
        self.assertFalse(list((self.root/'02_pages').glob('*.xml')))
        self.assertEqual(self.factory.call_count, 1)

    def test_get_png_does_not_change_files(self):
        self.split(); self.windows()
        before = {p:p.read_bytes() for p in self.root.rglob('*')
                  if p.is_file() and not p.is_relative_to(self.root/'cache/previews')}
        self.factory.reset_mock()
        r = self.client.get('/page/1')
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.headers['content-type'], 'image/png')
        self.assertEqual(before, {p:p.read_bytes() for p in self.root.rglob('*')
                                 if p.is_file() and not p.is_relative_to(self.root/'cache/previews')})
        self.factory.assert_not_called()

    def test_invalid_generated_plan_retains_xml(self):
        self.split(); path = self.root/'02_pages/page1.xml'; before = path.read_bytes()
        self.answer(PLAN.replace('x="66" y="75"', 'x="76" y="75"'))
        r = self.client.post('/page/1/windows', json={})
        self.assertEqual(r.status_code, 422)
        self.assertEqual(path.read_bytes(), before)

    def test_page_preview_size_and_original(self):
        self.split(); self.windows()
        self.factory.reset_mock()
        for suffix, expected in (('', (705, 1000)), ('?max_size=400', (282, 400)),
                                 ('?max_size=0', (1748, 2480)), ('?max_size=4096', (1748, 2480))):
            response = self.client.get('/page/1' + suffix)
            self.assertEqual(response.status_code, 200, response.text[:100] if response.status_code != 200 else '')
            with Image.open(io.BytesIO(response.content)) as image:
                self.assertEqual(image.size, expected)
        for size in ('-1', '4097', 'abc', '1.5'):
            self.assertEqual(self.client.get('/page/1?max_size=' + size).status_code, 400)
        self.factory.assert_not_called()

    def test_page_without_render_is_conflict(self):
        self.split()
        response = self.client.get('/page/1')
        self.assertEqual(response.status_code, 409)
        self.assertEqual(response.json()['error']['code'], 'page_not_renderable')

    def test_partial_and_legacy_sources_conflict(self):
        path = self.root/'02_pages/page1.xml'
        path.write_text('<page id="page1" version="2" width="1748" height="2480" dpi="300">'
                       '<story format="markdown">První věta.</story><windows/><render/></page>')
        self.assertEqual(self.client.post('/chapter/1/pages', json={}).status_code, 409)
        page = planning.xml.read(path)
        planning.ET.SubElement(page.find('windows'), 'window', id='P1W1', version='1')
        path.write_bytes(planning.ET.tostring(page))
        self.assertEqual(self.client.post('/page/1/windows', json={}).status_code, 409)
        self.factory.assert_not_called()

    def test_shared_cli_lock_and_missing_page(self):
        with planning.locked(self.root):
            r = self.client.post('/chapter/1/pages', json={})
        self.assertEqual(r.status_code, 409)
        self.factory.assert_not_called()
        self.assertEqual(self.client.get('/page/999').status_code, 404)

    def test_auto_start_after_spread(self):
        (self.root/'02_pages/page10.xml').write_text('<page id="page10" throughPage="11" version="2" width="3496" height="2480" dpi="300"><story format="markdown">Předchozí kapitola.</story><windows/><render/></page>')
        r = self.client.post('/chapter/1/pages', json={'dry_run': True})
        self.assertEqual(r.status_code, 200)
        request = json.loads((self.root/r.json()['results'][0]['audit']/'request.json').read_text())
        self.assertEqual(json.loads(request['input'])['startPage'], 12)
