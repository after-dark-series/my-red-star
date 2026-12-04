"""Single-file pages: story round trip, inline dependency discovery and page scope."""
import unittest
from render import xml
import test_sandbox as fixtures
sb, OWN, REF = fixtures.sb, fixtures.OWN, fixtures.REF

class UnifiedSandboxTests(unittest.TestCase):
    write = fixtures.SandboxTests.write
    png = fixtures.SandboxTests.png
    export = fixtures.SandboxTests.export
    returned = fixtures.SandboxTests.returned

    def setUp(self):
        fixtures.SandboxTests.setUp(self)
        (self.root/fixtures.PAGE).unlink(); (self.root/fixtures.WINDOW).unlink()
        (self.root/'02_pages/page7.md').unlink()
        self.name = '02_pages/page7.xml'
        self.write(self.name, f'''<page id="page7" version="2" width="100" height="100">
<story format="markdown">Original story.\n</story><windows>
<window id="P7W1" version="1"><scene><object id="Actor" source="/my-red-star/{REF}"/></scene>
<generation output="/my-red-star/03_composition/storyboard/006_007/P7W1.png"/></window>
</windows><render><layer key="actor" window="P7W1" id="P7W1-actor" image="{OWN}" x="1" y="2"/></render></page>''')

    def test_story_and_transform_roundtrip_in_only_one_authoring_file(self):
        self.export()
        files = self.manifest['files']
        self.assertIn(REF, files); self.assertIn(OWN, files)
        self.assertNotIn(fixtures.WINDOW, files); self.assertNotIn('02_pages/page7.md', files)
        page = xml.read(self.remote/self.name)
        page.find('story').text = '# Nový text\n\nŘeč & <gesto>.\n'
        page.find('./render/layer').set('x', '19')
        self.write(self.name, xml.serialize(page), root=self.remote)
        report = sb.import_bundle(self.root, self.returned())
        self.assertEqual(report['changed'], [self.name])
        actual = xml.read(self.root/self.name)
        self.assertEqual(actual.find('story').text, page.find('story').text)
        self.assertEqual(actual.find('./render/layer').get('x'), '19')

    def test_inline_cross_page_reuse_makes_asset_read_only(self):
        self.write('02_pages/page8.xml', f'''<page id="page8" version="2" width="100" height="100">
<story format="markdown">Neighbor</story><windows><window id="P8W1" version="1">
<scene><object id="Shared" source="/my-red-star/{OWN}"/></scene></window></windows><render/></page>''')
        self.export()
        self.assertEqual(self.manifest['files'][OWN]['role'], 'reference')
        self.assertEqual(self.manifest['files']['02_pages/page8.xml']['role'], 'reference')

    def test_bad_scale_return_is_rejected_before_any_import(self):
        from render.edit import PrintQualityError
        self.export()
        before=(self.root/self.name).read_bytes()
        artwork=(self.root/OWN).read_bytes()
        page=xml.read(self.remote/self.name)
        page.find('render/layer').set('scale','2')
        self.write(self.name,xml.serialize(page),root=self.remote)
        with self.assertRaisesRegex(PrintQualityError,'150.0 DPI.*300 DPI'):
            sb.import_bundle(self.root,self.returned())
        self.assertEqual((self.root/self.name).read_bytes(),before)
        self.assertEqual((self.root/OWN).read_bytes(),artwork)

    def test_changed_output_and_range_cannot_escape_page(self):
        self.export(); original = (self.remote/self.name).read_text()
        for text in (original.replace('006_007/P7W1.png','008_009/P8W1.png'),
                     original.replace('version="2"','version="2" throughPage="9"'),
                     original.replace('window="P7W1"','window="P7W99"')):
            self.write(self.name, text, root=self.remote)
            with self.assertRaises(ValueError): sb.import_bundle(self.root, self.returned())
            self.assertEqual((self.root/self.name).read_text(), original)

    def test_watercolor_composition_roundtrip_preserves_storyboard(self):
        story = '03_composition/storyboard/006_007/P7W1.png'
        water = '03_composition/watercolor/006_007/P7W1.png'
        self.png(story, 'red', self.root)
        document = xml.read(self.root/self.name)
        xml.ET.SubElement(document.find('render'), 'layer', key='storyboard', id='storyboard', window='P7W1', image=story)
        self.write(self.name, xml.serialize(document))
        self.export()
        self.assertEqual(self.manifest['files'][story]['role'], 'asset')
        self.png(water, 'blue', self.remote)
        document = xml.read(self.remote/self.name)
        xml.ET.SubElement(document.find('render'), 'layer', key='watercolor', id='watercolor', window='P7W1', image=water)
        self.write(self.name, xml.serialize(document), root=self.remote)
        before = (self.root/story).read_bytes()
        result = sb.import_bundle(self.root, self.returned())
        self.assertIn(water, result['changed'])
        self.assertEqual((self.root/story).read_bytes(), before)
