"""Frame skin is shared, cache-bound, and cannot paint inside authored windows."""
import copy
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from PIL import Image, ImageChops, ImageDraw

from render import xml, Page, RenderObject, filmstrip
from render import print as renderer
from orchestrator.proof_cache import page_proof, screen_key


class FilmstripTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(); self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.frame = '04_objects/frames/storyboard/film-c-border-test.png'
        path = self.root/self.frame; path.parent.mkdir(parents=True)
        frame = Image.new('RGBA', (40,40), 'black')
        ImageDraw.Draw(frame).rectangle((4,4,35,35),fill=(0,0,0,0));frame.save(path)
        self.art = '04_objects/test/foglar/art.png'
        path = self.root/self.art;path.parent.mkdir(parents=True)
        image=Image.new('RGBA',(400,400),'#77654a')
        ImageDraw.Draw(image).ellipse((20,30,360,340),fill='#e5c25b');image.save(path)
        self.path=self.root/'02_pages/page1.xml';self.path.parent.mkdir()
        self.path.write_text(f'''<page id="page1" version="2" width="1748" height="2480" dpi="300">
<story format="markdown">test</story><windows><window id="P1W1" version="1">
<geometry type="rectangle"><position x="210.2" y="110.4"/><size width="400" height="400"/>
<clip x0="210.2" y0="110.4" x1="610.2" y1="510.4"/></geometry><scene/>
<generation output="/my-red-star/03_composition/foglar/001/P1W1.png"><composition/></generation>
</window></windows><render><layer key="art" id="art" window="P1W1" image="{self.art}" x="210" y="110"/>
<layer key="frame" id="P1W1-frame" window="P1W1" image="{self.frame}" x="206" y="106">
<nineSlice width="408" height="408" left="4" top="4" right="4" bottom="4"/></layer></render></page>''')
        self.raw=self.path.read_bytes();self.doc=xml.parse(self.raw)

    def setting(self, selected=filmstrip.STYLE):
        p=self.root/filmstrip.CONFIG;p.parent.mkdir(exist_ok=True)
        p.write_text(json.dumps({'version':1,'style':selected}))

    def render(self):return page_proof(self.root,self.path,self.raw)[0]

    def test_api_proof_cache_invalidates_and_all_aperture_pixels_remain_exact(self):
        old=self.render();old_key=screen_key(self.root,self.path,self.raw,max_size=100)
        self.setting();new=self.render()
        self.assertNotEqual(old_key,screen_key(self.root,self.path,self.raw,max_size=100))
        self.assertNotEqual(old.tobytes(),new.tobytes())
        self.assertEqual(old.crop((210,110,611,511)).tobytes(),new.crop((210,110,611,511)).tobytes())
        self.assertEqual(self.path.read_bytes(),self.raw)
        self.setting('film-C');self.assertEqual(old.tobytes(),self.render().tobytes())

    def test_shared_page_and_visibility_fullpage_use_the_same_skin(self):
        from orchestrator.visibility_preview import _render
        self.setting();expected=self.render()
        _,_,snapshots=xml.page_documents(self.root,self.path)
        objects=[i['object'] for i in snapshots]
        with patch.object(renderer,'ROOT',self.root):
            with Page('page1',size=expected.size,frame_windows=filmstrip.windows(self.doc,self.path)) as page:
                for obj in objects:page.draw(obj)
            self.assertEqual(page.canvas.tobytes(),expected.tobytes())
            page.finish();self.assertEqual(page.canvas.tobytes(),expected.tobytes())
        raw=_render(self.root,self.doc,None,[{'key':'fixed','nodes':objects,'available':True,'enabled':True}],{})
        with Image.open(io.BytesIO(raw)) as actual:self.assertEqual(actual.tobytes(),expected.tobytes())

    def test_partial_visibility_pass_keeps_authored_aperture(self):
        from orchestrator.visibility_preview import _render
        _,_,snaps=xml.page_documents(self.root,self.path);objects=[i['object'] for i in snaps]
        passes=[{'key':'fixed','nodes':objects,'available':True,'enabled':True}]
        old=_render(self.root,self.doc,(210,110,611,511),passes,{},key='fixed')
        self.setting();new=_render(self.root,self.doc,(210,110,611,511),passes,{},key='fixed')
        self.assertEqual(old,new)

    def test_wide_and_split_frames_preserve_all_three_images(self):
        self.setting();canvas=Image.new('RGBA',(1748,2480),'white')
        windows=[{'id':'P2W1','box':[82,82,1666,1122],'keep':[82,82,1666,1122]},
                 {'id':'P2W2','box':[82,1282,840,2398],'keep':[82,1282,840,2398]},
                 {'id':'P2W3','box':[908,1282,1666,2398],'keep':[908,1282,1666,2398]}]
        d=ImageDraw.Draw(canvas)
        for i,w in enumerate(windows):d.rectangle(w['box'],fill=(50+i*50,70,120,255))
        original=canvas.copy();border=RenderObject('frame').set_png(self.frame)
        self.assertTrue(filmstrip.apply(canvas,[border],self.root,windows))
        for w in windows:self.assertEqual(canvas.crop(w['keep']).tobytes(),original.crop(w['keep']).tobytes())
        self.assertEqual(canvas.getpixel((874,1700))[:3],(24,24,24))
        self.assertEqual(canvas.getpixel((0,0)),original.getpixel((0,0)))

    def test_existing_lettering_outside_windows_cannot_be_covered(self):
        self.setting();canvas=Image.new('RGBA',(1748,2480),'white')
        border=RenderObject('frame').set_png(self.frame)
        text=RenderObject('caption').set_text('Caption retained',font='LiberationSans-Regular.ttf',font_size=22).set_position(180,700)
        with patch.object(renderer,'ROOT',self.root):renderer.render_object(canvas,text)
        previous=canvas.copy();ws=filmstrip.windows(self.doc,self.path)
        lettering=Image.new('RGBA',canvas.size)
        with patch.object(renderer,'ROOT',self.root):renderer.render_object(lettering,text)
        filmstrip.apply(canvas,[border,text],self.root,ws)
        diff=ImageChops.difference(previous,canvas)
        self.assertIsNone(ImageChops.multiply(diff.getchannel('R'),lettering.getchannel('A')).getbbox())

    def test_strip_ends_follow_shorter_landscape_compositions(self):
        self.setting();canvas=Image.new('RGBA',(1748,2480),'white')
        ws=[{'id':'P26W1','box':[400,350,1200,850],'keep':[400,350,1200,850]},
            {'id':'P26W2','box':[400,1000,1200,1800],'keep':[400,1000,1200,1800]}]
        filmstrip.apply(canvas,[RenderObject('frame').set_png(self.frame)],self.root,ws)
        self.assertEqual(canvas.getpixel((350,100)),(255,255,255,255))
        self.assertEqual(canvas.getpixel((350,2000)),(255,255,255,255))
        self.assertEqual(canvas.getpixel((350,320))[:3],(24,24,24))
        self.assertEqual(canvas.getpixel((350,1820))[:3],(24,24,24))

    def test_protected_native_and_xml_are_unchanged_by_skin(self):
        from render import protection
        protection.capture(self.root,self.doc,'P1W1');self.raw=xml.serialize(self.doc).encode();self.path.write_bytes(self.raw)
        originals={p:p.read_bytes() for p in (self.root/self.art,self.root/self.frame,self.path)}
        self.setting();self.render()
        for p,data in originals.items():self.assertEqual(p.read_bytes(),data)
        self.assertTrue(protection.locked(xml.read(self.path).find('windows/window')))
        from render.edit import validate_page_change
        probe=xml.parse(self.raw);probe.find('render/layer').set('disabled','true')
        with self.assertRaises(protection.ArtworkProtectedError):
            validate_page_change(self.root,self.path,xml.serialize(probe),before=self.raw)

    def test_deferred_and_unframed_pages_retain_their_original_style(self):
        self.setting();self.assertIsNone(filmstrip.windows(self.doc,self.root/'02_pages/deferred/test/page1.xml'))
        canvas=Image.new('RGBA',(1748,2480),'white');original=canvas.tobytes()
        self.assertFalse(filmstrip.apply(canvas,[],self.root,filmstrip.windows(self.doc,self.path)))
        self.assertEqual(canvas.tobytes(),original)

    def test_invalid_profile_is_rejected_without_changing_canvas(self):
        self.setting();p=self.root/filmstrip.CONFIG;p.write_text('{"version":1,"style":"anything"}')
        canvas=Image.new('RGBA',(1748,2480),'white');original=canvas.tobytes()
        with self.assertRaises(ValueError):filmstrip.apply(canvas,[RenderObject('frame').set_png(self.frame)],self.root,filmstrip.windows(self.doc,self.path))
        self.assertEqual(canvas.tobytes(),original)
