"""Shared monthly bookkeeping without network, prompt storage or production writes."""
import base64
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime,timezone
from io import BytesIO
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock,patch

from orchestrator import openai_usage as u


class UsageTests(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory();self.addCleanup(temp.cleanup);self.root=Path(temp.name)
        clock=patch.object(u,'utc_now',return_value=datetime(2026,9,22,12,tzinfo=timezone.utc))
        clock.start();self.addCleanup(clock.stop)

    def read(self):return json.loads((self.root/'orchestrator/usage.json').read_text())

    def test_utf8_prompts_upload_sizes_and_reported_tokens(self):
        image=BytesIO(b'image bytes');image.seek(3)
        response=SimpleNamespace(usage=SimpleNamespace(input_tokens=123,output_tokens=456))
        api=Mock(return_value=response)
        returned=u.request(self.root,api,prompt='Žluťoučký',instructions='abc',image=[image],api_key='secret-not-logged')
        self.assertIs(returned,response);self.assertEqual(image.tell(),3)
        bucket=self.read()['months']['2026-09']
        self.assertEqual(bucket,dict(calls=1,failed_calls=0,prompt_bytes=len('Žluťoučkýabc'.encode()),
            input_images=1,image_bytes=11,input_tokens=123,output_tokens=456,calls_with_token_usage=1))
        text=(self.root/'orchestrator/usage.json').read_text()
        for secret in ('Žluťoučký','secret-not-logged','image bytes'):self.assertNotIn(secret,text)

    def test_multimodal_base64_not_counted_as_text(self):
        url='data:image/png;base64,'+base64.b64encode(b'12345').decode()
        request={'instructions':'hi','input':[{'role':'user','content':[
            {'type':'input_text','text':'čau'},{'type':'input_image','image_url':url},
            {'type':'input_image','image_url':'https://example.invalid/image.png'}]}]}
        self.assertEqual(u.request_sizes(request),{'prompt_bytes':len('hičau'.encode()),'input_images':2,'image_bytes':5})
        self.assertEqual(u.request_sizes({'input':'{"chapter":"abc"}'} )['prompt_bytes'],17)

    def test_failed_attempt_counted_once_and_original_exception_preserved(self):
        error=RuntimeError('sentinel');api=Mock(side_effect=error)
        with self.assertRaises(RuntimeError) as caught:u.request(self.root,api,prompt='test')
        self.assertIs(caught.exception,error);api.assert_called_once()
        bucket=self.read()['months']['2026-09']
        self.assertEqual((bucket['calls'],bucket['failed_calls'],bucket['calls_with_token_usage']),(1,1,0))
        self.assertNotIn('sentinel',str(self.read()))

    def test_month_rollover_and_missing_usage_are_distinct(self):
        u.request(self.root,lambda **kw:{},prompt='one')
        with patch.object(u,'utc_now',return_value=datetime(2026,10,1,tzinfo=timezone.utc)):
            u.request(self.root,lambda **kw:{'usage':{'input_tokens':0,'output_tokens':0}},prompt='two')
        months=self.read()['months'];self.assertEqual(list(months),['2026-09','2026-10'])
        self.assertEqual(months['2026-09']['calls_with_token_usage'],0)
        self.assertEqual(months['2026-10']['calls_with_token_usage'],1)

    def test_concurrent_updates_do_not_lose_calls(self):
        with ThreadPoolExecutor(max_workers=8) as executor:
            list(executor.map(lambda _:u.request(self.root,lambda **kw:{'usage':{'input_tokens':2,'output_tokens':3}},prompt='x'),range(40)))
        bucket=self.read()['months']['2026-09']
        self.assertEqual((bucket['calls'],bucket['prompt_bytes'],bucket['input_tokens'],bucket['output_tokens']),(40,40,80,120))

    def test_corrupt_log_fails_before_paid_call_and_does_not_reset(self):
        path=self.root/'orchestrator/usage.json';path.parent.mkdir();path.write_text('{broken')
        api=Mock()
        with self.assertRaises(ValueError):u.request(self.root,api,prompt='x')
        api.assert_not_called();self.assertEqual(path.read_text(),'{broken')

    def test_completion_log_failure_does_not_discard_paid_response(self):
        response={'usage':{'input_tokens':1,'output_tokens':2}}
        original=u.add;calls=0
        def fail_second(*args):
            nonlocal calls
            calls+=1
            if calls==2:raise OSError('private filesystem detail')
            return original(*args)
        with patch.object(u,'add',side_effect=fail_second),self.assertWarns(RuntimeWarning):
            self.assertIs(u.request(self.root,lambda **kw:response,prompt='x'),response)
        self.assertEqual(self.read()['months']['2026-09']['calls'],1)
