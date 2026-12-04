"""A source-alpha underpaint isolates multiply artwork from its background."""
import importlib
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from PIL import Image

from render import RenderObject, xml

renderer = importlib.import_module('render.print')


class SilhouetteTests(unittest.TestCase):
    def test_fill_preserves_source_alpha_exactly_and_keeps_input_unchanged(self):
        source = Image.new('RGBA', (4, 1))
        source.putdata([(0, 0, 0, 255), (70, 80, 90, 128), (120, 80, 20, 17), (0, 0, 0, 0)])
        before = source.tobytes()
        fill, _ = renderer._transform_layer(source, {'anchor':'top_left', 'silhouette_fill':'#FFFFFF'})
        self.assertEqual(fill.getchannel('A').tobytes(), source.getchannel('A').tobytes())
        self.assertEqual(source.tobytes(), before)
        self.assertEqual(list(fill.convert('RGB').get_flattened_data()), [(255,255,255)] * 4)

    def test_optional_gain_makes_imported_interiors_opaque_but_keeps_empty_space_and_soft_edges(self):
        source = Image.new('RGBA', (5,1))
        source.putdata([(30,40,50,a) for a in (0,32,128,250,254)])
        fill, _ = renderer._transform_layer(source, {'anchor':'top_left', 'silhouette_fill':'#FFFFFF',
                                                      'silhouette_alpha_gain':1.02})
        self.assertEqual(list(fill.getchannel('A').get_flattened_data()), [0,33,131,255,255])
        self.assertEqual(list(source.getchannel('A').get_flattened_data()), [0,32,128,250,254])

    def test_background_stays_outside_body_while_wash_and_ink_remain(self):
        source = Image.new('RGBA', (4, 1))
        source.putdata([(255,255,255,255), (128,128,128,255), (0,0,0,255), (0,0,0,0)])
        canvas = Image.new('RGBA', (4, 1), '#F050C0')
        renderer._render_source(canvas, source, {'anchor':'top_left', 'silhouette_fill':'#FFFFFF'})
        renderer._render_source(canvas, Image.new('RGBA', (3,1), '#808080'), {'anchor':'top_left'})
        renderer._render_source(canvas, source, {'anchor':'top_left', 'blend_mode':'multiply'})
        self.assertEqual(list(canvas.get_flattened_data()),
                         [(128,128,128,255), (64,64,64,255), (0,0,0,255), (240,80,192,255)])

    def test_fill_shares_transform_and_polygon_clip_with_regular_source(self):
        source = Image.new('RGBA', (6, 6), (90,30,10,128))
        metadata = {'anchor':'center', 'position':[7,7], 'scale':1.5,
                    'rotation_deg':20, 'clip_polygon':[[1,1],[12,1],[1,12]]}
        regular = Image.new('RGBA', (15,15)); filled = regular.copy()
        renderer._render_source(regular, source, metadata)
        renderer._render_source(filled, source, {**metadata,'silhouette_fill':'#FFFFFF'})
        self.assertEqual(regular.getchannel('A').tobytes(), filled.getchannel('A').tobytes())

    def test_xml_roundtrip_clone_and_saved_file_render_keep_fill(self):
        node = xml.parse('''<layer key="base" id="base" image="04_objects/eli/storyboard/eli.png"
silhouetteFill="#FFFFFF" silhouetteAlphaGain="1.02" x="2" y="1" scale="0.5"><nativeSize width="8" height="8"/></layer>''')
        obj = xml.layer_object(node)
        clone = obj.instance('base-copy')
        parent = xml.ET.Element('render')
        written = xml.write_layer(parent, {'key':'copy','id':clone.id,'png':clone.png_path,
                                          'disabled':False,'metadata':clone.metadata})
        self.assertEqual(written.get('silhouetteFill'), '#FFFFFF')
        self.assertEqual(xml.layer_object(written).metadata, obj.metadata)
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); asset = root / obj.png_path; asset.parent.mkdir(parents=True)
            Image.new('RGBA', (8,8), 'black').save(asset)
            before = asset.read_bytes()
            canvas = Image.new('RGBA', (10,10))
            with patch.object(renderer, 'ROOT', root):
                renderer.render_object(canvas, clone)
            self.assertEqual(canvas.getpixel((3,2)), (255,255,255,255))
            self.assertEqual(asset.read_bytes(), before)

    def test_fill_rejects_invalid_colors(self):
        for value in ('white', '#fff', '#FFFFFF00', 'url(x)', None, 4):
            with self.subTest(value=value), self.assertRaises(ValueError):
                RenderObject('base').set_silhouette_fill(value)
        with self.assertRaises(ValueError):
            xml.layer_object(xml.parse('<layer key="x" id="x" silhouetteFill="white"/>'))
        for gain in (0, -1, 256, True, float('nan')):
            with self.subTest(gain=gain), self.assertRaises(ValueError):
                RenderObject('base').set_silhouette_alpha_gain(gain)
        with self.assertRaises(ValueError):
            xml.layer_object(xml.parse('<layer key="x" id="x" silhouetteAlphaGain="2"/>'))
