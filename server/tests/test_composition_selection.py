"""Composition preview follows authored XML, never a directory style priority."""
import copy
import io
import unittest

from PIL import Image
from render import xml
from orchestrator import composition_components as components, visibility_preview as preview, window_render
from orchestrator.composition import render_preview
from server.tests import test_components as fixtures


class CompositionSelectionTests(unittest.TestCase):
    fixture=fixtures.ComponentTests.fixture

    def setUp(self):
        fixtures.ComponentTests.setUp(self)
        old=self.source.relative_to(self.root).as_posix()
        self.source=self.root/'03_composition/storyboard/001/P1W1-03.png'
        self.source.parent.mkdir(parents=True,exist_ok=True)
        (self.root/old).rename(self.source)
        Image.new('RGBA',(200,200),(180,180,180,255)).save(self.source,dpi=(600,600))
        doc=xml.parse(self.page.read_text().replace(old,self.source.relative_to(self.root).as_posix()))
        doc.find('windows/window').set('renderMode','composition')
        doc.find("render/layer[@key='drawing']").set('scale','0.5')
        self.page.write_text(xml.serialize(doc))

    def add_foglar(self):
        target=self.root/'03_composition/foglar/001/P1W1.png'
        Image.new('RGBA',(200,200),(80,80,80,255)).save(target,dpi=(600,600))
        return target

    def manifest(self):
        return preview.state(self.root,1,1,'composition')

    def pixels(self):
        state=self.manifest()
        raw=preview.image(self.root,1,1,'composition',revision_id=state['revision'],max_size=100)
        return Image.open(io.BytesIO(raw))

    def assert_matches_page(self):
        raw=render_preview(self.root,self.page,self.page.read_bytes(),crop=(0,0,100,100),max_size=100)
        self.assertEqual(self.pixels().tobytes(),Image.open(io.BytesIO(raw)).tobytes())

    def test_storyboard_is_read_only_and_pixel_identical_to_page_without_a_drawing_toggle(self):
        before=self.page.read_bytes()
        state=components.state(self.root,1,1)
        self.assertEqual(state['drawing']['style'],'storyboard')
        self.assertEqual(state['drawing']['name'],'P1W1-03.png')
        self.assertFalse(state['components'][0]['available'])
        self.assertFalse(any(p['controlled'] for p in self.manifest()['passes']))
        self.assertEqual(self.pixels().getpixel((25,25))[:3],(180,)*3)
        self.assert_matches_page()
        self.assertEqual(before,self.page.read_bytes())
        self.assertFalse((self.root/'orchestrator/usage.json').exists())

    def test_adding_unreferenced_foglar_never_overrides_active_storyboard(self):
        target=self.add_foglar();before=self.page.read_bytes()
        self.assertEqual(components.state(self.root,1,1)['drawing']['style'],'storyboard')
        self.assertEqual(window_render.state(self.root,1,1)['image'],self.source.relative_to(self.root).as_posix())
        self.assertEqual(self.pixels().getpixel((25,25))[:3],(180,)*3)
        self.assert_matches_page()
        self.assertEqual(before,self.page.read_bytes())
        self.assertTrue(target.is_file());self.assertTrue(self.source.is_file())

    def test_changing_the_xml_selection_explicitly_activates_foglar_and_keeps_old_asset(self):
        target=self.add_foglar();original=self.source.read_bytes()
        state=window_render.state(self.root,1,1)
        window_render.edit(self.root,1,1,{'revision':state['revision'],'mode':'composition'})
        self.assertEqual(components.state(self.root,1,1)['drawing']['style'],'storyboard')
        state=window_render.state(self.root,1,1)
        window_render.edit(self.root,1,1,{'revision':state['revision'],'mode':'composition',
                                       'image':target.relative_to(self.root).as_posix()})
        self.assertEqual(components.state(self.root,1,1)['drawing']['style'],'foglar')
        self.assertEqual(xml.read(self.page).find("render/layer[@key='drawing']").get('disabled'),'true')
        self.assertEqual(self.source.read_bytes(),original)
        self.assertEqual(self.pixels().getpixel((25,25))[:3],(80,)*3)
        self.assert_matches_page()

    def test_newer_unselected_storyboard_does_not_replace_xml_version(self):
        Image.new('RGBA',(200,200),'red').save(self.source.with_name('P1W1-04.png'))
        self.assertEqual(components.state(self.root,1,1)['drawing']['name'],'P1W1-03.png')
        self.assertEqual(self.pixels().getpixel((25,25))[:3],(180,)*3)

    def test_replacing_selected_asset_invalidates_cache_without_an_xml_change(self):
        before=self.page.read_bytes();version=components.state(self.root,1,1)['drawing']['version']
        self.assertEqual(self.pixels().getpixel((25,25))[:3],(180,)*3)
        Image.new('RGBA',(200,200),(50,50,50,255)).save(self.source,dpi=(600,600))
        self.assertNotEqual(components.state(self.root,1,1)['drawing']['version'],version)
        self.assertEqual(self.pixels().getpixel((25,25))[:3],(50,)*3)
        self.assertEqual(self.page.read_bytes(),before)

    def test_disabled_selected_composition_is_not_replaced_by_another_style(self):
        target=self.add_foglar();state=window_render.state(self.root,1,1)
        window_render.edit(self.root,1,1,{'revision':state['revision'],'mode':'composition',
                                       'image':target.relative_to(self.root).as_posix()})
        doc=xml.read(self.page)
        for node in doc.findall('render/layer'):node.set('disabled','true')
        self.page.write_text(xml.serialize(doc))
        self.assertEqual(components.state(self.root,1,1)['drawing']['style'],'foglar')
        self.assertEqual(self.pixels().getpixel((25,25))[:3],(255,)*3)
        self.assert_matches_page()

    def test_missing_xml_source_is_reported_without_a_style_fallback(self):
        self.add_foglar();self.source.unlink();before=self.page.read_bytes()
        state=components.state(self.root,1,1)['drawing']
        self.assertFalse(state['available']);self.assertIn('Chybí soubor',state['reason'])
        self.assertEqual(state['style'],'storyboard')
        self.assertEqual(self.pixels().getpixel((25,25))[:3],(255,)*3)
        self.assertEqual(self.page.read_bytes(),before)

    def test_active_watercolor_wins_over_other_files_and_conflicting_generation_output(self):
        target=self.add_foglar()
        watercolor=self.root/'03_composition/watercolor/001/P1W1.png'
        watercolor.parent.mkdir(parents=True);Image.new('RGBA',(200,200),'red').save(watercolor)
        doc=xml.read(self.page)
        doc.find("render/layer[@key='drawing']").set('image',watercolor.relative_to(self.root).as_posix())
        doc.find('windows/window/generation').set('output','/my-red-star/'+target.relative_to(self.root).as_posix())
        self.page.write_text(xml.serialize(doc))
        self.assertEqual(components.state(self.root,1,1)['drawing']['style'],'watercolor')
        self.assertEqual(window_render.state(self.root,1,1)['image'],watercolor.relative_to(self.root).as_posix())
        self.assert_matches_page()

    def test_xml_paint_order_transforms_and_multiple_composition_passes_are_preserved(self):
        target=self.add_foglar();doc=xml.read(self.page)
        second=copy.deepcopy(doc.find("render/layer[@key='drawing']"))
        second.set('key','second');second.set('id','second');second.set('x','30');second.set('opacity','0.5')
        second.set('image',target.relative_to(self.root).as_posix());doc.find('render').append(second)
        self.page.write_text(xml.serialize(doc));before=self.page.read_bytes()
        self.assert_matches_page()
        self.assertEqual(self.pixels().getpixel((10,25))[:3],(180,)*3)
        self.assertLess(self.pixels().getpixel((50,25))[0],180)
        self.assertEqual(self.page.read_bytes(),before)
