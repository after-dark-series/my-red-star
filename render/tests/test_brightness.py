"""Layer lightness changes colors, never geometry, coverage or source artwork."""
import importlib
import unittest

from PIL import Image
from render import RenderObject, xml

renderer = importlib.import_module('render.print')


class BrightnessTests(unittest.TestCase):
    def source(self):
        source = Image.new('RGBA', (4, 1))
        source.putdata([(0, 0, 0, 255), (80, 120, 160, 128), (255, 255, 255, 17), (30, 50, 70, 0)])
        return source

    def test_neutral_is_pixel_identical_and_does_not_add_default_metadata(self):
        source = self.source()
        plain, _ = renderer._transform_layer(source, {'anchor':'top_left'})
        neutral, _ = renderer._transform_layer(source, {'anchor':'top_left', 'brightness':0})
        self.assertEqual(plain.tobytes(), neutral.tobytes())
        self.assertEqual(source.tobytes(), neutral.tobytes())
        # Existing composition fingerprints must not change merely by loading XML.
        self.assertNotIn('brightness', RenderObject('old').metadata)

    def test_lighten_black_darken_white_and_keep_alpha_and_input_exact(self):
        source = self.source(); before = source.tobytes()
        for light, expected in ((.5, [(128,128,128), (168,188,208), (255,255,255), (142,152,162)]),
                                (-.5, [(0,0,0), (40,60,80), (128,128,128), (15,25,35)]),
                                (1, [(255,255,255)]*4), (-1, [(0,0,0)]*4)):
            with self.subTest(light=light):
                image, _ = renderer._transform_layer(source, {'anchor':'top_left', 'brightness':light})
                self.assertEqual(list(image.convert('RGB').get_flattened_data()), expected)
                self.assertEqual(image.getchannel('A').tobytes(), source.getchannel('A').tobytes())
                self.assertEqual(source.tobytes(), before)

    def test_clips_rotation_opacity_and_multiply_use_adjusted_colors(self):
        source = Image.new('RGBA', (8,8), (0,0,0,160))
        metadata = {'anchor':'center', 'position':[8,8], 'scale':1.5, 'rotation_deg':25,
                    'opacity':.7, 'clip_polygon':[[0,0],[14,0],[0,14]], 'blend_mode':'multiply'}
        plain = Image.new('RGBA',(16,16)); lighter = plain.copy()
        renderer._render_source(plain, source, metadata)
        renderer._render_source(lighter, source, {**metadata,'brightness':.5})
        self.assertEqual(plain.getchannel('A').tobytes(), lighter.getchannel('A').tobytes())
        canvas = Image.new('RGBA',(1,1),(200,100,50,255))
        renderer._render_source(canvas, Image.new('RGBA',(1,1),'black'),
                                {'anchor':'top_left','brightness':.5,'blend_mode':'multiply'})
        self.assertEqual(canvas.getpixel((0,0)), (100,50,25,255))

    def test_xml_roundtrip_and_independent_instance(self):
        node = xml.parse('<layer key="ink" id="ink" image="04_objects/eli/storyboard/a.png" brightness="0.37"/>')
        obj = xml.layer_object(node)
        clone = obj.instance('lighter').set_brightness(.8)
        self.assertEqual(obj.metadata['brightness'], .37)
        parent = xml.ET.Element('render')
        written = xml.write_layer(parent, {'key':'copy','id':clone.id,'png':clone.png_path,
                                          'disabled':False,'metadata':clone.metadata})
        self.assertEqual(xml.layer_object(written).metadata['brightness'], .8)

    def test_invalid_values_are_rejected_by_xml_object_and_renderer(self):
        for light in (-1.01, 1.01, True, float('nan'), float('inf'), '0.5'):
            with self.subTest(light=light), self.assertRaises((ValueError, RuntimeError)):
                RenderObject('ink').set_brightness(light)
            with self.subTest(renderer=light), self.assertRaises((ValueError, RuntimeError)):
                renderer._transform_layer(self.source(), {'anchor':'top_left','brightness':light})
        for light in ('-1.01', '1.01', 'NaN', 'Inf', 'true'):
            with self.subTest(xml=light), self.assertRaises(ValueError):
                xml.layer_object(xml.parse(f'<layer key="ink" id="ink" brightness="{light}"/>'))
