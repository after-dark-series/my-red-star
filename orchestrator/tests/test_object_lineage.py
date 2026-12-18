"""Ancestry must not turn guesses, modified PNGs or descendants into approvals."""

from pathlib import Path
import hashlib
import tempfile
import unittest
import xml.etree.ElementTree as ET

from PIL import Image
import yaml

from orchestrator.object_lineage import LineageError, digest, export_html, load_lineage


class ObjectLineageTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / '02_pages').mkdir()
        (self.root / '02_pages/page1.xml').write_text('<page><render/></page>')
        (self.root / '04_objects/eli').mkdir(parents=True)
        self.doc = ET.Element('objectLineage', version='1', subject='eli', catalog='04_objects/eli/eli.yaml')
        scope = ET.SubElement(self.doc, 'scope', chapter='01_chapters/chapter1.md', firstPage='1', lastPage='1')
        ET.SubElement(scope, 'page', source='02_pages/page1.xml')
        evidence = ET.SubElement(self.doc, 'evidence')
        record = ET.SubElement(evidence, 'record', id='ev', source='02_pages/page1.xml', sha256=digest(self.root / '02_pages/page1.xml'), locator='fixture')
        ET.SubElement(record, 'excerpt').text = 'Retained historical evidence'
        self.nodes = ET.SubElement(self.doc, 'nodes')
        self.catalog = {'styles': {'storyboard': {}}}
        for i, status in [(1, 'approved'), (2, 'generated')]:
            source = f'04_objects/eli/{i}.png'
            Image.new('RGBA', (20, 30), (i * 100, 0, 0, 255)).save(self.root / source)
            sha = digest(self.root / source)
            self.catalog['styles']['storyboard'][str(i)] = {'image': source, 'sha256': sha, 'status': status}
            n = ET.SubElement(self.nodes, 'image', id=f'img{i}', source=source, sha256=sha, width='20', height='30', style='storyboard', scope='chapter', entry=str(i), evidence='ev')
            ET.SubElement(n, 'label').text = f'Image {i}'
        prompt = ET.SubElement(self.nodes, 'prompt', id='prompt', origin='reconstructed', sha256=hashlib.sha256(b'new recipe').hexdigest(), evidence='ev')
        ET.SubElement(prompt, 'label').text = 'New recipe'
        ET.SubElement(prompt, 'text').text = 'new recipe'
        self.edges = ET.SubElement(self.doc, 'edges')
        ET.SubElement(self.edges, 'edge', id='parent', attrib={'from': 'img1', 'to': 'img2', 'role': 'source', 'certainty': 'documented', 'evidence': 'ev'})
        recipe = ET.SubElement(self.edges, 'edge', id='recipe', attrib={'from': 'prompt', 'to': 'img2', 'role': 'prompt', 'certainty': 'proposed', 'evidence': 'ev'})
        ET.SubElement(recipe, 'note').text = 'Proposed reconstruction, not historical use'
        self.refs = ET.SubElement(self.doc, 'references')
        self.path = self.root / '04_objects/eli/lineage.xml'

    def load(self):
        (self.root / '04_objects/eli/eli.yaml').write_text(yaml.safe_dump(self.catalog))
        ET.ElementTree(self.doc).write(self.path, encoding='utf-8')
        return load_lineage(self.root, self.path)

    def test_deleted_disabled_history_is_warned_and_active_missing_is_rejected(self):
        page = self.root / '02_pages/page1.xml'
        page.write_text('<page><render><layer id="retired" image="04_objects/eli/deleted.png" disabled="true"/></render></page>')
        graph = self.load()
        self.assertTrue(any('historická karta bez PNG' in warning for warning in graph['warnings']))
        self.assertFalse((self.root / '04_objects/eli/deleted.png').exists())
        page.write_text(page.read_text().replace('disabled="true"', 'disabled="false"'))
        with self.assertRaisesRegex(LineageError, 'chybí obrázek'):
            self.load()

    def test_approval_is_hash_bound_and_not_inherited(self):
        graph = self.load()
        nodes = {n['id']: n for n in graph['nodes']}
        self.assertTrue(nodes['img1']['approved'])
        self.assertFalse(nodes['img2']['approved'])
        Image.new('RGBA', (20, 30), 'white').save(self.root / '04_objects/eli/1.png')
        with self.assertRaisesRegex(LineageError, 'jiný SHA-256'):
            self.load()

    def test_catalog_hash_drift_does_not_keep_approval(self):
        self.catalog['styles']['storyboard']['1']['sha256'] = '0' * 64
        with self.assertRaisesRegex(LineageError, 'Katalog neodpovídá'):
            self.load()

    def test_recorded_rename_keeps_hash_bound_history_and_current_usage(self):
        import json
        old = '04_objects/eli/1.png'
        new = '04_objects/eli/storyboard/p1w1-eli.png'
        target = self.root/new
        target.parent.mkdir()
        (self.root/old).rename(target)
        (self.root/'orchestrator').mkdir()
        (self.root/'orchestrator/asset_relocations.json').write_text(json.dumps({'version':1,'assets':{old:{'target':new}}}))
        self.catalog['styles']['storyboard']['1']['image'] = new
        (self.root/'02_pages/page1.xml').write_text(f'<page><render><layer id="current" image="{new}"/></render></page>')
        node = next(n for n in self.load()['nodes'] if n['id'] == 'img1')
        self.assertEqual(node['source'], old)
        self.assertTrue(node['approved'])
        self.assertEqual(node['uses'][0]['page'], 'page1')
        self.catalog['styles']['storyboard']['1']['sha256'] = '0'*64
        with self.assertRaisesRegex(LineageError, 'Katalog neodpovídá'):
            self.load()

    def test_archived_catalog_entry_keeps_its_history_and_exact_hash(self):
        entry = self.catalog['styles']['storyboard'].pop('2')
        entry['status'] = 'historical-withdrawn'
        self.catalog['archived_styles'] = {'storyboard': {'2': entry}}
        node = next(n for n in self.load()['nodes'] if n['id'] == 'img2')
        self.assertEqual(node['status'], 'historical-withdrawn')
        self.assertFalse(node['approved'])
        entry['sha256'] = '0' * 64
        with self.assertRaisesRegex(LineageError, 'Katalog neodpovídá'):
            self.load()

    def test_reconstructed_prompt_cannot_be_historical_evidence(self):
        self.edges.find("edge[@id='recipe']").set('certainty', 'documented')
        with self.assertRaisesRegex(LineageError, 'není historický doklad'):
            self.load()

    def test_cycles_and_missing_parents_are_rejected(self):
        self.edges.find("edge[@id='parent']").set('from', 'missing')
        with self.assertRaisesRegex(LineageError, 'Neplatná hrana'):
            self.load()
        self.edges.find("edge[@id='parent']").set('from', 'img1')
        ET.SubElement(self.edges, 'edge', id='cycle', attrib={'from': 'img2', 'to': 'img1', 'role': 'source', 'certainty': 'documented', 'evidence': 'ev'})
        with self.assertRaisesRegex(LineageError, 'cyklus'):
            self.load()

    def test_new_page_object_must_be_in_inventory(self):
        (self.root / '02_pages/page1.xml').write_text('<page><render><layer image="04_objects/eli/new.png"/></render></page>')
        with self.assertRaisesRegex(LineageError, 'chybí obrázek použitý'):
            self.load()

    def test_evidence_excerpt_survives_missing_export(self):
        self.doc.find('evidence/record').set('source', 'exports/removed.json')
        graph = self.load()
        self.assertEqual(graph['evidence']['ev']['state'], 'excerpt-only')
        self.assertEqual(graph['evidence']['ev']['excerpt'], 'Retained historical evidence')

    def test_archived_raw_input_can_be_absent_but_canonical_image_cannot(self):
        node = self.nodes.find("image[@id='img1']")
        node.set('scope', 'archive')
        (self.root / node.get('source')).unlink()
        with self.assertRaisesRegex(LineageError, 'chybí nebo má jiný SHA-256'):
            self.load()
        node.set('source', 'exports/sources/old-key.png')
        del node.attrib['entry']
        graph = self.load()
        self.assertFalse(graph['nodes'][0]['sourceAvailable'])
        self.assertEqual(graph['nodes'][0]['sha256'], node.get('sha256'))
        output = self.root / 'exports/preview/index.html'
        export_html(self.root, graph, output)
        self.assertEqual(len(list((output.parent / 'thumbnails').glob('*.jpg'))), 1)

    def test_present_archive_with_wrong_hash_is_rejected(self):
        node = self.nodes.find("image[@id='img1']")
        node.set('scope', 'archive')
        node.set('source', 'exports/sources/old-key.png')
        del node.attrib['entry']
        archive = self.root / node.get('source')
        archive.parent.mkdir(parents=True)
        Image.new('RGBA', (20, 30), 'white').save(archive)
        with self.assertRaisesRegex(LineageError, 'jiný SHA-256'):
            self.load()

    def test_explicitly_removed_history_keeps_original_path_hash_and_edges(self):
        node = self.nodes.find("image[@id='img1']")
        source, sha = node.get('source'), node.get('sha256')
        node.set('scope', 'archive'); node.set('removed', 'true')
        del node.attrib['entry']
        ET.SubElement(node, 'note').text = 'Author explicitly removed this obsolete variant; approval evidence retained.'
        (self.root/source).unlink()
        graph = self.load()
        retired = next(n for n in graph['nodes'] if n['id'] == 'img1')
        self.assertEqual((retired['source'], retired['sha256']), (source, sha))
        self.assertFalse(retired['sourceAvailable'])
        self.assertEqual(retired['status'], 'retired')
        self.assertFalse(retired['approved'])
        self.assertTrue(any(e['from'] == 'img1' and e['to'] == 'img2' for e in graph['edges']))
        self.catalog['identity_reference'] = source
        with self.assertRaisesRegex(LineageError, 'odstraněného historického'):
            self.load()

    def test_removed_history_still_rejects_an_existing_changed_raster(self):
        node = self.nodes.find("image[@id='img1']")
        node.set('scope', 'archive'); node.set('removed', 'true')
        del node.attrib['entry']
        ET.SubElement(node, 'note').text = 'Explicit removal evidence.'
        Image.new('RGBA', (20, 30), 'white').save(self.root/node.get('source'))
        with self.assertRaisesRegex(LineageError, 'jiný SHA-256'):
            self.load()

    def test_paths_and_unknown_schema_are_rejected(self):
        self.nodes.find('image').set('source', '../../outside.png')
        with self.assertRaisesRegex(LineageError, 'mimo projekt'):
            self.load()
        self.nodes.find('image').set('source', '04_objects/eli/1.png')
        self.nodes.find('image').set('approved', 'true')
        with self.assertRaisesRegex(LineageError, 'Neznámá'):
            self.load()

    def test_primary_is_current_catalog_selection_not_an_approval(self):
        self.catalog['identity_reference'] = '04_objects/eli/2.png'
        ET.SubElement(self.refs, 'reference', node='img2', role='body-master', evidence='ev')
        self.assertFalse(self.load()['nodes'][1]['approved'])
        self.refs.find('reference').set('node', 'img1')
        with self.assertRaisesRegex(LineageError, 'reference neodpovídá'):
            self.load()

    def test_disabled_layer_is_used_and_catalog_approval_does_not_define_use(self):
        page = self.root / '02_pages/page1.xml'
        page.write_text('<page><render><layer key="off" id="off" image="04_objects/eli/2.png" disabled="true" layersDisabled="true"/></render></page>')
        before = page.read_bytes()
        graph = self.load()
        nodes = {n['id']: n for n in graph['nodes']}
        self.assertEqual(nodes['img2']['usageState'], 'used')
        self.assertFalse(nodes['img2']['uses'][0]['active'])
        self.assertFalse(nodes['img2']['uses'][0]['layersActive'])
        self.assertEqual(nodes['img1']['usageState'], 'unused')
        self.assertTrue(nodes['img1']['approved'])
        self.assertEqual(page.read_bytes(), before)

    def test_usage_in_another_chapter_counts_but_scene_reference_is_not_placement(self):
        (self.root / '02_pages/page1.xml').write_text('<page><windows><window><scene><object source="04_objects/eli/2.png"/></scene></window></windows><render/></page>')
        (self.root / '02_pages/page12.xml').write_text('<page><render><layer key="later" id="later" image="04_objects/eli/1.png" disabled="true"/></render></page>')
        nodes = {n['id']: n for n in self.load()['nodes']}
        self.assertEqual(nodes['img1']['usageState'], 'used')
        self.assertEqual(nodes['img1']['uses'][0]['page'], 'page12')
        self.assertEqual(nodes['img2']['usageState'], 'unused')

    def test_each_use_has_own_print_size_after_rotation_anchor_and_clip(self):
        (self.root / '02_pages/page1.xml').write_text('''<page width="200" height="200" dpi="254"><render>
          <layer key="small" id="small" image="04_objects/eli/1.png" x="10" y="10" scale="0.5" disabled="true"/>
          <layer key="rotated" id="rotated" image="04_objects/eli/1.png" x="100" y="100" anchor="center" scale="2" rotation="90">
            <clip x0="85" y0="90" x1="115" y1="110"/>
          </layer>
        </render></page>''')
        node = next(n for n in self.load()['nodes'] if n['id'] == 'img1')
        small, rotated = [u['print'] for u in node['uses']]
        for actual, expected in zip(small['sizeMm'], [1, 1.5]):
            self.assertAlmostEqual(actual, expected)
        for actual, expected in zip(rotated['sizeMm'], [3, 2]):
            self.assertAlmostEqual(actual, expected)
        self.assertEqual(rotated['boundsPagePx'], [85, 90, 115, 110])
        self.assertEqual(small['sourceCanvasPx'], [20, 30])
        self.assertEqual(small['effectivePpi'], [508, 508])
        self.assertFalse(small['samplingVerified'])

    def test_transparent_padding_is_excluded_and_page_boundary_clips(self):
        source = self.root / '04_objects/eli/1.png'
        image = Image.new('RGBA', (20, 30))
        image.paste((0, 0, 0, 255), (5, 10, 15, 20))
        image.save(source)
        self.catalog['styles']['storyboard']['1']['sha256'] = digest(source)
        self.nodes.find("image[@id='img1']").set('sha256', digest(source))
        (self.root / '02_pages/page1.xml').write_text('''<page width="200" height="200" dpi="254"><render>
          <layer key="a" id="a" image="04_objects/eli/1.png"/>
          <layer key="b" id="b" image="04_objects/eli/1.png" x="-10" y="0"/>
        </render></page>''')
        uses = next(n for n in self.load()['nodes'] if n['id'] == 'img1')['uses']
        for actual, expected in zip(uses[0]['print']['sizeMm'], [1, 1]):
            self.assertAlmostEqual(actual, expected)
        for actual, expected in zip(uses[1]['print']['sizeMm'], [.5, 1]):
            self.assertAlmostEqual(actual, expected)
        self.assertEqual(uses[0]['print']['sourceAlphaBoundsPx'], [5, 10, 15, 20])

    def test_html_export_keeps_prompt_text_inert(self):
        value = '</script><script>alert(1)</script>'
        self.nodes.find('prompt/text').text = value
        self.nodes.find('prompt').set('sha256', hashlib.sha256(value.encode()).hexdigest())
        graph = self.load()
        output = self.root / 'exports/lineage/index.html'
        export_html(self.root, graph, output)
        self.assertNotIn(value, output.read_text())
        self.assertEqual(len(list((output.parent / 'thumbnails').glob('*.jpg'))), 2)
