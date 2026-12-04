"""Reconnect and durable review contract; all successful image calls are mocked."""
import json
import os
import time
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from starlette.testclient import TestClient
from orchestrator import composition_jobs as jobs
from orchestrator.service import PlanningService
from server.app import create_app
from render import xml
from server.tests.test_composition import CompositionApiTests


class CompositionJobsTests(unittest.TestCase):
    setUp = CompositionApiTests.setUp
    fake_process = CompositionApiTests.fake_process
    seed_composition = CompositionApiTests.seed_composition
    carousel_body = CompositionApiTests.carousel_body
    # Reuse fixture utilities, without running the inherited suite a second time.
    def launch(self, body):
        self.command = None
        def spawn(command, **kwargs):
            self.command, self.worker_options = command, kwargs
            return SimpleNamespace(pid=os.getpid(), wait=lambda: 0)
        with patch.object(jobs.subprocess, 'Popen', side_effect=spawn) as popen:
            response = self.client.post(self.url, json={**body, 'async': True})
        self.assertEqual(response.status_code, 202, response.text)
        return response.json(), popen.call_count

    def finish(self):
        options = self.worker_options
        with open(os.devnull, 'w') as log:
            self.fake_process(self.command, env=options['env'], stdout=log,
                              stderr=options['stderr'], cwd=options['cwd'])

    def restart_client(self):
        service = PlanningService(self.root, {})
        return self.enterContext(TestClient(create_app(self.root, {}, service=service),
                                            base_url='http://127.0.0.1:8770'))

    def test_job_reconnects_after_lost_response_and_server_recreation(self):
        body = self.carousel_body()
        first, count = self.launch(body)
        self.assertEqual(count, 1)
        self.assertTrue(self.worker_options['start_new_session'])
        self.factory.assert_not_called()
        client = self.restart_client()
        state = client.get(self.url+'?format=json').json()
        self.assertEqual(state['jobs'][0]['id'], first['job']['id'])
        self.assertEqual(state['jobs'][0]['status'], 'running')
        with patch.object(jobs.subprocess, 'Popen') as popen:
            retry = client.post(self.url, json={**body, 'async': True})
        self.assertEqual(retry.status_code, 202, retry.text)
        self.assertEqual(retry.json()['job']['id'], first['job']['id'])
        popen.assert_not_called()
        self.finish()
        state = client.get(self.url+'?format=json').json()
        proposal = state['jobs'][0]
        self.assertEqual(proposal['status'], 'ready')
        self.assertEqual(proposal['previous'], self.output.relative_to(self.root).as_posix())
        self.assertTrue((self.root/proposal['image']).exists())
        self.assertFalse(next(v for g in state['variants'] for v in g['items'] if v['image'] == proposal['image'])['active'])
        self.sdk.images.edit.assert_called_once()
        # A retry of the original request reconnects without another paid call.
        with patch.object(jobs.subprocess, 'Popen') as popen:
            retry = client.post(self.url, json={**body, 'async':True})
        self.assertEqual(retry.status_code, 202)
        self.assertEqual(retry.json()['job']['id'], proposal['id'])
        popen.assert_not_called()
        # A fresh request at the current revision replaces the unused draft.
        new_body = {**body, 'async':True, 'carousel':{**body['carousel'], 'revision':state['revision']}}
        pending, count = self.launch(new_body)
        self.assertEqual(count, 1)
        self.assertNotEqual(pending['job']['id'], proposal['id'])
        record = next(jobs.directory(self.root).glob('*/job.json')).read_text()
        self.assertNotIn('test-secret', record)

    def test_new_success_replaces_only_the_unused_draft_and_retains_its_local_backup(self):
        body=self.carousel_body(); self.launch(body); self.finish()
        state=self.client.get(self.url+'?format=json').json()
        first=state['jobs'][0]; old=self.root/first['image']; original=old.read_bytes()
        body['carousel']['revision']=state['revision']
        new,_=self.launch(body)
        self.assertTrue(old.exists())  # Nothing is discarded while work is pending.
        self.finish()
        state=self.client.get(self.url+'?format=json').json()
        self.assertEqual(next(j for j in state['jobs'] if j['id']==first['id'])['status'],'resolved')
        self.assertFalse(old.exists())
        current=next(j for j in state['jobs'] if j['id']==new['job']['id'])
        self.assertTrue((self.root/current['image']).exists())
        self.assertTrue(self.output.exists())
        self.assertNotIn(first['image'],[n.get('image') for n in xml.read(self.path).findall('render/layer')])
        self.assertTrue(any(p.read_bytes()==original for p in (self.root/'cache/openai').rglob('replaced/'+old.name)))
        self.assertEqual(self.sdk.images.edit.call_count,2)

    def test_failed_replacement_retains_the_previous_draft_and_page(self):
        body=self.carousel_body();self.launch(body);self.finish()
        state=self.client.get(self.url+'?format=json').json();old=self.root/state['jobs'][0]['image']
        original=old.read_bytes();before=self.path.read_bytes()
        body['carousel']['revision']=state['revision'];self.launch(body)
        self.sdk.images.edit.side_effect=RuntimeError('Fake failure')
        self.finish()
        self.assertEqual(old.read_bytes(),original);self.assertEqual(self.path.read_bytes(),before)

    def test_publication_failure_retains_the_previous_draft_and_page(self):
        body=self.carousel_body();self.launch(body);self.finish()
        state=self.client.get(self.url+'?format=json').json();old=self.root/state['jobs'][0]['image']
        original=old.read_bytes();before=self.path.read_bytes()
        body['carousel']['revision']=state['revision'];self.launch(body)
        with patch('orchestrator.composition_drafts.save_page',side_effect=ValueError('Guard refused')):
            self.finish()
        self.assertEqual(old.read_bytes(),original);self.assertEqual(self.path.read_bytes(),before)

    def test_an_unused_draft_referenced_by_another_layer_is_not_removed(self):
        body=self.carousel_body();self.launch(body);self.finish()
        state=self.client.get(self.url+'?format=json').json();image=state['jobs'][0]['image']
        doc=xml.read(self.path)
        xml.ET.SubElement(doc.find('render'),'layer',key='shared',id='shared',image=image,disabled='true')
        self.path.write_text(xml.serialize(doc))
        body['carousel']['revision']=self.client.get(self.url+'?format=json').json()['revision']
        self.launch(body);self.finish()
        self.assertTrue((self.root/image).exists())

    def preserve_reviewed_draft(self, action):
        body=self.carousel_body();self.launch(body);self.finish()
        state=self.client.get(self.url+'?format=json').json()
        job=next(j for j in reversed(state['jobs']) if j['status']=='ready')
        payload={'revision':state['revision'],'image':job['image']}
        if action=='keep':payload['action']='keep'
        accepted=self.client.patch(self.url,json=payload)
        self.assertEqual(accepted.status_code,200)
        if action=='use':
            self.client.patch(self.url,json={'revision':accepted.json()['revision'],'image':self.output.relative_to(self.root).as_posix()})
        state=self.client.get(self.url+'?format=json').json()
        body['carousel']['revision']=state['revision'];self.launch(body);self.finish()
        self.assertTrue((self.root/job['image']).is_file())

    def test_explicitly_kept_draft_is_preserved_on_regeneration(self):
        self.preserve_reviewed_draft('keep')

    def test_previously_used_draft_is_preserved_even_after_switching_to_another_composition(self):
        self.preserve_reviewed_draft('use')

    def test_missing_selected_png_shows_text_without_writing_and_does_not_offer_a_stale_job(self):
        body=self.carousel_body();self.launch(body);self.finish()
        state=self.client.get(self.url+'?format=json').json();image=state['jobs'][0]['image']
        self.client.patch(self.url,json={'revision':state['revision'],'image':image})
        (self.root/image).unlink();before=self.path.read_bytes()
        from orchestrator import visibility_preview
        root,path,raw,doc,crop,passes,local=visibility_preview.plan(self.root,1,1,'composition')
        self.assertEqual(self.path.read_bytes(),before)
        self.assertTrue(any(n.description_enabled for item in passes for n in item['nodes']))
        state=self.client.get(self.url+'?format=json').json()
        self.assertTrue(all(j['status']!='ready' for j in state['jobs']))

    def test_keep_is_durable_without_changing_page_or_deleting_images(self):
        self.launch(self.carousel_body()); self.finish()
        state = self.client.get(self.url+'?format=json').json()
        image = state['jobs'][0]['image']; before = self.path.read_bytes()
        response = self.client.patch(self.url, json={'revision':state['revision'], 'image':image, 'action':'keep'})
        self.assertEqual(response.status_code, 200, response.text)
        state = self.restart_client().get(self.url+'?format=json').json()
        self.assertEqual(state['jobs'][0]['status'], 'resolved')
        self.assertEqual(self.path.read_bytes(), before)
        self.assertTrue((self.root/image).exists()); self.assertTrue(self.output.exists())

    def test_activation_and_discard_resolve_review_across_reload(self):
        self.launch(self.carousel_body()); self.finish()
        state = self.client.get(self.url+'?format=json').json()
        image = state['jobs'][0]['image']
        response = self.client.patch(self.url, json={'revision':state['revision'], 'image':image})
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(self.restart_client().get(self.url+'?format=json').json()['jobs'][0]['status'], 'resolved')
        # Selecting the old image again must not resurrect the accepted proposal.
        state = self.client.get(self.url+'?format=json').json()
        self.client.patch(self.url, json={'revision':state['revision'], 'image':self.output.relative_to(self.root).as_posix()})
        self.assertEqual(self.client.get(self.url+'?format=json').json()['jobs'][0]['status'], 'resolved')

    def test_discard_remains_discarded_after_reload(self):
        self.launch(self.carousel_body()); self.finish()
        state = self.client.get(self.url+'?format=json').json(); image = state['jobs'][0]['image']
        item = next(v for g in state['variants'] for v in g['items'] if v['image'] == image)
        response = self.client.delete('/page/1/window/1/layers/image', params={'revision':state['revision'], 'key':item['key']})
        self.assertEqual(response.status_code, 200, response.text)
        self.assertTrue((self.root/image).exists())
        self.assertEqual(self.restart_client().get(self.url+'?format=json').json()['jobs'][0]['status'], 'resolved')
        self.assertTrue(self.output.exists())

    def test_dead_worker_is_reported_without_automatic_paid_retry(self):
        self.launch(self.carousel_body())
        with patch.object(jobs.os, 'kill', side_effect=ProcessLookupError), patch.object(jobs.subprocess, 'Popen') as spawn:
            state = self.restart_client().get(self.url+'?format=json').json()
        self.assertEqual(state['jobs'][0]['status'], 'interrupted')
        spawn.assert_not_called(); self.factory.assert_not_called()

    def test_worker_lease_distinguishes_alive_job_from_reused_pid(self):
        self.launch(self.carousel_body())
        path, job = next(jobs.records(self.root))
        with jobs.worker_lease(path.parent):
            self.assertEqual(jobs.status(path, job)['status'], 'running')
        # os.getpid still exists, but this job has ended without a result.
        self.assertEqual(jobs.status(path, job)['status'], 'interrupted')

    def test_worker_error_and_spawn_failure_are_durable(self):
        body = self.carousel_body()
        body['carousel']['layers'][0]['key'] = 'foreign'
        self.launch(body); self.finish()
        state = self.restart_client().get(self.url+'?format=json').json()
        self.assertEqual(state['jobs'][0]['status'], 'failed')
        self.factory.assert_not_called()
        with patch.object(jobs.subprocess, 'Popen', side_effect=OSError('cannot spawn')):
            self.assertEqual(self.client.post(self.url, json={**body, 'async':True}).status_code, 500)
        self.assertEqual(self.client.get(self.url+'?format=json').json()['jobs'][-1]['status'], 'failed')

    def test_real_detached_worker_publishes_error_without_http_wait_or_api_call(self):
        body = self.carousel_body()
        # A foreign key fails before SDK construction, even with inherited credentials.
        body['carousel']['layers'][0]['key'] = 'foreign'
        response = self.client.post(self.url, json={**body, 'async': True})
        self.assertEqual(response.status_code, 202, response.text)
        job = response.json()['job']
        result = jobs.directory(self.root)/job['id']/'result.json'
        deadline = time.monotonic() + 15
        while not result.exists() and time.monotonic() < deadline:
            time.sleep(0.05)
        self.assertTrue(result.exists(), 'Detached worker did not publish its result')
        state = self.restart_client().get(self.url+'?format=json').json()
        self.assertEqual(state['jobs'][0]['status'], 'failed')
        self.assertEqual(json.loads(result.read_text())['error']['status'], 422)
        self.factory.assert_not_called()


del CompositionApiTests
