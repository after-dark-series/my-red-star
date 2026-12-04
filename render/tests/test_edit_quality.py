"""Real write boundary: invalid edits never reach canonical XML or PNGs."""
from io import BytesIO
import hashlib
from pathlib import Path
import tempfile
import unittest
from PIL import Image
from render import xml
from render.edit import (PrintQualityError, save_page, validate_page_change,
                         working_placement_fingerprint)


class EditQualityTests(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory();self.addCleanup(temp.cleanup)
        self.root=Path(temp.name).resolve();self.path=self.root/'02_pages/page1.xml';self.path.parent.mkdir()
        self.asset=self.root/'04_objects/test/storyboard/art.png';self.asset.parent.mkdir(parents=True)
        Image.new('RGBA',(100,100),'black').save(self.asset)
        self.page=xml.parse('''<page id="page1" version="2" width="400" height="300" dpi="300">
<story format="markdown">Story.</story><windows/><render>
<layer key="a" id="Mehmet" image="04_objects/test/storyboard/art.png" scale="0.5"/>
<layer key="b" id="old-rocks" image="04_objects/test/storyboard/art.png" scale="1.5" x="200"/>
</render></page>''')
        self.path.write_text(xml.serialize(self.page));self.before=self.path.read_bytes()

    def save(self):save_page(self.root,self.path,xml.serialize(self.page),before=self.before)

    def test_twofold_enlargement_passes_despite_unrelated_old_debt(self):
        self.page.find('render/layer').set('scale','1');self.save()
        self.assertEqual(xml.read(self.path).find('render/layer').get('scale'),'1')

    def test_excess_scale_rejected_with_readable_error_and_unchanged_xml(self):
        self.page.find('render/layer').set('scale','2')
        with self.assertRaisesRegex(PrintQualityError,'Mehmet.*150.0 DPI.*300 DPI.*50.00 %') as caught:self.save()
        self.assertEqual(caught.exception.status,422)
        self.assertEqual(self.path.read_bytes(),self.before)
        self.assertFalse((self.root/'06_print').exists())

    def working_approval(self, ppi=150):
        node = self.page.find('render/layer')
        digest = hashlib.sha256(self.asset.read_bytes()).hexdigest()
        return {'a': {'source_sha256': digest,
                      'fingerprint': working_placement_fingerprint(self.page, node, digest),
                      'minimum_effective_ppi': ppi,
                      'reason': 'Author explicitly selected this low-PPI working placement.'}}

    def test_explicit_working_approval_saves_but_print_audit_still_fails(self):
        from render.resolution import audit_page
        self.page.set('status', 'planned')
        self.page.find('render/layer').set('scale', '2')
        save_page(self.root, self.path, xml.serialize(self.page), before=self.before,
                  working_approvals=self.working_approval())
        report = audit_page(self.root, self.path)
        self.assertFalse(report['print_quality_pass'])
        self.assertTrue(any('Mehmet: 150.0 DPI' in failure for failure in report['failures']))

    def test_working_approval_does_not_cover_another_placement_or_source(self):
        self.page.set('status', 'planned')
        self.page.find('render/layer').set('scale', '2')
        approval = self.working_approval()
        self.page.find('render/layer').set('x', '1')
        with self.assertRaises(PrintQualityError):
            validate_page_change(self.root, self.path, xml.serialize(self.page), before=self.before,
                                 working_approvals=approval)
        self.page.find('render/layer').attrib.pop('x')
        Image.new('RGBA', (100, 100), 'red').save(self.asset)
        with self.assertRaises(PrintQualityError):
            validate_page_change(self.root, self.path, xml.serialize(self.page), before=self.before,
                                 working_approvals=approval)
        self.assertEqual(self.path.read_bytes(), self.before)

    def test_working_approval_does_not_cover_other_layers_or_changed_sampling(self):
        from render.resolution import record_generated
        self.page.set('status', 'planned')
        self.page.find('render/layer').set('scale', '2')
        approval = self.working_approval()
        self.page.find("render/layer[@key='b']").set('scale', '1.2')
        with self.assertRaisesRegex(PrintQualityError, 'old-rocks'):
            validate_page_change(self.root, self.path, xml.serialize(self.page), before=self.before,
                                 working_approvals=approval)
        self.page.find("render/layer[@key='b']").set('scale', '1.5')
        record_generated(self.root, self.asset, (50, 50))
        with self.assertRaisesRegex(PrintQualityError, 'Mehmet'):
            validate_page_change(self.root, self.path, xml.serialize(self.page), before=self.before,
                                 working_approvals=approval)

    def test_working_approval_requires_reason_and_working_page(self):
        self.page.set('status', 'approved')
        self.page.find('render/layer').set('scale', '2')
        with self.assertRaises(PrintQualityError):
            validate_page_change(self.root, self.path, xml.serialize(self.page), before=self.before,
                                 working_approvals=self.working_approval())
        self.page.set('status', 'planned')
        approval = self.working_approval(); approval['a']['reason'] = ''
        with self.assertRaises(PrintQualityError):
            validate_page_change(self.root, self.path, xml.serialize(self.page), before=self.before,
                                 working_approvals=approval)

    def test_one_bad_axis_is_rejected(self):
        node=self.page.find('render/layer');node.attrib.pop('scale');node.set('scaleX','0.5');node.set('scaleY','2')
        with self.assertRaises(PrintQualityError):self.save()

    def test_legacy_bad_layer_edit_must_fix_it_not_only_improve_it(self):
        self.page.find("render/layer[@key='b']").set('scale','1.2')
        with self.assertRaisesRegex(PrintQualityError,'old-rocks'):self.save()
        self.page.find("render/layer[@key='b']").set('scale','1');self.save()

    def test_activating_bad_layer_or_moving_it_onto_page_rejected(self):
        for attr,value in (('disabled','true'),('x','500')):
            with self.subTest(attr=attr):
                page=xml.parse(self.before);node=page.find("render/layer[@key='b']");node.set(attr,value)
                before=xml.serialize(page);node.attrib.pop(attr,None)
                with self.assertRaisesRegex(PrintQualityError,'old-rocks'):
                    validate_page_change(self.root,self.path,xml.serialize(page),before=before)

    def test_staged_source_checked_before_any_file_is_published(self):
        data=BytesIO();Image.new('RGBA',(100,100),'red').save(data,format='PNG')
        new=self.root/'04_objects/test/storyboard/new.png'
        node=self.page.find('render/layer');node.set('image',new.relative_to(self.root).as_posix());node.set('scale','2')
        with self.assertRaises(PrintQualityError):
            validate_page_change(self.root,self.path,xml.serialize(self.page),before=self.before,files={new:data.getvalue()})
        self.assertFalse(new.exists());self.assertEqual(self.path.read_bytes(),self.before)

    def test_scene_only_change_and_stale_save(self):
        self.page.find('story').text='Updated story';self.save()
        with self.assertRaisesRegex(ValueError,'mezitím'):self.save()

    def test_missing_original_raster_can_be_removed_without_restoring_deleted_pixels(self):
        self.asset.unlink()
        self.page.find('render').clear()
        self.save()
        self.assertEqual(len(xml.read(self.path).find('render')),0)

    def test_repairing_a_missing_raster_still_checks_new_content_and_retained_missing_sources(self):
        self.asset.unlink()
        self.page.find('render/layer').set('x','1')
        with self.assertRaises(PrintQualityError):self.save()
        self.assertEqual(self.path.read_bytes(),self.before)
        replacement=self.asset.with_name('replacement.png')
        Image.new('RGBA',(100,100),'red').save(replacement)
        for node in self.page.findall('render/layer'):
            node.set('image',replacement.relative_to(self.root).as_posix());node.set('scale','2')
        with self.assertRaisesRegex(PrintQualityError,'150.0 DPI'):self.save()
        self.assertEqual(self.path.read_bytes(),self.before)

    def test_source_mode_alone_cannot_expose_an_insufficient_wash(self):
        from render.lazura_source import layers_hash
        page=xml.parse('''<page id="page1" version="2" width="100" height="100" dpi="300">
<story format="markdown">Story.</story><windows><window id="P1W1" version="1" renderMode="composition">
<geometry type="rectangle"><position x="0" y="0"/><size width="100" height="100"/>
<clip x0="0" y0="0" x1="100" y1="100"/></geometry></window></windows><render>
<layer key="drawing" id="drawing" window="P1W1" image="04_objects/test/storyboard/art.png" layersDisabled="false"/>
</render></page>''')
        Image.new('RGBA',(100,100),'white').save(self.asset)
        wash=self.root/'03_composition/lazura/001/P1W1-layers.png';wash.parent.mkdir(parents=True)
        Image.new('RGBA',(20,20),(0,0,0,128)).save(wash)
        fingerprint=layers_hash(self.root,page,'P1W1')
        xml.ET.SubElement(page.find('render'),'layer',key='wash',id='wash',window='P1W1',
            image='03_composition/lazura/001/P1W1-layers.png',scale='5',
            lazuraSourceMode='layers',lazuraSourceHash=fingerprint)
        before=xml.serialize(page);self.path.write_text(before)
        page.find('windows/window').set('renderMode','layers')
        with self.assertRaisesRegex(PrintQualityError,'wash.*60.0 DPI'):
            save_page(self.root,self.path,xml.serialize(page),before=before)
        self.assertEqual(self.path.read_text(),before)

    def test_remembering_visibility_does_not_change_legacy_drawing(self):
        for node in self.page.findall('render/layer'):
            node.set('layersDisabled', 'false')
        self.save()
        self.assertEqual(xml.read(self.path).find("render/layer[@key='b']").get('layersDisabled'), 'false')

    def test_group_and_label_do_not_reclassify_legacy_pixels_as_changed(self):
        node = self.page.find("render/layer[@key='b']")
        node.set('group', 'Pozadí'); node.set('label', 'Okno')
        self.save()
        self.assertEqual(xml.read(self.path).find("render/layer[@key='b']").get('group'), 'Pozadí')

    def test_bad_output_grid_is_rejected(self):
        self.page.set('dpi','150')
        with self.assertRaisesRegex(PrintQualityError,'stránka.*150 DPI'):self.save()

    def test_downgrading_xml_cannot_bypass_guard(self):
        self.page.set('version','1')
        with self.assertRaisesRegex(PrintQualityError,'verze 2'):self.save()

    def test_uncovering_low_resolution_pixels_without_changing_their_bounds_fails(self):
        cover=xml.ET.SubElement(self.page.find('render'),'layer',key='cover',id='cover',x='250',y='40')
        xml.ET.SubElement(cover,'rule',width='20',thickness='20',fill='#ffffff')
        before=xml.serialize(self.page)
        cover.set('x','280')
        with self.assertRaisesRegex(PrintQualityError,'old-rocks'):
            validate_page_change(self.root,self.path,xml.serialize(self.page),before=before)
