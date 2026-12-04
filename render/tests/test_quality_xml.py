from pathlib import Path
import tempfile
import unittest
from PIL import Image
from render import xml
from render.quality import read_policy, update_page
from render.resolution import audit_page, record_generated


class QualityXmlTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);self.root=Path(tmp.name).resolve()
        self.path=self.root/'02_pages/page1.xml';self.path.parent.mkdir()
        self.image=self.root/'04_objects/test/watercolor/art.png';self.image.parent.mkdir(parents=True)
        Image.new('RGBA',(1000,1000),'black').save(self.image)
        self.page=xml.parse('''<page id="page1" version="2" width="2200" height="1200" dpi="300">
<story format="markdown">Keep story.</story><windows/><render>
<layer key="a" id="a" image="04_objects/test/watercolor/art.png"/>
<layer key="b" id="b" image="04_objects/test/watercolor/art.png" x="1100"/>
</render></page>''')
        update_page(self.page,self.root)
        self.save()

    def save(self):self.path.write_text(xml.serialize(self.page))
    def audit(self):return audit_page(self.root,self.path)

    def test_300_passes_without_600_reserve_or_historical_evidence(self):
        report=self.audit()
        self.assertTrue(report['print_quality_pass'])
        self.assertEqual(report['reserve_shortfalls'],['b','a'])
        self.assertEqual(len(report['unverified']),2)
        self.assertFalse(report['source_sampling_verified'])

    def test_one_299_layer_fails_without_averaging_or_changing_output_grid(self):
        self.page.find("render/layer[@key='b']").set('scale',str(300/299))
        self.save();report=self.audit()
        self.assertEqual(report['output_ppi'],300)
        self.assertFalse(report['print_quality_pass'])
        self.assertEqual(len(report['failures']),1)
        self.assertIn('b:',report['failures'][0])
        self.assertAlmostEqual(report['layers'][1]['minimum_effective_ppi'],299.1,places=1)

    def test_placement_change_recalculates_from_xml_not_cached_ppi(self):
        before=self.page.find('printQuality/asset').attrib.copy()
        self.page.find('render/layer').set('scale','1.5');self.save()
        r=self.audit();self.assertEqual(r['layers'][0]['minimum_effective_ppi'],200)
        self.assertFalse(r['print_quality_pass'])
        self.assertEqual(self.page.find('printQuality/asset').attrib,before)

    def test_generated_600_has_twofold_enlargement_budget_then_fails(self):
        record_generated(self.root,self.image,(1000,1000))
        update_page(self.page,self.root)
        self.page.find('render').remove(self.page.find("render/layer[@key='b']"))
        layer=self.page.find('render/layer')
        for scale,expected,passes in ((0.5,600,True),(1,300,True),(1.01,300/1.01,False)):
            with self.subTest(scale=scale):
                layer.set('scale',str(scale));self.save();report=self.audit()
                self.assertAlmostEqual(report['layers'][0]['minimum_effective_ppi'],expected)
                self.assertEqual(report['print_quality_pass'],passes)

    def test_output_grid_must_also_meet_300(self):
        self.page.set('dpi','150')
        for layer in self.page.findall('render/layer'):layer.set('scale','0.5')
        self.save();report=self.audit()
        self.assertTrue(all(l['minimum_effective_ppi']==300 for l in report['layers']))
        self.assertFalse(report['print_quality_pass'])
        self.assertIn('Output raster',report['failures'][0])

    def test_xml_generation_floor_is_600_even_for_old_pages(self):
        self.assertEqual(read_policy(self.page)['generation'],600)
        self.page.find('printQuality').set('generationPpi','599')
        with self.assertRaisesRegex(ValueError,'at least 600'):read_policy(self.page)

    def test_replaced_source_invalidates_stored_hash_and_pixel_dimensions(self):
        Image.new('RGBA',(2000,2000),'black').save(self.image)
        report=self.audit()
        self.assertFalse(report['print_quality_pass'])
        self.assertEqual(len(report['metadata_failures']),2)
        self.assertIn('hash/dimensions changed',report['metadata_failures'][0])

    def test_xml_data_roundtrip_and_invalid_values(self):
        data=read_policy(xml.parse(xml.serialize(self.page)))
        record=next(iter(data['assets'].values()))[1]
        self.assertEqual(record['output_px'],[1000,1000])
        self.assertEqual(self.page.findtext('story'),'Keep story.')
        self.page.find('printQuality/asset').set('samplesX','2')
        with self.assertRaisesRegex(ValueError,'cannot exceed one'):xml.page_documents(self.root,self.path,{self.path:xml.serialize(self.page)})

    def test_known_upscale_remains_below_minimum_after_registration(self):
        record_generated(self.root,self.image,(500,500))
        # Registration upgrades the earlier observed record to measured API evidence.
        update_page(self.page,self.root);self.save()
        r=self.audit();self.assertEqual(r['layers'][0]['minimum_effective_ppi'],150)
        self.assertFalse(r['print_quality_pass'])
        self.assertTrue((self.root/'orchestrator/raster_provenance.xml').exists())
        self.assertFalse((self.root/'orchestrator/raster_provenance.json').exists())
