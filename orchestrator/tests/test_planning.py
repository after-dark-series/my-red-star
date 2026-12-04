"""Observable planning behavior with a fake Responses transport; no paid requests."""
import copy
import json
from pathlib import Path
import shutil
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch
import xml.etree.ElementTree as ET
from PIL import Image
import yaml

from orchestrator import planning as p
from render import xml

FRAME='04_objects/frames/storyboard/rectangle.png'
PLAN=f'''<plan><windows><window id="P1W1" version="1">
<geometry type="H" anchor="top_left"><position x="10" y="10"/><size width="180" height="180"/><clip x0="10" y0="10" x1="190" y1="190"/></geometry>
<camera view="front"/><scene><object id="Astrid"><box x="0" y="0" width="100" height="170"/><description>Astrid waits.</description><orientation head="toward water"/><contacts/></object></scene>
<generation output="/my-red-star/03_composition/storyboard/001/P1W1.png"><composition><instruction>Astrid on the shore.</instruction></composition><decomposition canvas="composition" background="#00FF00"><layer id="astrid" output="/my-red-star/04_objects/astrid/storyboard/P1W1-astrid.png"><member ref="Astrid"/><instruction>Only Astrid.</instruction></layer></decomposition></generation>
</window></windows><render><layer key="frame" id="P1W1-frame" window="P1W1" image="{FRAME}" x="0" y="0"/></render></plan>'''
SPLIT='<pages><page number="1"><story>První věta.</story></page><page number="2"><story>Druhá věta.</story></page></pages>'

class PlanningTests(unittest.TestCase):
    def test_new_plan_uses_one_description_and_technical_members_without_separate_camera_or_extraction_plan(self):
        plan=xml.parse(PLAN);window=plan.find('windows/window')
        from render.scene_description import simplify
        simplify(window,'Zepředu v celku. Astrid stojí na břehu a dívá se k vodě.')
        path=self.page();self.respond(xml.serialize(plan));result=self.run_stage('windows')
        self.assertEqual(result['status'],'generated')
        actual=xml.read(path).find('windows/window')
        self.assertEqual(actual.findtext('description'),'Zepředu v celku. Astrid stojí na břehu a dívá se k vodě.')
        self.assertEqual(len(actual.findall('.//description')),1)
        self.assertEqual(actual.find('scene/object').attrib,{'id':'astrid'})
        self.assertIsNone(actual.find('camera'));self.assertIsNone(actual.find('generation/decomposition'))
        self.factory.reset_mock();self.assertEqual(self.run_stage('windows')['status'],'skipped')
        self.factory.assert_not_called()

    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);self.root=Path(tmp.name).resolve()
        (self.root/'01_chapters').mkdir();(self.root/'02_pages').mkdir()
        self.chapter=self.root/'01_chapters/chapter1.md';self.chapter.write_text('První věta.\nDruhá věta.')
        self.env={'ORCHESTRATOR_CHAPTER':'chapter1.md','ORCHESTRATOR_PAGE':'1','ORCHESTRATOR_MODEL':'test-model','OPENAI_API_KEY':'secret-sentinel'}
        path=self.root/FRAME;path.parent.mkdir(parents=True);Image.new('RGBA',(200,200)).save(path)
        (self.root/'04_objects/frames/frames.yaml').write_text(yaml.safe_dump({'styles':{'storyboard':{'rectangle':{'image':FRAME,'native_size':[200,200],'insets':[10,10,10,10]}}}}))
        self.client=Mock();self.factory=Mock(return_value=self.client)
        self.respond(SPLIT)

    def respond(self, text, status='completed'):
        self.client.responses.create.return_value=SimpleNamespace(output_text=text,status=status,output=[])

    def run_stage(self, kind, **env):
        return p.run(kind,self.root,{**self.env,**env},self.factory)

    def page(self, body='První věta.'):
        path=self.root/'02_pages/page1.xml'
        node=ET.Element('page',id='page1',version='2',width='200',height='200',dpi='300')
        ET.SubElement(node,'story',format='markdown').text=body
        ET.SubElement(node,'windows',status='planned');ET.SubElement(node,'render')
        path.write_text(xml.serialize(node));return path

    def test_split_exact_text_and_repeat_skips_without_client_or_credentials(self):
        result=self.run_stage('pages');self.assertEqual(result['status'],'generated')
        before={p:p.read_bytes() for p in (self.root/'02_pages').glob('*.xml')}
        self.factory.assert_called_once();self.factory.reset_mock()
        result=self.run_stage('pages',OPENAI_API_KEY='',ORCHESTRATOR_MODEL='')
        self.assertEqual(result['status'],'skipped');self.factory.assert_not_called()
        usage=json.loads((self.root/'orchestrator/usage.json').read_text())
        self.assertEqual(sum(m['calls'] for m in usage['months'].values()),1)
        self.assertEqual(before,{p:p.read_bytes() for p in before})
        for path in before:
            page=xml.read(path);self.assertEqual(len(page.find('windows')),0);self.assertEqual(len(page.find('render')),0)
            self.assertEqual(page.find('story').get('status'),'generated')
        for audit in (self.root/'cache/orchestrator').rglob('*.json'):
            self.assertNotIn('secret-sentinel',audit.read_text())

    def test_bad_split_never_partially_writes(self):
        for response in (SPLIT.replace('Druhá','Jiná'),SPLIT.replace('number="2"','number="3"'),SPLIT.replace('</story>','<script/></story>',1),'<pages><page>', '<!DOCTYPE pages><pages/>'):
            with self.subTest(response=response):
                self.respond(response)
                with self.assertRaises((ValueError,ET.ParseError)):self.run_stage('pages')
                self.assertEqual(list((self.root/'02_pages').iterdir()),[])

    def test_window_planner_cannot_invent_composition_creation_history(self):
        path=self.page();before=path.read_bytes()
        plan=xml.parse(PLAN)
        ET.SubElement(plan.find('windows/window/generation/composition'), 'snapshot',
                      source='/my-red-star/03_composition/storyboard/001/P1W1.png',
                      sha256='0'*64,unknown='true')
        self.respond(xml.serialize(plan))
        with self.assertRaisesRegex(ValueError,'Snapshot'):
            self.run_stage('windows')
        self.assertEqual(path.read_bytes(),before)

    def test_collision_stale_and_downstream_guard_precede_api(self):
        self.page();before=(self.root/'02_pages/page1.xml').read_bytes()
        with self.assertRaisesRegex(ValueError,'already belongs'):self.run_stage('pages')
        self.factory.assert_not_called();self.assertEqual(before,(self.root/'02_pages/page1.xml').read_bytes())
        (self.root/'02_pages/page1.xml').unlink();self.run_stage('pages');self.factory.reset_mock()
        self.chapter.write_text('New text.')
        with self.assertRaisesRegex(ValueError,'stale or partial'):self.run_stage('pages')
        self.factory.assert_not_called()
        path=self.root/'02_pages/page1.xml';page=xml.read(path);page.find('windows').append(xml.parse('<window id="P1W1" version="1"/>'));path.write_text(xml.serialize(page))
        with self.assertRaisesRegex(ValueError,'existing windows'):self.run_stage('pages',ORCHESTRATOR_FORCE='true')
        self.factory.assert_not_called()

    def test_force_repartitions_only_owned_text_pages(self):
        self.run_stage('pages')
        path=self.root/'02_pages/page1.xml';page=xml.read(path);page.set('width','1200');ET.SubElement(page,'notes').text='Keep my note';path.write_text(xml.serialize(page))
        self.respond('<pages><page number="1"><story>První věta. Druhá věta.</story></page></pages>')
        self.run_stage('pages',ORCHESTRATOR_FORCE='true')
        self.assertFalse((self.root/'02_pages/page2.xml').exists())
        self.assertEqual(xml.read(path).get('width'),'1200');self.assertEqual(xml.read(path).find('notes').text,'Keep my note')
        self.assertEqual(xml.read(self.root/'02_pages/page1.xml').find('story').get('parts'),'1')

    def test_spread_sequence_and_next_chapter_number(self):
        self.respond('<pages><page number="2" throughPage="3"><story>První věta.</story></page><page number="4"><story>Druhá věta.</story></page></pages>')
        self.run_stage('pages',ORCHESTRATOR_START_PAGE='2')
        self.assertEqual(xml.read(self.root/'02_pages/page2.xml').get('width'),'3496')
        self.factory.reset_mock();self.run_stage('pages',ORCHESTRATOR_START_PAGE='2');self.factory.assert_not_called()

    def test_windows_create_valid_frames_and_description_then_skip(self):
        path=self.page();self.respond(PLAN);self.run_stage('windows')
        page=xml.read(path);self.assertEqual(page.find('story').text,'První věta.')
        self.assertEqual(page.find('windows').get('status'),'generated')
        self.assertEqual(page.find('./windows/window/generation/composition').get('status'),'planned')
        _,_,layers=xml.page_documents(self.root,path);self.assertEqual(len(layers),2)
        self.assertTrue(layers[0]['object'].description_enabled)
        self.assertEqual(layers[1]['object'].png_path,FRAME)
        self.factory.reset_mock();self.run_stage('windows');self.factory.assert_not_called()
        usage=json.loads((self.root/'orchestrator/usage.json').read_text())
        self.assertEqual(sum(m['calls'] for m in usage['months'].values()),1)
        page.find('story').text='Changed';path.write_text(xml.serialize(page))
        with self.assertRaisesRegex(ValueError,'stale'):self.run_stage('windows')
        self.factory.assert_not_called()

    def test_complete_legacy_plans_adopt_status_without_api(self):
        path=self.page();self.respond(PLAN);self.run_stage('windows')
        page=xml.read(path);page.find('windows').attrib.clear();path.write_text(xml.serialize(page))
        self.factory.reset_mock();self.run_stage('windows');self.factory.assert_not_called()
        self.assertEqual(xml.read(path).find('windows').get('status'),'generated')

    def test_partial_legacy_windows_are_not_marked_complete(self):
        path=self.page();page=xml.read(path);page.find('windows').append(xml.parse('<window id="P1W1" version="1"><scene><object id="Astrid"/></scene></window>'));path.write_text(xml.serialize(page))
        before=path.read_bytes()
        with self.assertRaisesRegex(ValueError,'partial'):self.run_stage('windows')
        self.factory.assert_not_called();self.assertEqual(path.read_bytes(),before)

    def test_invalid_windows_never_change_story_or_layers(self):
        path=self.page();before=path.read_bytes()
        for response in (PLAN.replace('x1="190"','x1="189"'), PLAN.replace(FRAME,'04_objects/frames/storyboard/missing.png'), PLAN.replace('ref="Astrid"','ref="Nobody"'), PLAN.replace('P1W1.png','P2W1.png'), PLAN.replace('head="toward water"','evil="yes"'),PLAN.replace('<camera view="front"/>',''),PLAN.replace('x="0" y="0"/></render>','x="-10" y="0"/></render>')):
            with self.subTest(response=response):
                self.respond(response)
                with self.assertRaises((ValueError,p.gen.AppError)):self.run_stage('windows')
                self.assertEqual(path.read_bytes(),before)

    def test_conflict_during_api_preserves_concurrent_edit(self):
        path=self.page()
        def create(**kwargs):
            path.write_text(path.read_text().replace('První věta.','Concurrent edit.'))
            return SimpleNamespace(output_text=PLAN,status='completed',output=[])
        self.client.responses.create.side_effect=create
        with self.assertRaisesRegex(ValueError,'changed during'):self.run_stage('windows')
        self.assertIn('Concurrent edit.',path.read_text());self.assertEqual(len(xml.read(path).find('windows')),0)

    def test_dry_run_and_incomplete_response_no_writes(self):
        self.run_stage('pages',ORCHESTRATOR_DRY_RUN='true',OPENAI_API_KEY='',ORCHESTRATOR_MODEL='')
        self.factory.assert_not_called();self.assertEqual(list((self.root/'02_pages').iterdir()),[])
        self.assertFalse((self.root/'orchestrator/usage.json').exists())
        self.respond(SPLIT,status='incomplete')
        with self.assertRaisesRegex(ValueError,'incomplete'):self.run_stage('pages')
        self.assertEqual(list((self.root/'02_pages').iterdir()),[])

    def test_batch_install_failure_rolls_back(self):
        real_atomic=p.atomic
        def fail(path,data):
            if path==self.root/'02_pages/page2.xml':raise OSError('disk error')
            real_atomic(path,data)
        with patch.object(p,'atomic',side_effect=fail):
            with self.assertRaises(OSError):self.run_stage('pages')
        self.assertEqual(list((self.root/'02_pages').iterdir()),[])

    def test_lock_and_path_traversal_prevent_api(self):
        with p.locked(self.root):
            with self.assertRaisesRegex(ValueError,'Another planning'):self.run_stage('pages')
        with self.assertRaises(ValueError):self.run_stage('pages',ORCHESTRATOR_CHAPTER='../chapter1.md')
        self.factory.assert_not_called()

    def test_empty_template_receives_only_story_and_preserves_canvas_notes(self):
        path=self.page('');page=xml.read(path);ET.SubElement(page,'notes').text='Keep this plan';page.find('windows').append(xml.parse('<window id="P1W1" version="1"/>'));path.write_text(xml.serialize(page))
        self.run_stage('pages')
        actual=xml.read(path)
        self.assertEqual(actual.get('width'),'200');self.assertEqual(actual.find('notes').text,'Keep this plan')
        self.assertEqual(len(actual.find('windows')),1);self.assertEqual(actual.find('story').text,'První věta.')

    def test_marked_complete_but_broken_plan_is_not_skipped(self):
        path=self.page();self.respond(PLAN);self.run_stage('windows')
        page=xml.read(path);page.find('./windows/window/generation/composition').clear();path.write_text(xml.serialize(page))
        self.factory.reset_mock()
        with self.assertRaisesRegex(ValueError,'partial'):self.run_stage('windows')
        self.factory.assert_not_called()


    def test_new_window_ids_are_lowercase_with_all_structured_references(self):
        plan = xml.parse(PLAN)
        window = plan.find('windows/window')
        scene = window.find('scene'); astrid = scene.find('object')
        bed = copy.deepcopy(astrid); bed.set('id', 'Bed');scene.append(bed)
        ET.SubElement(astrid, 'gaze', target='Bed')
        ET.SubElement(astrid.find('contacts'), 'contact', part='hand', target='Bed', targetPart='edge', type='touching')
        ET.SubElement(window.find('generation/decomposition/layer'), 'member', ref='Bed')
        path = self.page();self.respond(ET.tostring(plan, encoding='unicode'))
        # Exercise the same create-only path used by HTTP POST /page/{page}/windows.
        p.run('windows', self.root, self.env, self.factory, create_only=True)
        page = xml.read(path);window = page.find('windows/window')
        self.assertEqual([o.get('id') for o in window.findall('scene/object')], ['astrid', 'bed'])
        self.assertEqual(window.find('scene/object/gaze').get('target'), 'bed')
        self.assertEqual(window.find('scene/object/contacts/contact').get('target'), 'bed')
        self.assertEqual([m.get('ref') for m in window.findall('generation/decomposition/layer/member')], ['astrid', 'bed'])
        self.assertEqual(window.find('scene/object/description').text, 'Astrid waits.')
        self.assertEqual(window.get('id'), 'P1W1')
        self.assertEqual(window.find('generation').get('output'), '/my-red-star/03_composition/storyboard/001/P1W1.png')

    def test_lowercase_collision_and_invalid_slug_never_publish_xml(self):
        path = self.page();before = path.read_bytes()
        for identifier in ('astrid', 'Bedroom Wall'):
            plan = xml.parse(PLAN); scene = plan.find('windows/window/scene')
            duplicate = copy.deepcopy(scene.find('object'));duplicate.set('id', identifier);scene.append(duplicate)
            self.respond(ET.tostring(plan, encoding='unicode'))
            with self.assertRaisesRegex(ValueError, 'collide|slug'):
                self.run_stage('windows')
            self.assertEqual(path.read_bytes(), before)

    def test_existing_mixed_case_ids_are_not_migrated_when_skipped(self):
        path=self.page();self.respond(PLAN);self.run_stage('windows')
        page = xml.read(path)
        page.find('windows/window/scene/object').set('id', 'Astrid')
        page.find('windows/window/generation/decomposition/layer/member').set('ref', 'Astrid')
        path.write_text(xml.serialize(page))
        before=path.read_bytes();self.factory.reset_mock()
        self.run_stage('windows')
        self.assertEqual(path.read_bytes(), before);self.factory.assert_not_called()
