"""An author lock survives ordinary edits and pins actual native bytes."""
import copy
import hashlib
import io
import json
import unittest
from unittest.mock import Mock
from PIL import Image
from render import xml, protection
from render.edit import save_page, validate_page_change
from orchestrator import artwork_protection, asset_storage, composition_components
from server.tests import test_layer_editor


class ArtworkProtectionTests(unittest.TestCase):
    # Reuse the real HTTP fixture, not the editor's test methods.
    body = test_layer_editor.LayerEditorTests.body

    def setUp(self):
        test_layer_editor.LayerEditorTests.setUp(self)
        self.lock_url = '/page/1/window/1/protection'

    def toggle(self, value):
        state = self.client.get(self.lock_url)
        self.assertEqual(state.status_code, 200, state.text)
        return self.client.put(self.lock_url, json={'revision':state.json()['revision'], 'protected':value})

    def protect(self):
        response = self.toggle(True)
        self.assertEqual(response.status_code, 200, response.text)
        self.assertTrue(response.json()['protected'])
        self.before = self.path.read_bytes()
        self.doc = xml.parse(self.before)

    def check_rejected(self, change):
        doc = copy.deepcopy(self.doc)
        change(doc)
        with self.assertRaises(protection.ArtworkProtectedError):
            validate_page_change(self.root, self.path, xml.serialize(doc), before=self.before)
        self.assertEqual(self.path.read_bytes(), self.before)

    def test_explicit_lock_is_metadata_only_and_unlock_allows_later_edit(self):
        from orchestrator.composition import render_preview
        before = render_preview(self.root, self.path, self.path.read_bytes())
        native = (self.root/self.source).read_bytes()
        self.protect()
        after = render_preview(self.root, self.path, self.path.read_bytes())
        with Image.open(io.BytesIO(before)) as a, Image.open(io.BytesIO(after)) as b:
            self.assertEqual(a.tobytes(), b.tobytes())
        self.assertEqual((self.root/self.source).read_bytes(), native)
        self.assertTrue(self.client.get(self.url).json()['protected'])
        result = self.client.patch(self.url, json=self.body(x=3))
        self.assertEqual(result.status_code, 422, result.text)
        self.assertIn('protected', result.text)
        self.assertEqual(self.client.delete(self.url+'/image', params={
            'key':'eli','revision':self.client.get(self.url).json()['revision']}).status_code, 422)
        self.assertEqual(self.toggle(False).status_code, 200)
        self.assertEqual(self.client.patch(self.url, json=self.body(x=3)).status_code, 200)
        self.assertFalse(any(self.doc.iter('snapshot')))
        self.factory.assert_not_called()

    def test_lock_endpoint_revision_invalid_body_and_read_only_views(self):
        stale = self.client.get(self.lock_url).json()['revision']
        self.protect()
        response = self.client.put(self.lock_url,json={'revision':stale,'protected':False})
        self.assertEqual(response.status_code,409,response.text)
        for body in ({'protected':False},{'revision':stale,'protected':'false'},
                     {'revision':stale,'protected':False,'override':True}):
            self.assertIn(self.client.put(self.lock_url,json=body).status_code,(400,422))
        self.assertEqual(self.path.read_bytes(),self.before)
        state = composition_components.state(self.root,1,1)
        self.assertIn('components',state)
        response=self.client.get('/page/1/window/1/layers',headers={'Accept':'text/html'})
        self.assertEqual(response.status_code,200,response.text[:300])
        self.assertIn('data-artwork-protection',response.text)

    def test_guard_rejects_replacement_transform_visibility_and_raw_unlock(self):
        self.protect()
        for key,value in [('image',self.other),('x','1'),('disabled','true'),('layersDisabled','true')]:
            with self.subTest(key=key):
                self.check_rejected(lambda doc:doc.find('render/layer').set(key,value))
        self.check_rejected(lambda doc:doc.find('render').remove(doc.find('render/layer')))
        self.check_rejected(lambda doc:doc.find('windows').remove(doc.find('windows/window')))
        def unlock(doc):
            window=doc.find('windows/window');window.attrib.pop('protected');window.remove(window.find('protection'))
        self.check_rejected(unlock)
        doc=copy.deepcopy(self.doc);unlock(doc);doc.find('render/layer').set('x','1')
        with self.assertRaisesRegex(protection.ArtworkProtectedError,'Odemčení'):
            validate_page_change(self.root,self.path,xml.serialize(doc),before=self.before,unprotect_window='P1W1')

    def test_guard_rejects_new_overlays_with_or_without_window_membership(self):
        self.protect()
        for attrs in ({'window':'P1W1'},{}):
            with self.subTest(attrs=attrs):
                self.check_rejected(lambda doc:xml.ET.SubElement(doc.find('render'),'layer',
                    key='overlay',id='overlay',image=self.source,**attrs))

    def test_metadata_fast_path_still_checks_staged_native_edits_and_deletions(self):
        self.protect()
        original=(self.root/self.source).read_bytes()
        buffer=io.BytesIO();Image.new('RGBA',(20,20),'black').save(buffer,format='PNG')
        for data in (buffer.getvalue(),None):
            with self.subTest(deleted=data is None):
                with self.assertRaises(protection.ArtworkProtectedError):
                    validate_page_change(self.root,self.path,self.before,before=self.before,
                                         files={self.root/self.source:data})
        self.assertEqual((self.root/self.source).read_bytes(),original)

    def test_external_native_change_is_detected_before_metadata_save(self):
        self.protect()
        Image.new('RGBA',(20,20),'black').save(self.root/self.source)
        doc=copy.deepcopy(self.doc);doc.find('story').text='Only metadata'
        with self.assertRaises(protection.ArtworkProtectedError):
            save_page(self.root,self.path,xml.serialize(doc),before=self.before)
        self.assertEqual(self.path.read_bytes(),self.before)

    def test_unrelated_window_changes_and_off_proposal_cleanup_are_allowed(self):
        doc=xml.read(self.path)
        other=copy.deepcopy(doc.find('windows/window'));other.set('id','P1W2');doc.find('windows').append(other)
        node=xml.ET.SubElement(doc.find('render'),'layer',key='w2',id='w2',window='P1W2',
                              image=self.other,x='75',y='75')
        off=xml.ET.SubElement(doc.find('render'),'layer',key='off',id='off',window='P1W1',
                             image=self.other,disabled='true',layersDisabled='true')
        self.path.write_text(xml.serialize(doc));self.protect()
        doc=copy.deepcopy(self.doc)
        doc.find("render/layer[@key='w2']").set('x','76')
        doc.find('render').remove(doc.find("render/layer[@key='off']"))
        save_page(self.root,self.path,xml.serialize(doc),before=self.before)
        self.assertTrue(protection.locked(xml.read(self.path).find('windows/window')))

    def test_same_byte_relocation_is_allowed_but_old_hash_stays_authority(self):
        self.protect()
        original=self.root/self.source;target=original.with_name('renamed.png')
        original.rename(target)
        index=self.root/'orchestrator/asset_relocations.json';index.parent.mkdir()
        index.write_text(json.dumps({'version':1,'assets':{self.source:{'target':target.relative_to(self.root).as_posix()}}}))
        doc=copy.deepcopy(self.doc)
        for n in doc.findall('render/layer'):
            if n.get('image')==self.source:n.set('image',target.relative_to(self.root).as_posix())
        save_page(self.root,self.path,xml.serialize(doc),before=self.before)
        self.assertIn(target.relative_to(self.root).as_posix(),protection.protected_sources(self.root))

    def test_required_storage_pins_protected_manifest(self):
        self.protect()
        self.assertIn(self.source,asset_storage.required(self.root))
        records=protection.manifest(self.doc.find('windows/window'))
        self.assertIn((self.source,hashlib.sha256((self.root/self.source).read_bytes()).hexdigest()),records)

    def test_generation_is_rejected_before_provider_or_job_creation(self):
        self.protect()
        service=Mock(root=self.root)
        with self.assertRaises(protection.ArtworkProtectedError):
            composition_components.generate(service,1,1,{'revision':self.client.get(self.url).json()['revision'],'component':'foglar'})
        service.create_composition.assert_not_called()
        from orchestrator import composition_jobs,lazura,layer_foglar,decomposition
        revision=self.client.get(self.url).json()['revision']
        for operation in (lambda:composition_jobs.start(self.root,{},1,1,{'carousel':{'revision':revision,'layers':[]},'style':'foglar'}),
                          lambda:lazura.start(self.root,{},1,1,{'revision':revision,'image':self.source}),
                          lambda:decomposition.check_creation(self.root,1,1),
                          lambda:layer_foglar.selected(self.root,1,1,'eli')):
            with self.assertRaises(protection.ArtworkProtectedError):operation()
        self.factory.assert_not_called()
