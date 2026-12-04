"""Paper overlays preserve ink and work on transparent exports as well."""
import importlib
import unittest

from PIL import Image
from render import xml

renderer = importlib.import_module('render.print')


class MultiplyTests(unittest.TestCase):
    def test_opaque_paper_tints_white_preserves_black_and_multiplies_gray(self):
        canvas = Image.new('RGBA', (3, 1))
        canvas.putdata([(255, 255, 255, 255), (0, 0, 0, 255), (128, 128, 128, 255)])
        paper = Image.new('RGBA', (3, 1), (240, 220, 200, 255))
        renderer._render_source(canvas, paper, {'anchor': 'top_left', 'blend_mode': 'multiply'})
        self.assertEqual(list(canvas.get_flattened_data()),
                         [(240, 220, 200, 255), (0, 0, 0, 255), (120, 110, 100, 255)])

    def test_source_over_alpha_matches_float_reference_including_transparent_backdrop(self):
        src = (210, 140, 70, 127)
        for alpha in (0, 64, 128, 255):
            dst = (180, 90, 45, alpha)
            canvas = Image.new('RGBA', (1, 1), dst)
            renderer._render_source(canvas, Image.new('RGBA', (1, 1), src),
                                    {'anchor': 'top_left', 'blend_mode': 'multiply'})
            sa, da = src[3]/255, dst[3]/255
            out_a = sa + da*(1-sa)
            rgb = [round((sa*(1-da)*s + sa*da*s*d/255 + (1-sa)*da*d)/out_a)
                   for s, d in zip(src[:3], dst[:3])]
            expected = (*rgb, round(out_a*255))
            for actual, target in zip(canvas.getpixel((0, 0)), expected):
                self.assertLessEqual(abs(actual-target), 1)

    def test_xml_opacity_position_and_clip_limit_the_overlay(self):
        node = xml.parse('''<layer key="paper" id="paper" x="1" y="0"
            opacity="0.5" blendMode="multiply">
            <rule width="4" thickness="2" fill="#808080"/>
            <clip x0="2" y0="0" x1="4" y1="1"/>
        </layer>''')
        canvas = Image.new('RGBA', (6, 2), 'white')
        renderer.render_object(canvas, xml.layer_object(node))
        self.assertEqual(canvas.getpixel((2, 0)), (191, 191, 191, 255))
        self.assertEqual(canvas.getpixel((3, 0)), (191, 191, 191, 255))
        for point in ((0, 0), (1, 0), (4, 0), (2, 1)):
            self.assertEqual(canvas.getpixel(point), (255, 255, 255, 255))
        node.set('blendMode', 'screen')
        with self.assertRaises(ValueError):
            xml.layer_object(node)
