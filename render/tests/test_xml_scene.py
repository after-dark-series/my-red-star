"""XML is data: round trips, strict parsing and exact deterministic draw semantics."""
import importlib
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import xml.etree.ElementTree as ET
from PIL import Image
from render import xml
api=importlib.import_module('render');objects=importlib.import_module('render.object');renderer=importlib.import_module('render.print')

class XmlTests(unittest.TestCase):
    def test_single_window_description_round_trip_and_snapshot_preserve_reference_members(self):
        from render import composition_snapshot
        value = 'Zezadu nad vodou; Daniel se drží nízké skály.\nDruhá věta & <detail>.'
        data = {'Description':value, 'Composition':[value],
                'Output':'/my-red-star/03_composition/foglar/008_009/P9W2.png',
                'Window':{'Type':'rectangle','Position':{'X':0,'Y':0},'Size':{'Width':100,'Height':100},
                          'Anchor':'top_left','Clip':[0,0,100,100]},
                'Objects':[{'Name':'daniel','Source':'/my-red-star/04_objects/daniel/foglar/reference.png'}]}
        panel = xml.write_window('P9W2',data)
        self.assertEqual(xml.window_manifest(panel)['P9W2'],data)
        self.assertEqual(len(panel.findall('.//description')),1)
        self.assertIsNone(panel.find('generation/composition/instruction'))
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);output=root/data['Output'].removeprefix('/my-red-star/')
            output.parent.mkdir(parents=True);Image.new('RGBA',(200,200),'white').save(output)
            document=ET.Element('page');ET.SubElement(document,'windows').append(panel)
            frozen=composition_snapshot.capture(root,document,'P9W2',data,output)
            composition_snapshot.record(root,document,'P9W2',output,frozen)
            record=composition_snapshot.find(panel,data['Output'])
            self.assertEqual(record['Entry'],frozen)
            self.assertEqual(record['Entry']['Decomposition']['Layers'][0]['Members'],['daniel'])
            self.assertEqual(record['Entry']['Description'],value)
            empty={**data,'Objects':[]}
            frozen=composition_snapshot.capture(root,document,'P9W2',empty,output)
            holder=ET.Element('composition')
            composition_snapshot.write(holder,'P9W2',{'Source':data['Output'],'Sha256':'0'*64,'Entry':frozen})
            self.assertNotIn('Decomposition',frozen)

    def test_group_metadata_does_not_enter_render_object_and_requires_a_name(self):
        node = ET.fromstring('<layer key="a" id="a" group="Pozadí" label="Okno" x="2" scale="0.5"/>')
        grouped = xml.layer_object(node)
        node.attrib.pop('group'); node.attrib.pop('label')
        self.assertEqual(grouped.metadata, xml.layer_object(node).metadata)
        for name in ('group', 'label'):
            for value in ('', '  ', 'a' * 121):
                with self.subTest(name=name, value=value), self.assertRaises(ValueError):
                    xml.layer_object(ET.fromstring(f'<layer key="a" id="a" {name}="{value}"/>'))

    def test_scene_roundtrip_preserves_biomechanics_and_text(self):
        data={'Output':'/my-red-star/03_composition/storyboard/001/P1W1.png',
              'Window':{'Type':'H','Position':{'X':1,'Y':2},'Size':{'Width':30,'Height':20},'Anchor':'top_left','Clip':[1,2,31,22]},
              'Camera':{'View':'high','PitchDownDegrees':70},
              'Objects':[{'Name':'A','Description':'Český text & <ruce>\ndruhý řádek','Box':{'X':0,'Y':0,'Width':10,'Height':10},
                          'Orientation':{'Head':'zakloněná'},'Gaze':{'Target':'A','TargetPart':'hand'},'Contacts':[]}],
              'Composition':['Záběr.'],'Bubbles':[{'Speaker':'A','Text':'Ahoj!','Placement':'top'}],
              'Labels':[{'Text':'Ticho.'}],'Sound':['Šplouch!']}
        node=xml.write_window('P1W1',data)
        self.assertEqual(xml.window_manifest(xml.parse(xml.serialize(node))),{'P1W1':data})
        self.assertIn('head="zakloněná"',xml.serialize(node))

    def test_unknown_attributes_and_entities_are_rejected(self):
        for encoding in ('utf-16', 'utf-16-le', 'utf-16-be'):
            with self.assertRaises(ValueError):
                xml.parse('<!DOCTYPE x [<!ENTITY a "bad">]><window/>'.encode(encoding))
        for content in ['<!DOCTYPE x [<!ENTITY a "bad">]><window/>',
                        '<window id="P1W1" version="1" typo="x"/>',
                        '<window id="P1W1" version="1"><camera view="high" typo="x"/></window>',
                        '<window id="P1W1" version="1"><description>Záběr.</description><camera view="high"/></window>',
                        '<window id="P1W1" version="1"><description>Záběr.</description><scene><object id="a"><description>Jiná póza.</description></object></scene></window>',
                        '<window id="P1W1" version="1"><scene/><scene/></window>']:
            with self.subTest(content=content),self.assertRaises(ValueError):xml.window_manifest(xml.parse(content))

    def test_effects_and_transforms_roundtrip(self):
        obj=(api.RenderObject('A').set_position(2.125,-20).set_scale([.6,1.2])
             .set_anchor([8,9]).set_rotation(-35).set_clip([0,0,10,10])
             .set_clip_polygon([[0,0],[10,0],[5,10]]).set_clip_feather(2)
             .set_nine_slice_size(30,40,borders=[2,3,4,5])
             .set_properties(effect='corner_crumple',corner_crumple={'strength':.5,'creases':[{'p1':[1,2],'p2':[3,4]}]}))
        parent=ET.Element('render');xml.write_layer(parent,{'key':'0','id':obj.id,'png':None,'disabled':False,'metadata':obj.metadata})
        actual=xml.layer_object(xml.parse(xml.serialize(parent))[0])
        self.assertEqual(actual.metadata,obj.metadata)

    def test_page_paint_order_matches_python_and_disabled_layers(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);(root/'04_objects').mkdir();(root/'render').mkdir();(root/'03_windows/001').mkdir(parents=True)
            Image.new('RGBA',(8,8),(30,80,200,128)).save(root/'04_objects/blue.png')
            with patch.object(objects,'ROOT',root),patch.object(renderer,'ROOT',root):
                a=api.RenderObject('P1W1-a').set_png('04_objects/blue.png').set_position(2,3)
                b=a.instance('P1W2-b').set_position(5,3).set_rotation(15)
                c=a.instance('P1W1-c').setDisabled()
                snapshots=[(a,'P1W1'),(b,'P1W2'),(c,'P1W1'),(a.instance('P1W1-repeat'),'P1W1')]
                page=ET.Element('page',version='1',id='page1',width='20',height='20',dpi='144');refs=ET.SubElement(page,'windows');paint=ET.SubElement(page,'paint')
                wins={name:xml.write_window(name,{}) for name in ('P1W1','P1W2')}
                for name,node in wins.items():ET.SubElement(node,'render');ET.SubElement(refs,'window',id=name,src=f'03_windows/001/{name}.xml')
                for i,(obj,name) in enumerate(snapshots):
                    xml.write_layer(wins[name].find('render'),{'key':str(i),'id':obj.id,'png':obj.png_path,'disabled':obj.disabled,'metadata':obj.metadata})
                    ET.SubElement(paint,'draw',window=name,layer=str(i))
                for name,node in wins.items():(root/f'03_windows/001/{name}.xml').write_text(xml.serialize(node))
                path=root/'render/page1.xml';path.write_text(xml.serialize(page))
                with api.Page(size=(20,20)) as expected:
                    for obj,_ in snapshots:obj.render()
                namespace=renderer.load_page('page1')
                with api.Page(size=namespace['PAGE_SIZE']) as actual:namespace['draw']()
                self.assertEqual(actual.canvas.tobytes(),expected.canvas.tobytes())
                self.assertEqual([o.id for o in actual.drawn_objects],[o.id for o in expected.drawn_objects])
                self.assertEqual(namespace['DPI'],144)
                paint[0].set('layer','missing');path.write_text(xml.serialize(page))
                with self.assertRaisesRegex(ValueError,'Unknown paint'):xml.page_documents(root,path)
                with self.assertRaises(ValueError):xml.confined(root,'../outside.xml')
