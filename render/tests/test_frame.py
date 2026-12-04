"""Frame geometry and constant-width resizing preserve artwork apertures."""
from importlib import import_module
import unittest
from PIL import Image, ImageDraw

api = import_module('render')
renderer = import_module('render.print')


class FrameTests(unittest.TestCase):
    def frame(self):
        image = Image.new('RGBA', (10, 9), (0, 0, 0, 255))
        ImageDraw.Draw(image).rectangle((2, 3, 8, 6), fill=(0, 0, 0, 0))
        image.putpixel((0, 0), (255, 0, 0, 255))
        image.putpixel((9, 8), (0, 0, 255, 255))
        return image

    def test_resizing_keeps_asymmetric_borders_corners_and_transparent_aperture(self):
        obj = api.RenderObject('frame').set_nine_slice_size(25, 14, borders=[2, 3, 1, 2])
        result, anchor = renderer._transform_layer(self.frame(), obj.metadata)
        self.assertEqual(result.size, (25, 14))
        self.assertEqual(anchor, (0, 0))
        self.assertEqual(result.getpixel((0, 0)), (255, 0, 0, 255))
        self.assertEqual(result.getpixel((24, 13)), (0, 0, 255, 255))
        alpha = result.getchannel('A')
        self.assertEqual(alpha.crop((2, 3, 24, 12)).getextrema(), (0, 0))
        for point in [(1, 7), (24, 7), (12, 2), (12, 12)]:
            self.assertEqual(alpha.getpixel(point), 255)

    def test_native_size_is_pixel_identical_and_instances_remain_independent(self):
        obj = api.RenderObject('frame').set_nine_slice_size(10, 9, borders=[2, 3, 1, 2])
        clone = obj.instance('clone').set_nine_slice_size(20, 15, borders=[2, 3, 1, 2]).set_anchor('center')
        image = self.frame()
        result, _ = renderer._transform_layer(image, obj.metadata)
        enlarged, anchor = renderer._transform_layer(image, clone.metadata)
        self.assertEqual(result.tobytes(), image.tobytes())
        self.assertEqual(enlarged.size, (20, 15))
        self.assertEqual(anchor, (10, 7.5))
        self.assertEqual(obj.metadata['nine_slice']['size'], [10, 9])

    def test_invalid_sizes_fail_before_drawing(self):
        for size, borders in [((2, 9), [2, 3, 1, 2]), ((10, 9), [-1, 1, 1, 1]),
                              ((10.5, 9), [1, 1, 1, 1]), ((10, True), [1, 1, 1, 1])]:
            with self.subTest(size=size, borders=borders), self.assertRaises(ValueError):
                api.RenderObject('frame').set_nine_slice_size(*size, borders=borders)
        obj = api.RenderObject('frame').set_nine_slice_size(20, 20, borders=[5, 1, 5, 1])
        with self.assertRaisesRegex(RuntimeError, 'source PNG'):
            renderer._transform_layer(self.frame(), obj.metadata)

    def test_geometry_translates_both_rectangular_and_polygon_clips(self):
        box = api.FrameBox((100, 200), (100, 80), (5, 6, 7, 8),
                           ((5, 6), (93, 6), (40, 72)))
        self.assertEqual(box.clip, [105, 206, 193, 272])
        self.assertEqual(box.clip_polygon, [[105, 206], [193, 206], [140, 272]])
        self.assertIsNone(api.FrameBox((0, 0), (10, 10), (1, 1, 1, 1)).clip_polygon)
        with self.assertRaises(ValueError):
            api.FrameBox((0, 0), (10, 10), (5, 1, 5, 1))


if __name__ == '__main__':
    unittest.main()
