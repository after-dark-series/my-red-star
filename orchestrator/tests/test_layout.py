import unittest
import xml.etree.ElementTree as ET
from orchestrator import layout


def bounds(cell):
    return (cell['x'], cell['y'], cell['x'] + cell['width'], cell['y'] + cell['height'])


class LayoutTests(unittest.TestCase):
    def setUp(self):
        self.page = ET.Element('page', width='1748', height='2480')

    def test_three_rows_and_merged_kitchen(self):
        self.assertEqual(layout.policy()['rows'], [3])
        boxes = [bounds(c) for c in layout.grid(3)['cells']]
        layout.validate(self.page, boxes)
        boxes[2:4] = [(boxes[2][0], boxes[2][1], boxes[3][2], boxes[3][3])]
        layout.validate(self.page, boxes)

    def test_four_rows_rejected(self):
        boxes = [bounds(c) for c in layout.grid(4)['cells']]
        with self.assertRaisesRegex(ValueError, 'at most three rows'):
            layout.validate(self.page, boxes)

    def test_vertical_merge_allowed_but_local_detail_split_rejected(self):
        boxes = [bounds(c) for c in layout.grid(3)['cells']]
        a, b = boxes[0], boxes[2]
        boxes[0] = (a[0], a[1], b[2], b[3]); del boxes[2]
        layout.validate(self.page, boxes)
        x0,y0,x1,y1 = boxes[-1]
        mid = (y0+y1)//2
        boxes[-1:] = [(x0,y0,x1,mid-18),(x0,mid+18,x1,y1)]
        with self.assertRaisesRegex(ValueError, 'no row subdivisions'):
            layout.validate(self.page, boxes)

    def test_third_column_and_five_main_rows_rejected(self):
        boxes = [bounds(c) for c in layout.grid(3)['cells']]
        boxes[0] = (66,75,560,820)
        with self.assertRaisesRegex(ValueError,'two columns'):
            layout.validate(self.page, boxes)
        boxes = [(66,75+i*460,856,500+i*460) for i in range(5)]
        with self.assertRaisesRegex(ValueError,'at most three rows'):
            layout.validate(self.page, boxes)

    def test_custom_canvas_and_authored_spread_exempt(self):
        self.page.set('throughPage','11');layout.validate(self.page,[(1,2,3,4)])
        self.page.attrib.pop('throughPage');self.page.set('width','200')
        layout.validate(self.page,[(1,2,3,4)])
