"""Exercise real HTTP color-key edits using disposable catalog images only."""
import io
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

from PIL import Image, PngImagePlugin
from starlette.testclient import TestClient

from orchestrator import background, planning
from orchestrator.service import PlanningService
from server.app import create_app


class BackgroundTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.path = self.root / '04_objects/eli/storyboard/pose.png'
        self.path.parent.mkdir(parents=True)
        self.factory = Mock(side_effect=AssertionError('No OpenAI'))
        self.service = PlanningService(self.root, {}, client_factory=self.factory)
        self.client = self.enterContext(TestClient(create_app(self.root, {}, service=self.service),
                                                   base_url='http://127.0.0.1:8770'))
        self.body = {'type': 'storyboard', 'name': 'pose.png', 'rgb': '#00FF00'}
        self.url = '/object/eli/remove-background'
        self.image()

    def image(self, rgb=(0, 255, 0)):
        pixels = [(*rgb, 255), (255, 255, 255, 255), (31, 42, 53, 128),
                  (*rgb, 128), (0, 0, 0, 0), (0, 254, 0, 255)]
        image = Image.new('RGBA', (3, 2))
        image.putdata(pixels)
        metadata = PngImagePlugin.PngInfo()
        metadata.add_text('note', 'test metadata')
        image.save(self.path, dpi=(300, 300), pnginfo=metadata)
        return pixels

    def test_exact_colors_preserve_other_pixels_and_repeat_without_writing(self):
        for rgb in ((0, 255, 0), (255, 0, 255), (12, 34, 56), (255, 255, 255)):
            with self.subTest(rgb=rgb):
                pixels = self.image(rgb)
                self.path.chmod(0o640)
                response = self.client.post(self.url, json={**self.body, 'rgb': '#' + ''.join(f'{value:02x}' for value in rgb)})
                self.assertEqual(response.status_code, 200, response.text)
                expected = [(0, 0, 0, 0) if p[:3] == rgb and p[3] else p for p in pixels]
                self.assertEqual(response.headers['content-type'], 'image/png')
                self.assertEqual(response.content, self.path.read_bytes())
                with Image.open(io.BytesIO(response.content)) as result:
                    self.assertEqual(result.mode, 'RGBA')
                    self.assertEqual(result.size, (3, 2))
                    self.assertEqual(list(result.getdata()), expected)
                    self.assertAlmostEqual(result.info['dpi'][0], 300, places=1)
                    self.assertEqual(result.text['note'], 'test metadata')
                self.assertEqual(self.path.stat().st_mode & 0o777, 0o640)
                before, mtime = self.path.read_bytes(), self.path.stat().st_mtime_ns
                again = self.client.post(self.url, json={**self.body, 'rgb': '#' + ''.join(f'{value:02x}' for value in rgb)})
                self.assertEqual(again.status_code, 422, again.text)
                self.assertIn('Žádné viditelné pixely', again.json()['error']['message'])
                self.assertEqual((self.path.read_bytes(), self.path.stat().st_mtime_ns), (before, mtime))
        self.factory.assert_not_called()
        self.assertFalse((self.root / 'orchestrator/usage.json').exists())
        self.assertEqual(list(self.path.parent.iterdir()), [self.path])

    def test_invalid_request_missing_asset_and_invalid_png_leave_original(self):
        before = self.path.read_bytes()
        for body in ({}, {**self.body, 'extra': 1}, {**self.body, 'type': '../storyboard'},
                     {**self.body, 'name': '../pose.png'}, {**self.body, 'rgb': [0, 256, 0]},
                     {**self.body, 'rgb': [0, 1]}, {**self.body, 'rgb': [True, 0, 0]},
                     {**self.body, 'rgb': [0, 255, 0]}, {**self.body, 'rgb': [0.5, 0, 0]},
                     *({**self.body, 'rgb': value} for value in
                       ('00FF00', '#0F0', '#00FF0000', '#00GG00', '#00FF00\n', '', None, 65280))):
            response = self.client.post(self.url, json=body)
            self.assertEqual(response.status_code, 400, response.text)
            self.assertEqual(self.path.read_bytes(), before)
        for url, body in (('/object/missing/remove-background', self.body),
                          (self.url, {**self.body, 'name': 'missing.png'})):
            self.assertEqual(self.client.post(url, json=body).status_code, 404)
        self.path.write_bytes(b'not an image')
        self.assertEqual(self.client.post(self.url, json=self.body).status_code, 422)
        self.assertEqual(self.path.read_bytes(), b'not an image')

    def test_only_transparent_matches_return_error_without_writing(self):
        image = Image.new('RGBA', (2, 1))
        image.putdata([(0, 255, 0, 0), (0, 254, 0, 255)])
        image.save(self.path)
        before, mtime = self.path.read_bytes(), self.path.stat().st_mtime_ns
        response = self.client.post(self.url, json=self.body)
        self.assertEqual(response.status_code, 422, response.text)
        self.assertIn('#00FF00', response.json()['error']['message'])
        self.assertEqual((self.path.read_bytes(), self.path.stat().st_mtime_ns), (before, mtime))

    def test_symlink_cannot_edit_other_catalog_image(self):
        other = self.root / '04_objects/other/storyboard/pose.png'
        other.parent.mkdir(parents=True)
        self.path.rename(other)
        self.path.symlink_to(other)
        before = other.read_bytes()
        self.assertEqual(self.client.post(self.url, json=self.body).status_code, 422)
        self.assertEqual(other.read_bytes(), before)

    def test_busy_locks_and_concurrent_edit_do_not_overwrite(self):
        before = self.path.read_bytes()
        with self.service.creation_lock:
            self.assertEqual(self.client.post(self.url, json=self.body).status_code, 409)
        with planning.locked(self.root):
            self.assertEqual(self.client.post(self.url, json=self.body).status_code, 409)
        self.assertEqual(self.path.read_bytes(), before)
        original = background.remove_rgb
        def concurrent(source, rgb):
            result = original(source, rgb)
            self.path.write_bytes(b'concurrent user edit')
            return result
        with patch.object(background, 'remove_rgb', side_effect=concurrent):
            response = self.client.post(self.url, json=self.body)
        self.assertEqual(response.status_code, 409, response.text)
        self.assertEqual(self.path.read_bytes(), b'concurrent user edit')
        self.assertEqual(list(self.path.parent.iterdir()), [self.path])

    def test_encoding_failure_preserves_source(self):
        before = self.path.read_bytes()
        with patch.object(Image.Image, 'save', side_effect=OSError('disk full')):
            with self.assertRaises(OSError):
                self.service.remove_background('eli', self.body)
        self.assertEqual(self.path.read_bytes(), before)
        self.assertEqual(list(self.path.parent.iterdir()), [self.path])
