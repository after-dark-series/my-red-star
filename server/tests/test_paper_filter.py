"""One switch affects subsequent pages/exports; no page or source is rewritten."""
import io
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock

from PIL import Image, ImageChops
from starlette.testclient import TestClient
from orchestrator.service import PlanningService
from render.paper import SOURCE, CONFIG
from server.app import create_app


class PaperFilterTests(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory();self.addCleanup(temp.cleanup);self.root=Path(temp.name)
        art=self.root/'04_objects/test/foglar/art.png';art.parent.mkdir(parents=True)
        Image.new('RGB',(100,140),(180,180,180)).save(art)
        paper=self.root/SOURCE;paper.parent.mkdir(parents=True)
        Image.new('RGB',(200,280),(244,232,210)).save(paper)
        (self.root/'02_pages').mkdir()
        for n in (1,2):
            (self.root/f'02_pages/page{n}.xml').write_text(f'''<page id="page{n}" version="2" width="100" height="140" dpi="300">
<story format="markdown">test</story><windows/><render>
<layer key="art" id="art" image="04_objects/test/foglar/art.png"/>
<layer key="paper" id="paper" image="{SOURCE}" scale="0.5" blendMode="multiply"/>
</render></page>''')
        self.before={p:p.read_bytes() for p in self.root.rglob('*') if p.is_file()}
        self.factory=Mock(side_effect=AssertionError('No model calls'));self.runner=Mock(side_effect=AssertionError('No model calls'))
        service=PlanningService(self.root,{},self.factory,self.runner)
        self.client=self.enterContext(TestClient(create_app(self.root,{},service=service),base_url='http://127.0.0.1:8770'))

    def image(self,n=1,max_size=0):
        response=self.client.get(f'/page/{n}?format=png&max_size={max_size}')
        self.assertEqual(response.status_code,200)
        return Image.open(io.BytesIO(response.content)).convert('RGB')

    def test_roundtrip_changes_only_tint_across_pages_and_invalidates_preview_cache(self):
        on=self.image();preview_on=self.image(max_size=100)
        state=self.client.get('/paper-filter').json()
        off=self.client.patch('/paper-filter',json=dict(revision=state['revision'],enabled=False))
        self.assertEqual(off.status_code,200,off.text)
        neutral=self.image();r,g,b=neutral.split()
        self.assertEqual(r.tobytes(),g.tobytes());self.assertEqual(r.tobytes(),b.tobytes())
        self.assertEqual(neutral.tobytes(),self.image(2).tobytes())
        self.assertNotEqual(preview_on.tobytes(),self.image(max_size=100).tobytes())
        self.assertEqual(on.tobytes(),ImageChops.multiply(neutral,Image.new('RGB',neutral.size,(244,232,210))).tobytes())
        restored=self.client.patch('/paper-filter',json=dict(revision=off.json()['revision'],enabled=True))
        self.assertEqual(restored.status_code,200,restored.text)
        self.assertEqual(on.tobytes(),self.image().tobytes())
        self.assertEqual(on.tobytes(),self.image(2).tobytes())
        for p,raw in self.before.items():self.assertEqual(raw,p.read_bytes())
        self.factory.assert_not_called();self.runner.assert_not_called()

    def test_stale_revision_and_bad_boolean_do_not_mutate(self):
        response=self.client.patch('/paper-filter',json=dict(revision='0'*64,enabled=False))
        self.assertEqual(response.status_code,409,response.text)
        response=self.client.patch('/paper-filter',json=dict(revision='0'*64,enabled='false'))
        self.assertEqual(response.status_code,400,response.text)
        self.assertFalse((self.root/CONFIG).exists())
        for p,raw in self.before.items():self.assertEqual(raw,p.read_bytes())

    def test_browser_control_script_is_served(self):
        response=self.client.get('/assets/paper-filter.js')
        self.assertEqual(response.status_code,200,response.text)
        self.assertIn("fetch('/paper-filter'",response.text)
