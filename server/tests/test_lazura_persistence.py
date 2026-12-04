"""Finished workers need only XML state and canonical PNGs after browser closure."""
from pathlib import Path
import unittest
from unittest.mock import patch
import xml.etree.ElementTree as ET

from render import xml
from orchestrator import lazura, lazura_assets, lazura_smoothing
from orchestrator.lazura_store import read, cleanup, REGISTRY


class LazuraPersistenceTests(unittest.TestCase):
    def setUp(self):
        from server.tests.test_layers_lazura import LayersLazuraTests
        self.project = LayersLazuraTests('test_ready_job_survives_reload_and_can_be_enabled_without_prior_import')
        self.project.setUp()
        self.addCleanup(self.project.doCleanups)
        self.root = self.project.root

    def finish(self, folder):
        lazura.complete(self.root, folder, read(folder/'result.json'))
        cleanup(self.root, folder)

    def test_authored_python_maps_publish_without_inventing_api_sampling(self):
        import hashlib
        import uuid
        from datetime import datetime, timezone
        from render.lazura import generate
        from render.lazura_source import export_layers, layers_hash
        from render.resolution import read_registry
        from orchestrator.lazura_store import write
        p=self.project;doc=xml.read(p.page);before=p.page.read_bytes()
        plan=self.root/'04_objects/eli/lazura/P1W1-eli-plan.xml';plan.parent.mkdir(parents=True,exist_ok=True)
        plan.write_text('''<lazura version="1" id="P1W1-eli" width="100" height="100" rasterScale="2" textureMode="diffuse">
<shape id="cloth"><path d="M 20 20 L 70 22 L 65 70 L 23 65 Z"/></shape>
<wash id="cloth" label="Ručník" gray="140" opacity="0.2" seed="1"><include ref="cloth"/></wash></lazura>''')
        work=self.root/'exports/maps';generated=generate(plan,work,root=self.root)
        raw=(work/'P1W1-eli.png').read_bytes();sha=lambda data:hashlib.sha256(data).hexdigest()
        output=lazura_assets.install(self.root,1,1,raw,'layers',python=True,wash_type='splattered')
        source,registration=export_layers(self.root,doc,'P1W1',2)
        identifier=uuid.uuid4().hex;folder=self.root/f'cache/lazura/python-{identifier}'
        write(folder/'job.json',{'id':identifier,'page':1,'window':1,'style':'lazura-python',
            'created':datetime.now(timezone.utc).isoformat(),'previous':'layers:P1W1',
            'source_mode':'layers','wash_type':'splattered','storage':'xml','method':'procedural-curves'})
        write(folder/'inputs/manifest.json',{'source':'layers:P1W1','source_mode':'layers','wash_type':'splattered',
            'source_sha256':sha(source),'source_fingerprint':layers_hash(self.root,doc,'P1W1'),
            'source_px':[200,200],'output_px':[200,200],'registration':registration,
            'generation_ppi':600,'python_method':'authored-xml'})
        result={'output':output,'sampling':{'sha256':sha(raw),'samples_per_output_pixel':[1,1],
            'evidence':'procedural-native-raster-from-XML-curves; plan='+generated.get('planSha256')}}
        with patch.object(lazura,'openai_request',side_effect=AssertionError('No API call')):
            lazura.complete(self.root,folder,{'result':result});cleanup(self.root,folder)
            state=p.client.get(p.base,params={'source_mode':'layers','wash_type':'splattered'}).json()
        self.assertFalse((self.root/'orchestrator/usage.json').exists())
        self.assertFalse(folder.exists())
        self.assertTrue(state['python']['available']);self.assertFalse(state['python']['enabled'])
        self.assertEqual(state['latest_job']['status'],'ready')
        record=read_registry(self.root)[sha(raw)]
        self.assertNotIn('returned_px',record)
        self.assertEqual(record['samples_per_output_pixel'],[1,1])
        self.assertIn('procedural-native',record['evidence'])
        self.assertEqual(xml.read(p.page).findtext('story'),xml.parse(before).findtext('story'))

    def test_ai_publication_still_requires_actual_api_sampling(self):
        p=self.project;folder,_=p.launch();before=p.page.read_bytes()
        result=read(folder/'result.json')['result'];result['sampling'].pop('returned_px')
        with self.assertRaisesRegex(ValueError,'rozměry odpovědi API'):
            lazura_assets.publish(self.root,folder,read(folder/'job.json'),result)
        self.assertEqual(p.page.read_bytes(),before)
        self.assertTrue((self.root/result['output']).is_file())

    def test_finished_worker_automatically_adds_both_layers_and_survives_cache_removal(self):
        p = self.project
        source = p.source.read_bytes()
        folder, job = p.launch()
        self.assertFalse(list((self.root/'cache/lazura').rglob('*.json')))
        self.assertEqual(xml.read(self.root/REGISTRY).tag, 'lazuraJobs')
        self.finish(folder)  # detached worker completion, without another browser request
        doc = xml.read(p.page)
        self.assertEqual(doc.find("windows/window[@id='P1W1']").get('renderMode'), 'layers')
        state = p.state()
        self.assertTrue(state['lazura']['available'])
        self.assertTrue(state['python']['available'])
        self.assertTrue(state['python_source']['available'])
        self.assertFalse(state['lazura']['enabled'])
        self.assertFalse(state['python']['enabled'])
        self.assertTrue(all(j['selected'] for j in state['jobs']))
        self.assertFalse(list((self.root/'cache/lazura').rglob('*.png')))
        self.assertEqual(len(list((self.root/'03_composition/lazura').rglob('*.png'))), 2)
        self.assertEqual(p.source.read_bytes(), source)
        before = p.page.read_bytes(), (self.root/REGISTRY).read_bytes()
        for current in state['jobs']:
            self.assertEqual(p.client.get(current['wash_url']).status_code, 200)
        p.state()
        self.assertEqual(before, (p.page.read_bytes(), (self.root/REGISTRY).read_bytes()))
        self.assertNotIn('test-secret', (self.root/REGISTRY).read_text())
        self.assertEqual(read(folder/'result.json')['result']['integration'], 'added-to-xml')
        # Completion is idempotent; polling/reconnection cannot create duplicates.
        self.finish(folder)
        self.assertEqual(p.page.read_bytes(), before[0])
        self.assertEqual(len(list((self.root/'03_composition/lazura').rglob('*.png'))), 2)

    def test_automatic_import_preserves_concurrent_story_edits(self):
        p = self.project
        folder, _ = p.launch()
        doc = xml.read(p.page)
        doc.find('story').text = 'Souběžná autorská úprava.'
        p.page.write_text(xml.serialize(doc))
        self.finish(folder)
        self.assertEqual(xml.read(p.page).findtext('story'), 'Souběžná autorská úprava.')
        self.assertTrue(p.state()['python']['available'])

    def test_changed_artwork_keeps_paid_png_but_rejects_automatic_import(self):
        p = self.project
        folder, _ = p.launch()
        doc = xml.read(p.page)
        doc.find("render/layer[@key='person']").set('x', '2')
        p.page.write_text(xml.serialize(doc))
        before = p.page.read_bytes()
        usage = (self.root/'orchestrator/usage.json').read_bytes()
        self.finish(folder)
        self.assertEqual(p.page.read_bytes(), before)
        result = read(folder/'result.json')['result']
        self.assertIn('změnily', result['integration_error'])
        self.assertTrue((self.root/result['output']).is_file())
        self.assertEqual((self.root/'orchestrator/usage.json').read_bytes(), usage)

    def test_replacement_preserves_each_visibility_and_previous_pngs(self):
        p = self.project
        folder, _ = p.launch(); self.finish(folder)
        p.change(enabled=True)
        original = p.state()['lazura']['image']
        encoded = (self.root/original).read_bytes()
        folder, _ = p.launch(); self.finish(folder)
        state = p.state()
        self.assertTrue(state['lazura']['enabled'])
        self.assertFalse(state['python']['enabled'])
        self.assertNotEqual(state['lazura']['image'], original)
        self.assertEqual((self.root/original).read_bytes(), encoded)
        self.assertTrue(all(j['selected'] for j in state['jobs'][-2:]))

    def test_python_failure_still_automatically_publishes_the_paid_ai_wash(self):
        p = self.project
        with patch.object(lazura_smoothing, 'smooth', side_effect=OSError('filter failed')):
            folder, _ = p.launch()
        self.finish(folder)
        state = p.state()
        self.assertTrue(state['lazura']['available'])
        self.assertFalse(state['python']['available'])
        self.assertIn('filter failed', read(folder/'result.json')['result']['python_error'])
        self.assertFalse(list((self.root/'cache/lazura').rglob('*.png')))
        self.assertEqual(len(list((self.root/'03_composition/lazura').rglob('*.png'))), 1)

    def test_failed_print_publication_restores_page_and_keeps_canonical_pngs(self):
        p = self.project
        folder, _ = p.launch(); before = p.page.read_bytes()
        with patch.object(lazura_assets, 'atomic_bytes', side_effect=OSError('disk full')):
            self.finish(folder)
        self.assertEqual(p.page.read_bytes(), before)
        result = read(folder/'result.json')['result']
        self.assertEqual(result['integration_error'], 'disk full')
        self.assertTrue((self.root/result['output']).exists())


class CompositionPersistenceTests(unittest.TestCase):
    def setUp(self):
        from server.tests.test_lazura import LazuraTests
        self.project = LazuraTests('test_get_and_button_are_read_only')
        self.project.setUp()
        self.addCleanup(self.project.doCleanups)
        p = self.project
        p.body.pop('pythonMethod')
        source = p.root/'03_composition/foglar/001/P1W1.png'
        source.parent.mkdir(parents=True)
        p.source.rename(source)
        p.source = source
        p.body['image'] = source.relative_to(p.root).as_posix()
        doc = xml.read(p.page)
        doc.find('windows/window/generation').set('output', '/my-red-star/'+p.body['image'])
        doc.find('windows/window').set('renderMode', 'composition')
        ET.SubElement(doc.find('render'), 'layer', key='drawing', id='P1W1-composition',
            window='P1W1', image=p.body['image'], scale='1')
        p.page.write_text(xml.serialize(doc))
        p.body['revision'] = lazura.revision(p.page.read_bytes())

    def test_readiness_waits_for_both_xml_bindings_and_preserves_composition(self):
        p = self.project
        folder = p.launch()
        result = p.generate(folder)
        publish = lazura_assets.publish
        observed = []

        def bind(*args):
            observed.append([job['status'] for job in lazura.jobs(p.root, 1, 1)])
            return publish(*args)

        with patch.object(lazura_assets, 'publish', side_effect=bind):
            lazura.complete(p.root, folder, {'result':result})
        cleanup(p.root, folder)
        self.assertEqual(observed, [['running'], ['running']])
        doc = xml.read(p.page)
        layers = doc.findall('render/layer')
        self.assertEqual([n.get('compositionRole') for n in layers], ['lazura-ai','lazura-python',None])
        self.assertEqual(layers[-1].get('image'), p.body['image'])
        self.assertTrue(all(n.get('disabled') == 'true' for n in layers[:2]))
        self.assertEqual(doc.find('windows/window').get('renderMode'), 'composition')
        state = p.client.get('/page/1/window/1/composition/components').json()
        self.assertTrue(all(job['selected'] for job in state['jobs']))
        self.assertEqual(len(list((p.root/'03_composition/lazura').rglob('*.png'))), 2)

    def test_completion_retains_a_mode_changed_while_worker_was_running(self):
        p = self.project
        folder = p.launch()
        result = p.generate(folder)
        doc = xml.read(p.page)
        doc.find('windows/window').set('renderMode', 'layers')
        p.page.write_text(xml.serialize(doc))
        lazura.complete(p.root, folder, {'result':result})
        doc = xml.read(p.page)
        self.assertEqual(doc.find('windows/window').get('renderMode'), 'layers')
        self.assertEqual(len(doc.findall("render/layer[@lazuraSourceMode='composition']")), 2)

