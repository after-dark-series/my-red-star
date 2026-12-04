"""One raster pass can expose several apertures without painting their gap."""
import importlib
import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from PIL import Image, ImageDraw
from render import Page, RenderObject, xml

renderer = importlib.import_module('render.print')
objects = importlib.import_module('render.object')


class ClipRegionsTests(unittest.TestCase):
    def test_lazura_export_offsets_and_scales_both_apertures_and_keeps_underpaint(self):
        from render.lazura_source import export_layers
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            background = root/'04_objects/kitchen/foglar/P1W1-kitchen.png'
            background.parent.mkdir(parents=True)
            Image.new('RGBA',(80,40),(30,80,160,255)).save(background)
            mask = root/'05_masks/eli/foglar/P1W1-eli-mask.png';mask.parent.mkdir(parents=True)
            pixels = Image.new('RGBA',(80,40));ImageDraw.Draw(pixels).rectangle((54,8,62,28),fill='white');pixels.save(mask)
            doc = xml.parse('''<page id="page1" version="2" width="120" height="100" dpi="300">
<story format="markdown">Source export.</story><windows><window id="P1W1" version="1" renderMode="layers">
<geometry type="rectangle"><position x="30" y="40"/><size width="40" height="20"/>
<clip x0="30" y0="40" x1="70" y1="60"/></geometry><camera view="front"/><scene/></window></windows>
<render><layer key="landscape" id="landscape" window="P1W1" x="30" y="40" scale="0.5"
image="04_objects/kitchen/foglar/P1W1-kitchen.png"><clipRegions>
<clip x0="32" y0="42" x1="40" y1="56"/><clip x0="56" y0="44" x1="66" y1="58"/>
</clipRegions></layer><layer key="underpaint" id="eli-underpaint" window="P1W1" x="30" y="40" scale="0.5"
image="05_masks/eli/foglar/P1W1-eli-mask.png"/></render></page>''')
            before = xml.serialize(doc), background.read_bytes(), mask.read_bytes()
            raw, placement = export_layers(root,doc,'P1W1',2)
            with Image.open(io.BytesIO(raw)) as output:
                self.assertEqual(output.size,(80,40))
                for point in ((6,6),(68,12)):
                    self.assertEqual(output.getpixel(point)[:3],(30,80,160))
                for point in ((0,0),(40,20),(60,20)):
                    self.assertEqual(output.getpixel(point)[:3],(255,255,255))
            self.assertEqual(placement['position'],[30,40])
            self.assertEqual(placement['scale'],.5)
            self.assertEqual(before,(xml.serialize(doc),background.read_bytes(),mask.read_bytes()))

    def test_one_pass_matches_two_disjoint_passes_with_alpha_transforms_and_multiply(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); target = root/'04_objects/background.png'; target.parent.mkdir()
            art = Image.new('RGBA', (50, 40), (40, 80, 140, 150))
            ImageDraw.Draw(art).ellipse((10, 5, 30, 30), fill=(210, 60, 30, 220)); art.save(target)
            with patch.object(renderer, 'ROOT', root), patch.object(objects, 'ROOT', root):
                regions = [[6.3, 3.1, 17.4, 22.2], [25.2, 4.2, 39.1, 25.4]]
                base = (RenderObject('landscape').set_png('04_objects/background.png')
                        .set_position(3.2, 1.7).set_scale(.8).set_rotation(7))
                for blend in ('normal', 'multiply'):
                    base.set_blend_mode(blend)
                    expected = Page(size=(50, 35)); expected.canvas.paste((150, 170, 190, 230), (0, 0, 50, 35))
                    actual = Page(size=(50, 35)); actual.canvas = expected.canvas.copy()
                    for i, region in enumerate(regions): base.instance(str(i)).set_clip(region).render(expected)
                    base.instance('single').set_clip_regions(regions).render(actual)
                    self.assertEqual(actual.canvas.tobytes(), expected.canvas.tobytes())
                    self.assertEqual(len(actual.drawn_objects), 1)
                    self.assertEqual(actual.canvas.getpixel((21, 12)), (150, 170, 190, 230))

    def test_overlapping_regions_are_a_union_and_do_not_double_opacity(self):
        canvas = Image.new('RGBA', (12, 8))
        source = Image.new('RGBA', canvas.size, (30, 40, 50, 128))
        renderer._composite_clipped(canvas, source, 0, 0, None,
                                   clip_regions=((1, 1, 7, 7), (4, 1, 10, 7)))
        self.assertEqual(canvas.getpixel((5, 3)), (30, 40, 50, 128))
        self.assertEqual(canvas.getpixel((10, 3))[3], 0)

    def test_regions_intersect_polygon_and_feather_and_restrict_backdrop_blur(self):
        regions = ((2, 2, 7, 10), (20, 2, 26, 10))
        mask = renderer._raster_clip_mask((30, 12), page_left=0, page_top=0, canvas_size=(30, 12),
                 clip=(0, 0, 30, 12), clip_polygon=((0, 0), (24, 0), (24, 11), (0, 11)),
                 clip_regions=regions, feather_px=.5)
        self.assertEqual(mask.getpixel((14, 6)), 0)
        self.assertGreater(mask.getpixel((4, 6)), 240)
        self.assertEqual(mask.getpixel((28, 6)), 0)
        canvas = Image.new('RGBA', (30, 12), 'white')
        ImageDraw.Draw(canvas).line((0, 6, 29, 6), fill='black', width=1)
        before = canvas.copy()
        renderer._blur_under_region(canvas, radius=1, clip=None, clip_regions=regions)
        self.assertNotEqual(canvas.getpixel((4, 6)), before.getpixel((4, 6)))
        self.assertEqual(canvas.getpixel((14, 6)), before.getpixel((14, 6)))

    def test_xml_roundtrip_and_invalid_region_data(self):
        obj = RenderObject('one').set_clip_regions([[1, 2, 3, 4], [8, 9, 12, 14]])
        parent = xml.ET.Element('render')
        node = xml.write_layer(parent, {'key':'one','id':'one','png':None,'disabled':False,'metadata':obj.metadata})
        self.assertEqual(xml.layer_object(node).metadata, obj.metadata)
        for value in ([], [None], [[0, 0, 0, 1]], [[0, 0, 1, float('nan')]], [[0, 0, 1, 1]] * 65):
            with self.subTest(value=value), self.assertRaises(ValueError): obj.set_clip_regions(value)
        for content in ('<clipRegions/>', '<clipRegions><clip x0="0" y0="0" x1="1" y1="1" typo="a"/></clipRegions>',
                        '<clipRegions><rule/></clipRegions>', '<clipRegions/><clipRegions/>'):
            with self.subTest(content=content), self.assertRaises(ValueError):
                xml.layer_object(xml.parse('<layer key="one" id="one">'+content+'</layer>'))
