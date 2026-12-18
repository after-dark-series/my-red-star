"""Whole-stack wash registration, explicit source choice and stale-source rendering."""
import io
import json
import os
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from PIL import Image, ImageDraw
from render import xml
from render.lazura_source import compatible, export_layers, layers, layers_hash
from orchestrator import lazura, layers_lazura
from orchestrator.composition import render_preview
from orchestrator.lazura_store import write, read, wash_path, exists
from orchestrator.layer_editor import choices
from server.tests.test_lazura import LazuraTests


class LayersLazuraTests(unittest.TestCase):
    fixture = LazuraTests.setUp
    generate_image = LazuraTests.generate

    def setUp(self):
        self.fixture()
        self.base = '/page/1/window/1/composition/components'
        self.room = '04_objects/bedroom/foglar/P1W1-bedroom.png'
        self.person = '04_objects/eli/foglar/P1W1-eli.png'
        self.frame = '04_objects/frames/storyboard/frame.png'
        self.old_wash = '04_objects/lazura/lazura/old.png'
        for name in (self.room, self.person, self.frame, self.old_wash):
            (self.root/name).parent.mkdir(parents=True, exist_ok=True)
        Image.new('RGBA', (200,200), 'white').save(self.root/self.room)
        person = Image.new('RGBA',(200,200)); ImageDraw.Draw(person).rectangle((96,0,103,199),fill='black')
        person.save(self.root/self.person)
        frame = Image.new('RGBA',(200,200)); ImageDraw.Draw(frame).rectangle((0,0,199,199),outline='red',width=8)
        frame.save(self.root/self.frame)
        Image.new('RGBA',(200,200),(0,0,0,60)).save(self.root/self.old_wash)
        source = self.body['image']
        del self.body
        self.page.write_text(self.page.read_text().replace('<window id="P1W1"', '<window renderMode="layers" id="P1W1"')
            .replace('<render/>', f'''<render>
<layer key="room" id="room" window="P1W1" image="{self.room}" scale="0.5"/>
<layer key="person" id="person" window="P1W1" image="{self.person}" scale="0.5"/>
<layer key="old" id="old" window="P1W1" image="{self.old_wash}" scale="0.5"/>
<layer key="composition" id="composition" window="P1W1" image="{source}" disabled="true"/>
<layer key="frame" id="frame" window="P1W1" image="{self.frame}" scale="0.5"/>
<layer key="caption" id="caption" window="P1W1" x="10" y="10"><text fontSize="12">TEXT</text></layer>
</render>'''))

    def state(self):
        response = self.client.get(self.base,params={'source_mode':'layers'})
        self.assertEqual(response.status_code,200,response.text)
        return response.json()

    def body(self, **fields):
        return {'revision':self.state()['revision'], 'component':'lazura-ai', 'sourceMode':'layers', **fields}

    def launch(self):
        with patch.object(lazura.subprocess,'Popen',return_value=SimpleNamespace(pid=os.getpid(),wait=lambda:0)) as spawn:
            response = self.client.post(self.base,json=self.body())
            duplicate = self.client.post(self.base,json=self.body())
            self.assertEqual(duplicate.status_code,202,duplicate.text)
            self.assertEqual(response.json()['job']['id'],duplicate.json()['job']['id'])
            spawn.assert_called_once()
        self.assertEqual(response.status_code,202,response.text)
        job = response.json()['job']
        folder = lazura.job_folder(self.root,job['id'])
        result = self.generate_image(folder)
        self.assertEqual(result['python_method'],'smooth')
        self.assertNotIn('python_plan_sha256',result)
        write(folder/'result.json',{'result':result})
        return folder,job

    def change(self, **fields):
        response = self.client.patch(self.base,json=self.body(**fields))
        self.assertEqual(response.status_code,200,response.text)
        return response.json()

    def pixels(self):
        proof = render_preview(self.root,self.page,self.page.read_bytes())
        return Image.open(io.BytesIO(proof)).convert('RGB')

    def add_backgrounds(self):
        doc=xml.read(self.page)
        for index,directory in enumerate(('04_objects','05_masks')):
            name=f'{directory}/backgrounds/foglar/P1W1-backgrounds.png'
            target=self.root/name;target.parent.mkdir(parents=True,exist_ok=True)
            Image.new('RGBA',(200,200),'red').save(target)
            node=xml.ET.Element('layer',key=f'background-{index}',id=f'backdrop-{index}',
                                window='P1W1',image=name,scale='0.5',disabled='false',layersDisabled='false')
            doc.find('render').insert(0,node)
        self.page.write_text(xml.serialize(doc))

    def test_generation_excludes_visible_backgrounds_and_keeps_object_underpaint(self):
        self.add_backgrounds()
        name='05_masks/eli/foglar/P1W1-eli-mask.png'
        target=self.root/name;target.parent.mkdir(parents=True,exist_ok=True)
        mask=Image.new('RGBA',(200,200));ImageDraw.Draw(mask).rectangle((90,20,110,60),fill='white')
        mask.save(target)
        doc=xml.read(self.page)
        xml.ET.SubElement(doc.find('render'),'layer',key='underpaint',id='eli-underpaint',
                          window='P1W1',image=name,scale='0.5')
        self.page.write_text(xml.serialize(doc))
        before=self.page.read_bytes()
        self.assertEqual([n.get('key') for n in layers(doc,'P1W1')],['room','person','underpaint'])
        folder,_=self.launch()
        with Image.open(folder/'inputs/linework.png') as image:
            self.assertEqual(image.getpixel((25,25))[:3],(255,255,255))
            self.assertEqual(image.getpixel((100,40))[:3],(255,255,255))  # object mask still occludes ink
            self.assertEqual(image.getpixel((100,100))[:3],(0,0,0))
        self.assertEqual(self.page.read_bytes(),before)

    def test_background_edits_do_not_change_input_pixels_or_wash_binding(self):
        self.add_backgrounds()
        _,job=self.launch();self.change(job=job['id'],enabled=True)
        doc=xml.read(self.page);fingerprint=layers_hash(self.root,doc,'P1W1')
        original=export_layers(self.root,doc,'P1W1',2)[0]
        before=self.page.read_bytes()
        for change in ('visibility','position','order','pixels'):
            with self.subTest(change=change):
                doc=xml.parse(before)
                for node in doc.findall('render/layer'):
                    if not node.get('key','').startswith('background-'): continue
                    if change=='visibility': node.set('disabled','true');node.set('layersDisabled','true')
                    elif change=='position': node.set('x','20')
                    elif change=='order': doc.find('render').remove(node);doc.find('render').append(node)
                    else: Image.new('RGBA',(200,200),'blue').save(self.root/node.get('image'))
                self.page.write_text(xml.serialize(doc))
                self.assertEqual(layers_hash(self.root,doc,'P1W1'),fingerprint)
                self.assertEqual(export_layers(self.root,doc,'P1W1',2)[0],original)
                self.assertTrue(compatible(self.root,doc,layers_lazura.nodes(doc,'P1W1')[-1]))
                state=self.state()
                self.assertFalse(state['lazura']['reason'])
                self.assertTrue(state['jobs'][0]['source_matches'])
                self.assertTrue(state['python_source']['available'])

    def test_backgrounds_and_previous_washes_alone_cannot_start_generation(self):
        self.add_backgrounds();doc=xml.read(self.page)
        for key in ('room','person'): doc.find(f"render/layer[@key='{key}']").set('disabled','true')
        self.page.write_text(xml.serialize(doc));before=self.page.read_bytes()
        state=self.state()
        self.assertFalse(state['source_available'])
        self.assertIn('Pozadí a existující lazury',state['source_reason'])
        with patch.object(lazura.subprocess,'Popen') as spawn:
            response=self.client.post(self.base,json=self.body())
            self.assertEqual(response.status_code,422,response.text)
            spawn.assert_not_called()
        self.assertEqual(self.page.read_bytes(),before)
        self.assertFalse((self.root/'orchestrator/usage.json').exists())

    def test_generates_from_print_sized_objects_without_frame_text_or_previous_wash(self):
        before = self.page.read_bytes(),self.source.read_bytes()
        folder,job = self.launch()
        with Image.open(folder/'inputs/linework.png') as image:
            self.assertEqual(image.size,(200,200))
            for point in ((0,0),(25,25),(150,150)):
                self.assertEqual(image.getpixel(point)[:3],(255,255,255))
            self.assertEqual(image.getpixel((100,100))[:3],(0,0,0))
        manifest = read(folder/'inputs/manifest.json')
        self.assertEqual(manifest['generation_ppi'],600)
        self.assertEqual(manifest['source_mode'],'layers')
        self.assertTrue(self.state()['jobs'][0]['source_matches'])
        self.assertEqual(before,(self.page.read_bytes(),self.source.read_bytes()))
        state = self.change(job=job['id'])
        self.assertFalse(state['lazura']['enabled'])
        self.assertEqual(state['lazura']['image'],'03_composition/lazura/001/P1W1-layers.png')
        node = layers_lazura.nodes(xml.read(self.page),'P1W1')[-1]
        self.assertEqual(node.get('lazuraSourceMode'),'layers')
        self.assertIsNone(node.get('compositionRole'))
        self.assertEqual(node.get('lazuraSourceHash'),manifest['source_fingerprint'])
        self.assertEqual(self.client.get(self.base).json()['jobs'],[])
        self.assertEqual(choices(self.root,state['lazura']['image'],'P1W1'),[
            {'image':state['lazura']['image'],'style':'lazura','name':'P1W1-layers.png'}])

    def test_mode_switch_uses_only_matching_wash_and_survives_without_job_archive(self):
        folder,job = self.launch(); self.change(job=job['id']); self.change(enabled=True)
        washed = self.pixels()
        # Existing wash was part of the original art stack, but is never an AI input.
        self.assertLess(washed.getpixel((75,75))[0],self.pixels_before_wash())
        self.assertEqual(washed.getpixel((50,50)),(0,0,0))
        self.assertEqual(washed.getpixel((0,0)),(255,0,0))  # frame stays above the pigment
        source_url='/page/1/window/1/render-source'
        def switch(mode):
            payload={'revision':self.state()['revision'],'mode':mode}
            if mode=='composition': payload['image']=self.source.relative_to(self.root).as_posix()
            response=self.client.patch(source_url,json=payload)
            self.assertEqual(response.status_code,200,response.text)
        switch('composition')
        self.assertEqual(self.pixels().getpixel((75,75)),(255,255,255))
        self.assertEqual(layers_lazura.nodes(xml.read(self.page),'P1W1')[-1].get('disabled'),'false')
        switch('layers')
        self.assertEqual(self.pixels().tobytes(),washed.tobytes())
        import shutil
        shutil.rmtree(self.root/'cache')
        self.assertEqual(self.pixels().tobytes(),washed.tobytes())

    def pixels_before_wash(self):
        doc=xml.read(self.page)
        for node in layers_lazura.nodes(doc,'P1W1'): node.set('disabled','true')
        raw=render_preview(self.root,self.page,xml.serialize(doc).encode())
        return Image.open(io.BytesIO(raw)).getpixel((75,75))[0]

    def test_source_changes_disable_wash_in_renderer_and_reject_reactivation(self):
        _,job=self.launch(); self.change(job=job['id']); self.change(enabled=True)
        original=self.page.read_bytes(); source=(self.root/self.room).read_bytes()
        for change in ('position','visibility','order','pixels'):
            self.page.write_bytes(original); (self.root/self.room).write_bytes(source)
            doc=xml.read(self.page); person=doc.find("render/layer[@key='person']")
            if change=='position': person.set('x','1')
            elif change=='visibility': person.set('disabled','true')
            elif change=='order':
                doc.find('render').remove(person); doc.find('render').insert(0,person)
            else: Image.new('RGBA',(200,200),'#eeeeee').save(self.root/self.room)
            self.page.write_text(xml.serialize(doc))
            before=self.page.read_bytes()
            self.assertTrue(self.state()['lazura']['reason'],change)
            self.assertFalse(self.state()['jobs'][0]['source_matches'],change)
            self.assertEqual(self.pixels().getpixel((75,75))[0],self.pixels_before_wash(),change)
            response=self.client.patch(self.base,json=self.body(enabled=True))
            self.assertEqual(response.status_code,422,(change,response.text))
            self.assertEqual(self.page.read_bytes(),before)

    def test_replacement_keeps_old_file_and_uses_last_xml_binding(self):
        _,first=self.launch(); self.change(job=first['id']); self.change(enabled=True)
        old=self.state()['lazura']['image']; old_bytes=(self.root/old).read_bytes()
        _,second=self.launch(); state=self.change(job=second['id'])
        self.assertTrue(state['lazura']['enabled'])
        self.assertEqual(state['lazura']['job'],second['id'])
        self.assertTrue(state['lazura']['image'].endswith('/P1W1-02-layers.png'))
        self.assertEqual((self.root/old).read_bytes(),old_bytes)
        self.assertEqual(layers_lazura.nodes(xml.read(self.page),'P1W1')[0].get('disabled'),'true')

    def test_both_source_types_coexist_and_never_paint_over_the_other_source(self):
        old=self.source.relative_to(self.root).as_posix()
        target=self.root/'03_composition/foglar/001/P1W1.png'
        target.parent.mkdir(parents=True); self.source.rename(target); self.source=target
        self.page.write_text(self.page.read_text().replace(old,target.relative_to(self.root).as_posix()))
        _,layer_job=self.launch(); self.change(job=layer_job['id']); self.change(enabled=True)
        baseline=self.pixels().tobytes()
        response=self.client.patch('/page/1/window/1/render-source', json={
            'revision':self.state()['revision'], 'mode':'composition', 'image':target.relative_to(self.root).as_posix()})
        self.assertEqual(response.status_code,200,response.text)
        with patch.object(lazura.subprocess,'Popen',return_value=SimpleNamespace(pid=os.getpid(),wait=lambda:0)):
            response=self.client.post(self.base,json={'revision':self.state()['revision'],
                'sourceMode':'composition','component':'lazura-ai'})
        self.assertEqual(response.status_code,202,response.text)
        job=response.json()['job']; folder=lazura.job_folder(self.root,job['id'])
        write(folder/'result.json',{'result':self.generate_image(folder)})
        before=self.page.read_bytes()
        wrong=self.client.patch(self.base,json=self.body(job=job['id']))
        self.assertEqual(wrong.status_code,422,wrong.text)
        self.assertEqual(self.page.read_bytes(),before)
        response=self.client.patch(self.base,json={'revision':self.state()['revision'],
            'sourceMode':'composition','component':'lazura-ai','job':job['id'],'enabled':True})
        self.assertEqual(response.status_code,200,response.text)
        self.assertEqual(self.pixels().getpixel((75,75)),(180,180,180))
        doc=xml.read(self.page)
        washes=[n for n in doc.findall('render/layer') if n.get('lazuraSourceMode')]
        self.assertEqual({n.get('lazuraSourceMode') for n in washes},{'composition','layers'})
        self.assertTrue(all(n.get('disabled')=='false' for n in washes))
        self.assertEqual(len(self.state()['jobs']),2)
        self.assertEqual(len(self.client.get(self.base).json()['jobs']),2)
        self.change(enabled=True)
        self.assertEqual(self.pixels().tobytes(),baseline)

    def test_validation_conflicts_and_print_failure_preserve_page_and_proof(self):
        _,job=self.launch(); self.change(job=job['id'])
        before=self.page.read_bytes(); proof=(self.root/'06_print/page1.png').read_bytes()
        bad=self.body(enabled=True); bad['revision']='0'*64
        self.assertEqual(self.client.patch(self.base,json=bad).status_code,409)
        with patch.object(layers_lazura,'atomic_bytes',side_effect=OSError('disk full')):
            response=self.client.patch(self.base,json=self.body(enabled=True))
        self.assertEqual(response.status_code,500,response.text)
        self.assertEqual(self.page.read_bytes(),before)
        self.assertEqual((self.root/'06_print/page1.png').read_bytes(),proof)
        node=layers_lazura.nodes(xml.read(self.page),'P1W1')[-1]
        for update in ({'lazuraSourceMode':'other'},{'lazuraSourceHash':'bad'},
                       {'image':node.get('image').replace('-layers','-composition')}):
            doc=xml.parse(before); changed=layers_lazura.nodes(doc,'P1W1')[-1]; changed.attrib.update(update)
            with self.assertRaises(ValueError): xml.layer_object(changed)

    def test_both_device_views_have_the_same_local_control_and_reads_do_not_write(self):
        before=self.page.read_bytes()
        for profile in ('mac','iphone'):
            html=self.client.get(f'/{profile}/page/1/window/1/foglar').text
            self.assertIn('data-layers-lazura-url=',html)
            self.assertIn('data-layers-lazura-generate',html)
            self.assertNotIn('data-layers-lazura-python-generate',html)
            self.assertIn('>Vytvořit lazuru</button>',html)
            self.assertIn('data-layers-lazura-python-visible',html)
            self.assertLess(html.index('data-lazura-card="lazura-ai"'),html.index('class="window-stage"'))
            self.assertLess(html.index('data-lazura-card="lazura-python"'),html.index('class="window-stage"'))
            self.assertNotIn('data-layers-lazura-proof',html)
            other=self.client.get(f'/{profile}/page/1/window/1/storyboard').text
            self.assertNotIn('data-layers-lazura-generate',other)
        self.assertEqual(self.client.get('/assets/layers-lazura.js').status_code,200)
        self.assertTrue(self.state()['source_available'])
        self.assertEqual(before,self.page.read_bytes())
        self.assertFalse(lazura.directory(self.root).exists())

    def test_one_generation_produces_ai_and_python_with_independent_binding_and_visibility(self):
        folder, ai_job = self.launch()
        state = self.change(job=ai_job['id'], enabled=True)
        original_wash = wash_path(self.root, folder).read_bytes()
        usage = (self.root/'orchestrator/usage.json').read_bytes()
        self.assertTrue(state['python_source']['available'])
        ai_result = read(folder/'result.json')['result']
        python_job = ai_result['python_job']
        python_folder = lazura.job_folder(self.root, python_job)
        result = read(python_folder/'result.json')['result']
        self.assertEqual(result['source_mode'], 'layers')
        self.assertEqual(result['method'], 'gentle-alpha-smoothing-v1')
        # Reload discovers the local proposal; generation itself never writes XML.
        self.assertFalse(self.state()['python']['available'])
        self.assertTrue(any(j['id'] == python_job and j['component'] == 'lazura-python'
                            and j['source_matches'] for j in self.state()['jobs']))
        state = self.change(component='lazura-python', job=python_job, enabled=True)
        self.assertTrue(state['python']['enabled'])
        self.assertTrue(state['lazura']['enabled'])
        self.assertTrue(state['python']['image'].endswith('/P1W1-python-layers.png'))
        state = self.change(enabled=False)
        self.assertFalse(state['lazura']['enabled'])
        self.assertTrue(state['python']['enabled'])
        composition = self.client.get(self.base).json()
        self.assertFalse(next(c for c in composition['components'] if c['role']=='lazura-python')['available'])
        doc = xml.read(self.page)
        python = layers_lazura.nodes(doc, 'P1W1', 'lazura-python')[-1]
        self.assertEqual(python.get('lazuraSourceMode'), 'layers')
        self.assertEqual(python.get('lazuraSourceHash'), layers_hash(self.root, doc, 'P1W1'))
        frame = doc.find("render/layer[@key='frame']")
        self.assertLess(list(doc.find('render')).index(python), list(doc.find('render')).index(frame))
        self.assertEqual(wash_path(self.root, folder).read_bytes(), original_wash)
        self.assertEqual((self.root/'orchestrator/usage.json').read_bytes(), usage)
        Image.new('RGBA', (200,200), 'gray').save(self.root/self.room)
        self.assertFalse(self.state()['python_source']['available'])
        self.assertTrue(self.state()['python']['reason'])

    def test_ready_job_survives_reload_and_can_be_enabled_without_prior_import(self):
        _,job = self.launch()
        before = self.page.read_bytes()
        for profile in ('mac', 'iphone'):
            self.assertEqual(self.client.get(f'/{profile}/page/1/window/1/layers').status_code, 200)
            ready = next(j for j in self.state()['jobs'] if j['id']==job['id'])
            self.assertTrue(ready['source_matches'])
            self.assertFalse(ready['selected'])
        self.assertEqual(before, self.page.read_bytes())
        state = self.change(job=job['id'], enabled=True)
        self.assertTrue(state['lazura']['enabled'])
        self.assertTrue(next(j for j in state['jobs'] if j['id']==job['id'])['selected'])
        self.assertEqual(state['lazura']['job'], job['id'])

    def test_stale_composition_view_cannot_start_paid_generation_from_layers(self):
        before = self.page.read_bytes()
        with patch.object(lazura, 'start') as start:
            response = self.client.post(self.base, json={'revision':self.state()['revision'],
                'sourceMode':'composition', 'component':'lazura-ai'})
        self.assertEqual(response.status_code, 409, response.text)
        self.assertEqual(response.json()['error']['code'], 'source_changed')
        start.assert_not_called()
        self.assertEqual(before, self.page.read_bytes())


del LazuraTests
