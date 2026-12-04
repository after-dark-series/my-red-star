"""Whole-book printing follows XML, independent of saved generation selectors."""
from contextlib import redirect_stdout
import importlib
import io
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from PIL import Image
from render import book, xml
from render.quality import update_page

renderer = importlib.import_module('render.print')
REPO = Path(__file__).resolve().parents[2]


class BookPrintTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(); self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        (self.root/'02_pages').mkdir()
        self.enterContext(patch.object(renderer, 'ROOT', self.root))
        self.enterContext(patch.dict(os.environ, {'RENDER_PAGE':'page999', 'RENDER_SOURCE':'wrong',
            'RENDER_OUTPUT':'wrong', 'RENDER_PREFLIGHT':'warn', 'OPENAI_COMPOSITION_STYLE':'watercolor',
            'DPI':'72', 'PAGE_WIDTH_MM':'999'}))
        self.enterContext(redirect_stdout(io.StringIO()))

    def page(self, number, color='blue', scale=1, empty=False):
        source=f'03_composition/storyboard/001/P{number}W1.png'
        path=self.root/source; path.parent.mkdir(parents=True,exist_ok=True)
        Image.new('RGB',(16,16),color).save(path)
        layers='' if empty else f'<layer key="active" id="active" image="{source}" scale="{scale}"/>'
        doc=xml.parse(f'<page id="page{number}" version="2" width="16" height="16" dpi="300"><story format="markdown">Story</story><windows/><render>{layers}</render></page>')
        update_page(doc,self.root)
        page=self.root/f'02_pages/page{number}.xml'; page.write_text(xml.serialize(doc))
        return page

    def test_all_pages_follow_xml_order_active_images_and_dimensions(self):
        self.page(10,'green'); self.page(2,'red'); self.page(3,empty=True)
        path=self.page(1)
        doc=xml.read(path)
        # A saved watercolor variant must not replace authored active storyboard.
        other=self.root/'03_composition/watercolor/001/P1W1.png';other.parent.mkdir(parents=True)
        Image.new('RGB',(16,16),'red').save(other)
        import xml.etree.ElementTree as ET
        ET.SubElement(doc.find('render'),'layer',key='alternative',id='alternative',image=other.relative_to(self.root).as_posix(),disabled='true')
        update_page(doc,self.root); path.write_text(xml.serialize(doc))
        before=path.read_bytes()
        result=book.build()
        self.assertEqual(result,{'printed':['page1','page2','page10'],'skipped':['page3'],'failed':[]})
        self.assertEqual(before,path.read_bytes())
        with Image.open(self.root/'06_print/page1.png') as im:
            self.assertEqual(im.size,(16,16));self.assertEqual(im.getpixel((0,0)),(0,0,255,255))
            self.assertAlmostEqual(im.info['dpi'][0],300,places=1)
        self.assertFalse((self.root/'wrong').exists())

    def test_quality_failure_keeps_old_png_and_continues_other_pages(self):
        self.page(1,scale=2);self.page(2)
        old=self.root/'06_print/page1.png';old.parent.mkdir();old.write_bytes(b'old-proof')
        result=book.build()
        self.assertEqual(result['failed'],['page1']); self.assertEqual(result['printed'],['page2'])
        self.assertEqual(old.read_bytes(),b'old-proof')

    def test_explicit_page_selection_and_missing_page_are_reported(self):
        self.page(1);self.page(2)
        self.assertEqual(book.build('2')['printed'],['page2'])
        self.assertFalse((self.root/'06_print/page1.png').exists())
        self.assertEqual(book.build('9')['failed'],['page9'])
        with self.assertRaises(ValueError):book.build('../outside')

    def test_print_wrapper_does_not_load_dotenv_or_require_credentials(self):
        (self.root/'scripts').mkdir(); (self.root/'.venv/bin').mkdir(parents=True)
        shutil.copyfile(REPO/'scripts/print.sh',self.root/'scripts/print.sh')
        (self.root/'artifacts').mkdir()
        (self.root/'artifacts/.env').write_text('echo DO-NOT-LOAD; exit 33\n')
        python=self.root/'.venv/bin/python'
        python.write_text('#!/bin/sh\nprintf "%s\\n" "$@"\n');python.chmod(0o755)
        completed=subprocess.run(['/bin/bash',str(self.root/'scripts/print.sh'),'--page','all'],capture_output=True,text=True)
        self.assertEqual(completed.returncode,0,completed.stderr)
        self.assertEqual(completed.stdout,'-m\norchestrator.print\n--page\nall\n')
