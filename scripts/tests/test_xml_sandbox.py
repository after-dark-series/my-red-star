"""Portable XML page return, scope safety and complete runtime dependencies."""
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path
from render import xml
import test_sandbox as fixtures
sb, OWN, REF = fixtures.sb, fixtures.OWN, fixtures.REF

class XmlSandboxTests(unittest.TestCase):
    setUp_base=fixtures.SandboxTests.setUp
    write=fixtures.SandboxTests.write
    png=fixtures.SandboxTests.png
    export=fixtures.SandboxTests.export
    returned=fixtures.SandboxTests.returned

    def setUp(self):
        self.setUp_base()
        (self.root/'render/page7.py').unlink();(self.root/'03_windows/006_007/P7W1.yaml').unlink()
        self.write('render/xml.py', (Path(__file__).resolve().parents[2]/'render/xml.py').read_text())
        self.write('render/page7.xml','''<page id="page7" version="1" width="100" height="100" dpi="300">
          <windows><window id="P7W1" src="03_windows/006_007/P7W1.xml"/></windows>
          <paint><draw window="P7W1" layer="actor"/></paint></page>''')
        self.write('03_windows/006_007/P7W1.xml',f'''<window id="P7W1" version="1">
          <scene><object id="Actor" source="/my-red-star/{REF}"><description>Pose</description></object></scene>
          <generation output="/my-red-star/03_composition/storyboard/006_007/P7W1.png"/>
          <render><layer key="actor" id="P7W1-actor" image="{OWN}" x="1" y="2"/></render></window>''')

    def test_roundtrip_xml_position_without_execution(self):
        self.export()
        self.assertTrue((self.remote/'render/xml.py').exists())
        window=self.remote/'03_windows/006_007/P7W1.xml';node=xml.read(window);node.find('./render/layer').set('x','12')
        window.write_text(xml.serialize(node))
        result=sb.import_bundle(self.root,self.returned())
        self.assertIn('03_windows/006_007/P7W1.xml',result['changed'])
        self.assertEqual(xml.read(self.root/'03_windows/006_007/P7W1.xml').find('./render/layer').get('x'),'12')
        self.assertFalse(sb.import_bundle(self.root,self.returned())['changed'])

    def test_cross_page_and_unknown_render_reference_rejected(self):
        self.export();p=self.remote/'render/page7.xml';before=p.read_bytes()
        for update in ['<page id="page7" version="1" width="100" height="100"><windows><window id="P8W1" src="03_windows/008_009/P8W1.xml"/></windows><paint/></page>',
                       before.decode().replace('layer="actor"','layer="missing"')]:
            p.write_text(update)
            # Either export or import must reject, without any publication.
            with self.assertRaises(ValueError):sb.import_bundle(self.root,self.returned())
            self.assertEqual((self.root/'render/page7.xml').read_bytes(),before)

    def test_referenced_window_cannot_be_deleted(self):
        self.export()
        name = '03_windows/006_007/P7W1.xml'
        (self.remote / name).unlink()
        with self.assertRaisesRegex(ValueError, 'deleted window'):
            sb.import_bundle(self.root, self.returned())
        self.assertTrue((self.root / name).exists())
