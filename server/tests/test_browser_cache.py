"""Revalidated image responses stay current without rerendering stable pages."""
import unittest
from unittest.mock import patch

from PIL import Image
from orchestrator import planning
from server.tests.test_layer_editor import LayerEditorTests


class BrowserCacheTests(unittest.TestCase):
    setUp = LayerEditorTests.setUp

    def test_page_revalidation_uses_disk_cache_even_while_planning_is_busy(self):
        url='/page/1?format=webp&max_size=64'
        first=self.client.get(url)
        self.assertEqual(first.status_code,200,first.text if first.status_code!=200 else '')
        self.assertEqual(first.headers['cache-control'],'private, no-cache')
        etag=first.headers['etag']
        with planning.locked(self.root), patch('orchestrator.composition.render_preview',side_effect=AssertionError('No rerender')):
            unchanged=self.client.get(url,headers={'If-None-Match':etag})
        self.assertEqual(unchanged.status_code,304,unchanged.text)
        self.assertEqual(unchanged.content,b'')
        self.assertEqual(unchanged.headers['etag'],etag)

        Image.new('RGBA',(20,20),'blue').save(self.root/self.source)
        with planning.locked(self.root):
            busy=self.client.get(url,headers={'If-None-Match':etag})
        self.assertEqual(busy.status_code,409)
        self.assertEqual(busy.headers['cache-control'],'no-store')
        changed=self.client.get(url,headers={'If-None-Match':etag})
        self.assertEqual(changed.status_code,200)
        self.assertNotEqual(changed.headers['etag'],etag)

    def test_xml_changes_and_thumbnail_scope_are_checked_before_revalidation(self):
        url='/page/1?format=png&max_size=64'
        first=self.client.get(url)
        self.path.write_text(self.path.read_text().replace('x="0"','x="10"'))
        moved=self.client.get(url,headers={'If-None-Match':first.headers['etag']})
        self.assertEqual(moved.status_code,200)
        self.assertNotEqual(moved.headers['etag'],first.headers['etag'])
        thumb='/page/1/window/1/layers/image?key=eli&format=webp'
        response=self.client.get(thumb)
        self.assertEqual(self.client.get(thumb,headers={'If-None-Match':response.headers['etag']}).status_code,304)
        self.path.write_text(self.path.read_text().replace('key="eli"','key="removed"'))
        invalid=self.client.get(thumb,headers={'If-None-Match':response.headers['etag']})
        self.assertEqual(invalid.status_code,404)
        self.assertEqual(invalid.headers['cache-control'],'no-store')

    def test_static_files_cache_and_html_json_and_drafts_stay_uncached(self):
        url='/assets/page-preview.js'; first=self.client.get(url)
        self.assertEqual(first.status_code,200)
        self.assertEqual(self.client.get(url,headers={'If-None-Match':'W/'+first.headers['etag']}).status_code,304)
        for url in ('/mac/page/1','/page/1/window/1/layers'):
            self.assertEqual(self.client.get(url).headers['cache-control'],'no-store')
        draft=self.client.post('/page/1/window/1/layers/preview',json=self.body(x=10))
        self.assertEqual(draft.status_code,200,draft.text if draft.status_code!=200 else '')
        self.assertEqual(draft.headers['cache-control'],'no-store')

    def test_mobile_html_versions_the_actual_workspace_script_and_styles(self):
        import hashlib,re
        from pathlib import Path
        response=self.client.get('/iphone/page/1/window/1/layers')
        self.assertEqual(response.status_code,200,response.text)
        for name in ('workspace.js','workspace.css'):
            data=(Path(__file__).parents[1]/'static'/name).read_bytes()
            version=hashlib.sha256(data).hexdigest()[:12]
            url=f'/assets/{name}?v={version}'
            self.assertIn(url,response.text)
            result=self.client.get(url)
            self.assertEqual(result.status_code,200,result.text)
            self.assertEqual(result.content,data)

    body = LayerEditorTests.body


del LayerEditorTests
