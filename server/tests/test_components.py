"""Independent component generation and persistent XML paint/visibility semantics."""
import io
import json
import os
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from PIL import Image
from render import xml
from orchestrator import lazura, lazura_python, composition_components as components
from orchestrator.composition_jobs import write
from orchestrator.lazura_store import write as write_wash, read as read_wash, wash_path
from server.tests.test_lazura import LazuraTests


class ComponentTests(unittest.TestCase):
    fixture = LazuraTests.setUp
    launch = LazuraTests.launch
    generate = LazuraTests.generate

    def setUp(self):
        self.fixture()
        new = self.root/'03_composition/foglar/001/P1W1.png'
        new.parent.mkdir(parents=True); self.source.rename(new); self.source = new
        self.page.write_text(self.page.read_text().replace('/storyboard/001/P1W1.png','/foglar/001/P1W1.png')
            .replace('<render/>','<render><layer key="drawing" id="drawing" window="P1W1" image="03_composition/foglar/001/P1W1.png" x="0" y="0" scale="1"/></render>'))
        self.body = {'revision':lazura.revision(self.page.read_bytes()), 'image':new.relative_to(self.root).as_posix(), 'pythonMethod':'xml-plan'}
        self.original = self.page.read_bytes(),new.read_bytes()
        self.base = '/page/1/window/1/composition/components'

    def state(self):
        response = self.client.get(self.base)
        self.assertEqual(response.status_code,200,response.text)
        return response.json()

    def change(self,role,**fields):
        response = self.client.patch(self.base,json={'revision':self.state()['revision'],'component':role,**fields})
        self.assertEqual(response.status_code,200,response.text)
        return response.json()

    def ai(self):
        folder = self.launch(); result = self.generate(folder)
        write_wash(folder/'result.json',{'result':result})
        job = read_wash(folder/'job.json'); job['component_mode'] = True; write_wash(folder/'job.json',job)
        self.change('lazura-ai',job=job['id'])
        return folder,job

    def image(self,view='composite'):
        response = self.client.get(self.base+'/preview',params={'view':view,'format':'png','max_size':100})
        self.assertEqual(response.status_code,200,response.text[:150] if response.status_code!=200 else '')
        return Image.open(io.BytesIO(response.content)).convert('RGB')

    def test_reads_are_unchanged_and_visibility_is_xml_with_independent_solo_preview(self):
        state = self.state()
        self.assertEqual([(c['role'],c['available'],c['enabled']) for c in state['components']],
                         [('foglar',True,True),('lazura-ai',False,False),('lazura-python',False,False)])
        self.assertEqual(self.page.read_bytes(),self.original[0])
        solo = self.image('foglar').tobytes()
        self.change('foglar',enabled=False)
        self.assertEqual(self.image('composite').getpixel((50,50)),(255,255,255))
        self.assertEqual(self.image('foglar').tobytes(),solo)
        doc = xml.read(self.page)
        self.assertEqual(doc.find('windows/window').get('renderMode'),'composition')
        self.assertEqual(doc.find("render/layer[@key='drawing']").get('disabled'),'true')
        self.assertEqual(doc.findtext('story'),xml.parse(self.original[0]).findtext('story'))

    def test_foglar_button_is_fixed_and_does_not_generate_either_wash(self):
        service = Mock(root=self.root,image_env=self.env,env=self.env)
        service.create_composition.return_value = {'status':'accepted','job':{'id':'a'*32}}
        with patch.object(lazura,'start',side_effect=AssertionError('No wash while drawing')), patch.object(lazura_python,'run',side_effect=AssertionError('No Python while drawing')):
            result = components.generate(service,1,1,{'revision':self.state()['revision'],'component':'foglar'})
        self.assertEqual(result['status'],'accepted')
        body = service.create_composition.call_args.args[2]
        self.assertEqual(body['style'],'foglar')
        self.assertTrue(body['component_mode'])
        self.assertTrue(body['async'])

    def test_ai_and_python_each_have_one_current_version_and_independent_switches(self):
        folder,job = self.ai()
        self.assertTrue(self.state()['python_plan']['available'])
        current = self.change('lazura-ai',enabled=True)
        self.assertEqual([c['enabled'] for c in current['components']],[True,True,False])
        ai_pixel = self.image().getpixel((25,25))[0]
        self.assertEqual(ai_pixel,180)
        self.assertEqual(self.image().getpixel((50,50))[0],0)
        usage = (self.root/'orchestrator/usage.json').read_bytes()
        with patch.object(lazura_python,'openai_request',side_effect=AssertionError('Python cannot call AI')):
            response = self.client.post(self.base,json={'revision':current['revision'],'component':'lazura-python'})
        self.assertEqual(response.status_code,201,response.text)
        python_id = response.json()['job']['id']
        self.change('lazura-python',job=python_id)
        both = self.change('lazura-python',enabled=True)
        self.assertEqual([c['enabled'] for c in both['components']],[True,True,True])
        self.assertLess(self.image().getpixel((25,25))[0],ai_pixel)
        only_python = self.change('lazura-ai',enabled=False)
        self.assertEqual([c['enabled'] for c in only_python['components']],[True,False,True])
        self.assertEqual((self.root/'orchestrator/usage.json').read_bytes(),usage)
        self.assertEqual(self.source.read_bytes(),self.original[1])
        self.assertTrue(wash_path(self.root,folder).exists())
        self.assertTrue(self.state()['components'][1]['image'].endswith('/P1W1-composition.png'))
        self.assertTrue(self.state()['components'][2]['image'].endswith('/P1W1-python-composition.png'))
        doc = xml.read(self.page)
        self.assertEqual(len(components.nodes(doc,'P1W1','foglar')),1)
        self.assertEqual(len(components.nodes(doc,'P1W1','lazura-ai')),1)
        self.assertEqual(len(components.nodes(doc,'P1W1','lazura-python')),1)
        order = [n.get('compositionRole') for n in doc.findall('render/layer') if n.get('compositionRole')]
        self.assertEqual(order,['lazura-ai','lazura-python','foglar'])
        self.assertFalse(self.state()['jobs'][0]['selected'] is False)

    def test_one_ai_request_produces_both_composition_proposals_without_browser_followup(self):
        before = self.page.read_bytes()
        with patch.object(lazura.subprocess,'Popen',return_value=SimpleNamespace(pid=os.getpid(),wait=lambda:0)):
            response = self.client.post(self.base,json={'revision':self.state()['revision'],'component':'lazura-ai'})
        self.assertEqual(response.status_code,202,response.text)
        job = response.json()['job']
        folder = lazura.job_folder(self.root,job['id'])
        result = self.generate(folder)
        self.assertIn('python_job',result)
        # No half-finished Python proposal can be imported before its AI parent.
        self.assertEqual([j['component'] for j in self.state()['jobs']],['lazura-ai'])
        write_wash(folder/'result.json',{'result':result})
        jobs = self.state()['jobs']
        self.assertEqual({j['component'] for j in jobs},{'lazura-ai','lazura-python'})
        self.assertTrue(all(j['status']=='ready' for j in jobs))
        self.assertEqual(self.page.read_bytes(),before)
        usage = (self.root/'orchestrator/usage.json').read_bytes()
        self.change('lazura-ai',job=job['id'],enabled=True)
        state = self.change('lazura-python',job=result['python_job'],enabled=False)
        self.assertEqual([c['available'] for c in state['components']],[True,True,True])
        state = self.change('lazura-ai',enabled=False)
        state = self.change('lazura-python',enabled=True)
        self.assertEqual([c['enabled'] for c in state['components']],[True,False,True])
        self.assertEqual((self.root/'orchestrator/usage.json').read_bytes(),usage)

    def test_modified_source_and_stale_revision_fail_before_publishing(self):
        self.ai(); before = self.page.read_bytes()
        response = self.client.patch(self.base,json={'revision':'0'*64,'component':'foglar','enabled':False})
        self.assertEqual(response.status_code,409)
        Image.new('RGB',(100,100),'gray').save(self.source)
        self.assertTrue(self.state()['components'][1]['reason'])
        response = self.client.patch(self.base,json={'revision':self.state()['revision'],'component':'lazura-ai','enabled':True})
        self.assertEqual(response.status_code,422,response.text)
        self.assertEqual(self.page.read_bytes(),before)

    def test_new_wash_replaces_only_current_wash_and_preserves_archive_and_visibility(self):
        first,old_job = self.ai()
        self.change('lazura-ai',enabled=True)
        old_image = self.state()['components'][1]['image']
        old_bytes = (self.root/old_image).read_bytes()
        self.body['revision'] = self.state()['revision']
        second = self.launch(); result = self.generate(second)
        write_wash(second/'result.json',{'result':result})
        job = read_wash(second/'job.json'); job['component_mode']=True; write_wash(second/'job.json',job)
        state = self.change('lazura-ai',job=job['id'])
        self.assertTrue(state['components'][1]['enabled'])
        self.assertEqual(state['components'][1]['job'],job['id'])
        self.assertNotEqual(state['components'][1]['image'],old_image)
        self.assertEqual((self.root/old_image).read_bytes(),old_bytes)
        self.assertEqual(len(components.nodes(xml.read(self.page),'P1W1','lazura-ai')),1)

    def test_print_write_failure_rolls_back_xml_and_keeps_existing_print(self):
        self.change('foglar',enabled=False)
        before = self.page.read_bytes(); print_path=self.root/'06_print/page1.png'; proof=print_path.read_bytes()
        original=components.atomic_bytes
        def fail_print(path,data):
            if path.resolve() == print_path.resolve():
                raise OSError('print unavailable')
            return original(path,data)
        with patch.object(components,'atomic_bytes',side_effect=fail_print):
            response=self.client.patch(self.base,json={'revision':self.state()['revision'],'component':'foglar','enabled':True})
        self.assertEqual(response.status_code,500)
        self.assertEqual(self.page.read_bytes(),before)
        self.assertEqual(print_path.read_bytes(),proof)

    def test_new_foglar_invalidates_old_wash_and_hidden_selection_allows_new_generation(self):
        self.ai(); self.change('lazura-ai',enabled=True)
        target=self.source.with_name('P1W1-02.png'); Image.new('RGB',(200,200),'white').save(target)
        relative=target.relative_to(self.root).as_posix()
        doc=xml.read(self.page)
        xml.write_layer(doc.find('render'),{'key':'new-drawing','id':'new-drawing','png':relative,'disabled':True,
            'metadata':{'position':[0,0],'anchor':'top_left','scale':.5,'native_size':[200,200]}}).set('window','P1W1')
        self.page.write_text(xml.serialize(doc))
        job_id='b'*32; folder=self.root/'cache/composition-jobs'/job_id; folder.mkdir(parents=True)
        write(folder/'job.json',{'id':job_id,'page':1,'window':1,'style':'foglar','created':'2099-01-01T00:00:00Z',
            'previous':self.body['image'],'component_mode':True})
        write(folder/'result.json',{'result':{'output':relative}})
        state=self.change('foglar',job=job_id,enabled=False)
        self.assertFalse(state['components'][0]['enabled'])
        self.assertFalse(state['components'][1]['enabled'])
        self.assertTrue(state['components'][1]['reason'])
        self.assertFalse(state['python_plan']['available'])
        self.assertFalse(state['python_source']['available'])
        self.assertEqual(json.loads((folder/'job.json').read_text())['decision'],'component-selected')
        with patch('orchestrator.composition_jobs.subprocess.Popen',return_value=SimpleNamespace(pid=os.getpid(),wait=lambda:0)):
            response=self.client.post(self.base,json={'revision':state['revision'],'component':'foglar'})
        self.assertEqual(response.status_code,202,response.text)
        self.assertNotEqual(response.json()['job']['id'],job_id)


del LazuraTests
