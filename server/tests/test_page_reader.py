"""Desktop book pagination uses live pages without changing artwork or PNG APIs."""
import io
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock

from PIL import Image
from starlette.testclient import TestClient

from orchestrator.service import PlanningService
from server.app import create_app
from server.tests.test_window_views import PAGE


class PageReaderTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        (self.root / '02_pages').mkdir()
        source = self.root / '04_objects/eli/storyboard/reference.png'
        source.parent.mkdir(parents=True)
        Image.new('RGB', (100, 140), 'red').save(source)
        for n in (0, 1, 2, 3, 4, 5, 8, 9, 10, 12, 14, 15):
            content = PAGE.replace('page1', f'page{n}').replace('P1W1', f'P{n}W1')
            content = content.replace('height="100" dpi=', 'height="140" dpi=')
            if n == 10:
                content = content.replace('width="100" height="140"', 'throughPage="11" width="200" height="140"', 1)
            if n in (14, 15):
                content = f'<page id="page{n}" version="2" width="100" height="140" dpi="300"><story format="markdown">Text {n}</story><windows/><render/></page>'
            else:
                content = content.replace('<render/>', '<render><layer key="art" id="art" image="04_objects/eli/storyboard/reference.png"/></render>')
            (self.root / f'02_pages/page{n}.xml').write_text(content)
        self.factory = Mock(side_effect=AssertionError('Reader must not call AI'))
        self.runner = Mock(side_effect=AssertionError('Reader must not generate'))
        service = PlanningService(self.root, {}, self.factory, self.runner)
        self.client = self.enterContext(TestClient(create_app(self.root, {}, service=service),
            base_url='http://127.0.0.1:8770'))

    def html(self, number, prefix='mac'):
        response = self.client.get(f'/{prefix}/page/{number}', headers={'Accept': 'text/html'})
        self.assertEqual(response.status_code, 200, response.text)
        return response.text

    def test_even_and_odd_urls_show_same_facing_pages_and_window_links(self):
        before = {p: p.read_bytes() for p in (self.root/'02_pages').iterdir()}
        html = self.html(3)
        self.assertEqual(html, self.html(2))
        self.assertIn('aria-label="Dvojstrana 2–3"', html)
        self.assertIn('viewBox="0 0 200 140"', html)
        self.assertLess(html.index('data-reader-page="2"'), html.index('data-reader-page="3"'))
        for n in (2, 3):
            self.assertIn(f'data-preview-url="/page/{n}?format=webp&amp;max_size=1800"', html)
            self.assertIn(f'href="/mac/page/{n}/window/1"', html)
        self.assertIn('href="/mac/page/1" rel="prev"', html)
        self.assertIn('href="/mac/page/4" rel="next"', html)
        self.assertIn('<option value="/mac/page/2" selected>Dvojstrana 2–3</option>', html)
        self.assertNotIn('<option value="/mac/page/3"', html)
        self.assertEqual(before, {p: p.read_bytes() for p in before})
        self.factory.assert_not_called()
        self.runner.assert_not_called()

    def test_authored_spread_is_not_duplicated_and_second_folio_resolves_to_it(self):
        html = self.html(10)
        self.assertEqual(html, self.html(11))
        self.assertEqual(html.count('data-page-image '), 1)
        self.assertIn('viewBox="0 0 200 140"', html)
        self.assertIn('data-reader-page="10"', html)
        self.assertIn('href="/mac/page/8" rel="prev"', html)
        self.assertIn('href="/mac/page/12" rel="next"', html)
        self.assertNotIn('/page/11?', html)

    def test_authored_first_spread_pairs_one_two_and_then_three_four(self):
        (self.root/'02_pages/layout.xml').write_text(
            '<layout version="1" firstSpread="1" targetWindowsPerPage="3" frame="film-C" approvedThroughPage="2"/>')
        html = self.html(1)
        self.assertEqual(html, self.html(2))
        self.assertIn('aria-label="Dvojstrana 1–2"', html)
        self.assertLess(html.index('data-reader-page="1"'), html.index('data-reader-page="2"'))
        self.assertIn('href="/mac/page/3" rel="next"', html)
        following = self.html(3)
        self.assertEqual(following, self.html(4))
        self.assertIn('aria-label="Dvojstrana 3–4"', following)
        self.assertIn('href="/mac/page/1" rel="prev"', following)

    def test_authored_first_spread_preserves_missing_left_partner_position(self):
        (self.root/'02_pages/layout.xml').write_text('<layout version="1" firstSpread="1"/>')
        html = self.html(8)
        self.assertIn('aria-label="Stránka 7"', html)
        self.assertIn('data-reader-page="8"', html)
        self.assertIn('x="100" y="0" width="100" height="140"', html)

    def test_cover_opening_and_missing_partner_keep_their_artwork_whole(self):
        for n in (0, 1):
            html = self.html(n)
            self.assertNotIn('book-sheet', html)
            self.assertEqual(html.count('data-page-image '), 1)
        last = self.html(12)
        self.assertIn('data-reader-page="12"', last)
        self.assertIn('aria-label="Stránka 13"', last)
        self.assertIn('Stránka zatím není připravená.', last)
        self.assertNotIn('/page/13?', last)

    def test_missing_left_partner_keeps_odd_page_on_the_right(self):
        content = (self.root/'02_pages/page3.xml').read_text().replace('page3','page7').replace('P3W1','P7W1')
        (self.root/'02_pages/page7.xml').write_text(content)
        html = self.html(7)
        self.assertIn('aria-label="Stránka 6"', html)
        self.assertIn('x="100" y="0" width="100" height="140"', html)
        self.assertNotIn('/page/6?', html)
        self.assertIn('href="/mac/page/7/window/1"', html)
        self.assertIn('href="/mac/export"', html)

    def test_planned_pair_retains_both_texts_and_planning_actions(self):
        html = self.html(15)
        self.assertIn('Dvojstrana 14–15', html)
        for n in (14, 15):
            self.assertIn(f'Text {n}', html)
            self.assertIn(f'data-plan-url="/page/{n}/windows"', html)
        self.assertNotIn('data-page-preview-url=', html)

    def test_phone_and_explicit_png_still_return_one_page(self):
        html = self.html(3, 'iphone')
        self.assertNotIn('book-sheet', html)
        self.assertNotIn('data-reader-page="2"', html)
        self.assertIn('href="/iphone/page/2" rel="prev"', html)
        self.assertIn('href="/iphone/page/4" rel="next"', html)
        self.assertIn('data-preview-url="/page/3?format=webp&amp;max_size=1408"', html)
        automatic = self.client.get('/page/3', headers={'Accept': 'text/html'})
        self.assertIn('Dvojstrana 2–3', automatic.text)
        png = self.client.get('/page/3?format=png&max_size=0', headers={'Accept': 'text/html'})
        self.assertEqual(png.status_code, 200)
        self.assertEqual(Image.open(io.BytesIO(png.content)).size, (100, 140))

