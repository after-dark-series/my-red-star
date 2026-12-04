"""Prompt edits remain small even when immutable generation history grows."""
import json
import unittest
from unittest.mock import patch

from PIL import Image
from render import xml, composition_snapshot
from render.edit import signature
from server.tests.test_window_xml import WindowXmlTests


class CompositionProposalTests(unittest.TestCase):
    setUp = WindowXmlTests.setUp
    state = WindowXmlTests.state
    pngs = WindowXmlTests.pngs

    def editable(self):
        data=self.client.get(self.proposal).json()
        return {key:data[key] for key in ('revision','text')}

    def large_history(self):
        doc=xml.read(self.path);panel=doc.find('windows/window')
        output=self.root/'03_composition/storyboard/001/P1W1.png'
        output.parent.mkdir(parents=True);Image.new('RGB',(100,100),'white').save(output)
        frozen=composition_snapshot.capture(self.root,doc,'P1W1',xml.window_manifest(panel)['P1W1'],output)
        frozen['Objects'][0]['Description']='Historický popis scény. '*4000
        composition_snapshot.record(self.root,doc,'P1W1',output,frozen)
        self.path.write_text(xml.serialize(doc))
        self.proposal='/page/1/window/1/composition/proposal'

    def test_large_window_edits_only_live_text_preserving_history_and_artwork(self):
        self.large_history();before=self.path.read_bytes();pngs=self.pngs()
        old=xml.parse(before)
        self.assertGreater(len(self.state()['xml'].encode()),32768)
        state=self.client.get(self.proposal).json()
        self.assertEqual(set(state),{'text','revision'})
        self.assertLess(len(json.dumps(state).encode()),8192)
        self.assertNotIn('Historický popis scény.',json.dumps(state,ensure_ascii=False))
        updated='Daniel zezadu.\n\n<Úhel> & české znaky.'
        response=self.client.put(self.proposal,json={**state,'text':updated})
        self.assertEqual(response.status_code,200,response.text)
        after=xml.read(self.path)
        from render.scene_description import simplify
        simplify(old.find('windows/window'), updated)
        self.assertEqual(signature(old),signature(after))
        self.assertEqual(len(after.findall('windows/window/description')),1)
        self.assertEqual(self.client.get(self.proposal).json()['text'],updated)
        self.assertEqual(self.pngs(),pngs);self.factory.assert_not_called()
        current=self.path.read_bytes()
        result=self.client.put(self.proposal,json=response.json() | {'text':updated})
        self.assertEqual(result.status_code,400)  # response-only status is not input
        result=self.client.put(self.proposal,json={'revision':response.json()['revision'],'text':updated})
        self.assertEqual(result.json()['status'],'unchanged')
        self.assertEqual(self.path.read_bytes(),current)

    def test_conflict_invalid_text_and_guard_rejection_leave_xml_intact(self):
        self.large_history();state=self.editable();before=self.path.read_bytes()
        for body,status in [({**state,'revision':'0'*64},409),({**state,'text':'   '},422),
                            ({**state,'text':'bad\x01text'},422),({**state,'text':4},400)]:
            response=self.client.put(self.proposal,json=body)
            self.assertEqual(response.status_code,status,response.text)
            self.assertEqual(self.path.read_bytes(),before)
        with patch('orchestrator.composition_proposal.save_page',side_effect=ValueError('Guard refused')) as guard:
            response=self.client.put(self.proposal,json={**state,'text':'New text'})
        self.assertEqual(response.status_code,422);guard.assert_called_once()
        self.assertEqual(self.path.read_bytes(),before)
        self.assertEqual(self.client.get('/page/1/window/999/composition/proposal').status_code,404)
        self.factory.assert_not_called()

    def test_empty_composition_displays_text_read_only_and_save_restores_its_layer(self):
        self.large_history();doc=xml.read(self.path)
        doc.find('windows/window').set('renderMode','composition')
        slot=xml.ET.SubElement(doc.find('render'),'layer',key='description',id='P1W1-composition',
                              window='P1W1',description='true',disabled='true',layersDisabled='true')
        xml.ET.SubElement(slot,'clip',x0='0',y0='0',x1='100',y1='100')
        self.path.write_text(xml.serialize(doc));before=self.path.read_bytes();pngs=self.pngs()
        from orchestrator.visibility_preview import plan
        _,_,_,preview,_,passes,_=plan(self.root,1,1,'composition')
        self.assertEqual(preview.find("render/layer[@key='description']").get('disabled'),'false')
        self.assertTrue(passes)
        self.assertEqual(self.path.read_bytes(),before)
        state=self.editable()
        recovered=self.client.put(self.proposal,json=state)
        self.assertEqual(recovered.status_code,200,recovered.text)
        self.assertEqual(recovered.json()['status'],'updated')
        self.assertEqual(recovered.json()['text'],state['text'])
        state={'revision':recovered.json()['revision'],'text':state['text']}
        response=self.client.put(self.proposal,json={**state,'text':'Upravený návrh, který lze přečíst.'})
        self.assertEqual(response.status_code,200,response.text)
        self.assertEqual(xml.read(self.path).find("render/layer[@key='description']").get('disabled'),'false')
        self.assertEqual(xml.read(self.path).find("render/layer[@key='description']").get('layersDisabled'),'true')
        self.assertEqual(self.pngs(),pngs);self.factory.assert_not_called()
        current=self.path.read_bytes()
        response=self.client.put(self.proposal,json={'revision':response.json()['revision'],
                                                    'text':'Upravený návrh, který lze přečíst.'})
        self.assertEqual(response.json()['status'],'unchanged');self.assertEqual(self.path.read_bytes(),current)

    def test_text_save_does_not_reveal_description_over_an_active_composition(self):
        self.large_history();doc=xml.read(self.path);doc.find('windows/window').set('renderMode','composition')
        render=doc.find('render')
        xml.ET.SubElement(render,'layer',key='composition',id='composition',window='P1W1',
                          image='03_composition/storyboard/001/P1W1.png')
        slot=xml.ET.SubElement(render,'layer',key='description',id='P1W1-composition',window='P1W1',
                              description='true',disabled='true')
        xml.ET.SubElement(slot,'clip',x0='0',y0='0',x1='100',y1='100')
        self.path.write_text(xml.serialize(doc))
        state=self.editable()
        response=self.client.put(self.proposal,json={**state,'text':'Nový text pro příští generaci.'})
        self.assertEqual(response.status_code,200,response.text)
        self.assertEqual(xml.read(self.path).find("render/layer[@key='description']").get('disabled'),'true')

    def test_full_xml_round_trip_above_32_kib_and_its_bounded_limit(self):
        self.large_history();state=self.state()
        self.assertGreater(len(json.dumps(state).encode()),32768)
        response=self.client.put(self.url,json=state)
        self.assertEqual(response.status_code,200,response.text)
        self.assertEqual(response.json()['status'],'unchanged')
        before=self.path.read_bytes()
        from server.transport import MAX_XML_BODY
        response=self.client.put(self.url,content=' '*(MAX_XML_BODY+1),headers={'Content-Type':'application/json'})
        self.assertEqual(response.status_code,413)
        self.assertIn('2 MiB',response.json()['error'])
        self.assertEqual(self.path.read_bytes(),before)

    def test_one_description_removes_old_constraints_and_preserves_technical_records(self):
        self.large_history();doc=xml.read(self.path);panel=doc.find('windows/window')
        panel.find('geometry').set('anchor','top_left')
        panel.find('camera').set('position','OLD_KNEE camera')
        actor=panel.find('scene/object');actor.find('description').text='OLD_KNEE pose'
        actor.find('orientation').set('movement','OLD_KNEE movement')
        actor.find('contacts/contact').set('part','OLD_KNEE contact')
        import copy
        neighbor=copy.deepcopy(panel);neighbor.set('id','P1W2');doc.find('windows').append(neighbor)
        self.path.write_text(xml.serialize(doc));before=xml.read(self.path);pngs=self.pngs()
        state=self.editable()
        response=self.client.put(self.proposal,json=state)
        self.assertEqual(response.status_code,200,response.text)
        after=xml.read(self.path);new_panel=after.find('windows/window')
        self.assertEqual(new_panel.findtext('description'),state['text'])
        self.assertIsNone(new_panel.find('camera'))
        self.assertIsNone(new_panel.find('generation/composition/instruction'))
        self.assertIsNone(new_panel.find('generation/decomposition'))
        for old_obj,new_obj in zip(panel.findall('scene/object'),new_panel.findall('scene/object')):
            self.assertEqual(old_obj.attrib,new_obj.attrib);self.assertEqual(len(new_obj),0)
        from orchestrator.images import validate_entry,build_prompt,prompt_contract
        entry=validate_entry(self.path,'P1W1',xml.window_manifest(new_panel)['P1W1'],
                             resolve_sources=False,root=self.root)
        prompt=build_prompt(entry)
        self.assertNotIn('OLD_KNEE',prompt)
        self.assertEqual(prompt_contract(entry)['Description'],state['text'])
        self.assertNotIn('Composition',prompt_contract(entry))
        for query in ('story','render',"windows/window[@id='P1W2']",
                      'windows/window/generation/composition/snapshot','windows/window/geometry'):
            self.assertEqual(signature(before.find(query)),signature(after.find(query)))
        self.assertEqual(self.pngs(),pngs);self.factory.assert_not_called()
        current=self.path.read_bytes()
        noop=self.client.put(self.proposal,json=self.editable())
        self.assertEqual(noop.json()['status'],'unchanged');self.assertEqual(self.path.read_bytes(),current)

    def test_long_single_description_is_bounded_and_old_editor_payloads_are_rejected(self):
        self.large_history();state=self.editable()
        payload={**state,'text':'Dlouhý popis okna. '*3000}
        self.assertGreater(len(json.dumps(payload).encode()),32768)
        response=self.client.put(self.proposal,json=payload)
        self.assertEqual(response.status_code,200,response.text)
        self.assertIn('Historický popis scény.',self.path.read_text())
        self.assertNotIn('Historický popis scény.',json.dumps(response.json(),ensure_ascii=False))
        before=self.path.read_bytes()
        for body in ({**self.editable(),'fields':{}},{'revision':self.editable()['revision'],'xml':'<window/>'}):
            self.assertEqual(self.client.put(self.proposal,json=body).status_code,400)
        from server.transport import MAX_XML_BODY
        response=self.client.put(self.proposal,content=' '*(MAX_XML_BODY+1),headers={'Content-Type':'application/json'})
        self.assertEqual(response.status_code,413);self.assertEqual(self.path.read_bytes(),before)


del WindowXmlTests
