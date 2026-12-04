"""Artistic types retain independent registered washes and durable AI/Python pairs."""
import os
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from PIL import Image
from render import xml
from orchestrator import lazura, lazura_types, layers_lazura, composition_components
from orchestrator.lazura_store import read, cleanup
from server.tests import test_layers_lazura as layer_fixtures, test_components as component_fixtures


class LazuraTypeTests(unittest.TestCase):
    def project(self, composition=False):
        fixture = component_fixtures.ComponentTests if composition else layer_fixtures.LayersLazuraTests
        p = fixture('test_reads_are_unchanged_and_visibility_is_xml_with_independent_solo_preview'
                    if composition else 'test_ready_job_survives_reload_and_can_be_enabled_without_prior_import')
        p.setUp()
        self.addCleanup(p.doCleanups)
        reference = p.root / lazura_types.REFERENCE
        reference.parent.mkdir(parents=True, exist_ok=True)
        Image.new('RGBA', (80, 90), (90, 80, 70, 130)).save(reference)
        return p

    def state(self, p, kind, composition=False):
        response = p.client.get(p.base, params={'source_mode':'composition' if composition else 'layers', 'wash_type':kind})
        self.assertEqual(response.status_code, 200, response.text)
        return response.json()

    def body(self, p, kind, composition=False, **extra):
        return {'revision':self.state(p,kind,composition)['revision'], 'component':'lazura-ai',
                'sourceMode':'composition' if composition else 'layers', 'washType':kind, **extra}

    def finish(self, p, kind, composition=False):
        with patch.object(lazura.subprocess, 'Popen', return_value=SimpleNamespace(pid=os.getpid(),wait=lambda:0)):
            response = p.client.post(p.base, json=self.body(p,kind,composition))
        self.assertEqual(response.status_code, 202, response.text)
        self.assertEqual(response.json()['job']['wash_type'], kind)
        folder = lazura.job_folder(p.root,response.json()['job']['id'])
        with patch.object(lazura,'openai_request',wraps=lazura.openai_request) as api:
            generated = p.generate(folder) if composition else p.generate_image(folder)
        self.assertEqual(len(api.call_args.kwargs['image']), 2 if kind == 'splattered' else 1)
        manifest = read(folder/'inputs/manifest.json')
        self.assertEqual(manifest['wash_type'], kind)
        if kind == 'splattered':
            self.assertIn('záhyb', (folder/'inputs/prompt.txt').read_text())
            self.assertIn('pouze vzor', (folder/'inputs/prompt.txt').read_text())
            self.assertEqual((folder/'inputs/style-reference.png').read_bytes(), (p.root/lazura_types.REFERENCE).read_bytes())
        lazura.complete(p.root,folder,{'result':generated})
        cleanup(p.root,folder)
        return generated

    def test_types_coexist_in_layers_and_composition_and_survive_cache_cleanup(self):
        for composition in (False,True):
            with self.subTest(composition=composition):
                p = self.project(composition)
                soft = self.finish(p,'soft',composition)
                response = p.client.patch(p.base,json=self.body(p,'soft',composition,enabled=True))
                self.assertEqual(response.status_code,200,response.text)
                before = [(n.get('key'),n.get('disabled'),n.get('image')) for n in xml.read(p.page).findall('render/layer')
                          if n.get('lazuraType') == 'soft']
                first = self.finish(p,'splattered',composition)
                state = self.state(p,'splattered',composition)
                self.assertEqual({j['wash_type'] for j in state['jobs']},{'splattered'})
                self.assertTrue(all(j['selected'] for j in state['jobs']))
                bindings = state['components'][1:] if composition else [state['lazura'],state['python']]
                self.assertTrue(all(v['available'] and not v['enabled'] for v in bindings))
                if not composition:
                    other = state['other_washes']
                    self.assertEqual({v['keys'][0] for v in other}, {key for key, _, _ in before})
                    self.assertEqual({v['wash_type'] for v in other}, {'soft'})
                    self.assertEqual({v['role'] for v in other}, {'lazura-ai', 'lazura-python'})
                    self.assertTrue(all(v['available'] for v in other))
                self.assertEqual(before,[(n.get('key'),n.get('disabled'),n.get('image')) for n in xml.read(p.page).findall('render/layer')
                                        if n.get('lazuraType') == 'soft'])
                from orchestrator.visibility_preview import state as preview_state
                passes = preview_state(p.root,1,1,'composition' if composition else 'layers')['passes']
                self.assertTrue({key for key,_,_ in before} <= {item['key'] for item in passes})
                self.assertNotEqual(soft['output'],first['output'])
                self.assertIn('-splattered-',first['output'])
                self.assertEqual(read(lazura.job_folder(p.root,first['python_job'])/'job.json')['wash_type'],'splattered')
                response = p.client.patch(p.base,json=self.body(p,'splattered',composition,enabled=True))
                self.assertEqual(response.status_code,200,response.text)
                second = self.finish(p,'splattered',composition)
                self.assertNotEqual(first['output'],second['output'])
                current = self.state(p,'splattered',composition)
                self.assertTrue(current['components'][1]['enabled'] if composition else current['lazura']['enabled'])
                if not composition:
                    # Only the latest pair is shown, with its exact visibility,
                    # even when requesting the other type after cache cleanup.
                    other = self.state(p, 'soft')['other_washes']
                    _, python = lazura.result_record(p.root, 1, 1, lazura.job_folder(p.root, second['python_job']))
                    self.assertEqual({v['image'] for v in other}, {second['output'], python['output']})
                    self.assertEqual(len(other), 2)
                    self.assertTrue(next(v for v in other if v['role'] == 'lazura-ai')['enabled'])
                for output in (soft['output'],first['output'],second['output']):
                    self.assertTrue((p.root/output).is_file())
                self.assertEqual(before,[(n.get('key'),n.get('disabled'),n.get('image')) for n in xml.read(p.page).findall('render/layer')
                                        if n.get('lazuraType') == 'soft'])
                self.assertFalse(list((p.root/'cache/lazura').rglob('*.png')))
                usage = (p.root/'orchestrator/usage.json').read_bytes()
                with patch.object(lazura,'openai_request',side_effect=AssertionError('No paid call on reload')):
                    self.state(p,'soft',composition); self.state(p,'splattered',composition)
                self.assertEqual(usage,(p.root/'orchestrator/usage.json').read_bytes())
                nodes = (composition_components.nodes if composition else layers_lazura.nodes)(xml.read(p.page),'P1W1','lazura-ai','soft')
                self.assertEqual(len(nodes),1)

    def test_wrong_type_job_cannot_be_imported_and_invalid_type_is_rejected(self):
        p = self.project()
        generated = self.finish(p,'splattered')
        job = read(lazura.job_folder(p.root,generated['python_job'])/'job.json')['ai_job']
        before = p.page.read_bytes()
        response = p.client.patch(p.base,json=self.body(p,'soft',job=job))
        self.assertEqual(response.status_code,422,response.text)
        self.assertEqual(p.page.read_bytes(),before)
        with patch.object(lazura.subprocess,'Popen') as spawn:
            for kind in ('unknown',None):
                response = p.client.post(p.base,json={**self.body(p,'soft'), 'washType':kind})
                self.assertEqual(response.status_code,400,response.text)
            spawn.assert_not_called()

    def test_changed_reference_is_rejected_before_paid_call_and_running_types_do_not_deduplicate(self):
        p = self.project()
        with patch.object(lazura.subprocess,'Popen',return_value=SimpleNamespace(pid=os.getpid(),wait=lambda:0)) as spawn:
            response = p.client.post(p.base,json=self.body(p,'splattered'))
            self.assertEqual(response.status_code,202,response.text)
            duplicate = p.client.post(p.base,json=self.body(p,'splattered'))
            self.assertEqual(duplicate.json()['job']['id'],response.json()['job']['id'])
            wrong = p.client.post(p.base,json=self.body(p,'soft'))
            self.assertEqual(wrong.status_code,409,wrong.text)
            spawn.assert_called_once()
        folder = lazura.job_folder(p.root,response.json()['job']['id'])
        (folder/'inputs/style-reference.png').write_bytes(b'changed')
        with patch.object(lazura,'openai_request',side_effect=AssertionError('Must reject first')) as api:
            with self.assertRaisesRegex(ValueError,'pigmentového vzoru'):
                lazura.generate(p.root,folder,p.env)
            api.assert_not_called()

    def test_legacy_without_type_remains_soft_and_soft_prompt_is_unchanged(self):
        p = self.project()
        before, raw, manifest = lazura.prepare(p.root,1,1,{'revision':lazura.revision(p.page.read_bytes()),'sourceMode':'layers'},p.env)
        self.assertTrue(manifest['prompt'].startswith(lazura.PROMPT.read_text()))
        self.assertNotIn('style_reference',manifest)
        self.assertEqual(lazura_types.of(xml.parse('<layer/>')),'soft')
        self.assertEqual(lazura_types.of({}),'soft')
        (p.root/lazura_types.REFERENCE).unlink()
        with patch.object(lazura.subprocess,'Popen') as spawn:
            response = p.client.post(p.base,json=self.body(p,'splattered'))
            self.assertEqual(response.status_code,422,response.text)
            self.assertIn('P12W2',response.text)
            spawn.assert_not_called()
