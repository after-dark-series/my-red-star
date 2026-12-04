from io import BytesIO
import os
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from PIL import Image
from orchestrator.image_resolution import asset_plan, choose_size, valid_size, require_no_upscale
from orchestrator import images, composition
from render.resolution import read_registry


class ImageResolutionTests(unittest.TestCase):
    def test_watercolor_and_storyboard_both_require_600(self):
        entry=SimpleNamespace(manifest_path=Path('/missing.xml'),width=1584,height=713,output_path=Path('03_composition/watercolor/012_013/P12W3.png'))
        with patch.dict(os.environ,{},clear=True):
            self.assertEqual(asset_plan(entry)['output_px'],[3168,1426])
            entry.output_path=Path('03_composition/storyboard/012_013/P12W3.png')
            self.assertEqual(asset_plan(entry)['output_px'],[3168,1426])
            self.assertEqual(asset_plan(entry,ppi=600)['output_px'],[3168,1426])

    def test_600_floor_cannot_be_lowered_by_environment_or_xml_reserve(self):
        with tempfile.TemporaryDirectory() as tmp,patch.dict(os.environ,{},clear=True):
            path=Path(tmp)/'page1.xml'
            path.write_text('<page dpi="300"><printQuality minimumPpi="300" reservePpi="300" generationPpi="600"/></page>')
            for style in ('storyboard','watercolor','foglar'):
                entry=SimpleNamespace(manifest_path=path,width=100,height=80,output_path=Path(f'03_composition/{style}/001/P1W1.png'))
                with self.subTest(style=style):
                    self.assertEqual(asset_plan(entry)['style'],style)
                    self.assertEqual(asset_plan(entry)['target_ppi'],600)
                    for value in (300,599):
                        with self.assertRaisesRegex(ValueError,'at least 600'):asset_plan(entry,ppi=value)
                    with patch.dict(os.environ,{'OPENAI_ASSET_PPI':'300'}),self.assertRaises(ValueError):asset_plan(entry)
            path.write_text('<page dpi="300"><printQuality generationPpi="900"/></page>')
            self.assertEqual(asset_plan(entry)['output_px'],[300,240])
            with self.assertRaisesRegex(ValueError,'at least 900'):asset_plan(entry,ppi=600)

    def test_custom_api_canvas_covers_600ppi_wide_panel(self):
        value=choose_size((3168,1426),'gpt-image-2.5-sunburst')
        self.assertEqual(value,'3168x1440')
        self.assertTrue(valid_size(tuple(map(int,value.split('x')))))

    def test_limits_and_low_explicit_override_fail_before_request(self):
        for required,model,override in [((3496,4960),'gpt-image-2.5-sunburst',''),
                                        ((3168,1426),'gpt-image-1.5',''),
                                        ((3168,1426),'gpt-image-2.5-sunburst','1536x1024'),
                                        ((100,100),'gpt-image-2.5-sunburst','auto')]:
            with self.subTest(required=required,override=override),self.assertRaises(ValueError):
                choose_size(required,model,override)

    def test_too_small_actual_response_not_accepted(self):
        with self.assertRaisesRegex(ValueError,'refusing to upscale'):
            require_no_upscale((1024,1024),(3168,1426))

    def test_watercolor_save_keeps_600_and_records_actual_pixels(self):
        with tempfile.TemporaryDirectory() as temp,patch.dict(os.environ,{},clear=True):
            root=Path(temp);manifest=root/'02_pages/page1.xml';manifest.parent.mkdir()
            manifest.write_text('<page dpi="300"/>')
            output=root/'03_composition/watercolor/001/P1W1.png'
            entry=SimpleNamespace(name='P1W1',manifest_path=manifest,output_path=output,width=64,height=48)
            raw=BytesIO();Image.new('RGBA',(256,192),'white').save(raw,format='PNG')
            with patch.object(images,'ROOT',root):
                images.save_generated_image(raw.getvalue(),entry,root/'audit')
            with Image.open(output) as im:self.assertEqual(im.size,(128,96))
            record=next(iter(read_registry(root).values()))
            self.assertEqual(record['returned_px'],[256,192]);self.assertEqual(record['samples_per_output_pixel'],[1,1])
            before=output.read_bytes();small=BytesIO();Image.new('RGB',(64,48)).save(small,format='PNG')
            with patch.object(images,'ROOT',root),self.assertRaises(images.AppError):
                images.save_generated_image(small.getvalue(),entry,root/'audit')
            self.assertEqual(output.read_bytes(),before)

    def test_binding_high_resolution_composition_uses_uniform_half_scale(self):
        from test_composition import PAGE
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp).resolve();path=root/'02_pages/page1.xml';path.parent.mkdir();path.write_text(PAGE)
            output=root/'03_composition/storyboard/001/P1W1.png';output.parent.mkdir(parents=True)
            Image.new('RGBA',(128,96),'black').save(output)
            frame=root/'04_objects/frames/storyboard/frame.png';frame.parent.mkdir(parents=True)
            Image.new('RGBA',(64,48)).save(frame)
            composition.integrate(root,path,'P1W1',output)
            from render import xml
            layer=xml.read(path).find('render/layer')
            self.assertEqual(layer.get('scale'),'0.5')
            self.assertEqual(layer.find('nativeSize').get('width'),'128')

    def test_resolution_change_cannot_overwrite_existing_canvas(self):
        from orchestrator.image_resolution import protect_existing_canvas
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ,{},clear=True):
            root=Path(tmp);out=root/'watercolor/art.png';out.parent.mkdir()
            Image.new('RGB',(64,48)).save(out)
            entry=SimpleNamespace(manifest_path=root/'missing.xml',output_path=out,width=64,height=48)
            with self.assertRaisesRegex(ValueError,'new output variant'):
                protect_existing_canvas(entry)
