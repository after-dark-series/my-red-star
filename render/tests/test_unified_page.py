"""Unified documents preserve story text and render in actual XML child order."""
import importlib
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from PIL import Image
from render import xml

api = importlib.import_module('render')
objects = importlib.import_module('render.object')
renderer = importlib.import_module('render.print')

PAGE = '''<page id="page1" version="2" width="40" height="30" dpi="144">
<story format="markdown"><![CDATA[# Český příběh

  > Řeč & <ruce>

Poslední věta.
]]></story>
<windows>
  <window id="P1W1" version="1"><generation><composition status="planned"><instruction>První obraz.</instruction></composition></generation></window>
  <window id="P1W2" version="1"><generation><composition><instruction>Druhý obraz.</instruction></composition></generation></window>
</windows>
<render>
  <layer key="red" window="P1W2" id="P1W2-red" image="04_objects/red.png" x="3" y="4"/>
  <layer key="blue" window="P1W1" id="P1W1-blue" image="04_objects/blue.png" x="5" y="5"/>
  <layer key="hidden" window="P1W1" id="P1W1-hidden" image="04_objects/red.png" disabled="true"/>
</render></page>'''

class UnifiedPageTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(); self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        (self.root / '02_pages').mkdir(); (self.root / '04_objects').mkdir()
        self.path = self.root / '02_pages/page1.xml'; self.path.write_text(PAGE)
        Image.new('RGBA', (12, 12), 'red').save(self.root / '04_objects/red.png')
        Image.new('RGBA', (12, 12), (0, 0, 255, 128)).save(self.root / '04_objects/blue.png')
        self.addCleanup(patch.stopall)
        patch.object(objects, 'ROOT', self.root).start()
        patch.object(renderer, 'ROOT', self.root).start()

    def test_story_roundtrip_and_child_order_define_actual_pixels(self):
        original = xml.read(self.path)
        rewritten = xml.parse(xml.serialize(original))
        self.assertEqual(rewritten.find('story').text, '# Český příběh\n\n  > Řeč & <ruce>\n\nPoslední věta.\n')
        page, documents, items = xml.page_documents(self.root, self.path)
        self.assertEqual(list(documents), [self.path])
        self.assertEqual([i['window'] for i in items], [2, 1, 1])
        with api.Page(size=(40, 30)) as expected:
            api.RenderObject('red').set_png('04_objects/red.png').set_position(3, 4).render()
            api.RenderObject('blue').set_png('04_objects/blue.png').set_position(5, 5).render()
        with api.Page(size=(40, 30)) as actual:
            renderer.load_page('page1')['draw']()
        self.assertEqual(actual.canvas.tobytes(), expected.canvas.tobytes())
        layers = page.find('render'); blue = layers[1]; layers.remove(blue); layers.insert(0, blue)
        self.path.write_text(xml.serialize(page))
        with api.Page(size=(40, 30)) as reversed_page:
            renderer.load_page('page1')['draw']()
        self.assertNotEqual(actual.canvas.getpixel((6, 6)), reversed_page.canvas.getpixel((6, 6)))

    def test_description_resolves_embedded_window_and_preserves_story(self):
        page = xml.read(self.path); render = page.find('render'); render.clear()
        node = xml.parse('<layer key="text" window="P1W1" id="P1W1-composition" description="true"><clip x0="0" y0="0" x1="40" y1="30"/></layer>')
        render.append(node); self.path.write_text(xml.serialize(page))
        self.assertEqual(xml.layer_object(node).description, 'První obraz.')
        with api.Page(size=(40, 30)) as actual:
            renderer.load_page('page1')['draw']()
        self.assertEqual(len(actual.drawn_objects), 1)

        custom = self.root / 'preview'; custom.mkdir()
        path = custom / 'page1.xml'
        page.find('./windows/window/generation/composition/instruction').text = 'Custom source text.'
        path.write_text(xml.serialize(page))
        namespace = renderer.load_page('page1', 'preview')
        with api.Page(size=(40, 30)) as custom_page:
            namespace['draw']()
        self.assertEqual(custom_page.drawn_objects[0].description, 'Custom source text.')

    def test_bad_window_keys_and_competing_paint_sources_are_rejected(self):
        for changed in (PAGE.replace('window="P1W2"', 'window="P1W9"'),
                        PAGE.replace('key="blue"', 'key="red"'),
                        PAGE.replace('<render>', '<paint/><render>'),
                        PAGE.replace('status="planned"', 'status="done-ish"'),
                        PAGE.replace('id="P1W2" version', 'id="P2W2" version')):
            self.path.write_text(changed)
            with self.assertRaises(ValueError): xml.page_documents(self.root, self.path)

    def test_empty_template_is_a_valid_plan_not_a_finished_render(self):
        template = Path(__file__).resolve().parents[2] / 'docs/page-template.xml'
        self.path.write_bytes(template.read_bytes())
        page, _, layers = xml.page_documents(self.root, self.path)
        self.assertEqual(page.get('status'), 'planned')
        self.assertEqual(layers, [])
        self.assertIsNone(page.find('story').text)
        self.assertEqual(xml.manifest_document(page), {})

    def test_empty_cover_renders_white_but_empty_story_page_still_fails(self):
        cover = self.root / '02_pages/page0.xml'
        cover.write_text('''<page id="page0" version="2" width="40" height="30" dpi="300">
            <story format="markdown"/><windows/><render/></page>''')
        with patch.dict(os.environ, {'RENDER_PAGE':'page0', 'RENDER_OUTPUT':'06_print',
                                     'RENDER_SOURCE':'02_pages'}):
            output, drawn = renderer.render_page()
        self.assertEqual(output, self.root / '06_print/page0.png')
        self.assertEqual(drawn, [])
        with Image.open(output) as actual:
            self.assertEqual(actual.size, (40, 30))
            self.assertEqual(actual.convert('RGBA').tobytes(), Image.new('RGBA', (40, 30), 'white').tobytes())
            self.assertAlmostEqual(actual.info['dpi'][0], 300, delta=0.02)
        self.path.write_text(cover.read_text().replace('id="page0"', 'id="page1"'))
        with patch.dict(os.environ, {'RENDER_PAGE':'page1', 'RENDER_SOURCE':'02_pages'}):
            with self.assertRaisesRegex(RuntimeError, 'No enabled render layers'):
                renderer.render_page()

    def test_cover_layers_and_optional_windows_keep_paint_order(self):
        page = xml.parse(PAGE.replace('page1', 'page0').replace('P1W', 'P0W'))
        # Ungrouped cover artwork is valid alongside an optional window.
        del page.find('render/layer').attrib['window']
        path = self.root / '02_pages/page0.xml'
        path.write_text(xml.serialize(page))
        with api.Page(size=(40, 30)) as actual:
            renderer.load_page('page0')['draw']()
        with api.Page(size=(40, 30)) as expected:
            renderer.load_page('page1')['draw']()
        self.assertEqual(actual.canvas.tobytes(), expected.canvas.tobytes())
        for bad in ('page00', 'page-1'):
            page.set('id', bad)
            with self.assertRaises(ValueError): xml.page_windows(page)
        page.set('id', 'page0')
        for bad in ('P0W0', 'P00W1', 'P1W1'):
            page.find('windows/window').set('id', bad)
            with self.assertRaises(ValueError): xml.page_windows(page)

    def test_cover_description_resolves_its_embedded_window(self):
        page = xml.parse(PAGE.replace('page1', 'page0').replace('P1W', 'P0W'))
        page.find('render').clear()
        page.find('render').append(xml.parse('''<layer key="description" window="P0W1"
            id="P0W1-composition" description="true"><clip x0="0" y0="0" x1="40" y1="30"/></layer>'''))
        (self.root / '02_pages/page0.xml').write_text(xml.serialize(page))
        with api.Page(size=(40, 30)) as actual:
            renderer.load_page('page0')['draw']()
        self.assertEqual(actual.drawn_objects[0].description, 'První obraz.')

    def test_page0_is_wide_cover_with_native_back_text(self):
        from orchestrator.planning import read_pages
        page = xml.parse(PAGE.replace('page1', 'page0').replace('P1W', 'P0W'))
        page.set('width', '90')
        page.set('dpi', '300')
        layer = xml.ET.SubElement(page.find('render'), 'layer', key='back-text', id='back-text', x='50', y='0')
        xml.ET.SubElement(layer, 'text', fontSize='12').text = 'Příběh ve mlze.'
        (self.root / '02_pages/page0.xml').write_text(xml.serialize(page))
        original = self.path.read_bytes()
        with patch.dict(os.environ, {'RENDER_PAGE': 'page0', 'RENDER_SOURCE': '02_pages', 'RENDER_OUTPUT': '06_print'}):
            output, drawn = renderer.render_page()
        self.assertEqual(output.name, 'page0.png')
        with Image.open(output) as actual:
            self.assertEqual(actual.size, (90, 30))
            self.assertAlmostEqual(actual.info['dpi'][0], 300, delta=0.02)
        self.assertEqual(drawn[-1].text_spec['content'], 'Příběh ve mlze.')
        self.assertEqual(self.path.read_bytes(), original)
        self.assertEqual(set(read_pages(self.root)), {0, 1})
