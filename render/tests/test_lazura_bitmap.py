"""Existing pigment is filtered in place without a new scene or paid calls."""
import hashlib
from pathlib import Path
import tempfile
import unittest

from PIL import Image, ImageChops, ImageDraw

from render.lazura import generate
from render.lazura_bitmap import watercolor, splatter, shadow_blooms


class BitmapLazuraTests(unittest.TestCase):
    def pigment(self):
        image = Image.new('RGBA',(160,120))
        ImageDraw.Draw(image).rectangle((40,30,100,90),fill=(0,0,0,160))
        return image

    def test_same_canvas_source_untouched_seed_repeatability_and_empty_paper(self):
        source = self.pigment(); before = source.tobytes()
        a = watercolor(source,droplets=10,seed=3)
        self.assertEqual(a.size,source.size)
        self.assertEqual(source.tobytes(),before)
        self.assertEqual(a.tobytes(),watercolor(source,droplets=10,seed=3).tobytes())
        self.assertNotEqual(a.tobytes(),watercolor(source,droplets=10,seed=4).tobytes())
        self.assertEqual(a.getpixel((0,0))[3],0)
        self.assertGreater(a.getpixel((70,60))[3],50)

    def test_density_accounts_for_color_and_alpha_and_never_paints_white_or_empty(self):
        for color in [(255,255,255,255),(0,0,0,0)]:
            result = watercolor(Image.new('RGBA',(60,60),color))
            self.assertIsNone(result.getchannel('A').getbbox())
        a = watercolor(Image.new('RGBA',(60,60),(0,0,0,128)),droplets=0)
        b = watercolor(Image.new('RGBA',(60,60),(127,127,127,255)),droplets=0)
        self.assertEqual(a.tobytes(),b.tobytes())

    def test_blur_softens_existing_boundary_without_moving_the_pigment(self):
        source = self.pigment()
        result = watercolor(source,blur=3,breakup=0,bleed=0,droplets=0)
        alpha = result.getchannel('A')
        self.assertGreater(alpha.getpixel((39,60)),0)
        self.assertLess(alpha.getpixel((40,60)),160)
        self.assertGreater(alpha.getpixel((70,60)),150)
        self.assertEqual(alpha.getpixel((10,60)),0)

    def test_hash_bound_recipe_uses_shared_make_entry_and_rejects_changed_input(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);source=root/'03_composition/lazura/source.png'
            source.parent.mkdir(parents=True);self.pigment().save(source)
            raw=source.read_bytes();digest=hashlib.sha256(raw).hexdigest()
            plan=root/'plan.xml';plan.write_text(f'<lazuraFilter version="1" id="wash" image="03_composition/lazura/source.png" sha256="{digest}" blur="3" breakup=".6" bleed="1" droplets="10" seed="4"><notes>Stejný pigment.</notes><splash x="40" y="60" radius="4" reach="20" drops="8" opacity=".5" /><bloom diffusion="8" strength="1"><point x="40" y="30" /><point x="100" y="30" /><point x="100" y="90" /><point x="40" y="90" /></bloom></lazuraFilter>')
            manifest=generate(plan,root/'out',root=root)
            self.assertEqual(manifest.tag,'lazuraFilterOutput')
            self.assertEqual(manifest.get('sourceSha256'),digest)
            self.assertEqual(len(manifest.findall('splash')),1)
            self.assertEqual(len(manifest.findall('bloom/point')),4)
            self.assertEqual(manifest.get('method'),'watercolor-shadow-connected-blooms-v1')
            with Image.open(root/'out/wash.png') as painted:
                self.assertEqual(painted.size,(160,120))
            self.assertEqual(source.read_bytes(),raw)
            source.write_bytes(b'changed')
            with self.assertRaisesRegex(ValueError,'Source pigment changed'):
                generate(plan,root/'rejected',root=root)
            self.assertFalse((root/'rejected').exists())

    def test_splash_clusters_add_visible_satellites_without_changing_existing_shading(self):
        source=self.pigment()
        settings=[dict(x=40,y=60,radius=5,reach=20,drops=15,opacity=.6)]
        before=watercolor(source,droplets=0,seed=4).getchannel('A')
        after=watercolor(source,droplets=0,seed=4,splashes=settings).getchannel('A')
        self.assertIsNone(ImageChops.subtract(before,after).getbbox())
        added=ImageChops.subtract(after,before)
        # Wet impacts and satellites must read beyond the original pigment,
        # while remote blank paper and unrelated shading remain undisturbed.
        self.assertGreater(added.crop((10,25,39,95)).getextrema()[1],20)
        self.assertIsNone(added.crop((0,0,10,120)).getbbox())
        self.assertEqual(before.getpixel((80,60)),after.getpixel((80,60)))
        again=watercolor(source,droplets=0,seed=4,splashes=settings)
        self.assertEqual(after.tobytes(),again.getchannel('A').tobytes())
        self.assertNotEqual(after.tobytes(),watercolor(source,droplets=0,seed=5,splashes=settings).getchannel('A').tobytes())

    def test_splashes_require_existing_pigment_and_validate_geometry(self):
        settings=dict(x=40,y=60,radius=5,reach=20,drops=10,opacity=.6)
        self.assertIsNone(splatter(Image.new('L',(160,120)),[settings],seed=4).getbbox())
        for bad in [dict(x=-1),dict(radius=0),dict(drops=2.5),dict(opacity=float('nan'))]:
            with self.assertRaises(ValueError):
                splatter(self.pigment().getchannel('A'),[settings|bad],seed=4)

    def test_bad_parameters_are_rejected(self):
        for kwargs in [{'blur':-1},{'breakup':1.1},{'bleed':float('nan')},{'droplets':2.5}]:
            with self.assertRaises(ValueError):
                watercolor(self.pigment(),**kwargs)

    def test_bloom_follows_source_shadow_and_forms_one_connected_wet_area(self):
        region=dict(diffusion=8,strength=1.1,points=[(40,30),(100,30),(100,90),(40,90)])
        source=self.pigment().getchannel('A')
        bloom=shadow_blooms(source,[region],seed=4)
        self.assertEqual(bloom.tobytes(),shadow_blooms(source,[region],seed=4).tobytes())
        self.assertGreater(bloom.getpixel((35,60)),20)
        self.assertEqual(bloom.getpixel((0,0)),0)
        # Every visible wet passage belongs to the original shadow; no detached
        # spray can appear elsewhere in the selected area.
        visible={(x,y) for y in range(120) for x in range(160) if bloom.getpixel((x,y))>10}
        todo=[(70,60)];visited=set()
        while todo:
            p=todo.pop()
            if p not in visible or p in visited:
                continue
            visited.add(p);x,y=p
            todo.extend([(x-1,y),(x+1,y),(x,y-1),(x,y+1)])
        self.assertEqual(visited,visible)
        faint=shadow_blooms(source.point(lambda v:v//2),[region],seed=4)
        self.assertLess(faint.getpixel((35,60)),bloom.getpixel((35,60)))
        self.assertIsNone(shadow_blooms(Image.new('L',source.size),[region],seed=4).getbbox())

    def test_blooms_preserve_geometry_source_and_unaffected_pigment(self):
        source=self.pigment();original=source.tobytes()
        region=dict(diffusion=8,strength=1.1,points=[(40,30),(55,30),(55,90),(40,90)])
        before=watercolor(source,droplets=0,seed=4).getchannel('A')
        after=watercolor(source,droplets=0,seed=4,blooms=[region]).getchannel('A')
        self.assertIsNone(ImageChops.subtract(before,after).getbbox())
        self.assertEqual(source.tobytes(),original)
        self.assertEqual(before.getpixel((90,60)),after.getpixel((90,60)))
        self.assertEqual(after.size,source.size)
        for bad in [dict(diffusion=0),dict(strength=3),dict(points=[(40,30),(55,30)])]:
            with self.assertRaises(ValueError):
                shadow_blooms(source.getchannel('A'),[region|bad],seed=4)
