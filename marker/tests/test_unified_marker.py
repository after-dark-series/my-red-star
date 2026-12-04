"""Marker edits only selected transforms inside the single page document."""
import unittest
import xml.etree.ElementTree as ET
from PIL import Image
from render import xml
from marker.backend.marker import Editor, Conflict
import test_xml_marker as fixtures

class UnifiedMarkerTests(unittest.TestCase):
    overlay = fixtures.XmlMarkerTests.overlay

    def setUp(self):
        fixtures.XmlMarkerTests.setUp(self)
        old, _, items = xml.page_documents(self.root, self.root/'render/page6.xml')
        page = ET.Element('page', {**old.attrib, 'version':'2'})
        ET.SubElement(page, 'story', format='markdown').text = '# Story\n\n> unchanged & exact\n'
        windows = ET.SubElement(page, 'windows')
        for n in (1, 2): windows.append(xml.write_window(f'P6W{n}', {}))
        render = ET.SubElement(page, 'render')
        for item in items:
            node = item['node']
            if item['window']: node.set('window', f"P6W{item['window']}")
            render.append(node)
        (self.root/'render/page6.xml').unlink()
        (self.root/'02_pages').mkdir()
        self.path = self.root/'02_pages/page6.xml'; self.path.write_text(xml.serialize(page))
        for p in (self.root/'03_windows').rglob('*.xml'): p.unlink()
        self.editor = Editor(self.root, {'page':6,'window':1})
        self.before = self.path.read_text()

    setUp_base = fixtures.XmlMarkerTests.setUp_base

    def test_save_preserves_story_other_window_and_exact_preview(self):
        updates = {'0': {'position':[25,30], 'scale':0.75, 'rotation_deg':35}}
        expected,_ = self.editor.evaluate(overrides=updates)
        self.editor.state(updates, self.editor.revision)
        self.assertEqual(self.path.read_text(), self.before)
        original = xml.parse(self.before)
        self.editor.save({'revision':self.editor.revision, 'transforms':updates, 'annotations':self.overlay()})
        actual = xml.read(self.path)
        self.assertEqual(actual.find('story').text, original.find('story').text)
        self.assertEqual(ET.tostring(actual.find('windows')), ET.tostring(original.find('windows')))
        self.assertEqual([ET.tostring(n) for n in actual.find('render')][1:], [ET.tostring(n) for n in original.find('render')][1:])
        with Image.open(self.root/'06_print/page6.png') as image:
            self.assertEqual(image.tobytes(), expected.canvas.tobytes())

    def test_story_edit_blocks_stale_save(self):
        self.path.write_text(self.before.replace('unchanged &amp; exact','new prose'))
        with self.assertRaises(Conflict):
            self.editor.save({'revision':self.editor.revision, 'annotations':self.overlay()})
        self.assertFalse((self.root/'06_print').exists())

    def test_multiply_preview_and_save_preserve_blend_mode(self):
        page = xml.read(self.path)
        page.find('render').append(xml.parse('''<layer key="paper" window="P6W1"
            id="paper" x="0" y="0" blendMode="multiply" opacity="0.6">
            <rule width="80" thickness="80" fill="#c0a080"/>
        </layer>'''))
        self.path.write_text(xml.serialize(page))
        editor = Editor(self.root, {'page':6, 'window':1})
        layer = next(n for n in editor.state()['layers'] if n['id']=='paper')
        changes = {layer['key']:{'position':[2,3], 'scale':1, 'rotation_deg':0}}
        expected, _ = editor.evaluate(overrides=changes)
        editor.save({'revision':editor.revision, 'transforms':changes,
                     'annotations':self.overlay()})
        saved = xml.read(self.path).find('render/layer[@key="paper"]')
        self.assertEqual(saved.get('blendMode'), 'multiply')
        self.assertEqual(saved.get('opacity'), '0.6')
        with Image.open(self.root/'06_print/page6.png') as image:
            self.assertEqual(image.tobytes(), expected.canvas.tobytes())

    def test_rule_can_move_and_save_without_an_image(self):
        page = xml.read(self.path)
        page.find('render').append(xml.parse('''<layer key="rule" window="P6W1" id="rule" x="10" y="10">
            <rule width="30" thickness="2" fill="#444444"/></layer>'''))
        self.path.write_text(xml.serialize(page))
        editor = Editor(self.root, {'page':6,'window':1})
        layer = next(n for n in editor.state()['layers'] if n['id']=='rule')
        self.assertEqual(layer['bounds'],[10,10,40,12])
        changes = {layer['key']:{'position':[20,30], 'scale':1.5, 'rotation_deg':10}}
        expected,_ = editor.evaluate(overrides=changes)
        editor.save({'revision':editor.revision, 'transforms':changes, 'annotations':self.overlay()})
        saved = xml.read(self.path).find('render/layer[@key="rule"]')
        self.assertIsNone(saved.get('image'))
        self.assertEqual(saved.find('rule').attrib,{'width':'30','thickness':'2','fill':'#444444'})
        with Image.open(self.root/'06_print/page6.png') as actual:
            self.assertEqual(actual.tobytes(),expected.canvas.tobytes())

    def test_xml_text_moves_and_saves_without_a_png_and_keeps_exact_lettering(self):
        page = xml.read(self.path)
        node = xml.parse('''<layer key="title" window="P6W1" id="title" x="5" y="5">
            <text fontSize="14" fill="#112233" letterSpacing="2" strokeWidth="1" strokeFill="#ffffff">Čas &amp; příběh
Druhý řádek</text></layer>''')
        page.find('render').append(node)
        self.path.write_text(xml.serialize(page))
        editor = Editor(self.root, {'page':6,'window':1})
        state = editor.state()
        text_layer = next(layer for layer in state['layers'] if layer['id']=='title')
        self.assertIsNotNone(text_layer['bounds'])
        changes = {text_layer['key']:{'position':[50,40], 'scale':1.2, 'rotation_deg':-12}}
        expected, _ = editor.evaluate(overrides=changes)
        editor.save({'revision':editor.revision, 'transforms':changes, 'annotations':self.overlay()})
        saved = xml.read(self.path).find('render/layer[@key="title"]')
        self.assertIsNone(saved.get('image'))
        self.assertEqual(saved.find('text').text, node.find('text').text)
        self.assertEqual(saved.find('text').attrib, node.find('text').attrib)
        with Image.open(self.root/'06_print/page6.png') as actual:
            self.assertEqual(actual.tobytes(), expected.canvas.tobytes())
        self.path.write_text(self.path.read_text().replace('Čas &amp; příběh','Nový název'))
        with self.assertRaises(Conflict): editor.save({'revision':editor.revision, 'annotations':self.overlay()})

    def test_empty_cover_opens_and_saves_without_inventing_layers(self):
        path = self.root/'02_pages/page0.xml'
        path.write_text('''<page id="page0" version="2" width="100" height="80" dpi="300">
            <story format="markdown"/><windows/><render/></page>''')
        before = path.read_bytes()
        editor = Editor(self.root, {'page':0, 'window':1})
        state = editor.state()
        self.assertEqual(state['page'], 0)
        self.assertEqual(state['layers'], [])
        self.assertEqual(state['viewport'], [0, 0, 100, 80])
        editor.save({'revision':editor.revision, 'transforms':{}, 'annotations':self.overlay()})
        self.assertEqual(path.read_bytes(), before)
        with Image.open(self.root/'06_print/page0.png') as actual:
            self.assertEqual(actual.convert('RGBA').tobytes(), Image.new('RGBA', (100,80), 'white').tobytes())

    def test_cover_pagewide_layer_can_move_and_save_without_window_membership(self):
        page = xml.parse(self.before.replace('page6', 'page0').replace('P6W', 'P0W'))
        del page.find('render/layer').attrib['window']
        path = self.root/'02_pages/page0.xml'; path.write_text(xml.serialize(page))
        editor = Editor(self.root, {'page':'page0', 'window':1})
        self.assertIn('0', [layer['key'] for layer in editor.state()['layers']])
        updates = {'0': {'position':[25,30], 'scale':0.75, 'rotation_deg':35}}
        expected, _ = editor.evaluate(overrides=updates)
        editor.save({'revision':editor.revision, 'transforms':updates, 'annotations':self.overlay()})
        actual = xml.read(path)
        self.assertIsNone(actual.find('render/layer').get('window'))
        self.assertEqual(actual.find('render/layer').get('x'), '25')
        self.assertEqual(ET.tostring(actual.find('windows')), ET.tostring(page.find('windows')))
        self.assertEqual([ET.tostring(n) for n in actual.find('render')][1:], [ET.tostring(n) for n in page.find('render')][1:])
        with Image.open(self.root/'06_print/page0.png') as rendered:
            self.assertEqual(rendered.tobytes(), expected.canvas.tobytes())
        other_window = Editor(self.root, {'page':0, 'window':2})
        with self.assertRaisesRegex(ValueError, 'not editable'):
            other_window.state(updates)
        for page_id, window_id in (('page00', 1), (-1, 1), (0, 0)):
            with self.assertRaises(ValueError): Editor(self.root, {'page':page_id, 'window':window_id})
