"""Registered passes and persisted controls must account for all drawn pigment."""
import io
import json
import unittest
from unittest.mock import patch

from PIL import Image
from render import xml
from orchestrator import visibility_preview as preview
from orchestrator.composition import render_preview
from orchestrator.planning import ResourceConflict
from render.print import _composite_clipped
from server.tests import test_layers_lazura as fixtures


class VisibilityPreviewTests(unittest.TestCase):
    fixture = fixtures.LayersLazuraTests.fixture
    # Reuse isolated scene setup, not its generation tests.
    def setUp(self):
        fixtures.LayersLazuraTests.setUp(self)
        doc = xml.read(self.page)
        # Start with the independent historical pigment switched off.
        doc.find("render/layer[@key='old']").set('disabled','true')
        self.page.write_text(xml.serialize(doc))

    def test_registered_passes_match_engine_and_hidden_objects_do_not_publish(self):
        doc=xml.read(self.page);doc.find("render/layer[@key='person']").set('blurUnder','1')
        self.page.write_text(xml.serialize(doc))
        before = self.page.read_bytes()
        state = preview.state(self.root,1,1)
        self.assertFalse(state['local'])  # Backdrop blur uses the full engine.
        raw = preview.image(self.root,1,1,revision_id=state['revision'],max_size=100)
        expected = render_preview(self.root,self.page,before,crop=(0,0,100,100),max_size=100)
        self.assertEqual(Image.open(io.BytesIO(raw)).tobytes(),Image.open(io.BytesIO(expected)).tobytes())
        hidden = preview.image(self.root,1,1,revision_id=state['revision'],visibility=json.dumps({'person':False}),max_size=100)
        self.assertNotEqual(raw,hidden)
        self.assertEqual(before,self.page.read_bytes())
        self.assertFalse((self.root/'06_print/page1.png').exists())
        self.assertFalse((self.root/'orchestrator/usage.json').exists())

    def test_scene_png_used_as_a_layer_is_visible_switchable_and_retained_after_hiding(self):
        doc=xml.read(self.page)
        source='03_composition/storyboard/001/P1W1-astrid.png'
        target=self.root/source;target.parent.mkdir(parents=True,exist_ok=True)
        target.write_bytes((self.root/self.person).read_bytes())
        doc.find("render/layer[@key='person']").set('image',source)
        self.page.write_text(xml.serialize(doc));before=self.page.read_bytes();pixels=target.read_bytes()
        state=preview.state(self.root,1,1)
        member=next(p for p in state['passes'] if p['key']=='person')
        self.assertTrue(member['controlled']);self.assertTrue(member['enabled'])
        visible=preview.image(self.root,1,1,revision_id=state['revision'],max_size=100)
        expected=render_preview(self.root,self.page,before,crop=(0,0,100,100),max_size=100)
        self.assertEqual(Image.open(io.BytesIO(visible)).tobytes(),Image.open(io.BytesIO(expected)).tobytes())
        self.assertEqual(self.page.read_bytes(),before)
        response=self.persist({'person':False})
        self.assertEqual(response.status_code,200,response.text)
        member=next(p for p in response.json()['passes'] if p['key']=='person')
        self.assertTrue(member['controlled']);self.assertFalse(member['enabled'])
        current=preview.state(self.root,1,1)
        hidden=preview.image(self.root,1,1,revision_id=current['revision'],max_size=100)
        self.assertNotEqual(visible,hidden)
        self.assertEqual(target.read_bytes(),pixels)
        self.assertFalse((self.root/'orchestrator/usage.json').exists())

    def test_local_passes_preserve_registration_clips_order_and_multiply(self):
        doc=xml.read(self.page)
        doc.find('render').remove(doc.find("render/layer[@key='caption']"))
        person=doc.find("render/layer[@key='person']");person.set('blendMode','multiply');person.set('opacity','0.7')
        person.set('x','2');person.set('rotation','5')
        self.page.write_text(xml.serialize(doc));before=self.page.read_bytes()
        state=preview.state(self.root,1,1);self.assertTrue(state['local'])
        output=Image.new('RGBA',(100,100),'white')
        for item in state['passes']:
            raw=preview.image(self.root,1,1,key=item['key'],revision_id=state['revision'],max_size=100)
            if item['enabled']:
                _composite_clipped(output,Image.open(io.BytesIO(raw)).convert('RGBA'),0,0,None,blend_mode=item['blend'])
        expected=render_preview(self.root,self.page,before,crop=(0,0,100,100),max_size=100)
        self.assertEqual(output.tobytes(),Image.open(io.BytesIO(expected)).tobytes())
        self.assertEqual(before,self.page.read_bytes())

    def test_existing_untyped_wash_keeps_its_pixels_and_is_not_a_new_proposal(self):
        doc=xml.read(self.page);doc.find("render/layer[@key='old']").set('disabled','false')
        self.page.write_text(xml.serialize(doc));before=self.page.read_bytes()
        state=preview.state(self.root,1,1)
        legacy=next(p for p in state['passes'] if p['key']=='old')
        self.assertTrue(legacy['controlled']);self.assertTrue(legacy['enabled'])
        raw=preview.image(self.root,1,1,revision_id=state['revision'],max_size=100)
        expected=render_preview(self.root,self.page,before,crop=(0,0,100,100),max_size=100)
        self.assertEqual(Image.open(io.BytesIO(raw)).tobytes(),Image.open(io.BytesIO(expected)).tobytes())
        self.assertEqual(before,self.page.read_bytes())

    def test_pass_cache_invalidates_changed_source_and_rejects_stale_xml_revision(self):
        doc=xml.read(self.page);doc.find('render').remove(doc.find("render/layer[@key='caption']"));self.page.write_text(xml.serialize(doc))
        state=preview.state(self.root,1,1)
        options=dict(key='room',revision_id=state['revision'],max_size=100)
        first=preview.image(self.root,1,1,**options)
        with patch('render.page.Page.draw',side_effect=AssertionError('Cached pass must not render')):
            self.assertEqual(first,preview.image(self.root,1,1,**options))
        Image.new('RGBA',(200,200),'gray').save(self.root/self.room)
        with self.assertRaises(ResourceConflict): preview.image(self.root,1,1,**options)
        options['revision_id']=preview.state(self.root,1,1)['revision']
        self.assertNotEqual(first,preview.image(self.root,1,1,**options))
        self.page.write_bytes(self.page.read_bytes()+b'\n')
        with self.assertRaises(ResourceConflict): preview.image(self.root,1,1,**options)

    def test_http_reads_are_revision_bound_and_do_not_change_xml(self):
        before=self.page.read_bytes()
        base='/page/1/window/1/preview-stack'
        response=self.client.get(base);self.assertEqual(response.status_code,200,response.text)
        state=response.json()
        response=self.client.get(base+'/image',params={'revision':state['revision'],'visibility':'{"person":false}'})
        self.assertEqual(response.status_code,200,response.text[:100])
        response=self.client.get(base+'/image',params={'revision':'stale'})
        self.assertEqual(response.status_code,409,response.text)
        self.assertEqual(before,self.page.read_bytes())

    def test_underpaint_is_independently_switchable_and_does_not_mask_room_after_hiding(self):
        doc = xml.read(self.page)
        doc.find('render').remove(doc.find("render/layer[@key='caption']"))
        Image.new('RGBA', (200, 200), 'black').save(self.root/self.room)
        mask = self.root/'05_masks/eli/foglar/P1W1-eli-mask.png'; mask.parent.mkdir(parents=True)
        Image.new('RGBA', (200, 200), 'white').save(mask)
        node = xml.ET.Element('layer', key='underpaint', id='eli-underpaint', window='P1W1',
                              image=mask.relative_to(self.root).as_posix(), scale='0.5')
        doc.find('render').insert(1, node)
        self.page.write_text(xml.serialize(doc)); before = self.page.read_bytes()
        state = preview.state(self.root, 1, 1)
        self.assertTrue(next(p for p in state['passes'] if p['key']=='underpaint')['controlled'])
        layers = self.client.get('/page/1/window/1/layers').json()['layers']
        self.assertTrue(next(p for p in layers if p['key']=='underpaint')['artwork'])
        self.assertEqual(self.client.get('/page/1/window/1/layers/image',params={'key':'underpaint'}).status_code,200)
        visible = preview.image(self.root,1,1,revision_id=state['revision'],visibility=json.dumps({'person':False}),max_size=100)
        hidden = preview.image(self.root,1,1,revision_id=state['revision'],visibility=json.dumps({'person':False,'underpaint':False}),max_size=100)
        self.assertEqual(Image.open(io.BytesIO(visible)).getpixel((25,25))[:3],(255,255,255))
        self.assertEqual(Image.open(io.BytesIO(hidden)).getpixel((25,25))[:3],(0,0,0))
        self.assertEqual(self.page.read_bytes(),before)

    def stale_wash(self, source_mode):
        """Registered wash, followed by an actual source PNG change."""
        from render.lazura_source import layers_hash, composition_hash, digest
        doc = xml.read(self.page)
        doc.find('render').remove(doc.find("render/layer[@key='caption']"))
        doc.find('windows/window').set('renderMode',source_mode)
        if source_mode == 'composition':
            name = '03_composition/foglar/001/P1W1.png'
            path = self.root/name;path.parent.mkdir(parents=True)
            path.write_bytes(self.source.read_bytes())
            base = doc.find("render/layer[@key='composition']")
            base.set('image',name);base.set('disabled','false');base.set('compositionRole','foglar')
            base.set('blendMode','multiply')
            for key in ('room','person'):doc.find(f"render/layer[@key='{key}']").set('disabled','true')
            fingerprint = composition_hash(self.root,doc,'P1W1',name)
        else:
            path=self.root/self.room
            fingerprint=layers_hash(self.root,doc,'P1W1')
        image=f'03_composition/lazura/001/P1W1-{source_mode}.png'
        wash=self.root/image;wash.parent.mkdir(parents=True,exist_ok=True)
        Image.new('RGBA',(200,200),(0,0,0,90)).save(wash)
        node=xml.ET.Element('layer',key='wash',id='wash',window='P1W1',image=image,
            scale='0.5',blendMode='multiply',compositionRole='lazura-ai',
            lazuraSourceMode=source_mode,lazuraSourceHash=fingerprint)
        if source_mode=='composition':
            node.set('compositionSource',name);node.set('compositionSourceHash',digest(path.read_bytes()))
        index=list(doc.find('render')).index(doc.find("render/layer[@key='frame']"))
        doc.find('render').insert(index,node)
        self.page.write_text(xml.serialize(doc))
        with Image.open(path) as source:size=source.size
        Image.new('RGBA',size,'#eeeeee').save(path)
        return wash

    def test_stale_layers_wash_can_be_previewed_but_not_saved_or_printed(self):
        self.assert_stale_preview('layers')

    def test_stale_composition_wash_can_be_previewed_but_not_saved_or_printed(self):
        self.assert_stale_preview('composition')

    def assert_stale_preview(self, source_mode):
        self.stale_wash(source_mode)
        before=self.page.read_bytes()
        state=preview.state(self.root,1,1,source_mode)
        wash=next(p for p in state['passes'] if p['key']=='wash')
        self.assertTrue(wash['available']);self.assertTrue(wash['stale']);self.assertFalse(wash['enabled'])
        options={'source_mode':source_mode,'revision_id':state['revision'],'max_size':100}
        with patch('orchestrator.lazura.openai_request',side_effect=AssertionError('No paid preview')):
            plain=preview.image(self.root,1,1,**options)
            shown=preview.image(self.root,1,1,visibility='{"wash":true}',**options)
            expected=render_preview(self.root,self.page,before,crop=(0,0,100,100),max_size=100)
        self.assertEqual(Image.open(io.BytesIO(plain)).tobytes(),Image.open(io.BytesIO(expected)).tobytes())
        self.assertLess(Image.open(io.BytesIO(shown)).getpixel((75,75))[0],Image.open(io.BytesIO(plain)).getpixel((75,75))[0]-40)
        # The browser uses an isolated registered bitmap when local=True.
        solo=preview.image(self.root,1,1,key='wash',**options)
        self.assertGreater(Image.open(io.BytesIO(solo)).getpixel((75,75))[3],0)
        other='composition' if source_mode=='layers' else 'layers'
        self.assertNotIn('wash',[p['key'] for p in preview.state(self.root,1,1,other)['passes']])
        from orchestrator import layers_lazura, composition_components
        save=layers_lazura.save if source_mode=='layers' else composition_components.save
        body={'revision':__import__('hashlib').sha256(before).hexdigest(),'component':'lazura-ai','enabled':True}
        if source_mode=='layers':body['sourceMode']='layers'
        with self.assertRaises(ValueError):save(self.root,1,1,body)
        self.assertEqual(self.page.read_bytes(),before)
        self.assertFalse((self.root/'06_print/page1.png').exists())
        self.assertFalse((self.root/'orchestrator/usage.json').exists())

    def test_missing_stale_wash_is_still_unavailable(self):
        self.stale_wash('layers').unlink()
        wash=next(p for p in preview.state(self.root,1,1)['passes'] if p['key']=='wash')
        self.assertFalse(wash['available']);self.assertFalse(wash['enabled'])

    def persist(self, flags, source_mode='layers', **extra):
        state=preview.state(self.root,1,1,source_mode)
        return self.client.patch('/page/1/window/1/visibility',json={
            'revision':state['revision'],'source_mode':source_mode,'visibility':flags,**extra})

    def test_checkbox_persists_print_pixels_and_layers_mode_memory_without_generation(self):
        doc=xml.read(self.page);doc.find('render').remove(doc.find("render/layer[@key='caption']"))
        self.page.write_text(xml.serialize(doc));before=self.page.read_bytes()
        initial=render_preview(self.root,self.page,before)
        with patch('orchestrator.lazura.openai_request',side_effect=AssertionError('No generation')):
            response=self.persist({'person':False})
        self.assertEqual(response.status_code,200,response.text)
        doc=xml.read(self.page);node=doc.find("render/layer[@key='person']")
        self.assertEqual(node.get('disabled'),'true');self.assertEqual(node.get('layersDisabled'),'true')
        self.assertNotEqual(initial,(self.root/'06_print/page1.png').read_bytes())
        self.assertEqual(render_preview(self.root,self.page,self.page.read_bytes()),(self.root/'06_print/page1.png').read_bytes())
        self.assertFalse(next(p for p in preview.state(self.root,1,1)['passes'] if p['key']=='person')['enabled'])
        self.assertEqual(self.persist({'person':True}).status_code,200)
        self.assertFalse((self.root/'orchestrator/usage.json').exists())

    def test_group_is_atomic_and_rejects_other_windows_frames_and_missing_assets(self):
        before=self.page.read_bytes()
        for flags in ({'room':False,'frame':False},{'person':False,'other-window':False},{'room':'false'}):
            response=self.persist(flags)
            self.assertIn(response.status_code,(400,422),response.text)
            self.assertEqual(before,self.page.read_bytes())
        (self.root/self.person).unlink()
        response=self.persist({'room':False,'person':True})
        self.assertEqual(response.status_code,422,response.text)
        self.assertEqual(before,self.page.read_bytes())
        Image.new('RGBA',(200,200),'black').save(self.root/self.person)
        response=self.persist({'room':False})
        self.assertEqual(response.status_code,200,response.text)

    def test_revision_binds_xml_png_and_selected_mode(self):
        state=preview.state(self.root,1,1)
        Image.new('RGBA',(200,200),'gray').save(self.root/self.room)
        response=self.persist({'room':False},revision=state['revision'])
        self.assertEqual(response.status_code,409,response.text)
        response=self.persist({'room':False},source_mode='composition')
        self.assertEqual(response.status_code,409,response.text)

    def test_dpi_failure_does_not_publish_checkbox_or_print(self):
        Image.new('RGBA',(200,200),'black').save(self.root/self.person)
        doc=xml.read(self.page);node=doc.find("render/layer[@key='person']")
        node.set('disabled','true');node.set('scale','2')
        self.page.write_text(xml.serialize(doc));before=self.page.read_bytes()
        output=self.root/'06_print/page1.png';output.parent.mkdir(exist_ok=True);output.write_bytes(b'old proof')
        response=self.persist({'person':True})
        self.assertEqual(response.status_code,422,response.text)
        self.assertEqual(before,self.page.read_bytes());self.assertEqual(output.read_bytes(),b'old proof')

    def test_print_write_failure_rolls_back_xml(self):
        from orchestrator import visibility
        before=self.page.read_bytes();original=visibility.atomic_bytes
        def fail_output(path,data):
            if path.suffix=='.png':raise OSError('disk full')
            return original(path,data)
        with patch.object(visibility,'atomic_bytes',side_effect=fail_output):
            with self.assertRaises(OSError):
                visibility.save(self.root,1,1,{'revision':preview.state(self.root,1,1)['revision'],
                    'source_mode':'layers','visibility':{'person':False}})
        self.assertEqual(before,self.page.read_bytes())

    def test_explicit_stale_wash_reuse_persists_but_next_source_edit_invalidates_it(self):
        from render.lazura_source import compatible
        for source_mode in ('layers','composition'):
            with self.subTest(source_mode=source_mode):
                self.setUp()
                self.stale_wash(source_mode)
                original=xml.read(self.page).find("render/layer[@key='wash']").get('lazuraSourceHash')
                with patch('orchestrator.lazura.openai_request',side_effect=AssertionError('No generation')):
                    response=self.persist({'wash':True},source_mode)
                self.assertEqual(response.status_code,200,response.text)
                doc=xml.read(self.page);wash=doc.find("render/layer[@key='wash']")
                self.assertEqual(wash.get('disabled'),'false')
                self.assertEqual(wash.get('lazuraSourceHash'),original)
                self.assertEqual(len(wash.get('lazuraAcceptedSourceHash')),64)
                self.assertTrue(compatible(self.root,doc,wash))
                self.assertTrue(next(p for p in preview.state(self.root,1,1,source_mode)['passes'] if p['key']=='wash')['enabled'])
                self.assertEqual((self.root/'06_print/page1.png').read_bytes(),render_preview(self.root,self.page,self.page.read_bytes()))
                source=(self.root/self.room if source_mode=='layers' else self.root/wash.get('compositionSource'))
                with Image.open(source) as image:size=image.size
                Image.new('RGBA',size,'#dddddd').save(source)
                self.assertFalse(compatible(self.root,doc,wash))
                self.assertFalse(next(p for p in preview.state(self.root,1,1,source_mode)['passes'] if p['key']=='wash')['enabled'])

    def test_explicit_reuse_is_dpi_checked_even_when_stale_xml_says_enabled(self):
        self.stale_wash('layers')
        doc=xml.read(self.page);doc.find("render/layer[@key='wash']").set('scale','2')
        self.page.write_text(xml.serialize(doc));before=self.page.read_bytes()
        response=self.persist({'wash':True})
        self.assertEqual(response.status_code,422,response.text)
        self.assertEqual(before,self.page.read_bytes())

    def test_existing_wash_can_be_used_with_all_objects_hidden_without_enabling_generation(self):
        self.stale_wash('layers')
        response=self.persist({'room':False,'person':False,'wash':True})
        self.assertEqual(response.status_code,200,response.text)
        self.assertTrue(next(p for p in response.json()['passes'] if p['key']=='wash')['enabled'])
        from orchestrator.layers_lazura import state
        self.assertFalse(state(self.root,1,1)['source_available'])

    def test_accepted_hash_requires_a_mode_and_valid_digest(self):
        for attrs in ({'lazuraAcceptedSourceHash':'0'*64},
                      {'lazuraAcceptedSourceHash':'bad','lazuraSourceMode':'layers','lazuraSourceHash':'0'*64}):
            with self.subTest(attrs=attrs),self.assertRaises(ValueError):
                xml.layer_object(xml.ET.Element('layer',key='bad',id='bad',**attrs))

    def test_legacy_pigment_has_a_persistent_control_when_all_objects_are_off(self):
        doc=xml.read(self.page)
        doc.find('render').remove(doc.find("render/layer[@key='caption']"))
        for key in ('room','person'):doc.find(f"render/layer[@key='{key}']").set('disabled','true')
        doc.find("render/layer[@key='old']").set('disabled','false')
        self.page.write_text(xml.serialize(doc));before=self.page.read_bytes()
        state=preview.state(self.root,1,1)
        self.assertTrue(next(p for p in state['passes'] if p['key']=='old')['controlled'])
        layers=self.client.get('/page/1/window/1/layers').json()['layers']
        wash=next(p for p in layers if p['key']=='old')
        self.assertTrue(wash['legacy_lazura']);self.assertTrue(wash['lazura'])
        shown=render_preview(self.root,self.page,before)
        self.assertLess(Image.open(io.BytesIO(shown)).getpixel((75,75))[0],220)
        with patch('orchestrator.lazura.openai_request',side_effect=AssertionError('No generation')):
            response=self.persist({'old':False})
        self.assertEqual(response.status_code,200,response.text)
        node=xml.read(self.page).find("render/layer[@key='old']")
        self.assertEqual(node.get('disabled'),'true');self.assertEqual(node.get('layersDisabled'),'true')
        self.assertFalse(next(p for p in preview.state(self.root,1,1)['passes'] if p['key']=='old')['enabled'])
        with Image.open(self.root/'06_print/page1.png') as image:self.assertEqual(image.getpixel((75,75))[:3],(255,255,255))
        self.assertEqual(self.persist({'old':True}).status_code,200)
        self.assertFalse((self.root/'orchestrator/usage.json').exists())

    def test_grouped_legacy_passes_keep_order_blending_and_save_together(self):
        import copy
        doc=xml.read(self.page);doc.find('render').remove(doc.find("render/layer[@key='caption']"))
        first=doc.find("render/layer[@key='old']");first.set('disabled','false');first.set('group','Původní lazura')
        second=copy.deepcopy(first);second.set('key','old-shadow');second.set('id','old-shadow');second.set('blendMode','multiply')
        doc.find('render').insert(list(doc.find('render')).index(first)+1,second)
        self.page.write_text(xml.serialize(doc));before=self.page.read_bytes()
        state=preview.state(self.root,1,1)
        controlled=[p for p in state['passes'] if p['controlled']]
        self.assertEqual([p['key'] for p in controlled if p['key'].startswith('old')],['old','old-shadow'])
        self.assertEqual(next(p for p in controlled if p['key']=='old-shadow')['blend'],'multiply')
        proof=preview.image(self.root,1,1,revision_id=state['revision'],max_size=100)
        expected=render_preview(self.root,self.page,before,crop=(0,0,100,100),max_size=100)
        self.assertEqual(Image.open(io.BytesIO(proof)).tobytes(),Image.open(io.BytesIO(expected)).tobytes())
        response=self.persist({'old':False,'old-shadow':False})
        self.assertEqual(response.status_code,200,response.text)
        for key in ('old','old-shadow'):self.assertEqual(xml.read(self.page).find(f"render/layer[@key='{key}']").get('disabled'),'true')

    def test_typed_current_washes_remain_distinct_from_legacy_cards(self):
        self.stale_wash('layers')
        layers=self.client.get('/page/1/window/1/layers').json()['layers']
        self.assertFalse(next(p for p in layers if p['key']=='wash')['legacy_lazura'])
        self.assertTrue(next(p for p in layers if p['key']=='old')['legacy_lazura'])
