"""The new recipe cannot upload finished art; metadata cannot change page paint/history."""
import copy
import io
import json
from pathlib import Path
import tempfile
import unittest
import xml.etree.ElementTree as ET
from unittest.mock import Mock,patch
from PIL import Image
import yaml
from starlette.testclient import TestClient
from render import xml,creation
from render.edit import render_signature
from orchestrator import creation_inputs as inputs
from orchestrator.object_style import ObjectStyleService
from orchestrator.service import PlanningService
from server.app import create_app


def recipe():
    return dict(version=1,kind='character',subject='daniel',state='authored',draft='Daniel sedí v tmavých kraťasech, pravá dlaň na levém stehně.',
                storyboard=dict(width=100,height=150,image='04_objects/daniel/storyboard/illustrated-pose.png',entities=[dict(id='daniel',kind='character',x=10,y=5,width=80,height=140,pose='seated',facing='left')]))

class CreationTests(unittest.TestCase):
    def setUp(self):
        self.tmp=self.enterContext(tempfile.TemporaryDirectory());self.root=Path(self.tmp)
        (self.root/'orchestrator').mkdir()
        self.config=dict(enabled=True,style='04_objects/tent/ink/tent_ink.png',avatars={'daniel':'04_objects/daniel/foglar/canon.png'})
        (self.root/inputs.POLICY).write_text(yaml.safe_dump(self.config))
        for path,color in [(self.config['style'],'red'),(self.config['avatars']['daniel'],'blue'),('04_objects/daniel/storyboard/P1W1-daniel.png','green'),('04_objects/daniel/storyboard/illustrated-pose.png','black')]:
            target=self.root/path;target.parent.mkdir(parents=True,exist_ok=True);Image.new('RGB',(100,150),color).save(target)
        target=self.root/'04_objects/daniel/daniel.yaml';target.write_text(yaml.safe_dump({'styles':{'storyboard':{'original':{'image':'04_objects/daniel/storyboard/P1W1-daniel.png'}}}}))
        self.path=self.root/'02_pages/page1.xml';self.path.parent.mkdir()
        self.doc=xml.parse('''<page id="page1" version="2" width="100" height="150" dpi="300"><story format="markdown">Scéna.</story><windows><window id="P1W1" version="1"><geometry type="rectangle" anchor="top_left"><position x="0" y="0"/><size width="100" height="150"/><clip x0="0" y0="0" x1="100" y1="150"/></geometry><scene/><generation output="/my-red-star/03_composition/foglar/001/P1W1.png"><composition><snapshot source="/my-red-star/03_composition/foglar/001/P1W1.png" sha256="aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa" unknown="true"/></composition></generation></window></windows><render><layer key="daniel" id="daniel" window="P1W1" image="04_objects/daniel/storyboard/P1W1-daniel.png" x="0" y="0" scale="1"/></render></page>''')
        creation.write(self.doc.find('render/layer'),recipe());whole=recipe();whole['kind']='composition';creation.write(self.doc.find('windows/window'),whole)
        self.path.write_text(xml.serialize(self.doc));self.before=self.path.read_bytes()

    def test_strict_geometry_and_metadata_round_trip(self):
        value=recipe();node=ET.Element('layer',key='x',id='x');creation.write(node,value)
        obj=xml.layer_object(node);parent=ET.Element('render');xml.write_layer(parent,{'key':'x','id':obj.id,'png':None,'disabled':False,'metadata':obj.metadata})
        self.assertEqual(creation.read(parent[0]),value)
        for field,bad in [('x',-1),('width',200),('x',float('nan'))]:
            broken=copy.deepcopy(value);broken['storyboard']['entities'][0][field]=bad
            with self.assertRaises(ValueError):creation.validate(broken)
        self.assertTrue(creation.png(value).startswith(b'\x89PNG'))
        self.assertIn('<svg',creation.svg(value))

    def test_bundle_drops_all_legacy_inputs_and_has_exact_reference_roles(self):
        raw=inputs.manifest(self.root,{'Creation':recipe(),'Objects':[{'Name':'petra','Source':'/my-red-star/03_composition/old.png'}],'References':['/my-red-star/old.png'],'Composition':['historical instructions']})
        self.assertNotIn('old.png',json.dumps(raw));self.assertNotIn('historical',json.dumps(raw))
        bundle=inputs.bundle(self.root,recipe())
        self.assertEqual([r.object_name for r in bundle['references']],['storyboard','style','avatar:daniel'])
        self.assertEqual(bundle['references'][1].local_path.read_bytes(),(self.root/self.config['style']).read_bytes())
        self.assertNotIn('old.png',bundle['prompt'])
        broken=recipe();broken['storyboard']['entities'][0]['id']='petra'
        with self.assertRaisesRegex(ValueError,'avatar'):inputs.bundle(self.root,broken)

    def test_geometry_alone_never_becomes_a_model_storyboard(self):
        value=recipe();value['storyboard'].pop('image')
        with patch('render.creation.png') as stick_renderer:
            with self.assertRaisesRegex(ValueError,'Chybí obrazový storyboard'):
                inputs.bundle(self.root,value)
            stick_renderer.assert_not_called()
        self.assertIn('zatím není vybraný',inputs.preview(self.root,value))
        self.assertNotIn('polyline',inputs.preview(self.root,value))

    def test_storyboard_attachment_preserves_selected_native_bytes(self):
        value=recipe();path=inputs.materialize(self.root,value)
        self.assertEqual((self.root/path).read_bytes(),(self.root/value['storyboard']['image']).read_bytes())
        self.assertIn('data:image/png;base64,',inputs.preview(self.root,value))
        value['storyboard']['image']='../outside.png'
        with self.assertRaises(ValueError):creation.validate(value)

    def test_creation_prompt_keeps_explicit_pixel_budget_and_print_requirement(self):
        from orchestrator.carousel_composition import prepare
        from orchestrator import pipeline
        _,_,_,entry=prepare(self.root.resolve(),1,1,
                            {'revision':__import__('hashlib').sha256(self.before).hexdigest(),'layers':[]},'foglar',pipeline.gen)
        text=pipeline.gen.build_prompt(entry,resolution={'output_px':[300,450],'achieved_ppi':900})
        self.assertIn('300 × 450 px',text)
        self.assertIn('900 PPI',text)
        self.assertIn('nikoli zvětšením menšího rastru',text)
        self.assertIn('200 × 300 px',pipeline.gen.build_prompt(entry))

    def test_pixel_export_uses_whole_layer_placement_not_avatar_or_storyboard_native_size(self):
        self.doc.find('render/layer').set('scale','.25')
        self.path.write_text(xml.serialize(self.doc))
        resolution=inputs.page_resolution(self.root,1,1,'daniel')
        self.assertEqual(resolution['output_px'],[50,75])
        exported=inputs.export(self.root,1,1,'daniel')
        record=json.loads(exported.read_text())
        self.assertEqual(record['raster_resolution'],resolution)
        self.assertIn('50 × 75 px',record['prompt'])
        self.assertIn('600 PPI',record['prompt'])
        self.assertEqual(inputs.page_resolution(self.root,1,1,'daniel',ppi=750)['output_px'],[75,113])
        with self.assertRaises(ValueError):inputs.page_resolution(self.root,1,1,'daniel',ppi=300)

    def test_storyboard_only_policy_rejects_finished_foglar_as_new_input(self):
        self.config['storyboard_source_style']='storyboard'
        (self.root/inputs.POLICY).write_text(yaml.safe_dump(self.config))
        value=recipe();value['storyboard']['image']=self.config['avatars']['daniel']
        with self.assertRaisesRegex(ValueError,'Hotový Foglar'):
            inputs.bundle(self.root,value)
        self.assertEqual(len(inputs.bundle(self.root,recipe())['references']),3)

    def test_disabled_history_neither_records_nor_accepts_reintroduced_snapshots(self):
        from render import composition_snapshot
        from render.edit import validate_page_change
        self.config['retain_composition_snapshots']=False
        (self.root/inputs.POLICY).write_text(yaml.safe_dump(self.config))
        panel=self.doc.find('windows/window');group=panel.find('generation/composition')
        group.remove(group.find('snapshot'))
        current=xml.serialize(self.doc).encode()
        self.assertIsNone(composition_snapshot.record(self.root,self.doc,'P1W1',self.root/'missing.png',{}))
        self.assertEqual(len(list(self.doc.iter('snapshot'))),0)
        validate_page_change(self.root,self.path,current,before=current)
        with self.assertRaisesRegex(ValueError,'Historie snapshotů'):
            validate_page_change(self.root,self.path,self.before,before=current)
        legacy=xml.parse(self.before).find('windows/window')
        self.assertIsNone(composition_snapshot.find(legacy,'/my-red-star/03_composition/foglar/001/P1W1.png',root=self.root))

    def test_authored_knee_ankle_geometry_survives_xml_and_drives_diagram(self):
        value=recipe();entity=value['storyboard']['entities'][0]
        entity['joints']={'hip_left':[45,75],'knee_left':[35,95],'ankle_left':[20,135],'toe_left':[12,140]}
        parent=ET.Element('layer');creation.write(parent,value)
        restored=creation.read(ET.fromstring(ET.tostring(parent)))
        self.assertEqual(restored,value)
        self.assertIn(('line',[(45,75),(35,95),(20,135),(12,140)]),creation.primitives(restored))
        svg=ET.fromstring(creation.svg(restored))
        self.assertTrue(any([tuple(map(float,p.split(','))) for p in n.get('points','').split()]==[(45,75),(35,95),(20,135),(12,140)] for n in svg.iter()))
        for bad in ([20,float('nan')],[-1,135],[101,135]):
            broken=copy.deepcopy(value);broken['storyboard']['entities'][0]['joints']['ankle_left']=bad
            with self.assertRaises(ValueError):creation.validate(broken)

    def test_object_dry_run_uses_storyboard_as_primary_never_finished_person_or_context(self):
        sdk=Mock();service=ObjectStyleService(self.root,{},sdk)
        result=service.convert('daniel',{'type':'storyboard','name':'P1W1-daniel.png','width_mm':10,'dry_run':True},creation=recipe(),context_image='03_composition/old.png')
        audit=self.root/result['audit'];request=json.loads((audit/'request.json').read_text())
        self.assertTrue(request['source'].endswith('/storyboard.png'))
        self.assertEqual(request['recipe'],'draft-storyboard-v1')
        self.assertEqual(len(request['references']),2)
        self.assertEqual([r['role'] for r in request['references']],['style','avatar:daniel'])
        self.assertNotEqual((audit/'source.png').read_bytes(),(self.root/'04_objects/daniel/storyboard/P1W1-daniel.png').read_bytes())
        self.assertNotIn('binding source',(audit/'prompt.txt').read_text());sdk.assert_not_called()
        self.assertIn(f"{request['output_px'][0]} × {request['output_px'][1]} px",(audit/'prompt.txt').read_text())
        self.assertIn('600 PPI',(audit/'prompt.txt').read_text())

    def test_http_edit_preserves_paint_and_raw_history_and_rejects_stale_revision(self):
        service=PlanningService(self.root,{})
        with TestClient(create_app(self.root,{},service=service),base_url='http://127.0.0.1:8770') as client:
            base='/page/1/window/1/creation';response=client.get(base+'?key=daniel');self.assertEqual(response.status_code,200,response.text)
            data=response.json();data['creation']['draft']='Daniel sedí; obě ruce patří jeho pažím.'
            data['creation']['storyboard']['entities'][0]['joints']={'knee_left':[35,95],'ankle_left':[20,135]}
            with patch('orchestrator.asset_storage.synchronize') as storage:
                result=client.put(base+'?key=daniel',json=data)
                storage.assert_not_called()
            self.assertEqual(result.status_code,200,result.text)
            self.assertEqual(result.json()['creation']['storyboard']['entities'][0]['joints'],data['creation']['storyboard']['entities'][0]['joints'])
            after=self.path.read_bytes();self.assertEqual(render_signature(xml.parse(self.before)),render_signature(xml.parse(after)))
            import re
            pattern=rb'<snapshot\b[^>]*?(?:/>|>.*?</snapshot>)'
            self.assertEqual(re.findall(pattern,self.before,re.S),re.findall(pattern,after,re.S))
            self.assertEqual(client.put(base+'?key=daniel',json=data).status_code,409)
            preview=client.post(base+'/preview',json=recipe());self.assertEqual(preview.status_code,200,preview.text);self.assertIn('<svg',preview.text)
            attached=client.get(base+'/inputs?key=daniel');self.assertEqual(attached.status_code,200,attached.text);self.assertEqual(len(attached.json()['references']),3)
            self.assertEqual(client.get('/assets/creation.js').status_code,200)

    def test_composition_path_ignores_finished_carousel_and_freezes_actual_recipe(self):
        from orchestrator.carousel_composition import prepare
        from orchestrator import pipeline
        root=self.root.resolve()
        _,_,_,entry=prepare(root,1,1,{'revision':__import__('hashlib').sha256(self.before).hexdigest(),
                                    'layers':[{'key':'old-finished-scene','image':'03_composition/old.png'}]},'foglar',pipeline.gen)
        self.assertEqual([r.object_name for r in entry.references][0],'podklad-1')
        self.assertTrue(entry.references[0].manifest_path.endswith('/storyboard.png'))
        self.assertEqual(len(entry.references),3)
        self.assertIsNone(entry.scene_context)
        self.assertIn('Creation',entry.composition_inputs)
        from render import composition_snapshot
        holder=ET.Element('composition')
        composition_snapshot.write(holder,'P1W1',{'Source':'/my-red-star/'+entry.output_path.relative_to(root).as_posix(),
                                                'Sha256':'b'*64,'Entry':entry.composition_inputs})
        self.assertEqual(composition_snapshot.read(holder[0],'P1W1')['Entry']['Creation'],entry.raw['Creation'])
        self.assertNotIn('old.png',json.dumps(entry.raw))

    def test_decomposition_dry_run_uses_separate_recipe_not_old_png(self):
        from orchestrator import pipeline,decomposition
        from types import SimpleNamespace
        root=self.root.resolve();old=root/'03_composition/foglar/001/P1W1.png';old.parent.mkdir(parents=True);Image.new('RGB',(100,150),'orange').save(old)
        with patch.object(pipeline.gen,'ROOT',root):
            _,_,entry=decomposition.prepare(root,1,1)
            self.assertEqual(set(entry.creation),{'daniel'})
            self.assertTrue(entry.raw['Decomposition']['Layers'][0]['Output'].endswith('/p1w1-daniel.png'))
            with patch.object(pipeline.gen,'import_openai_client') as provider:
                run=pipeline.decompose(SimpleNamespace(dry_run=True,overwrite=False),prepared_entry=entry)
                provider.assert_not_called()
            request=json.loads((run/'request.json').read_text())
            self.assertEqual(request['recipe'],'draft-storyboard-v1')
            self.assertEqual(len(request['actual_inputs']['daniel']),3)
            self.assertFalse((run/'attachment.png').exists())
            self.assertFalse((run/'composition.png').exists())
            self.assertNotIn(str(old),json.dumps(request['actual_inputs']))
            old.unlink()
            _,_,without_previous=decomposition.prepare(root,1,1)
            self.assertIsNone(without_previous.source_sha256)
            with patch.object(pipeline.gen,'import_openai_client') as provider:
                pipeline.decompose(SimpleNamespace(dry_run=True,overwrite=False),prepared_entry=without_previous)
                provider.assert_not_called()

    def test_selected_object_uses_layer_recipe_and_own_canvas(self):
        from orchestrator import pipeline
        with patch.object(pipeline.gen,'ROOT',self.root.resolve()),patch.dict('os.environ',{'OPENAI_PAGE':'1','OPENAI_WINDOW':'1','OPENAI_OBJECT':'daniel','OPENAI_OBJECT_OUTPUT':'04_objects/daniel/foglar/P1W1-daniel-03.png'}):
            entry=pipeline.selected_object_entry()
        self.assertEqual(entry.raw['Creation']['kind'],'character')
        self.assertEqual([o.name for o in entry.objects],['daniel'])
        self.assertEqual([entry.width,entry.height],[100,150])
        self.assertTrue(entry.references[0].manifest_path.endswith('/storyboard.png'))
        self.assertNotIn('P1W1-daniel.png',[r.local_path.name for r in entry.references])

    def test_appended_snapshot_preserves_existing_raw(self):
        import re
        doc=xml.parse(self.before);group=doc.find('.//composition')
        ET.SubElement(group,'snapshot',source='/my-red-star/03_composition/foglar/001/new.png',sha256='b'*64,unknown='true')
        proposed=xml.serialize_preserving_snapshots(doc,self.before,allow_new=True)
        pattern=r'<snapshot\b[^>]*?(?:/>|>.*?</snapshot>)'
        self.assertEqual(re.findall(pattern,self.before.decode(),re.S)[0],re.findall(pattern,proposed,re.S)[0])

    def test_raw_history_change_is_rejected(self):
        changed=xml.parse(self.before);changed.find('.//snapshot').set('sha256','b'*64)
        with self.assertRaises(ValueError):xml.serialize_preserving_snapshots(changed,self.before)

if __name__=='__main__':unittest.main()
