"""Marker XML previews/save use renderer pixels and check all referenced documents."""
import copy
import unittest
import xml.etree.ElementTree as ET
from unittest.mock import patch
from PIL import Image
from render import xml
from marker.backend.marker import Editor, Conflict
import test_marker as fixtures

class XmlMarkerTests(unittest.TestCase):
    setUp_base=fixtures.MarkerTests.setUp
    overlay=fixtures.MarkerTests.overlay

    def setUp(self):
        self.setUp_base()
        _,layers=self.editor.evaluate(paint=False)
        page=ET.Element('page',version='1',id='page6',width='100',height='80',dpi='300');refs=ET.SubElement(page,'windows');paint=ET.SubElement(page,'paint')
        windows={}
        for layer in layers:
            n=layer['window'];obj=layer['object'];owner=page
            if n is not None:
                if n not in windows:
                    windows[n]=xml.write_window(f'P6W{n}',{})
                    ET.SubElement(refs,'window',id=f'P6W{n}',src=f'03_windows/006_007/P6W{n}.xml')
                owner=windows[n]
            render=owner.find('render')
            if render is None:render=ET.SubElement(owner,'render')
            xml.write_layer(render,{'key':layer['key'],'id':obj.id,'png':obj._png_path,'disabled':obj.disabled,'metadata':obj.metadata})
            draw=ET.SubElement(paint,'draw',layer=layer['key'])
            if n is not None:draw.set('window',f'P6W{n}')
        folder=self.root/'03_windows/006_007';folder.mkdir(parents=True)
        for n,node in windows.items():(folder/f'P6W{n}.xml').write_text(xml.serialize(node))
        (self.root/'render/page6.xml').write_text(xml.serialize(page))
        self.editor=Editor(self.root,{'page':6,'window':1})
        self.before={p:p.read_bytes() for p in self.root.rglob('*.xml')}

    def test_preview_and_save_exact_pixels_only_selected_window_changes(self):
        updates={'0':{'position':[25,30],'scale':1.5,'rotation_deg':35}}
        self.editor.state(updates,self.editor.revision)
        self.assertTrue(all(p.read_bytes()==b for p,b in self.before.items()))
        expected,_=self.editor.evaluate(overrides=updates)
        self.editor.save({'revision':self.editor.revision,'transforms':updates,'annotations':self.overlay()})
        with Image.open(self.root/'06_print/page6.png') as actual:self.assertEqual(actual.tobytes(),expected.canvas.tobytes())
        for p,b in self.before.items():
            if p.name!='P6W1.xml':self.assertEqual(p.read_bytes(),b)
        _,items=self.editor.evaluate(paint=False)
        self.assertEqual(items[1]['object'].metadata['rotation_deg'],0)
        self.assertIn('rotation="35"',(self.root/'03_windows/006_007/P6W1.xml').read_text())

    def test_external_edit_in_another_window_blocks_save(self):
        p=self.root/'03_windows/006_007/P6W2.xml';p.write_text(p.read_text()+'\n')
        with self.assertRaises(Conflict):self.editor.save({'revision':self.editor.revision,'annotations':self.overlay()})
        self.assertFalse((self.root/'06_print').exists())

    def test_invalid_marks_and_other_window_transforms_write_nothing(self):
        with self.assertRaises(ValueError):self.editor.save({'revision':self.editor.revision,'transforms':{'0':{'position':[20,20],'scale':1}},'annotations':'bad'})
        with self.assertRaises(ValueError):self.editor.state({'2':{'position':[20,20],'scale':1}})
        self.assertTrue(all(p.read_bytes()==b for p,b in self.before.items()))
