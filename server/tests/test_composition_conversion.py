"""The two Foglar buttons keep their inputs distinct; all image APIs are fake."""
import copy
import hashlib
import json
import os
from types import SimpleNamespace
from pathlib import Path
import unittest
from unittest.mock import Mock, patch

from PIL import Image
from render import xml
from orchestrator import composition_components as components, composition_jobs as jobs
from server.tests.test_composition import CompositionApiTests
from server.tests.test_composition_jobs import CompositionJobsTests


class CompositionConversionTests(unittest.TestCase):
    setUp=CompositionApiTests.setUp
    fake_process=CompositionApiTests.fake_process
    seed_composition=CompositionApiTests.seed_composition
    carousel_body=CompositionApiTests.carousel_body
    post=CompositionApiTests.post
    launch=CompositionJobsTests.launch
    finish=CompositionJobsTests.finish

    def inputs(self):
        refs=self.carousel_body()
        source=self.output.relative_to(self.root).as_posix()
        direct={'style':'foglar','carousel':{'revision':refs['carousel']['revision'],
                'composition':{'image':source,'sha256':hashlib.sha256(self.output.read_bytes()).hexdigest()}}}
        return {**refs,'style':'foglar'},direct

    def test_direct_dry_run_sends_exactly_the_selected_xml_png_and_conversion_prompt(self):
        _,body=self.inputs();before=self.path.read_bytes()
        response=self.post({**body,'dry_run':True})
        self.assertEqual(response.status_code,200,response.text)
        result=response.json()
        audit=json.loads(next((self.root/result['audit']).glob('*.request.json')).read_text())
        self.assertEqual([(a['source_path'],a['role']) for a in audit['attachments']],
                         [(self.output.relative_to(self.root).as_posix(),'scene-context')])
        self.assertEqual((self.root/audit['attachments'][0]['audit_copy']).read_bytes(),self.output.read_bytes())
        prompt=(self.root/audit['prompt_path']).read_text()
        title=(Path(__file__).resolve().parents[2]/'prompts/foglar.md').read_text().splitlines()[0]
        for text in (title,'Nepřeskládávej scénu znovu',
                     'Předloha určuje kompozici','SceneContext:','prázdného obličeje'):
            self.assertIn(text,prompt)
        self.assertNotIn('Sestav jednu novou',prompt)
        self.assertNotIn('Compose one complete',prompt)
        self.assertNotIn('Source:',prompt)
        self.assertNotIn('RGB (0, 255, 0)',prompt)
        self.assertNotIn('ZELENÉ POZADÍ PRO CHROMA KEY',prompt)
        self.factory.assert_not_called()
        self.assertEqual(self.path.read_bytes(),before)

    def test_direct_generation_adds_a_disabled_native_resolution_variant_without_changing_source(self):
        _,body=self.inputs();before=xml.read(self.path);source=self.output.read_bytes()
        response=self.post(body)
        self.assertEqual(response.status_code,201,response.text)
        result=response.json();self.sdk.images.edit.assert_called_once();self.sdk.images.generate.assert_not_called()
        self.assertTrue(result['output'].startswith('03_composition/foglar/'))
        self.assertEqual(result['references'],['/my-red-star/'+self.output.relative_to(self.root).as_posix()])
        after=xml.read(self.path)
        from render.composition_snapshot import find
        frozen = find(after.find('windows/window'), result['output'])
        self.assertEqual([o['Name'] for o in frozen['Entry']['Objects']], ['Water'])
        self.assertEqual(frozen['DerivedFrom'], '/my-red-star/'+self.output.relative_to(self.root).as_posix())
        for node in before.findall('render/layer'):
            self.assertEqual(xml.serialize(node),xml.serialize(after.find(f"render/layer[@key='{node.get('key')}']")))
        self.assertEqual(after.find('windows/window/generation').get('output'),before.find('windows/window/generation').get('output'))
        self.assertEqual(after.find(f"render/layer[@key='{result['integration']['key']}']").get('disabled'),'true')
        with Image.open(self.root/result['output']) as image:self.assertEqual(image.size,(128,96))
        self.assertEqual(self.output.read_bytes(),source)

    def test_buttons_delegate_different_immutable_inputs_to_the_same_worker(self):
        refs,direct=self.inputs()
        service=Mock(root=self.root)
        service.create_composition.return_value={'status':'accepted'}
        common={'revision':direct['carousel']['revision'],'component':'foglar'}
        components.generate(service,1,1,{**common,'inputMode':'references'})
        self.assertEqual(service.create_composition.call_args.args[2]['carousel'],refs['carousel'])
        components.generate(service,1,1,{**common,'inputMode':'composition'})
        self.assertEqual(service.create_composition.call_args.args[2]['carousel'],direct['carousel'])

    def test_direct_component_http_snapshots_the_xml_source_before_starting_worker(self):
        _,direct=self.inputs()
        with patch.object(jobs.subprocess,'Popen',return_value=SimpleNamespace(pid=os.getpid(),wait=lambda:0)) as spawn:
            response=self.client.post(self.url+'/components',json={'revision':direct['carousel']['revision'],
                'component':'foglar','sourceMode':'composition','inputMode':'composition'})
        self.assertEqual(response.status_code,202,response.text)
        record=json.loads((jobs.directory(self.root)/response.json()['job']['id']/'request.json').read_text())
        self.assertEqual(record['carousel'],direct['carousel'])
        self.assertEqual(response.json()['job']['input_mode'],'composition')
        spawn.assert_called_once();self.factory.assert_not_called()

    def test_missing_selected_png_or_another_component_cannot_start_a_direct_job(self):
        _,body=self.inputs();self.output.unlink()
        with patch.object(jobs.subprocess,'Popen') as spawn:
            response=self.client.post(self.url+'/components',json={'revision':body['carousel']['revision'],
                'component':'foglar','inputMode':'composition'})
            self.assertEqual(response.status_code,422,response.text)
            response=self.client.post(self.url+'/components',json={'revision':body['carousel']['revision'],
                'component':'lazura-ai','inputMode':'composition'})
            self.assertEqual(response.status_code,422,response.text)
        spawn.assert_not_called();self.factory.assert_not_called()

    def test_source_changes_and_foreign_compositions_fail_before_api(self):
        _,body=self.inputs();before=self.path.read_bytes()
        foreign=copy.deepcopy(body);source=self.output.with_name('P1W1-old.png')
        foreign['carousel']['composition']={'image':source.relative_to(self.root).as_posix(),
            'sha256':hashlib.sha256(source.read_bytes()).hexdigest()}
        self.assertEqual(self.post(foreign).status_code,409)
        Image.new('RGB',(128,96),'green').save(self.output)
        self.assertEqual(self.post(body).status_code,409)
        self.factory.assert_not_called();self.assertEqual(self.path.read_bytes(),before)

    def test_requests_cannot_mix_reference_and_direct_inputs(self):
        refs,body=self.inputs()
        body['carousel']['layers']=refs['carousel']['layers']
        self.assertEqual(self.post(body).status_code,400)
        self.factory.assert_not_called()

    def test_pending_reference_result_is_not_reused_for_direct_conversion(self):
        refs,direct=self.inputs()
        first,_=self.launch(refs);self.finish()
        direct['carousel']['revision']=self.client.get(self.url+'?format=json').json()['revision']
        second,count=self.launch(direct)
        self.assertEqual(count,1)
        self.assertNotEqual(first['job']['id'],second['job']['id'])
        self.assertEqual(second['job']['input_mode'],'composition')

    def test_other_input_mode_cannot_attach_to_an_already_running_job(self):
        refs,direct=self.inputs();self.launch(refs)
        with patch.object(jobs.subprocess,'Popen') as spawn:
            response=self.client.post(self.url,json={**direct,'async':True})
        self.assertEqual(response.status_code,409,response.text)
        spawn.assert_not_called()


del CompositionApiTests,CompositionJobsTests
