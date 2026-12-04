"""Export uses current canonical text, inclusive ranges and immutable downloads."""
import hashlib
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock

from starlette.testclient import TestClient
from orchestrator.planning import locked
from orchestrator.service import PlanningService
from orchestrator.text_export import TextExport
from server.app import create_app


def page(number, windows):
    scenes = ''.join(f'''<window id="P{number}W{w}" version="1">
<description>Aktuální scéna {number}.{w}. Žádný archiv.</description><scene/>
<generation><bubbles><bubble speaker="daniel"><text>Živá replika {number}.{w}.</text></bubble></bubbles>
<labels><label><text>Mezitím.</text></label></labels><sound><text>Ťuk.</text></sound></generation></window>''' for w in windows)
    return f'''<page id="page{number}" version="2" width="200" height="100" dpi="300">
<story format="markdown"># Příběh {number}\n\nText stránky {number} s diakritikou.\n\n## P{number}W{windows[0]} — Název okna</story>
<windows>{scenes}</windows><render/></page>'''


class ExportTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        (self.root / '02_pages').mkdir()
        for n, windows in [(2, [1, 4]), (10, [1])]:
            (self.root / f'02_pages/page{n}.xml').write_text(page(n, windows))
        (self.root / '02_pages/page2-backup.xml').write_text('Not a canonical page')
        self.factory = Mock(side_effect=AssertionError('Export must never call AI'))
        self.runner = Mock(side_effect=AssertionError('Export must never render'))
        service = PlanningService(self.root, {'OPENAI_API_KEY':'secret-sentinel'}, self.factory, self.runner)
        self.client = self.enterContext(TestClient(create_app(self.root, {}, service=service),
            base_url='http://127.0.0.1:8770'))

    def authored(self):
        return {p.name:p.read_bytes() for p in (self.root / '02_pages').glob('*')}

    def test_index_numeric_order_stable_ids_and_read_only_html_on_both_profiles(self):
        before = self.authored()
        data = self.client.get('/export/index').json()
        self.assertEqual([p['number'] for p in data['pages']], [2, 10])
        self.assertEqual([w['id'] for w in data['windows']], ['P2W1','P2W4','P10W1'])
        self.assertIn('Název okna', data['windows'][0]['title'])
        for prefix in ('', '/mac', '/iphone'):
            response = self.client.get(prefix + '/export')
            self.assertEqual(response.status_code, 200, response.text)
            self.assertIn('Export komiksu', response.text)
            self.assertIn('PDF — komiks', response.text)
            self.assertIn('/assets/export.js', response.text)
            self.assertIn('Uložit do Souborů', response.text)
        for asset in ('export.js', 'export.css'):
            self.assertEqual(self.client.get('/assets/' + asset).status_code, 200)
        self.assertIn('href="/mac/export"', self.client.get('/mac').text)
        self.assertEqual(self.authored(), before)
        self.factory.assert_not_called(); self.runner.assert_not_called()

    def test_page_ranges_are_inclusive_and_read_current_xml_instead_of_print_cache(self):
        for options, contains, excludes in [({}, [2,10], []), ({'page_from':10}, [10], [2]),
                ({'page_to':2}, [2], [10]), ({'page_from':2,'page_to':2}, [2], [10])]:
            response = self.client.post('/export/txt/download', json=options)
            self.assertEqual(response.status_code, 200, response.text)
            self.assertTrue(response.headers['content-type'].startswith('text/plain'))
            self.assertIn('attachment; filename="my-red-star-stranky-', response.headers['content-disposition'])
            self.assertEqual(response.headers['cache-control'], 'no-store')
            self.assertEqual(response.headers['x-content-sha256'], hashlib.sha256(response.content).hexdigest())
            for n in contains:
                self.assertIn(f'Text stránky {n} s diakritikou.', response.text)
            for n in excludes:
                self.assertNotIn(f'Text stránky {n} s diakritikou.', response.text)
            self.assertNotIn('secret-sentinel', response.text)
        path = self.root / '02_pages/page2.xml'
        path.write_text(path.read_text().replace('Text stránky 2', 'Novější text stránky 2'))
        fresh = self.client.post('/export/txt/download', json={'page_to':2})
        self.assertIn('Novější text stránky 2', fresh.text)
        self.assertFalse((self.root / '06_print').exists())
        self.factory.assert_not_called(); self.runner.assert_not_called()

    def test_one_window_and_cross_page_window_range_include_live_dialogue_and_labels(self):
        one = self.client.post('/export/txt/download', json={'window_from':'P2W4','window_to':'P2W4'})
        self.assertEqual(one.status_code, 200, one.text)
        for text in ['Aktuální scéna 2.4.', 'daniel: Živá replika 2.4.', 'Popisek: Mezitím.', 'Zvuk: Ťuk.']:
            self.assertIn(text, one.text)
        self.assertNotIn('Aktuální scéna 2.1.', one.text)
        cross = self.client.post('/export/txt/download', json={'window_from':'P2W4','window_to':'P10W1'})
        self.assertIn('Aktuální scéna 10.1.', cross.text)
        self.assertNotIn('Aktuální scéna 2.1.', cross.text)
        self.assertLess(cross.text.index('Aktuální scéna 2.4.'), cross.text.index('Aktuální scéna 10.1.'))
        self.assertIn('my-red-star-okna-P2W4-P10W1.txt', cross.headers['content-disposition'])

    def test_invalid_ranges_preserve_sources_and_never_return_a_download(self):
        before = self.authored()
        for options in [{'page_from':10,'page_to':2}, {'page_from':3}, {'window_from':'P2W2'},
                {'window_from':'P10W1','window_to':'P2W4'}, {'page_from':2,'window_to':'P10W1'}]:
            response = self.client.post('/export/txt/download', json=options)
            self.assertEqual(response.status_code, 422, response.text)
            self.assertNotIn('content-disposition', response.headers)
        for options in [{'path':'/etc/passwd'}, {'page_from':True}, {'page_from':-1},
                {'window_from':'../../private'}, {'page_to':'2'}]:
            self.assertEqual(self.client.post('/export/txt/download', json=options).status_code, 400)
        self.assertEqual(self.authored(), before)

    def test_history_is_excluded_and_captured_download_cannot_be_replaced(self):
        path = self.root / '02_pages/page2.xml'
        path.write_text(path.read_text().replace('<generation>', '<generation><composition><snapshot><description>Historical secret.</description></snapshot></composition>', 1))
        exporter = TextExport(self.root)
        old = exporter.download({'window_to':'P2W1'})
        self.assertNotIn(b'Historical secret.', old['data'])
        path.write_text(path.read_text().replace('Aktuální scéna 2.1.', 'Změněná scéna 2.1.'))
        fresh = exporter.download({'window_to':'P2W1'})
        self.assertIn('Aktuální scéna 2.1.', old['data'].decode())
        self.assertIn('Změněná scéna 2.1.', fresh['data'].decode())
        self.assertNotEqual(old['sha256'], fresh['sha256'])

    def test_legacy_live_instruction_is_exported_without_migrating_the_window(self):
        path = self.root / '02_pages/page2.xml'
        source = path.read_text().replace('<description>Aktuální scéna 2.1. Žádný archiv.</description>', '', 1)
        source = source.replace('<generation>', '<generation><composition><instruction>Starší živé zadání.</instruction></composition>', 1)
        path.write_text(source)
        result = self.client.post('/export/txt/download', json={'window_to':'P2W1'})
        self.assertEqual(result.status_code, 200, result.text)
        self.assertIn('Starší živé zadání.', result.text)
        self.assertEqual(path.read_text(), source)

    def test_busy_book_malformed_xml_empty_book_and_cover_page(self):
        with locked(self.root):
            self.assertEqual(self.client.get('/export/index').status_code, 409)
            self.assertEqual(self.client.post('/export/txt/download', json={}).status_code, 409)
        path = self.root / '02_pages/page2.xml'
        path.write_text('<broken')
        self.assertEqual(self.client.post('/export/txt/download', json={}).status_code, 422)
        for path in (self.root / '02_pages').glob('*.xml'):
            path.unlink()
        self.assertEqual(self.client.get('/export/index').json(), {'pages':[], 'windows':[]})
        self.assertEqual(self.client.post('/export/txt/download', json={}).status_code, 422)
        (self.root / '02_pages/page0.xml').write_text(page(0,[1]))
        response = self.client.post('/export/txt/download', json={'page_from':0,'page_to':0})
        self.assertEqual(response.status_code, 200, response.text)
        self.assertIn('Obálka', response.text)

    def test_symlink_cannot_export_text_from_outside_the_book(self):
        with tempfile.TemporaryDirectory() as outside:
            source = Path(outside) / 'page1.xml'
            source.write_text(page(1,[1]))
            (self.root / '02_pages/page1.xml').symlink_to(source)
            response = self.client.post('/export/txt/download', json={})
            self.assertEqual(response.status_code, 422)

    def test_alias_cannot_repeat_another_page_under_a_different_number(self):
        (self.root / '02_pages/page1.xml').symlink_to(self.root / '02_pages/page2.xml')
        self.assertEqual(self.client.get('/export/index').status_code, 422)
