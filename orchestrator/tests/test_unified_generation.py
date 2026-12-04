"""API selection consumes one embedded window while retaining full-page audit."""
import unittest
import xml.etree.ElementTree as ET
from render import xml
import test_xml_generation as fixtures

pipeline, gen = fixtures.pipeline, fixtures.gen

class UnifiedGenerationTests(unittest.TestCase):
    setUp = fixtures.XmlGenerationTests.setUp
    save = fixtures.XmlGenerationTests.save
    configure = fixtures.XmlGenerationTests.configure
    run_object = fixtures.XmlGenerationTests.run_object
    run_decompose = fixtures.XmlGenerationTests.run_decompose
    response = fixtures.XmlGenerationTests.response

    def unified(self):
        self.manifest.unlink()
        page = ET.Element('page', id='page1', version='2', width='100', height='100')
        ET.SubElement(page, 'story', format='markdown').text = 'Preserved story & prose.\n'
        windows = ET.SubElement(page, 'windows')
        windows.append(xml.write_window(self.name, self.data))
        windows.append(xml.write_window('P1W2', {'Objects':[{'Name':'Unrelated','Source':'/my-red-star/04_objects/missing.png'}]}))
        ET.SubElement(page, 'render')
        from render.composition_snapshot import record
        record(self.root, page, self.name, self.output, self.data)
        self.manifest = self.root/'02_pages/page1.xml'; self.manifest.parent.mkdir()
        self.manifest.write_text(xml.serialize(page))

    def test_object_generation_uses_embedded_selection_and_preserves_source(self):
        self.configure(); self.unified()
        original = self.manifest.read_bytes()
        self.assertEqual(gen.window_manifest_path(1,1), self.manifest)
        self.assertEqual(set(gen.load_manifest(self.manifest)), {'P1W1','P1W2'})
        run,client,_ = self.run_object()
        self.assertEqual(self.manifest.read_bytes(), original)
        self.assertEqual((run/'source-manifest.xml').read_bytes(), original)
        self.assertNotIn('Unrelated', client.images.generate.call_args.kwargs['prompt'])

    def test_decomposition_keeps_page_and_writes_only_layer_proposal(self):
        self.unified(); original = self.manifest.read_bytes()
        run,_,_ = self.run_decompose()
        self.assertEqual(self.manifest.read_bytes(), original)
        self.assertEqual((run/'manifest.xml').read_bytes(), original)
        proposal = xml.read(run/'P1W1.xml')
        self.assertEqual(len(proposal.findall('./render/layer')),2)
