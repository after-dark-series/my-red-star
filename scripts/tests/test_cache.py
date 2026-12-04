"""Cache migration keeps paid images, durable XML and process exclusion intact."""
import fcntl
import hashlib
import json
from pathlib import Path
import shutil
import tempfile
import unittest

from PIL import Image
from orchestrator import lazura_store
from scripts.cache import migrate


class CacheTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)

    def write(self, relative, value=b'cache'):
        path = self.root/relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(value)
        return path

    def test_old_job_survives_migration_and_deleting_its_work_cache(self):
        identifier = 'a'*32
        folder = self.root/f'artifacts/lazura/ai-{identifier}'
        self.write(folder.relative_to(self.root)/'inputs/manifest.json', json.dumps({
            'source_mode':'layers', 'python_method':'smooth', 'source':str(folder.relative_to(self.root)/'inputs/linework.png')}).encode())
        job = {'id':identifier,'page':12,'window':1,'style':'lazura','created':'2026-10-24',
               'previous':'layers:P12W1','source_mode':'layers'}
        self.write(folder.relative_to(self.root)/'job.json', json.dumps(job).encode())
        Image.new('RGBA',(200,200),(0,0,0,80)).save(folder/'wash.png')
        raw = (folder/'wash.png').read_bytes()
        self.write(folder.relative_to(self.root)/'result.json',json.dumps({'result':{
            'output':str(folder.relative_to(self.root)/'wash.png'),
            'sampling':{'sha256':hashlib.sha256(raw).hexdigest()}}}).encode())
        self.write('artifacts/server/preview-cache/proof.bin')
        self.write('server/tests/browser/.browsers/chromium/browser')
        self.write('orchestrator/__pycache__/example.pyc')
        self.write('artifacts/.env', b'LOCAL_CONFIG=preserved')
        migrate(self.root)
        current = self.root/f'cache/lazura/ai-{identifier}'
        result = lazura_store.read(current/'result.json')['result']
        self.assertEqual((self.root/result['output']).read_bytes(),raw)
        self.assertFalse(folder.exists())
        self.assertTrue((self.root/'cache/previews/proof.bin').exists())
        self.assertTrue((self.root/'cache/playwright/chromium/browser').exists())
        self.assertFalse((self.root/'orchestrator/__pycache__').exists())
        self.assertEqual((self.root/'artifacts/.env').read_bytes(),b'LOCAL_CONFIG=preserved')
        self.assertEqual(lazura_store.read(current/'inputs/manifest.json')['source'],'layers:P12W1')
        before = (self.root/lazura_store.REGISTRY).read_bytes()
        migrate(self.root)
        self.assertEqual((self.root/lazura_store.REGISTRY).read_bytes(),before)
        self.assertEqual(len(list((self.root/'03_composition/lazura').rglob('*.png'))),1)
        shutil.rmtree(self.root/'cache/lazura')
        self.assertEqual(lazura_store.status(current/'job.json',job)['status'],'ready')
        self.assertEqual(lazura_store.wash_path(self.root,current).read_bytes(),raw)

    def test_live_old_worker_prevents_any_movement(self):
        source = self.write('artifacts/lazura/ai-'+'b'*32+'/running.lock',b'')
        preview = self.write('artifacts/server/preview-cache/proof.bin')
        with source.open('a') as lease:
            fcntl.flock(lease,fcntl.LOCK_EX | fcntl.LOCK_NB)
            with self.assertRaisesRegex(ValueError,'Probíhá'):
                migrate(self.root)
        self.assertTrue(source.exists())
        self.assertTrue(preview.exists())

    def test_conflicting_cache_files_are_never_overwritten(self):
        source = self.write('artifacts/server/preview-cache/proof.bin',b'old')
        target = self.write('cache/previews/proof.bin',b'new')
        with self.assertRaisesRegex(ValueError,'odlišný'):
            migrate(self.root)
        self.assertEqual(source.read_bytes(),b'old')
        self.assertEqual(target.read_bytes(),b'new')

    def test_legacy_geometric_reference_is_not_silently_broken(self):
        folder = 'artifacts/lazura/ai-'+'c'*32
        self.write(folder+'/job.json',json.dumps({'id':'c'*32,'page':1,'window':1,
            'style':'lazura','created':'2026-10-24','previous':'layers:P1W1'}).encode())
        self.write(folder+'/result.json',json.dumps({'result':{'output':folder+'/wash.png'}}).encode())
        self.write(folder+'/inputs/manifest.json',json.dumps({'python_method':'xml-plan',
            'source':folder+'/inputs/linework.png'}).encode())
        source = self.write(folder+'/inputs/linework.png')
        with self.assertRaisesRegex(ValueError,'převod referencí'):
            migrate(self.root)
        self.assertTrue(source.exists())
