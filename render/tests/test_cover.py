import copy
import unittest
import xml.etree.ElementTree as ET
from render.cover_spec import read_spec
from render import xml
from render.cover_pdf import preflight, vector_text


class CoverTests(unittest.TestCase):
    def setUp(self):
        self.page=ET.fromstring('''<page width="3674" height="2556" dpi="300">
          <printCover trimWidthMm="148" trimHeightMm="210" spineMm="8.636"
            bleedMm="3.175" textInsetMm="3.175" spineInsetMm="1.5875"
            barcodeWidthMm="50.8" barcodeHeightMm="30.48" barcodeMarginMm="6.35"/>
        </page>''')

    def test_exact_a5_geometry_and_barcode_clearance(self):
        spec=read_spec(self.page)
        self.assertAlmostEqual(spec.width,310.986)
        self.assertAlmostEqual(spec.height,216.35)
        self.assertAlmostEqual(spec.regions['spine_safe'][0],152.7625)
        self.assertAlmostEqual(spec.regions['spine_safe'][2],158.2235)
        box=spec.regions['barcode']; back=spec.regions['back']
        self.assertAlmostEqual(back[2]-box[2],6.35)
        self.assertAlmostEqual(back[3]-box[3],6.35)

    def test_wrong_canvas_and_narrow_spine_fail(self):
        self.page.set('width','3614')
        with self.assertRaises(ValueError):read_spec(self.page)
        self.page.set('width','3674')
        self.page.find('printCover').set('spineMm','2')
        with self.assertRaisesRegex(ValueError,'region'):read_spec(self.page)

    def test_duplicate_and_unknown_print_specs_fail(self):
        node=self.page.find('printCover')
        self.page.append(copy.deepcopy(node))
        with self.assertRaisesRegex(ValueError,'Duplicate'):read_spec(self.page)
        self.page.remove(self.page[-1]);node.set('typo','2')
        with self.assertRaisesRegex(ValueError,'Unknown'):read_spec(self.page)

    def test_turned_spine_text_is_checked_before_clipping(self):
        spec=read_spec(self.page)
        node=ET.fromstring('''<layer key="spine" id="spine" x="1836.5315" y="360" anchor="center" rotation="-90">
          <text fontSize="60">SPÍCÍ KRÁSA</text>
          <clip x0="1805" y0="100" x1="1870" y1="900"/>
        </layer>''')
        def check():return preflight(self.page,[{'object':xml.layer_object(node),'node':node}],spec)
        self.assertFalse(check()['failures'])
        node.find('text').set('fontSize','150')
        self.assertTrue(any('safe regions' in f for f in check()['failures']))

    def test_barcode_overlap_and_small_type_are_rejected(self):
        spec=read_spec(self.page)
        node=ET.fromstring('''<layer key="bad" id="bad" x="1200" y="2150"><text fontSize="20">TEXT</text></layer>''')
        result=preflight(self.page,[{'object':xml.layer_object(node),'node':node}],spec)
        self.assertTrue(any('7 pt' in f for f in result['failures']))
        self.assertTrue(any('barcode' in f for f in result['failures']))

    def test_effect_text_does_not_silently_lose_appearance(self):
        node=ET.fromstring('<layer key="t" id="t"><text fontSize="60">TITLE</text></layer>')
        self.assertTrue(vector_text(xml.layer_object(node)))
        node.find('text').set('inkWear','19')
        self.assertFalse(vector_text(xml.layer_object(node)))
        node.find('text').set('inkWear','0');node.set('blur','0.2')
        self.assertFalse(vector_text(xml.layer_object(node)))
