import importlib
import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from contextlib import redirect_stdout

from PIL import Image, ImageDraw
from render.resolution import audit_page, record_generated, axis_stretch


class ResolutionTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.path = self.root/'02_pages/page1.xml'; self.path.parent.mkdir()
        self.image = self.root/'04_objects/test/watercolor/art.png'; self.image.parent.mkdir(parents=True)
        Image.new('RGBA',(100,100),'black').save(self.image,dpi=(1200,1200))

    def page(self, layers, dpi=300):
        self.path.write_text(f'<page id="page1" version="2" width="500" height="500" dpi="{dpi}"><story format="markdown">story</story><windows/><render>{layers}</render></page>')

    def layer(self, extra='', key='a'):
        return f'<layer key="{key}" id="{key}" image="04_objects/test/watercolor/art.png" {extra}/>'

    def test_dpi_tag_cannot_hide_twofold_enlargement(self):
        self.page(self.layer('scale="2"'))
        report = audit_page(self.root,self.path)
        self.assertEqual(report['layers'][0]['effective_ppi'],[150,150])
        self.assertFalse(report['sampling_minimum_pass'])

    def test_verified_600_source_has_twofold_headroom(self):
        self.page(self.layer('scale="0.5"'))
        record_generated(self.root,self.image,(100,100))
        r=audit_page(self.root,self.path)
        self.assertTrue(r['reserve_pass'])
        self.assertEqual(r['layers'][0]['enlargement_headroom_at_300'],2)

    def test_historical_unknown_is_never_certified_from_size_alone(self):
        self.page(self.layer('scale="0.5"'))
        r=audit_page(self.root,self.path)
        self.assertTrue(r['sampling_minimum_pass']); self.assertFalse(r['source_sampling_verified'])

    def test_known_upscale_retains_original_sampling_bound(self):
        self.page(self.layer())
        record_generated(self.root,self.image,(50,50))
        r=audit_page(self.root,self.path)
        self.assertEqual(r['layers'][0]['effective_ppi'],[150,150])
        self.assertFalse(r['source_sampling_verified'])
        # Editing a DPI tag changes file hash, it cannot inherit provenance.
        with Image.open(self.image) as im: im.save(self.image,dpi=(600,600))
        self.assertFalse(audit_page(self.root,self.path)['layers'][0]['sampling_verified'])

    def test_anisotropic_rotation_and_clipping_use_worst_axis(self):
        self.page(self.layer('scaleX="0.5" scaleY="2" rotation="20" x="200" y="200"').replace('/>', '><clip x0="0" y0="0" x1="250" y1="250"/></layer>'))
        r=audit_page(self.root,self.path)
        self.assertEqual(r['layers'][0]['effective_ppi'],[600,150])

    def test_disabled_offpage_and_fully_occluded_do_not_fail(self):
        self.page(self.layer('disabled="true" scale="4"','disabled')+
                  self.layer('x="1000" scale="4"','outside')+
                  self.layer('scale="2"','hidden')+
                  '<layer key="cover" id="cover"><rule width="250" thickness="250" fill="#FFFFFF"/></layer>')
        self.assertEqual(audit_page(self.root,self.path)['layers'],[])

    def test_transparent_margins_do_not_increase_ppi(self):
        im=Image.new('RGBA',(100,100));ImageDraw.Draw(im).rectangle((40,40,60,60),fill='black');im.save(self.image)
        self.page(self.layer('scale="2"'))
        r=audit_page(self.root,self.path)
        self.assertEqual(r['layers'][0]['minimum_effective_ppi'],150)

    def test_nine_slice_accounts_for_stretched_ink_not_empty_center(self):
        im=Image.new('RGBA',(100,100));ImageDraw.Draw(im).rectangle((0,0,99,99),outline='black',width=10)
        stretches=axis_stretch(im,{'nine_slice':{'size':[200,100],'borders':[10,10,10,10]}})
        self.assertEqual(stretches,[2.25,1])

    def test_strict_render_retains_previous_png(self):
        renderer=importlib.import_module('render.print')
        self.page(self.layer('scale="2"'))
        out=self.root/'06_print/page1.png';out.parent.mkdir();out.write_bytes(b'previous')
        with patch.object(renderer,'ROOT',self.root),patch.dict(os.environ,{'RENDER_PAGE':'page1','RENDER_PREFLIGHT':'strict'},clear=True):
            with self.assertRaisesRegex(RuntimeError,'preflight failed'):renderer.render_page()
        self.assertEqual(out.read_bytes(),b'previous')
        self.assertFalse(out.with_suffix('.preflight.json').exists())

    def test_multiply_paper_does_not_hide_low_resolution_below(self):
        self.page(self.layer('scale="2"','low') + self.layer('scale="2" blendMode="multiply"','paper'))
        r=audit_page(self.root,self.path)
        self.assertEqual(len(r['layers']),2)
        self.assertFalse(r['sampling_minimum_pass'])

    def test_cli_strict_reports_failure_immediately_without_files(self):
        from render import resolution
        self.page(self.layer('scale="2"'))
        output=io.StringIO()
        with patch.object(resolution,'__file__',str(self.root/'render/resolution.py')), \
             patch('sys.argv',['resolution','--page','1','--strict']), redirect_stdout(output):
            with self.assertRaises(SystemExit) as error:resolution.main()
        self.assertEqual(error.exception.code,2)
        self.assertIn('150.0 DPI < 300',output.getvalue())
        self.assertFalse((self.root/'exports').exists())
        self.assertFalse(list(self.root.rglob('*.json')))

    def test_cli_can_explicitly_export_an_audit(self):
        from render import resolution
        from render import xml
        from render.quality import update_page
        self.page(self.layer('scale="0.5"'))
        page=xml.read(self.path);update_page(page,self.root);self.path.write_text(xml.serialize(page))
        with patch.object(resolution,'__file__',str(self.root/'render/resolution.py')), \
             patch('sys.argv',['resolution','--page','1','--output','exports/requested']), redirect_stdout(io.StringIO()):
            resolution.main()
        self.assertTrue(json.loads((self.root/'exports/requested/pages.json').read_text())[0]['print_quality_pass'])

    def test_extraction_does_not_restore_lost_detail_or_invent_history(self):
        from render.resolution import record_extraction, sha256, sampling, read_registry
        parent=record_generated(self.root,self.image,(50,50))
        parent_hash=sha256(self.image)
        out=self.image.with_name('extracted.png');Image.new('RGBA',(100,100),'red').save(out)
        record_extraction(self.root,out,parent_hash,(1024,1024),[12,12,1012,1012],(1024,1024))
        self.assertEqual(sampling(self.root,out,read_registry(self.root))['samples_per_pixel'],[0.5,0.5])
        self.assertIsNone(record_extraction(self.root,out,'unknown-parent',(1024,1024),[12,12,1012,1012],(1024,1024)))
