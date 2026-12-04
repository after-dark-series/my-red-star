"""Composition generation activates only unconfigured XML slots, without live APIs."""
import base64
from contextlib import redirect_stdout
from io import BytesIO,StringIO
import json
import os
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock,patch
import xml.etree.ElementTree as ET
from PIL import Image
from render import xml
from orchestrator import composition as c, planning

PAGE='''<page id="page1" version="2" width="100" height="90" dpi="300">
<story format="markdown">Exact story &amp; text.\n</story><windows>
<window id="P1W1" version="1"><geometry type="H" anchor="top_left"><position x="10" y="20"/><size width="64" height="48"/><clip x0="10" y0="20" x1="74" y1="68"/></geometry>
<camera view="front"/><scene><object id="Water"><box x="0" y="0" width="64" height="48"/><description>White water.</description></object></scene>
<generation output="/my-red-star/03_composition/storyboard/001/P1W1.png"><composition status="planned"><instruction>Water.</instruction></composition></generation></window>
</windows><render><layer key="slot" id="P1W1-composition" window="P1W1" x="0" y="0" description="true"><clip x0="10" y0="20" x1="74" y1="68"/></layer>
<layer key="frame" id="frame" window="P1W1" image="04_objects/frames/storyboard/frame.png" x="10" y="20"/></render></page>'''

class CompositionTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);self.root=Path(tmp.name).resolve()
        self.path=self.root/'02_pages/page1.xml';self.path.parent.mkdir();self.path.write_text(PAGE)
        self.output=self.root/'03_composition/storyboard/001/P1W1.png';self.output.parent.mkdir(parents=True)
        p=self.root/'04_objects/frames/storyboard/frame.png';p.parent.mkdir(parents=True)
        im=Image.new('RGBA',(64,48));im.putpixel((0,0),(0,0,0,255));im.save(p)
        self.env=patch.dict(os.environ,{'OPENAI_PAGE':'1','OPENAI_WINDOW':'1','OPENAI_API_KEY':'test-only','OPENAI_IMAGE_MODEL':'test-model'},clear=True);self.env.start();self.addCleanup(self.env.stop)
        rootpatch=patch.object(c.pipeline.gen,'ROOT',self.root);rootpatch.start();self.addCleanup(rootpatch.stop)

    def png(self):Image.new('RGBA',(64,48),(90,100,110,255)).save(self.output)
    def integrate(self,**kwargs):return c.integrate(self.root,self.path,'P1W1',self.output,**kwargs)
    def generation(self,dry=False,effect=None,standalone=False):
        stream=BytesIO();Image.new('RGB',(128,96),(90,100,110)).save(stream,format='PNG')
        client=Mock();response=SimpleNamespace(data=[SimpleNamespace(b64_json=base64.b64encode(stream.getvalue()).decode())])
        client.images.generate.side_effect=effect or (lambda **kw:response)
        client.images.edit.side_effect=effect or (lambda **kw:response)
        with patch.object(c.pipeline.gen,'import_openai_client',return_value=Mock(return_value=client)),redirect_stdout(StringIO()):
            if standalone:c.pipeline.gen.main(['--dry-run'] if dry else [])
            else:c.generate(SimpleNamespace(dry_run=dry,overwrite=False))
        return client

    def test_generation_binds_slot_and_renders_real_pixels_under_frame(self):
        original=xml.read(self.path);self.generation();page=xml.read(self.path)
        self.assertEqual(page.findtext('story'),original.findtext('story'))
        layer=page.find("render/layer[@key='slot']")
        self.assertEqual((layer.get('x'),layer.get('y')),('10','20'))
        self.assertIsNone(layer.get('description'));self.assertEqual(layer.get('image'),'03_composition/storyboard/001/P1W1.png')
        self.assertEqual(ET.tostring(page.find("render/layer[@key='frame']")).strip(),ET.tostring(original.find("render/layer[@key='frame']")).strip())
        with Image.open(self.root/'06_print/page1.png') as im:
            self.assertEqual(im.getpixel((10,20)),(0,0,0,255));self.assertEqual(im.getpixel((11,21)),(90,100,110,255));self.assertEqual(im.getpixel((75,21)),(255,255,255,255))
        usage=json.loads((self.root/'orchestrator/usage.json').read_text());self.assertEqual(sum(v['calls'] for v in usage['months'].values()),1)
        from render.composition_snapshot import find
        saved = find(page.find('windows/window'), '/my-red-star/03_composition/storyboard/001/P1W1.png')
        self.assertEqual([o['Name'] for o in saved['Entry']['Objects']], ['Water'])
        self.assertEqual(saved['Sha256'],c.pipeline.gen.sha256_file(self.output))
        self.assertEqual(saved['Entry']['Decomposition']['Layers'][0]['Members'], ['Water'])

    def test_existing_disabled_composition_and_tuned_transform_preserved(self):
        page=xml.read(self.path);l=page.find('render/layer');l.attrib.update(image='03_composition/storyboard/001/P1W1.png',x='42',y='31',rotation='15',scale='0.7',disabled='true');l.attrib.pop('description');self.path.write_text(xml.serialize(page));before=self.path.read_bytes();self.png()
        result=self.integrate();self.assertEqual(result['status'],'retained');self.assertEqual(before,self.path.read_bytes())

    def test_standalone_xml_generation_also_records_its_original_objects(self):
        client=self.generation(standalone=True)
        from render.composition_snapshot import find
        document=xml.read(self.path)
        frozen=find(document.find('windows/window'), '/my-red-star/03_composition/storyboard/001/P1W1.png')
        self.assertEqual([o['Name'] for o in frozen['Entry']['Objects']], ['Water'])
        self.assertEqual(document.findtext('story'),xml.parse(PAGE).findtext('story'))
        self.assertFalse((self.root/'06_print').exists())
        client.images.generate.assert_called_once()

    def test_identical_png_regeneration_retains_original_inventory_and_destinations(self):
        self.generation()
        original=ET.tostring(xml.read(self.path).find('windows/window/generation/composition/snapshot'))
        self.output.unlink()
        self.generation()
        after=xml.read(self.path).findall('windows/window/generation/composition/snapshot')
        self.assertEqual(len(after),1)
        self.assertEqual(ET.tostring(after[0]),original)

    def test_decomposed_window_not_covered_by_new_composition(self):
        page=xml.read(self.path);l=page.find('render/layer');l.attrib.update(image='04_objects/frames/storyboard/frame.png'.replace('frames','subject'));l.attrib.pop('description');self.path.write_text(xml.serialize(page))
        p=self.root/l.get('image');p.parent.mkdir(parents=True);Image.new('RGBA',(4,4),'red').save(p)
        self.png();before=self.path.read_bytes();self.assertEqual(self.integrate()['status'],'retained');self.assertEqual(before,self.path.read_bytes())

    def test_missing_slot_inserted_before_existing_frame(self):
        page=xml.read(self.path);page.find('render').remove(page.find('render/layer'));self.path.write_text(xml.serialize(page));self.png();self.integrate();layers=xml.read(self.path).findall('render/layer');self.assertEqual([l.get('key') for l in layers],['P1W1-composition','frame'])

    def test_ambiguous_slots_fail_before_api(self):
        page=xml.read(self.path);ET.SubElement(page.find('render'),'layer',key='another',id='another',window='P1W1',description='true');self.path.write_text(xml.serialize(page));before=self.path.read_bytes()
        with patch.object(c.pipeline.gen,'main') as generate:
            with self.assertRaisesRegex(ValueError,'ambiguous'):c.generate(SimpleNamespace(dry_run=False,overwrite=False))
            generate.assert_not_called()
        self.assertEqual(before,self.path.read_bytes())

    def test_dry_run_does_not_write_page_png_print_or_usage(self):
        before=self.path.read_bytes();client=self.generation(dry=True);client.images.generate.assert_not_called();self.assertEqual(self.path.read_bytes(),before)
        for p in [self.output,self.root/'06_print/page1.png',self.root/'orchestrator/usage.json']:self.assertFalse(p.exists())

    def context(self, size=(64,48)):
        target = self.root/'exports/layers.png'; target.parent.mkdir(exist_ok=True)
        Image.new('RGB', size, 'white').save(target)
        return '/my-red-star/exports/layers.png'

    def test_rendered_scene_is_one_context_attachment_without_new_objects_or_source_changes(self):
        page = xml.read(self.path)
        page.find('windows/window/scene/object').set('source', '/my-red-star/04_objects/old-missing.png')
        self.path.write_text(xml.serialize(page)); before = self.path.read_bytes()
        with patch.dict(os.environ, OPENAI_COMPOSITION_CONTEXT_IMAGE=self.context()):
            self.generation(dry=True)
        audit = self.root/'cache/openai/P1W1/storyboard'
        request = json.loads((audit/'P1W1.request.json').read_text())
        self.assertEqual(request['endpoint'], 'images.edit')
        self.assertEqual([(a['source_path'], a['role']) for a in request['attachments']],
                         [('exports/layers.png', 'scene-context')])
        self.assertEqual((self.root/request['attachments'][0]['audit_copy']).read_bytes(),
                         (self.root/'exports/layers.png').read_bytes())
        prompt = (audit/'P1W1.prompt.txt').read_text()
        self.assertIn('SceneContext:', prompt)
        self.assertIn('Nepřeskládávej scénu znovu', prompt)
        self.assertNotIn('Source:', prompt)
        self.assertNotIn('Name: rendered-scene', prompt)
        self.assertEqual(before, self.path.read_bytes())
        self.assertFalse((self.root/'orchestrator/usage.json').exists())

    def test_rendered_scene_uses_edit_and_records_one_image_input(self):
        with patch.dict(os.environ, OPENAI_COMPOSITION_CONTEXT_IMAGE=self.context()):
            client = self.generation()
        client.images.generate.assert_not_called(); client.images.edit.assert_called_once()
        usage = json.loads((self.root/'orchestrator/usage.json').read_text())
        self.assertEqual(sum(v['calls'] for v in usage['months'].values()), 1)
        self.assertEqual(sum(v['input_images'] for v in usage['months'].values()), 1)

    def test_incompatible_or_missing_rendered_context_fails_before_api(self):
        for path in (self.context((64,47)), '/my-red-star/exports/missing.png', '/my-red-star/../../outside.png'):
            with self.subTest(path=path), patch.dict(os.environ, OPENAI_COMPOSITION_CONTEXT_IMAGE=path), \
                 patch.object(c.pipeline.gen, 'import_openai_client') as factory:
                with self.assertRaises(c.pipeline.gen.AppError): self.generation(dry=True)
                factory.assert_not_called()

    def test_cover_page_zero_generates_and_integrates(self):
        self.path=self.root/'02_pages/page0.xml'
        self.path.write_text(PAGE.replace('page1','page0').replace('P1W1','P0W1').replace('/001/','/000/'))
        self.output=self.root/'03_composition/storyboard/000/P0W1.png';self.output.parent.mkdir(parents=True)
        with patch.dict(os.environ,{'OPENAI_PAGE':'0'}):
            self.generation(dry=True)
            self.assertFalse(self.output.exists())
            self.generation()
        page=xml.read(self.path)
        self.assertEqual(page.find('render/layer').get('image'),'03_composition/storyboard/000/P0W1.png')
        self.assertTrue((self.root/'06_print/page0.png').exists())

    def test_invalid_cover_selection_rejected_before_api(self):
        for values in ({'OPENAI_PAGE':'-1'}, {'OPENAI_WINDOW':'0'}):
            with self.subTest(values=values),patch.dict(os.environ,values),patch.object(c.pipeline.gen,'main') as generate:
                with self.assertRaises(c.pipeline.gen.AppError):
                    c.generate(SimpleNamespace(dry_run=False,overwrite=False))
                generate.assert_not_called()

    def test_failed_api_keeps_page(self):
        before=self.path.read_bytes()
        with self.assertRaisesRegex(c.pipeline.gen.AppError,'request failed'):self.generation(effect=RuntimeError('failed'))
        self.assertEqual(self.path.read_bytes(),before);self.assertFalse(self.output.exists())

    def test_concurrent_xml_edit_is_not_overwritten(self):
        before=self.path.read_bytes();self.path.write_bytes(before.replace(b'Exact story',b'Concurrent edit'));self.png()
        with self.assertRaisesRegex(ValueError,'changed during generation'):self.integrate(before=before)
        self.assertIn(b'Concurrent edit',self.path.read_bytes())

    def test_render_failure_leaves_xml_and_existing_print(self):
        self.png();before=self.path.read_bytes();printed=self.root/'06_print/page1.png';printed.parent.mkdir();printed.write_bytes(b'previous')
        with patch.object(c,'render_preview',side_effect=RuntimeError('bad render')):
            with self.assertRaisesRegex(RuntimeError,'bad render'):self.integrate()
        self.assertEqual(before,self.path.read_bytes());self.assertEqual(printed.read_bytes(),b'previous')

    def test_incompatible_canvas_does_not_bind(self):
        Image.new('RGBA',(32,48)).save(self.output);before=self.path.read_bytes()
        with self.assertRaisesRegex(ValueError,'canvas differs'):self.integrate()
        self.assertEqual(before,self.path.read_bytes())

    def test_print_failure_rolls_back_xml(self):
        self.png();before=self.path.read_bytes();write=c.atomic_bytes
        def fail_print(path,data):
            if path.suffix=='.png':raise OSError('disk full')
            return write(path,data)
        with patch.object(c,'atomic_bytes',side_effect=fail_print):
            with self.assertRaisesRegex(OSError,'disk full'):self.integrate()
        self.assertEqual(before,self.path.read_bytes())

    def test_create_guard_uses_xml_even_after_png_is_deleted_manually(self):
        self.png();self.integrate();self.output.unlink()
        with self.assertRaises(planning.ResourceConflict) as caught:
            c.check_creation(self.root,1,1,'storyboard')
        self.assertEqual(caught.exception.code,'composition_exists')
        self.assertIn('XML',str(caught.exception))

    def test_delete_clears_raster_binding_and_allows_clean_recreation(self):
        self.png();self.integrate()
        page=xml.read(self.path);layer=page.find('render/layer')
        layer.set('opacity','0.8');layer.set('rotation','5')
        self.path.write_text(xml.serialize(page))
        result=c.remove_composition(self.root,1,1,'storyboard')
        self.assertEqual(result['status'],'deleted');self.assertFalse(self.output.exists())
        page=xml.read(self.path);layer=page.find("render/layer[@id='P1W1-composition']")
        self.assertEqual(layer.get('description'),'true');self.assertIsNone(layer.get('image'))
        self.assertIsNone(layer.get('scale'));self.assertIsNone(layer.get('rotation'))
        self.assertIsNone(layer.get('opacity'));self.assertIsNone(layer.find('nativeSize'))
        self.assertEqual(page.find('windows/window/generation/composition').get('status'),'planned')
        self.assertEqual(c.check_creation(self.root,1,1,'storyboard'),self.output)

    def test_backup_creates_incrementing_png_and_xml_snapshots_then_deletes_live(self):
        self.png();self.integrate();before=self.path.read_bytes();png=self.output.read_bytes()
        first=c.remove_composition(self.root,1,1,'storyboard',backup=True)
        self.assertEqual(first['backup']['version'],2)
        self.assertEqual((self.root/first['backup']['png']).read_bytes(),png)
        self.assertEqual((self.root/first['backup']['xml']).read_bytes(),before)
        self.assertFalse(self.output.exists())
        self.png();self.integrate()
        second=c.remove_composition(self.root,1,1,'storyboard',backup=True)
        self.assertEqual(second['backup']['version'],3)
        self.assertTrue((self.root/second['backup']['png']).is_file())
        self.assertTrue((self.root/second['backup']['xml']).is_file())
