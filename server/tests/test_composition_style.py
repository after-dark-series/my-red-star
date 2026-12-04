"""Complete raster conversions use native sampling and never activate page XML."""
import base64
import io
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock

from PIL import Image, ImageDraw

from orchestrator.object_style import ObjectStyleService, digest
from render.resolution import read_registry


class CompositionStyleTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.source = '03_composition/storyboard/002_003/P2W1.png'
        self.output = '03_composition/foglar/002_003/P2W1.png'
        path = self.root/self.source
        path.parent.mkdir(parents=True)
        image = Image.new('RGBA', (80, 120))
        ImageDraw.Draw(image).rectangle((20, 10, 60, 110), fill='white', outline='black')
        image.save(path)
        self.sdk = Mock()
        self.sdk.images.edit.side_effect = self.respond
        self.factory = Mock(return_value=self.sdk)
        self.service = ObjectStyleService(self.root, {'OPENAI_API_KEY': 'test-only'}, self.factory)

    def respond(self, **kwargs):
        stream = io.BytesIO()
        Image.open(kwargs['image'][0]).save(stream, format='PNG')
        return SimpleNamespace(data=[SimpleNamespace(b64_json=base64.b64encode(stream.getvalue()).decode())])

    def test_cutout_keeps_white_interior_and_never_creates_library_or_xml(self):
        before = (self.root/self.source).read_bytes()
        result = self.service.convert_composition(self.source, self.output, 20, expected_source=digest(before))
        self.assertEqual((self.root/self.source).read_bytes(), before)
        with Image.open(self.root/self.output) as image:
            self.assertEqual(image.size, (473, 709))
            self.assertEqual(image.getchannel('A').getextrema(), (0, 255))
            self.assertEqual(image.getpixel((236, 350)), (255, 255, 255, 255))
        self.assertEqual(read_registry(self.root)[result['sha256']]['samples_per_output_pixel'], [1, 1])
        self.assertFalse((self.root/'04_objects').exists())
        self.assertFalse((self.root/'02_pages').exists())
        self.assertEqual(result['integration'], 'not-activated')

    def test_opaque_rectangle_stays_filled(self):
        Image.new('RGB', (80, 120), 'white').save(self.root/self.source)
        original_respond = self.sdk.images.edit.side_effect
        def fringe(**kwargs):
            image = Image.open(kwargs['image'][0]).copy()
            # A provider's key-colored fringe must not punch holes into a panel.
            ImageDraw.Draw(image).rectangle((0, 0, 30, image.height), fill='#00FF00')
            stream = io.BytesIO(); image.save(stream, format='PNG'); stream.seek(0)
            return original_respond(image=[stream])
        self.sdk.images.edit.side_effect = fringe
        self.service.convert_composition(self.source, self.output, 20)
        with Image.open(self.root/self.output) as image:
            self.assertEqual(image.getchannel('A').getextrema(), (255, 255))

    def test_color_residue_becomes_gray_without_removing_subject_alpha(self):
        image = Image.open(self.root/self.source).convert('RGBA')
        ImageDraw.Draw(image).rectangle((25, 20, 55, 100), fill='#0000FF')
        image.save(self.root/self.source)
        result = self.service.convert_composition(self.source, self.output, 20)
        with Image.open(self.root/self.output) as image:
            r, g, b, a = image.getpixel((236, 350))
            self.assertEqual((r, g, b, a), (29, 29, 29, 255))
        self.assertEqual(read_registry(self.root)[result['sha256']]['samples_per_output_pixel'], [1, 1])

    def test_bad_scope_hash_size_and_existing_target_never_call_provider(self):
        for args, kwargs in [
            ((self.source, self.output, 20), {'generation_ppi': 599}),
            ((self.source, self.output, 20), {'expected_source': 'wrong'}),
            ((self.source, '04_objects/max/foglar/P2W1.png', 20), {}),
            ((self.source, '03_composition/foglar/004_005/P2W1.png', 20), {}),
            ((self.source, self.output, 420), {}),
        ]:
            with self.subTest(args=args, kwargs=kwargs), self.assertRaises(Exception):
                self.service.convert_composition(*args, **kwargs)
        output = self.root/self.output
        output.parent.mkdir(parents=True)
        output.write_bytes(b'another author')
        with self.assertRaises(Exception):
            self.service.convert_composition(self.source, self.output, 20)
        self.assertEqual(output.read_bytes(), b'another author')
        self.factory.assert_not_called()

    def test_small_response_is_retained_only_in_audit(self):
        self.sdk.images.edit.side_effect = lambda **kwargs: self.respond(image=[io.BytesIO((self.root/self.source).read_bytes())])
        with self.assertRaises(Exception):
            self.service.convert_composition(self.source, self.output, 20)
        self.assertFalse((self.root/self.output).exists())
        self.assertFalse((self.root/'orchestrator/raster_provenance.xml').exists())
