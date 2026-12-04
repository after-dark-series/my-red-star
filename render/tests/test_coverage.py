"""Frame seams use real transformed alpha, including deliberately white art."""
from pathlib import Path
import tempfile
import unittest

from PIL import Image, ImageDraw

from render import xml
from render.coverage import audit_frames


class FrameCoverageTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve()
        self.path = self.root / '02_pages/page1.xml'
        self.path.parent.mkdir()
        self.art = self.root / '04_objects/room/storyboard/room.png'
        self.art.parent.mkdir(parents=True)
        Image.new('RGBA', (200, 200), 'white').save(self.art)
        self.frame = self.root / '04_objects/frames/storyboard/frame.png'
        self.frame.parent.mkdir(parents=True)
        image = Image.new('RGBA', (240, 240))
        ImageDraw.Draw(image).polygon([(20, 20), (220, 24), (215, 220), (25, 215)],
                                      outline='black', width=10)
        image.save(self.frame)
        self.page = xml.parse('''<page id="page1" version="2" width="120" height="120" dpi="300">
<story format="markdown"/><windows><window id="P1W1" version="1">
<geometry type="rectangle" anchor="top_left"><position x="15" y="15"/>
<size width="90" height="90"/><clip x0="15" y0="15" x1="105" y1="105"/></geometry>
<camera/><scene/><generation output="/my-red-star/03_composition/storyboard/001/P1W1.png"/>
</window></windows><render>
<layer key="room" id="room" window="P1W1" kind="panel"
 image="04_objects/room/storyboard/room.png" x="10" y="10" scale="0.5"/>
<layer key="frame" id="frame" window="P1W1"
 image="04_objects/frames/storyboard/frame.png" scale="0.5"/>
</render></page>''')

    def check(self, **options):
        return audit_frames(self.root, self.path,
                            documents={self.path: xml.serialize(self.page)}, **options)

    def test_opaque_white_art_covers_irregular_frame(self):
        self.assertEqual(self.check(), [])

    def test_one_pixel_strip_between_clip_and_frame_fails(self):
        layer = self.page.find('render/layer')
        xml.ET.SubElement(layer, 'clip', x0='16', y0='10', x1='110', y1='110')
        self.assertTrue(any('mezera' in e for e in self.check()))

    def test_enlarging_png_without_enlarging_clip_still_fails(self):
        layer = self.page.find('render/layer')
        layer.set('scale', '0.6')
        xml.ET.SubElement(layer, 'clip', x0='25', y0='25', x1='90', y1='90')
        self.assertTrue(self.check())

    def test_diagonal_polygon_clip_cannot_be_replaced_by_its_bbox(self):
        group = xml.ET.SubElement(self.page.find('render/layer'), 'clipPolygon')
        for x, y in [(10, 10), (110, 10), (10, 110)]:
            xml.ET.SubElement(group, 'point', x=str(x), y=str(y))
        self.assertTrue(self.check())

    def test_transparent_hole_fails_but_white_pixels_do_not(self):
        image = Image.open(self.art).convert('RGBA')
        ImageDraw.Draw(image).rectangle((95, 95, 105, 105), fill=(255, 255, 255, 0))
        image.save(self.art)
        self.assertTrue(self.check())

    def test_disabled_or_faint_panel_does_not_supply_coverage(self):
        self.page.find('render/layer').set('disabled', 'true')
        self.assertTrue(self.check(required_windows={'P1W1'}))
        self.page.find('render/layer').set('disabled', 'false')
        self.page.find('render/layer').set('opacity', '0.5')
        self.assertTrue(self.check())

    def test_frame_and_wash_cannot_fill_missing_art(self):
        layer = self.page.find('render/layer')
        xml.ET.SubElement(layer, 'clip', x0='30', y0='30', x1='90', y1='90')
        self.page.find('render').insert(1, xml.parse('''<layer key="wash" id="wash" window="P1W1"
image="04_objects/room/storyboard/room.png" compositionRole="lazura-ai" x="10" y="10" scale="0.5"/>'''))
        self.assertTrue(self.check())

    def test_later_exterior_white_mask_cannot_hide_gap(self):
        self.page.find('render').append(xml.parse('''<layer key="paper" id="paper" window="P1W1"
kind="gutter" x="20" y="20"><rule width="20" thickness="10" fill="#FFFFFF"/></layer>'''))
        self.assertTrue(self.check())

    def test_global_gutter_mask_is_checked_in_actual_paint_order(self):
        self.page.find('render').append(xml.parse('''<layer key="paper" id="paper"
kind="gutter" x="20" y="20"><rule width="20" thickness="10" fill="#FFFFFF"/></layer>'''))
        self.assertTrue(self.check())
        render = self.page.find('render')
        mask = render[-1]; render.remove(mask); render.insert(0, mask)
        self.assertEqual(self.check(), [])

    def test_disabled_exterior_mask_is_ignored(self):
        self.page.find('render').append(xml.parse('''<layer key="paper" id="paper" window="P1W1"
kind="gutter" disabled="true" x="20" y="20"><rule width="20" thickness="10" fill="#FFFFFF"/></layer>'''))
        self.assertEqual(self.check(), [])

    def test_character_only_white_background_is_intentional(self):
        self.page.find('render/layer').set('kind', 'object')
        self.page.find('render/layer').set('scale', '0.1')
        self.assertEqual(self.check(), [])

    def test_existing_fill_cannot_disappear_by_removing_panel_kind(self):
        self.page.find('render/layer').set('kind', 'object')
        self.assertTrue(self.check(required_windows={'P1W1'}))

    def test_moved_frame_is_checked_at_its_actual_position(self):
        self.page.find('render/layer[@key="frame"]').set('x', '6')
        self.assertTrue(self.check())

    def test_open_frame_fails_instead_of_reporting_empty_success(self):
        image = Image.open(self.frame).convert('RGBA')
        ImageDraw.Draw(image).rectangle((90, 10, 130, 45), fill=(0, 0, 0, 0))
        image.save(self.frame)
        self.assertTrue(any('uzavřený' in e for e in self.check()))

    def test_complete_composition_is_automatically_checked(self):
        destination = self.root / '03_composition/storyboard/001/P1W1.png'
        destination.parent.mkdir(parents=True)
        destination.write_bytes(self.art.read_bytes())
        layer = self.page.find('render/layer')
        layer.set('kind', 'object')
        layer.set('image', destination.relative_to(self.root).as_posix())
        layer.set('x', '20')
        self.assertTrue(self.check())

    def test_diagonal_frame_and_matching_clip_pass_then_inset_fails(self):
        image = Image.new('RGBA', (240, 240))
        ImageDraw.Draw(image).polygon([(20, 20), (220, 20), (20, 220)], outline='black', width=10)
        image.save(self.frame)
        geometry = self.page.find('windows/window/geometry')
        group = xml.ET.SubElement(geometry, 'clipPolygon')
        for x, y in [(15, 15), (100, 15), (15, 100)]:
            xml.ET.SubElement(group, 'point', x=str(x), y=str(y))
        clip = xml.ET.SubElement(self.page.find('render/layer'), 'clipPolygon')
        for x, y in [(10, 10), (110, 10), (10, 110)]:
            xml.ET.SubElement(clip, 'point', x=str(x), y=str(y))
        self.assertEqual(self.check(), [])
        clip[1].set('x', '90'); clip[2].set('y', '90')
        self.assertTrue(self.check())
