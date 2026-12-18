"""Workspace HTTP uses live XML, preserves PNG API clients, and never generates on GET."""
import io
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch
from PIL import Image
from starlette.testclient import TestClient

from server.app import create_app
from orchestrator.service import PlanningService
from server.tests.test_window_views import PAGE


class WorkspaceTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.path = self.root / '02_pages/page1.xml'
        self.path.parent.mkdir()
        self.path.write_text(PAGE)
        self.source = self.root / '04_objects/eli/storyboard/reference.png'
        self.source.parent.mkdir(parents=True)
        Image.new('RGB', (80, 100), 'red').save(self.source)
        self.factory = Mock(side_effect=AssertionError('GET must not call AI'))
        self.runner = Mock(side_effect=AssertionError('GET must not generate'))
        self.service = PlanningService(self.root, {}, self.factory, self.runner)
        self.client = self.enterContext(TestClient(create_app(self.root, {}, service=self.service), base_url='http://127.0.0.1:8770'))

    def snapshot(self):
        # Screen cache is disposable; GET still preserves all authoring files.
        return {str(p.relative_to(self.root)): p.read_bytes() for p in self.root.rglob('*')
                if p.is_file() and not p.is_relative_to(self.root/'cache/previews')}

    def test_unplaced_scene_avatar_is_selectable_and_has_confined_thumbnail(self):
        before = self.snapshot()
        base = '/page/1/window/1'
        refs = self.client.get(base + '/composition?format=json').json()
        self.assertEqual([(r['key'], r['image']) for r in refs['references']],
                         [('scene:eli', '04_objects/eli/storyboard/reference.png')])
        self.assertEqual(refs['references'][0]['objects'], ['eli'])
        self.assertEqual(self.client.get(base + '/layers').json()['layers'], [])
        thumbnail = self.client.get(base + '/layers/image', params={'key':'scene:eli'})
        self.assertEqual(thumbnail.status_code, 200)
        self.assertEqual(Image.open(io.BytesIO(thumbnail.content)).size, (80,100))
        rejected = self.client.get(base + '/layers/image', params={
            'key':'scene:eli', 'image':'04_objects/foreign.png'})
        self.assertEqual(rejected.status_code, 422)
        self.assertEqual(self.snapshot(), before)
        self.factory.assert_not_called()

    def test_reference_detail_is_bounded_confined_and_read_only(self):
        Image.new('RGBA', (2400, 1200), 'white').save(self.source)
        before = self.snapshot()
        url = '/page/1/window/1/layers/image'
        for size, expected in ((None, (480, 240)), (1800, (1800, 900)), (64, (64, 32))):
            params = {'key': 'scene:eli', 'format': 'webp'}
            if size is not None:
                params['max_size'] = size
            response = self.client.get(url, params=params)
            self.assertEqual(response.status_code, 200, response.text[:100] if response.status_code != 200 else '')
            self.assertEqual(response.headers['content-type'], 'image/webp')
            self.assertEqual(Image.open(io.BytesIO(response.content)).size, expected)
        for size in (0, 63, 1801, 'invalid'):
            response = self.client.get(url, params={'key': 'scene:eli', 'max_size': size})
            self.assertEqual(response.status_code, 400)
        rejected = self.client.get(url, params={'key': 'scene:eli', 'max_size': 1800,
                                               'image': '04_objects/foreign.png'})
        self.assertEqual(rejected.status_code, 422)
        self.assertEqual(self.snapshot(), before)
        Image.new('RGB', (80, 100), 'red').save(self.source)
        response = self.client.get(url, params={'key': 'scene:eli', 'max_size': 1800})
        self.assertEqual(Image.open(io.BytesIO(response.content)).size, (80, 100))
        self.factory.assert_not_called()
        self.runner.assert_not_called()

    def test_composition_and_layers_have_separate_routes_tools_and_contracts(self):
        output = self.root/'03_composition/storyboard/001/P1W1.png'
        output.parent.mkdir(parents=True)
        Image.new('RGB', (100,100), 'white').save(output)
        self.path.write_text(PAGE.replace('<render/>', '<render><layer key="eli" id="eli" '
            'window="P1W1" image="04_objects/eli/storyboard/reference.png" x="5" y="6" disabled="true"/>'
            '<layer key="composition" id="composition" window="P1W1" '
            'image="03_composition/storyboard/001/P1W1.png" x="0" y="0"/></render>'))
        before = self.snapshot()
        base = '/page/1/window/1'
        for prefix in ('', '/iphone', '/mac'):
            composition = self.client.get(prefix + base + '/composition', headers={'Accept':'text/html'})
            layers = self.client.get(prefix + base + '/layers', headers={'Accept':'text/html'})
            self.assertEqual(composition.status_code, 200, composition.text)
            self.assertEqual(layers.status_code, 200, layers.text)
            self.assertIn('data-workspace="composition"', composition.text)
            self.assertIn('data-components-url', composition.text)
            self.assertIn('Foglar (z referencí)', composition.text)
            self.assertIn('Storyboard do Foglaru', composition.text)
            self.assertNotIn('data-component-view', composition.text)
            self.assertNotIn('data-compose-style', composition.text)
            self.assertNotIn('id="layer-x"', composition.text)
            self.assertEqual(composition.text.count('data-component-generate='), 3)
            self.assertNotIn('data-layer-save', composition.text)
            self.assertIn('data-workspace="layers"', layers.text)
            self.assertIn('id="layer-x"', layers.text)
            self.assertIn('data-layer-step', layers.text)
            self.assertIn('data-layer-brightness-panel', layers.text)
            self.assertIn('id="layer-brightness" type="range"', layers.text)
            self.assertNotIn('data-layer-brightness-panel', composition.text)
            self.assertIn('Uložit do XML', layers.text)
            self.assertNotIn('data-compose-carousel', layers.text)
            self.assertIn('aria-label="Vrstvy XML a uložená viditelnost"', layers.text)
            self.assertNotIn('Objekty a podklady', layers.text)
            self.assertNotIn('href="'+base+'/objects"', composition.text)
            profile = prefix or '/mac'
            for response, mode in ((composition, 'composition'), (layers, 'layers')):
                self.assertNotIn('data-source-mode=', response.text)
                self.assertIn(f'data-workspace-chooser href="{profile}{base}"', response.text)
                self.assertIn('<summary>Nástroje</summary>', response.text)
                self.assertNotIn('data-component-plan', response.text)
                self.assertNotIn('data-layers-lazura-python-note', response.text)
                self.assertIn('data-window-enlarge', response.text)
            chooser = self.client.get(prefix + base + '?style=watercolor')
            self.assertEqual(chooser.status_code, 200)
            self.assertIn('data-source-choice-url="'+base+'/render-source"', chooser.text)
            self.assertIn(f'data-source-mode="composition" href="{profile}{base}/composition"', chooser.text)
            for style in ('storyboard','watercolor','foglar'):
                self.assertIn(f'data-source-mode="layers" href="{profile}{base}/{style}"', chooser.text)
            self.assertNotIn('data-components-url', chooser.text)
            self.assertNotIn('data-layers-url', chooser.text)
            self.assertNotIn('<image', chooser.text)
        references = self.client.get(base + '/composition?format=json').json()
        state = self.client.get(base + '/layers').json()
        self.assertEqual(references['revision'], state['revision'])
        self.assertEqual([r['key'] for r in references['references']], ['scene:eli'])
        self.assertEqual([r['key'] for r in state['layers']], ['eli', 'composition'])
        self.assertNotIn('order', references)
        self.assertNotIn('disabled', references['references'][0])
        self.assertNotIn('x', references['references'][0])
        self.assertTrue(state['layers'][0]['disabled'])
        self.assertEqual(state['layers'][0]['x'], 5)
        self.assertEqual(before, self.snapshot())
        self.runner.assert_not_called()

    def test_mode_formats_keep_png_json_and_html_unambiguous(self):
        output = self.root/'03_composition/storyboard/001/P1W1.png'
        output.parent.mkdir(parents=True); Image.new('RGB',(100,100),'white').save(output)
        base = '/page/1/window/1'
        for suffix in ('', '?format=png'):
            response = self.client.get(base + '/composition' + suffix)
            self.assertEqual(response.headers['content-type'], 'image/png')
        response = self.client.get(base + '/composition?format=png', headers={'Accept':'text/html'})
        self.assertEqual(response.headers['content-type'], 'image/png')
        for resource in ('composition', 'layers'):
            self.assertIn('text/html', self.client.get(base + '/' + resource + '?format=html').headers['content-type'])
            response = self.client.get(base + '/' + resource + '?format=json', headers={'Accept':'text/html'})
            self.assertIn('application/json', response.headers['content-type'])
            self.assertEqual(response.status_code, 200, response.text)
            self.assertEqual(self.client.get(base + '/' + resource + '?format=pdf').status_code, 400)

    def test_profiles_follow_host_and_explicit_navigation_without_changing_data(self):
        self.path.write_text(PAGE.replace('<render/>', '<render><layer key="eli" id="eli" '
            'window="P1W1" image="04_objects/eli/storyboard/reference.png" x="0" y="0"/></render>'))
        before = self.snapshot()
        origin = 'http://mac.example.ts.net'
        remote = self.enterContext(TestClient(create_app(self.root,
            {'SERVER_EXTERNAL_ORIGIN': origin}, service=self.service), base_url=origin))
        for client, automatic in ((self.client, 'mac'), (remote, 'iphone')):
            for prefix, expected in (('', automatic), ('/iphone', 'iphone'), ('/mac', 'mac')):
                with self.subTest(host=client.base_url, prefix=prefix):
                    index = client.get(prefix or '/')
                    page = client.get(prefix+'/page/1', headers={'Accept': 'text/html'})
                    window = client.get(prefix+'/page/1/window/1/composition?style=watercolor', headers={'Accept':'text/html'})
                    for response in (index, page, window):
                        self.assertEqual(response.status_code, 200, response.text)
                        self.assertIn(f'data-profile="{expected}"', response.text)
                        self.assertIn('text/html', response.headers['content-type'])
                    self.assertIn(f'href="/{expected}/page/1"', index.text)
                    self.assertIn(f'href="/{expected}/page/1/window/1"', page.text)
                    self.assertIn(f'href="/{expected}/page/1"', window.text)
                    self.assertIn(f'data-workspace-chooser href="/{expected}/page/1/window/1"', window.text)
                    cap = 1024 if expected == 'iphone' else 1800
                    page_cap = 1408 if expected == 'iphone' else 1800
                    self.assertIn(f'data-preview-max="{cap}"', window.text)
                    self.assertIn(f'/page/1?format=webp&amp;max_size={page_cap}', page.text)
                    self.assertIn('data-composition-workspace="/page/1/window/1"', window.text)
                    self.assertIn('data-composition-workspace="/page/1/window/1"', window.text)
            self.assertEqual(client.get('/android/page/1').status_code, 400)
            self.assertEqual(client.get('/iphone/page/1/window/1?style=bad').status_code, 400)
        # Forwarded host is never trusted to select a profile.
        spoofed = self.client.get('/', headers={'X-Forwarded-Host': 'mac.example.ts.net'})
        self.assertIn('data-profile="mac"', spoofed.text)
        self.assertEqual(before, self.snapshot())
        self.factory.assert_not_called()
        self.runner.assert_not_called()

    def test_browser_navigation_is_html_without_filesystem_writes(self):
        before = self.snapshot()
        index = self.client.get('/')
        self.assertEqual(index.status_code, 200, index.text)
        self.assertIn('href="/mac/page/1"', index.text)
        page = self.client.get('/page/1', headers={'Accept': 'text/html,application/xhtml+xml;q=0.9,*/*;q=0.8'})
        self.assertEqual(page.status_code, 200, page.text)
        self.assertIn('href="/mac/page/1/window/1"', page.text)
        self.assertIn('text/html', page.headers['content-type'])
        self.assertEqual(page.headers['vary'], 'Accept')
        window = self.client.get('/page/1/window/1/composition', headers={'Accept':'text/html'})
        self.assertEqual(window.status_code, 200, window.text)
        self.assertIn('data-composition-workspace="/page/1/window/1"', window.text)
        self.assertNotIn('data:image/', window.text)
        self.assertIn('data-detail-src="/page/1/window/1/layers/image?key=scene%3Aeli&amp;format=webp"', window.text)
        self.assertIn('Eli &lt;script&gt;alert(1)&lt;/script&gt;', window.text)
        self.assertNotIn('<script>alert', window.text)
        self.assertIn("script-src 'self'", window.headers['content-security-policy'])
        self.assertEqual(before, self.snapshot())
        self.factory.assert_not_called()
        self.runner.assert_not_called()

    def test_closed_reference_drawer_does_not_decode_or_embed_images(self):
        before = self.snapshot()
        with patch('server.window_views.png', side_effect=AssertionError('HTML must not decode artwork')):
            response = self.client.get('/iphone/page/1/window/1/composition', headers={'Accept': 'text/html'})
        self.assertEqual(response.status_code, 200, response.text)
        self.assertIn('data-detail-src=', response.text)
        self.assertNotIn('src="data:', response.text)
        self.assertNotIn('<img loading="lazy" src=', response.text)
        self.assertEqual(before, self.snapshot())

    def test_screen_formats_keep_dimensions_alpha_and_original_png_contract(self):
        output = self.root/'03_composition/storyboard/001/P1W1.png'
        output.parent.mkdir(parents=True)
        image = Image.effect_noise((800, 600), 25).convert('RGBA')
        image.putpixel((0, 0), (0, 0, 0, 0))
        image.save(output)
        image.save(self.source)
        self.path.write_text(PAGE.replace('<render/>', '<render><layer key="eli" id="eli" '
            'window="P1W1" image="04_objects/eli/storyboard/reference.png" x="0" y="0"/></render>'))
        from orchestrator import planning
        with planning.locked(self.root):
            pass
        before = self.snapshot()
        for url in ('/page/1?max_size=64', '/page/1/window/1/composition?max_size=64',
                    '/page/1/window/1/layers/image?key=eli'):
            with self.subTest(url=url):
                png = self.client.get(url + '&format=png', headers={'Accept': 'text/html'})
                webp = self.client.get(url + '&format=webp', headers={'Accept': 'text/html'})
                self.assertEqual(webp.status_code, 200, webp.text if webp.status_code != 200 else '')
                self.assertEqual(png.headers['content-type'], 'image/png')
                self.assertEqual(webp.headers['content-type'], 'image/webp')
                with Image.open(io.BytesIO(png.content)) as a, Image.open(io.BytesIO(webp.content)) as b:
                    self.assertEqual(a.size, b.size)
                    self.assertEqual(b.format, 'WEBP')
                    self.assertEqual(a.convert('RGBA').getchannel('A').tobytes(),
                                     b.convert('RGBA').getchannel('A').tobytes())
        png = self.client.get('/page/1/window/1/composition?format=png')
        webp = self.client.get('/page/1/window/1/composition?format=webp')
        self.assertLess(len(webp.content), len(png.content) * 0.6)
        base = '/page/1/window/1/layers'
        state = self.client.get(base).json()
        result = self.client.post(base + '/preview?crop=window&max_size=64&format=webp',
            json={'revision': state['revision'], 'changes': [], 'order': [v['key'] for v in state['layers']]})
        self.assertEqual(result.status_code, 200, result.text if result.status_code != 200 else '')
        self.assertEqual(result.headers['content-type'], 'image/webp')
        with Image.open(io.BytesIO(result.content)) as preview:
            self.assertLessEqual(max(preview.size), 64)
        self.assertEqual(before, self.snapshot())
        self.factory.assert_not_called()
        self.runner.assert_not_called()

    def test_png_default_and_explicit_format_remain_compatible(self):
        buffer = io.BytesIO()
        Image.new('RGB', (5, 8), 'white').save(buffer, format='PNG')
        self.service.page_png = Mock(return_value=buffer.getvalue())
        for headers, suffix in (({}, ''), ({'Accept': '*/*'}, ''),
                                ({'Accept': 'image/png,text/html;q=0.5'}, ''),
                                ({'Accept': 'text/html;q=0'}, ''),
                                ({'Accept': 'text/html'}, '?format=png')):
            result = self.client.get('/page/1'+suffix, headers=headers)
            self.assertEqual(result.status_code, 200, result.text)
            self.assertEqual(result.headers['content-type'], 'image/png')
            self.assertEqual(result.content, buffer.getvalue())
        self.assertIn('text/html', self.client.get('/page/1?format=html').headers['content-type'])
        self.assertEqual(self.client.get('/page/1?format=pdf').status_code, 400)

    def test_plan_action_is_only_offered_for_page_without_windows(self):
        self.path.write_text('<page id="page1" version="2" width="100" height="100" dpi="300"><story format="markdown">Text</story><windows/><render/></page>')
        result = self.client.get('/page/1?format=html')
        self.assertEqual(result.status_code, 200)
        self.assertIn('data-plan-url="/page/1/windows"', result.text)
        self.assertIn('Vytvořit okna', result.text)
        self.assertEqual(self.client.get('/page/1').status_code, 409)
        self.factory.assert_not_called()

    def test_diagonal_points_and_live_changes_come_from_xml(self):
        polygon = '<clipPolygon><point x="0" y="0"/><point x="100" y="0"/><point x="0" y="100"/></clipPolygon>'
        self.path.write_text(PAGE.replace('</geometry>', polygon + '</geometry>'))
        result = self.client.get('/page/1?format=html')
        self.assertEqual(result.status_code, 200, result.text)
        self.assertIn('points="0,0 100,0 0,100"', result.text)
        self.path.write_text(self.path.read_text().replace('Společný pohled.', 'Nový popis.'))
        self.assertIn('Nový popis.', self.client.get('/page/1?format=html').text)

    def test_legacy_styles_have_two_explicit_foglar_inputs_and_one_wash_button(self):
        output = self.root / '03_composition/storyboard/001/P1W1.png'
        output.parent.mkdir(parents=True)
        Image.new('RGB', (100, 100), 'white').save(output)
        response = self.client.get('/page/1/window/1/composition', headers={'Accept':'text/html'})
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.text.count('data-component-generate='),3)
        self.assertIn('Foglar (z referencí)',response.text)
        self.assertIn('Storyboard do Foglaru',response.text)
        self.assertEqual(response.text.count('data-component-visible='),2)
        self.assertNotIn('data-component-visible="foglar"',response.text)
        self.assertNotIn('data-variant=',response.text)
        self.assertEqual(self.client.get('/page/1/window/1/composition?style=storyboard&format=png').status_code,200)
        watercolor = self.client.get('/page/1/window/1/composition?style=watercolor', headers={'Accept':'text/html'})
        self.assertIn('data-composition-workspace="/page/1/window/1"', watercolor.text)
        self.assertNotIn('data-preview-view', watercolor.text)
        self.assertNotIn('<option value="watercolor"',watercolor.text)
        foglar = self.client.get('/page/1/window/1/composition?style=foglar', headers={'Accept':'text/html'})
        self.assertEqual(foglar.status_code, 200)
        self.assertNotIn('data-component-view', foglar.text)
        self.assertEqual(self.client.get('/page/1/window/1?style=invalid').status_code, 400)
        self.runner.assert_not_called()

    def test_missing_resources_and_local_host_boundary(self):
        for path in ('/page/999?format=html', '/page/1/window/99'):
            self.assertEqual(self.client.get(path).status_code, 404)
        for name, mime in (('workspace.css', 'text/css'), ('workspace.js', 'application/javascript'),
                           ('text-proposal.css', 'text/css'), ('text-proposal.js', 'application/javascript')):
            response = self.client.get('/assets/'+name)
            self.assertEqual(response.status_code, 200)
            self.assertIn(mime, response.headers['content-type'])
        self.assertEqual(self.client.get('/assets/service.py').status_code, 400)
        self.assertEqual(self.client.get('/', headers={'Host': 'my-red-star.localhost:8770'}).status_code, 200)
        self.assertEqual(self.client.get('/', headers={'Host': 'evil.localhost:8770'}).status_code, 403)
        self.assertEqual(self.client.post('/page/1/windows', headers={'Origin': 'http://evil.localhost:8770'}, json={}).status_code, 403)

    def test_cover_is_readable_without_offering_unsupported_generation(self):
        (self.path.parent / 'page0.xml').write_text(PAGE.replace('page1', 'page0').replace('P1W1', 'P0W1'))
        response = self.client.get('/page/0/window/1')
        self.assertEqual(response.status_code, 200, response.text)
        self.assertIn('data-workspace="layers"', response.text)
        self.assertNotIn('data-action="compose"', response.text)
        self.assertEqual(self.client.get('/page/0?format=html').status_code, 200)
