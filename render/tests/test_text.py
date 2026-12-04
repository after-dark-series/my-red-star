"""XML lettering is an independent layer, with no generated asset files."""
import importlib
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from PIL import Image, ImageChops
from render import Page, RenderObject, xml
from render.text import measure, rasterize, validate

renderer = importlib.import_module('render.print')
objects = importlib.import_module('render.object')


class TextTests(unittest.TestCase):
    def test_ink_wear_is_repeatable_alpha_only_and_opt_in(self):
        plain = rasterize(validate('SPÍCÍ KRÁSA', font_size=100))
        spec = validate('SPÍCÍ KRÁSA', font_size=100, ink_wear=30, ink_seed=17)
        worn = rasterize(spec)
        self.assertEqual(worn.size, plain.size)
        self.assertEqual(worn.tobytes(), rasterize(spec).tobytes())
        self.assertEqual(worn.convert('RGB').tobytes(), plain.convert('RGB').tobytes())
        self.assertLess(sum(worn.getchannel('A').getdata()), sum(plain.getchannel('A').getdata()))
        self.assertIsNone(ImageChops.subtract(worn.getchannel('A'), plain.getchannel('A')).getbbox())
        self.assertNotEqual(worn.tobytes(), rasterize(dict(spec, ink_seed=18)).tobytes())
        self.assertEqual(plain.tobytes(), rasterize(validate('SPÍCÍ KRÁSA', font_size=100, ink_wear=0, ink_seed=17)).tobytes())
        obj = xml.layer_object(xml.parse('<layer key="t" id="t"><text inkWear="30" inkSeed="17">SPÍCÍ</text></layer>'))
        self.assertEqual(obj.text_spec['ink_wear'], 30)
        for attrs in ('inkWear="101"', 'inkWear="-1"', 'inkWear="1.5"', 'inkSeed="-1"'):
            with self.assertRaises(ValueError):
                xml.layer_object(xml.parse(f'<layer key="t" id="t"><text {attrs}>A</text></layer>'))

    def setUp(self):
        tmp = tempfile.TemporaryDirectory(); self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        (self.root/'02_pages').mkdir()
        self.path = self.root/'02_pages/page0.xml'
        self.path.write_text('''<page id="page0" version="2" width="400" height="180" dpi="300">
          <story format="markdown"/><windows/><render>
            <layer key="title" id="cover-title" x="20" y="15">
              <text fontSize="38" fill="#a01020" align="center" lineSpacing="12">PŘÍBĚH &amp; ČAS
Žluťoučký kůň</text>
            </layer>
          </render></page>''')
        self.addCleanup(patch.stopall)
        patch.object(renderer, 'ROOT', self.root).start()
        patch.object(objects, 'ROOT', self.root).start()
        patch.dict(os.environ, {'RENDER_PAGE':'page0', 'RENDER_SOURCE':'02_pages',
                                'RENDER_OUTPUT':'06_print'}).start()

    def test_render_and_cli_preserve_text_and_need_no_png_source(self):
        page, _, layers = xml.page_documents(self.root, self.path)
        text = layers[0]['object']
        self.assertEqual(text.text_spec['content'], 'PŘÍBĚH & ČAS\nŽluťoučký kůň')
        before = self.path.read_bytes()
        output, drawn = renderer.render_page()
        self.assertEqual(len(drawn), 1)
        with Image.open(output) as actual:
            expected = Image.new('RGBA', (400, 180), 'white')
            expected.alpha_composite(rasterize(text.text_spec), (20, 15))
            self.assertEqual(actual.tobytes(), expected.tobytes())
            self.assertIsNotNone(ImageChops.difference(actual.convert('RGB'), Image.new('RGB',actual.size,'white')).getbbox())
        renderer.main()  # Logging must not require a PNG path either.
        self.assertEqual(self.path.read_bytes(), before)
        self.assertEqual(sorted(p.relative_to(self.root).as_posix() for p in self.root.rglob('*') if p.is_file()),
                         ['02_pages/page0.xml', '06_print/page0.png'])

    def test_xml_rule_uses_exact_dimensions_and_normal_layer_placement(self):
        node = xml.parse('''<layer key="line" id="line" x="60" y="10" anchor="top_right">
            <rule width="40" thickness="2" fill="#123456"/></layer>''')
        obj = xml.layer_object(node)
        with Page(size=(100,40)) as page: obj.render()
        self.assertEqual(page.canvas.getpixel((20,10)), (18,52,86,255))
        self.assertEqual(page.canvas.getpixel((59,11)), (18,52,86,255))
        self.assertEqual(page.canvas.getpixel((60,11)), (255,255,255,255))
        self.assertEqual(page.canvas.getpixel((59,12)), (255,255,255,255))
        clone = obj.instance('clone').set_rule(10, thickness=1)
        self.assertEqual(obj.rule_spec['width'],40)
        with Page(size=(100,40)) as hidden: clone.setDisabled().render()
        self.assertEqual(hidden.drawn_objects,[])
        with Page(size=(100,40)) as rotated:
            obj.instance('rotated').set_rotation(90).set_anchor('top_left').set_position(10,35).render()
        self.assertNotEqual(rotated.canvas.tobytes(),page.canvas.tobytes())
        page_xml = xml.read(self.path)
        page_xml.find('render').append(node)
        self.path.write_text(xml.serialize(page_xml))
        renderer.main()

    def test_rule_rejects_invalid_geometry_and_mixed_sources(self):
        for rule in ('<rule/>', '<rule width="0"/>', '<rule width="20" thickness="0"/>',
                     '<rule width="20" thickness="2.5"/>', '<rule width="20001"/>',
                     '<rule width="20" fill="red"/>', '<rule width="20" extra="x"/>'):
            with self.subTest(rule=rule), self.assertRaises(ValueError):
                xml.layer_object(xml.parse(f'<layer key="a" id="a">{rule}</layer>'))
        for extra in ('<text>Text</text>', '<nativeSize width="20" height="1"/>', '<rule width="20"/>'):
            with self.assertRaises(ValueError):
                xml.layer_object(xml.parse(f'<layer key="a" id="a"><rule width="20"/>{extra}</layer>'))
        for attr in ('image="04_objects/a.png"', 'description="true"'):
            with self.assertRaises(ValueError):
                xml.layer_object(xml.parse(f'<layer key="a" id="a" {attr}><rule width="20"/></layer>'))

    def test_text_obeys_layer_order_transforms_and_disabled_state(self):
        (self.root/'04_objects').mkdir()
        Image.new('RGBA', (400, 180), 'blue').save(self.root/'04_objects/blue.png')
        title = RenderObject('title').set_text('ČAS', font_size=50, fill='#ffffff')
        title.set_position(200,90).set_anchor('center').set_rotation(15).set_opacity(0.5)
        bg = RenderObject('background').set_png('04_objects/blue.png')
        with Page(size=(400,180)) as visible:
            bg.render(); title.render()
        with Page(size=(400,180)) as covered:
            title.render(); bg.render()
        self.assertNotEqual(visible.canvas.tobytes(), covered.canvas.tobytes())
        self.assertEqual(covered.canvas.tobytes(), Image.new('RGBA',(400,180),'blue').tobytes())
        with Page(size=(400,180)) as disabled:
            bg.render(); title.instance('disabled').setDisabled().render()
        self.assertEqual(disabled.canvas.tobytes(), covered.canvas.tobytes())
        self.assertEqual(len(disabled.drawn_objects), 1)
        clipped = title.instance('clipped').set_clip([0,0,5,5])
        with Page(size=(400,180)) as empty:
            bg.render(); clipped.render()
        self.assertEqual(empty.canvas.tobytes(), covered.canvas.tobytes())

    def test_style_validation_and_mutually_exclusive_sources(self):
        for attrs in ({'fontSize':'0'}, {'fontSize':'nan'}, {'fontSize':'4.5'},
                      {'fill':'red'}, {'align':'justify'}, {'strokeWidth':'-1'},
                      {'letterSpacing':'-1'}, {'letterSpacing':'1.5'},
                      {'font':'../secret.ttf'}, {'font':'Missing.ttf'}, {'unknown':'x'}):
            node = xml.parse('<layer key="t" id="t"><text>Test</text></layer>')
            node.find('text').attrib.update(attrs)
            with self.subTest(attrs=attrs), self.assertRaises(ValueError): xml.layer_object(node)
        for extra in ('image="04_objects/a.png"', 'description="true"'):
            with self.assertRaises(ValueError):
                xml.layer_object(xml.parse(f'<layer key="t" id="t" {extra}><text>Test</text></layer>'))
        for child in ('<nativeSize width="1" height="1"/>',
                      '<nineSlice width="10" height="10" left="1" right="1" top="1" bottom="1"/>',
                      '<text>Second</text>'):
            with self.assertRaises(ValueError):
                xml.layer_object(xml.parse(f'<layer key="t" id="t"><text>Test</text>{child}</layer>'))
        for content in ('', '  \n ', 'a'*10001):
            with self.assertRaises(ValueError): validate(content)

    def test_stroke_multiline_and_copies_preserve_content(self):
        obj = RenderObject('title').set_text('ŘÍŠE\nČASU', font_size=40, stroke_width=3,
            stroke_fill='#ffffff', line_spacing=20, align='right')
        clone = obj.instance('copy')
        self.assertEqual(obj.text_spec, clone.text_spec)
        clone.set_text('Jiný nápis')
        self.assertEqual(obj.text_spec['content'], 'ŘÍŠE\nČASU')
        single = validate('ŘÍŠE', font_size=40, stroke_width=3)
        self.assertGreater(measure(obj.text_spec)[1], measure(single)[1]*2)
        pixels = rasterize(obj.text_spec)
        self.assertEqual(pixels.mode, 'RGBA')
        self.assertEqual(pixels.getchannel('A').getextrema(), (0,255))
        self.assertIn((255,255,255,255), pixels.getdata())
        with self.assertRaises(ValueError): obj.set_png('04_objects/a.png')
        with self.assertRaises(ValueError): obj.enableDescription()

    def test_tracking_increases_gaps_without_a_trailing_gap_or_detached_accents(self):
        plain = validate('AAAA', font_size=40)
        spaced = validate('AAAA', font_size=40, letter_spacing=8)
        self.assertEqual(measure(spaced)[0]-measure(plain)[0], 24)
        self.assertEqual(measure(spaced)[1], measure(plain)[1])
        self.assertEqual(rasterize(validate('Ř', letter_spacing=8)).tobytes(),
                         rasterize(validate('Ř')).tobytes())
        self.assertEqual(rasterize(validate('Říše', letter_spacing=8)).tobytes(),
                         rasterize(validate('R\u030ci\u0301s\u030ce', letter_spacing=8)).tobytes())
        for align in ('left', 'center', 'right'):
            image = rasterize(validate('AAAA\nAA', font_size=40, letter_spacing=8, align=align))
            first = image.getchannel('A').crop((0,0,image.width,image.height//2)).getbbox()
            last = image.getchannel('A').crop((0,image.height//2,image.width,image.height)).getbbox()
            if align == 'left': self.assertEqual(first[0],last[0])
            elif align == 'right': self.assertEqual(first[2],last[2])
            else: self.assertLessEqual(abs((first[0]+first[2])-(last[0]+last[2])),1)
        node = xml.parse('<layer key="author" id="author"><text letterSpacing="8">Antoni Winter</text></layer>')
        self.assertEqual(xml.layer_object(node).text_spec['letter_spacing'], 8)
