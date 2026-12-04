"""Opt-in YAML descriptions replace a single PNG in normal render order."""
from importlib import import_module
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from PIL import Image, ImageChops, ImageDraw
import yaml

api = import_module('render')
renderer = import_module('render.print')
object_model = import_module('render.object')
description = import_module('render.description')


class DescriptionTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.path = self.root / '03_windows/006_007/P7W1.yaml'
        self.path.parent.mkdir(parents=True)
        (self.root / '04_objects').mkdir()
        Image.new('RGBA', (400, 300), 'red').save(self.root / '04_objects/red.png')
        self.data = {'Output': '/my-red-star/03_composition/storyboard/006_007/P7W1.png',
                     'Objects': [{'Name': 'Daniel', 'Description': 'Příliš žluťoučký kůň úpěl ďábelské ódy.'}],
                     'Composition': ['Daniel čeká.', 'Astrid se obrací.']}
        self.save()
        for module in (renderer, object_model):
            patcher = patch.object(module, 'ROOT', self.root)
            patcher.start()
            self.addCleanup(patcher.stop)

    def save(self):
        self.path.write_text(yaml.safe_dump({'P7W1': self.data}, allow_unicode=True))

    def obj(self):
        return api.RenderObject('P7W1-daniel').enableDescription()

    def render(self, obj, size=(400, 300)):
        page = api.Page(size=size)
        obj.render(page)
        return page

    def test_clip_replaces_missing_png_and_artwork_transforms(self):
        obj = (self.obj().set_png('04_objects/missing.png')
               .set_position(900, 900).set_scale(0.1).set_flip_x(True).set_rotation(30)
               .set_clip([40, 50, 360, 250]))
        page = self.render(obj)
        ink = ImageChops.difference(page.canvas.convert('RGB'), Image.new('RGB', page.size, 'white'))
        bounds = ink.getbbox()
        self.assertIsNotNone(bounds)
        self.assertGreaterEqual(bounds[0], 50)
        self.assertGreaterEqual(bounds[1], 60)
        self.assertLessEqual(bounds[2], 350)
        self.assertLessEqual(bounds[3], 240)
        self.assertEqual(page.drawn_objects[0].metadata['position'], [900, 900])
        self.assertEqual(obj.description, self.data['Objects'][0]['Description'])
        font = description._font(32)
        self.assertNotEqual(bytes(font.getmask('ř')), bytes(font.getmask('č')))

    def test_polygon_text_is_inside_aperture_without_losing_ink(self):
        points = [[20, 20], [370, 20], [100, 270], [20, 270]]
        obj = self.obj().set_clip([20, 20, 370, 270]).set_clip_polygon(points)
        source, _ = description.description_source(obj, self.root)
        expected = ImageChops.difference(source.convert('RGB'), Image.new('RGB', source.size, 'white'))
        page = self.render(obj)
        actual = ImageChops.difference(page.canvas.convert('RGB'), Image.new('RGB', page.size, 'white'))
        self.assertEqual(actual.crop((20, 20, 370, 270)).tobytes(), expected.tobytes())

    def test_native_dimensions_scale_text_and_preserve_long_words_and_newlines(self):
        obj = self.obj().set_native_size(160, 100).set_position(10, 10)
        small = self.render(obj)
        large = self.render(obj.instance('P7W1-daniel-instance-02').set_position(0, 0).set_scale(2))
        self.assertEqual(large.canvas.crop((0, 0, 320, 200)).tobytes(),
                         small.canvas.crop((10, 10, 170, 110)).resize((320, 200), Image.Resampling.LANCZOS).tobytes())
        wrapped = description._wrap('dlouhéslovo\nkonec', description._font(24), 50)
        self.assertIn('\n', wrapped)
        self.assertEqual(wrapped.replace('\n', ''), 'dlouhéslovokonec')

    def test_without_enable_no_yaml_is_read_and_clones_are_independent(self):
        original = api.RenderObject('P7W1-daniel').set_png('04_objects/red.png')
        clone = original.instance('P7W1-daniel-instance-02').enableDescription()
        self.assertFalse(original.description_enabled)
        self.assertTrue(clone.description_enabled)
        with patch.object(description, 'description_text', side_effect=AssertionError('YAML read')):
            self.assertEqual(self.render(original).canvas.getpixel((50, 50)), (255, 0, 0, 255))
        self.assertNotEqual(self.render(clone).canvas.getpixel((50, 50)), (255, 0, 0, 255))
        with Image.open(self.root / '04_objects/red.png') as png:
            self.assertEqual(png.getpixel((50, 50)), (255, 0, 0, 255))

    def test_later_artwork_covers_description_and_later_description_covers_artwork(self):
        text = self.obj().set_clip([40, 50, 360, 250])
        image = api.RenderObject('art').set_png('04_objects/red.png')
        covered = api.Page(size=(400, 300))
        text.render(covered)
        image.render(covered)
        self.assertEqual(covered.canvas.tobytes(), self.render(image).canvas.tobytes())
        visible = self.render(image)
        text.render(visible)
        expected = self.render(text).canvas.crop((40, 50, 360, 250))
        self.assertEqual(visible.canvas.crop((40, 50, 360, 250)).tobytes(), expected.tobytes())
        self.assertEqual(visible.canvas.getpixel((0, 0)), (255, 0, 0, 255))
        self.assertEqual([o.id for o in covered.drawn_objects], ['P7W1-daniel', 'art'])

    def test_lookup_source_reuse_layer_group_and_composition(self):
        self.data['Objects'] = [
            {'Name': 'First', 'Source': '/my-red-star/04_objects/old.png', 'Description': 'První postava.'},
            {'Name': 'Second', 'Description': 'Druhá postava.'}]
        self.data['Decomposition'] = {'Layers': [{'Id': 'pair', 'Members': ['First', 'Second'],
            'Output': '/my-red-star/04_objects/daniel/storyboard/P7W1-daniel-02.png'}]}
        self.save()
        self.assertEqual(description.description_text(self.obj().set_png('04_objects/old.png'), self.root), 'První postava.')
        grouped = self.obj().set_png('04_objects/daniel/storyboard/P7W1-daniel-02.png')
        self.assertEqual(grouped.description, 'První postava.\nDruhá postava.')
        pair = api.RenderObject('P7W1-pair').enableDescription()
        self.assertEqual(pair.description, grouped.description)
        composition = api.RenderObject('P7W1-composition').enableDescription()
        self.assertEqual(composition.description, '\n'.join(self.data['Composition']))

    def test_description_preserves_frame_before_or_after_it(self):
        folder = self.root / '04_objects/frames'
        folder.mkdir()
        png = Image.new('RGBA', (200, 150))
        ImageDraw.Draw(png).rectangle((0, 0, 199, 149), outline='black', width=8)
        # Include an antialiased edge pixel: preserve its composited value exactly.
        png.putpixel((8, 20), (0, 0, 0, 100))
        png.save(folder / 'panel.png')
        frame = (api.RenderObject('frame').set_png('04_objects/frames/panel.png')
                 .set_position(30, 40).set_scale(1.2))
        text = self.obj().set_clip([0, 0, 400, 300])
        first = self.render(frame)
        before = first.canvas.copy()
        mask_canvas = Image.new('RGBA', first.size)
        renderer.render_object(mask_canvas, frame)
        mask = mask_canvas.getchannel('A').point(lambda a: 255 if a else 0)
        text.render(first)
        delta = ImageChops.difference(before, first.canvas)
        self.assertIsNone(ImageChops.multiply(delta.convert('RGB'), Image.merge('RGB', (mask, mask, mask))).getbbox())
        self.assertNotEqual(before.tobytes(), first.canvas.tobytes())
        last = self.render(text)
        frame.render(last)
        self.assertEqual(last.canvas.getpixel((32, 42)), (0, 0, 0, 255))
        # Ordinary later artwork keeps its usual ability to cross the frame.
        api.RenderObject('art').set_png('04_objects/red.png').render(first)
        self.assertEqual(first.canvas.getpixel((32, 42)), (255, 0, 0, 255))

    def test_missing_ambiguous_empty_yaml_and_old_api_fail_explicitly(self):
        with self.assertRaises(TypeError):
            api.RenderObject('P7W1-daniel').enableDescription('inline text')
        self.assertFalse(hasattr(api.RenderObject, 'setDescription'))
        with self.assertRaisesRegex(ValueError, 'typed setters'):
            self.obj().set_properties(description_enabled=True)
        obj = self.obj().set_clip([0, 0, 300, 200])
        self.data['Objects'][0]['Description'] = ' '
        self.save()
        with self.assertRaisesRegex(ValueError, 'empty Description'):
            self.render(obj)
        self.data['Objects'] = [{'Name': 'Daniel', 'Description': 'A'}, {'Name': 'Daniel', 'Description': 'B'}]
        self.save()
        with self.assertRaisesRegex(ValueError, 'ambiguous'):
            self.render(obj)
        self.path.unlink()
        with self.assertRaisesRegex(ValueError, 'missing window manifest'):
            self.render(obj)
        self.assertEqual(self.render(obj.setDisabled()).drawn_objects, [])

    def test_changed_yaml_is_used_on_next_render(self):
        obj = self.obj().set_native_size(300, 200)
        before = self.render(obj).canvas.tobytes()
        self.data['Objects'][0]['Description'] = 'Nový popis.'
        self.save()
        self.assertNotEqual(before, self.render(obj).canvas.tobytes())

    def test_text_grows_with_panel_and_shrinks_with_longer_content(self):
        def bounds(size, text):
            image = description._paint_text(size, text)
            return ImageChops.difference(image.convert('RGB'), Image.new('RGB', size, 'white')).getbbox()
        small, large = bounds((200, 100), 'Astrid'), bounds((400, 200), 'Astrid')
        self.assertGreater(large[3] - large[1], 1.8 * (small[3] - small[1]))
        long = bounds((200, 100), 'Astrid čeká u vody. Daniel se pomalu obrací. ' * 8)
        self.assertGreaterEqual(min(long[:2]), 5)
        self.assertLessEqual(long[2], 195)
        self.assertLessEqual(long[3], 95)
        with self.assertRaisesRegex(ValueError, 'too small|too long'):
            description._paint_text((2, 2), 'Popis')


if __name__ == '__main__':
    unittest.main()
