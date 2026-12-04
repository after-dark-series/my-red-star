"""Authored coverage must stay registered, reproducible and independent."""
from pathlib import Path
import hashlib
import tempfile
import unittest

from PIL import Image

from render.lazura import generate


PLAN = '''<lazura version="1" id="example" width="40" height="40" rasterScale="2">
  <shape id="cloth"><path d="M 5 5 L 35 5 L 35 35 L 5 35 Z" /></shape>
  <shape id="arm"><path d="M 15 15 L 25 15 L 25 25 L 15 25 Z" /></shape>
  <wash id="base" gray="80" opacity="0.5" feather="0" seed="12">
    <include ref="cloth" /><exclude ref="arm" />
  </wash>
</lazura>'''


class LazuraTests(unittest.TestCase):
    def test_splattered_blooms_are_repeatable_and_keep_protected_and_empty_paper(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);plan=root/'plan.xml'
            source=PLAN.replace('rasterScale="2"','rasterScale="2" textureMode="splattered"')
            plan.write_text(source);generate(plan,root/'a');generate(plan,root/'b')
            self.assertEqual((root/'a/example-base.png').read_bytes(),(root/'b/example-base.png').read_bytes())
            with Image.open(root/'a/example-base.png') as image:
                self.assertEqual(image.getpixel((40,40))[3],0)
                self.assertEqual(image.getpixel((0,0))[3],0)
                self.assertGreater(image.getchannel('A').getextrema()[1],20)
                self.assertGreater(sum(bool(n) for n in image.getchannel('A').histogram()),20)
            plan.write_text(source.replace('seed="12"','seed="13"'));generate(plan,root/'c')
            self.assertNotEqual((root/'a/example-base.png').read_bytes(),(root/'c/example-base.png').read_bytes())

    def test_alpha_support_uses_silhouette_without_copying_source_colors(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); source = root/'04_objects/subject/source.png'
            source.parent.mkdir(parents=True)
            outputs = []
            for index,color in enumerate(('red','blue')):
                image = Image.new('RGBA',(40,40)); image.paste(color,(10,10,30,30)); image.save(source)
                digest = hashlib.sha256(source.read_bytes()).hexdigest()
                reference = f'<reference image="04_objects/subject/source.png" sha256="{digest}" />'
                support = '<alphaShape id="figure" image="04_objects/subject/source.png" x="0" y="0" scale="1" />'
                text = PLAN.replace('<shape id="cloth">',reference+support+'<shape id="cloth">')
                text = text.replace('<exclude ref="arm" />','<within ref="figure" />')
                plan = root/'plan.xml'; plan.write_text(text)
                generate(plan,root/str(index),root=root)
                path = root/str(index)/'example-base.png'; outputs.append(path.read_bytes())
                with Image.open(path) as painted:
                    self.assertEqual(painted.getpixel((12,12))[3],0)
                    self.assertGreater(painted.getpixel((40,40))[3],0)
            self.assertEqual(*outputs)

    def test_diffuse_material_support_limits_feathered_paint(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); plan = root/'plan.xml'
            source = PLAN.replace('rasterScale="2"', 'rasterScale="2" textureMode="diffuse"')
            source = source.replace('feather="0"', 'feather="10"')
            source = source.replace('<exclude ref="arm" />', '<within ref="arm" />')
            plan.write_text(source)
            generate(plan, root/'a'); generate(plan, root/'b')
            path = root/'a/example-base.png'
            self.assertEqual(path.read_bytes(), (root/'b/example-base.png').read_bytes())
            with Image.open(path) as image:
                self.assertGreater(image.getpixel((40,40))[3], 0)
                self.assertEqual(image.getpixel((20,20))[3], 0)
                self.assertEqual(image.getpixel((60,60))[3], 0)

    def test_registered_transparent_map_and_repeatability(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); plan = root/'plan.xml'; plan.write_text(PLAN)
            generate(plan,root/'a'); generate(plan,root/'b')
            path = root/'a/example-base.png'
            self.assertEqual(path.read_bytes(),(root/'b/example-base.png').read_bytes())
            with Image.open(path) as image:
                self.assertEqual(image.size,(80,80))
                self.assertEqual(image.getpixel((40,40))[3],0)  # protected arm
                self.assertEqual(image.getpixel((0,0))[3],0)  # empty paper
                self.assertGreater(image.getpixel((20,20))[3],0)
                r,g,b,_ = image.split()
                self.assertEqual(r.tobytes(),g.tobytes()); self.assertEqual(g.tobytes(),b.tobytes())
            changed = root/'changed.xml'; changed.write_text(PLAN.replace('seed="12"','seed="13"'))
            generate(changed,root/'c')
            self.assertNotEqual(path.read_bytes(),(root/'c/example-base.png').read_bytes())

    def test_changed_reference_blocks_generation(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); (root/'source.png').write_bytes(b'changed source')
            plan = root/'plan.xml'
            plan.write_text(PLAN.replace('<shape id="cloth">','<reference image="source.png" sha256="'+'0'*64+'" /><shape id="cloth">'))
            with self.assertRaisesRegex(ValueError,'Reference changed'):
                generate(plan,root/'out',root=root)
            self.assertFalse((root/'out').exists())

    def test_invalid_last_map_does_not_publish_partial_set(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); plan = root/'plan.xml'
            plan.write_text(PLAN.replace('</lazura>','<wash id="bad" opacity="0.3" /></lazura>'))
            with self.assertRaisesRegex(ValueError,'Empty wash'):
                generate(plan,root/'out')
            self.assertFalse((root/'out').exists())


if __name__ == '__main__':
    unittest.main()
