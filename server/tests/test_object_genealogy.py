"""Genealogy is a read-only view of exact image versions and current placements."""
import hashlib
import io
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock
import xml.etree.ElementTree as ET

from PIL import Image
from starlette.testclient import TestClient
import yaml

from orchestrator.service import PlanningService
from server.app import create_app


class ObjectGenealogyTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        (self.root / '02_pages').mkdir()
        self.folder = self.root / '04_objects/eli'
        self.folder.mkdir(parents=True)
        self.images = ['04_objects/eli/one.png', '04_objects/eli/two.png', 'exports/sources/old.png']
        hashes = []
        for index, source in enumerate(self.images):
            path = self.root / source
            path.parent.mkdir(parents=True, exist_ok=True)
            Image.new('RGBA', (20, 30), (index * 60, 20, 30, 255)).save(path)
            hashes.append(hashlib.sha256(path.read_bytes()).hexdigest())
        page = self.root / '02_pages/page1.xml'
        page.write_text(f'<page width="200" height="200" dpi="254"><render><layer key="off" id="off" image="{self.images[0]}" disabled="true"/></render></page>')
        catalog = {'identity_reference': self.images[0], 'styles': {'storyboard': {
            'one': {'image': self.images[0], 'sha256': hashes[0], 'status': 'generated'},
            'two': {'image': self.images[1], 'sha256': hashes[1], 'status': 'approved'}}}}
        (self.folder / 'eli.yaml').write_text(yaml.safe_dump(catalog))
        graph = ET.Element('objectLineage', version='1', subject='eli', catalog='04_objects/eli/eli.yaml')
        scope = ET.SubElement(graph, 'scope', chapter='01_chapters/chapter1.md', firstPage='1', lastPage='1')
        ET.SubElement(scope, 'page', source='02_pages/page1.xml')
        evidence = ET.SubElement(graph, 'evidence')
        record = ET.SubElement(evidence, 'record', id='ev', source='02_pages/page1.xml', sha256=hashlib.sha256(page.read_bytes()).hexdigest(), locator='fixture')
        ET.SubElement(record, 'excerpt').text = 'Exact fixture source'
        nodes = ET.SubElement(graph, 'nodes')
        for index, source in enumerate(self.images):
            attrs = dict(id=f'image{index}', source=source, sha256=hashes[index], width='20', height='30', style='storyboard', scope='archive' if index == 2 else 'chapter', evidence='ev')
            if index < 2:
                attrs['entry'] = ['one', 'two'][index]
            node = ET.SubElement(nodes, 'image', attrs)
            ET.SubElement(node, 'label').text = ['Used but disabled', 'Unused', 'Original input'][index]
        text = 'Domyšlený prompt pro novou pózu.'
        node = ET.SubElement(nodes, 'prompt', id='recipe', origin='reconstructed', sha256=hashlib.sha256(text.encode()).hexdigest(), evidence='ev')
        ET.SubElement(node, 'label').text = 'Proposed recipe'
        ET.SubElement(node, 'text').text = text
        edges = ET.SubElement(graph, 'edges')
        ET.SubElement(edges, 'edge', id='cleanup', attrib={'from': 'image2', 'to': 'image0', 'role': 'parent', 'certainty': 'documented', 'evidence': 'ev'})
        edge = ET.SubElement(edges, 'edge', id='prompt', attrib={'from': 'recipe', 'to': 'image1', 'role': 'prompt', 'certainty': 'proposed', 'evidence': 'ev'})
        ET.SubElement(edge, 'note').text = 'Proposed, not actual history'
        refs = ET.SubElement(graph, 'references')
        ET.SubElement(refs, 'reference', node='image0', role='body-master', evidence='ev')
        self.graph_path = self.folder / 'lineage.xml'
        ET.ElementTree(graph).write(self.graph_path, encoding='utf-8')
        self.factory = Mock(side_effect=AssertionError('Genealogy must not call OpenAI'))
        self.client = self.enterContext(TestClient(create_app(self.root, {}, service=PlanningService(self.root, {}, self.factory)), base_url='http://127.0.0.1:8770'))

    def graph(self):
        response = self.client.get('/objects/lineage', params={'subject': 'eli'})
        self.assertEqual(response.status_code, 200, response.text)
        return response.json()

    def test_routes_and_data_are_read_only_and_count_disabled_placements(self):
        files = [self.graph_path, self.folder / 'eli.yaml', self.root / '02_pages/page1.xml', *[self.root / source for source in self.images]]
        before = [p.read_bytes() for p in files]
        data = self.graph()
        nodes = {n['id']: n for n in data['nodes']}
        self.assertEqual(nodes['image0']['usageState'], 'used')
        self.assertFalse(nodes['image0']['uses'][0]['active'])
        self.assertAlmostEqual(nodes['image0']['uses'][0]['print']['sizeMm'][1], 3)
        self.assertEqual(nodes['image1']['usageState'], 'unused')
        self.assertEqual(nodes['recipe']['origin'], 'reconstructed')
        self.assertIn('/objects/lineage/image?', nodes['image0']['thumbnail'])
        for route in ('/objects/genealogy', '/mac/objects/genealogy', '/iphone/objects/genealogy'):
            response = self.client.get(route, params={'subject': 'eli', 'image': self.images[0], 'view': 'ancestors'})
            self.assertEqual(response.status_code, 200, response.text)
            self.assertIn('data-genealogy', response.text)
            self.assertIn('/assets/genealogy.js', response.text)
            self.assertNotIn('<script>', response.text)
            self.assertIn("script-src 'self'", response.headers['content-security-policy'])
        browse = self.client.get('/objects/library', params={'path': 'eli'}).json()
        self.assertEqual(browse['lineage_subject'], 'eli')
        self.assertIsNone(self.client.get('/objects/library').json()['lineage_subject'])
        self.assertEqual([p.read_bytes() for p in files], before)
        self.factory.assert_not_called()

    def test_thumbnails_are_exact_graph_members_and_revalidate(self):
        node = self.graph()['nodes'][0]
        url = node['thumbnail']
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200, response.text if response.status_code != 200 else '')
        self.assertEqual(response.headers['content-type'], 'image/webp')
        self.assertEqual(Image.open(io.BytesIO(response.content)).size, (20, 30))
        cached = self.client.get(url, headers={'If-None-Match': response.headers['etag']})
        self.assertEqual(cached.status_code, 304)
        bad = self.client.get('/objects/lineage/image', params={'subject': 'eli', 'node': 'unknown', 'revision': node['sha256']})
        self.assertEqual(bad.status_code, 404)
        Image.new('RGBA', (20, 30), 'white').save(self.root / self.images[0])
        self.assertEqual(self.client.get(url).status_code, 409)
        self.assertEqual(self.client.get('/objects/lineage', params={'subject': 'eli'}).status_code, 422)
        self.factory.assert_not_called()

    def test_archive_thumbnail_missing_graph_and_paths_are_handled(self):
        data = self.graph()
        archive = next(n for n in data['nodes'] if n['id'] == 'image2')
        self.assertEqual(self.client.get(archive['thumbnail']).status_code, 200)
        (self.root / self.images[2]).unlink()
        archive = next(n for n in self.graph()['nodes'] if n['id'] == 'image2')
        self.assertFalse(archive['sourceAvailable'])
        self.assertNotIn('thumbnail', archive)
        for subject in ('../eli', '/etc', 'eli/../../'):
            self.assertIn(self.client.get('/objects/lineage', params={'subject': subject}).status_code, (400, 422))
        self.assertEqual(self.client.get('/objects/lineage', params={'subject': 'missing'}).status_code, 404)
        (self.root / '04_objects/linked').symlink_to(self.folder, target_is_directory=True)
        self.assertEqual(self.client.get('/objects/lineage', params={'subject': 'linked'}).status_code, 422)

    def test_frontend_assets_are_registered_in_contract(self):
        for name in ('genealogy.js', 'genealogy.css'):
            response = self.client.get('/assets/' + name)
            self.assertEqual(response.status_code, 200, response.text)
        self.assertIn('data-object-genealogy', self.client.get('/mac/objects').text)
