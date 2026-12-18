"""Local variants remain usable while fresh clones need only active dependencies."""
import copy
import hashlib
import io
import json
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image, ImageChops
from render import assets, xml
from render.edit import save_page
from orchestrator import asset_storage
from orchestrator.composition_variants import catalog
from orchestrator.layer_editor import choices
from orchestrator.object_library import browse, thumbnail
from orchestrator.planning import locked
from orchestrator.proof_cache import page_proof
from server.tests import test_window_render as fixture


class AssetStorageTests(unittest.TestCase):
    state = fixture.WindowRenderTests.state
    body = fixture.WindowRenderTests.body
    save = fixture.WindowRenderTests.save
    pixels = fixture.WindowRenderTests.pixels
    def setUp(self):
        fixture.WindowRenderTests.setUp(self)
        config=self.root/asset_storage.CONFIG;config.parent.mkdir(exist_ok=True)
        config.write_text(json.dumps({'version':1,'enabled':True,'pins':[]}))

    def sync(self):
        with locked(self.root):
            return asset_storage.synchronize(self.root)

    def test_inactive_variants_move_without_changing_xml_bytes_or_pixels(self):
        before=self.path.read_bytes();image,_=page_proof(self.root,self.path,before)
        data=(self.root/self.alternative).read_bytes()
        result=self.sync()
        self.assertIn(self.alternative,result['archived'])
        self.assertEqual(self.path.read_bytes(),before)
        self.assertEqual(assets.resolve(self.root,self.alternative).read_bytes(),data)
        self.assertFalse((self.root/self.alternative).exists())
        after,_=page_proof(self.root,self.path,before)
        self.assertIsNone(ImageChops.difference(image,after).getbbox(alpha_only=False))
        self.assertTrue((self.root/self.object).is_file()) # Also active in another window.

    def test_local_variants_remain_in_pickers_and_thumbnails(self):
        self.sync()
        self.assertIn(self.alternative,{x['image'] for x in choices(self.root,self.object,'P1W1')})
        self.assertIn(self.composition,{x['image'] for g in catalog(self.root,xml.read(self.path),'P1W1') for x in g['items']})
        self.assertIn(self.alternative,{x.get('image') for x in browse(self.root,'eli/watercolor')['entries']})
        self.assertTrue(thumbnail(self.root,self.alternative))

    def test_preview_reads_local_source_without_promoting_then_save_promotes(self):
        self.sync();data=assets.resolve(self.root,self.composition).read_bytes()
        response=self.client.post(self.url+'/preview',json=self.body())
        self.assertEqual(response.status_code,200)
        self.assertFalse((self.root/self.composition).exists())
        self.save()
        self.assertEqual((self.root/self.composition).read_bytes(),data)
        self.assertFalse((self.root/assets.LOCAL/self.composition).exists())

    def test_disabling_last_use_archives_but_remembered_stack_and_shared_use_pin(self):
        doc=xml.read(self.path)
        n=doc.find("render/layer[@key='alternative']");n.set('layersDisabled','false')
        self.path.write_text(xml.serialize(doc));self.sync()
        self.assertTrue((self.root/self.alternative).is_file())
        before=self.path.read_bytes();doc=xml.parse(before)
        doc.find("render/layer[@key='alternative']").set('layersDisabled','true')
        save_page(self.root,self.path,xml.serialize(doc).encode(),before=before)
        self.assertFalse((self.root/self.alternative).exists())
        self.assertTrue((self.root/self.object).exists())

    def test_canon_and_actual_ancestors_are_retained_without_pin_on_history_outputs(self):
        folder=self.root/'04_objects/eli';image=self.root/self.alternative
        parent='04_objects/eli/storyboard/parent.png';Image.new('RGBA',(20,20),'pink').save(self.root/parent)
        (folder/'eli.yaml').write_text('styles:\n  watercolor:\n    other:\n      image: '+self.alternative+'\n      canonical: true\n      provenance:\n        source_image: '+parent+'\n      generation_uses:\n      - output: '+self.second+'\n')
        keep=asset_storage.required(self.root)
        self.assertIn(self.alternative,keep);self.assertIn(parent,keep)
        self.assertNotIn(self.second,keep)

    def test_compatibility_aliases_do_not_pin_unused_variants(self):
        (self.root/assets.RELOCATIONS).write_text(json.dumps({'version':1,'assets':{
            '04_objects/eli/watercolor/retired-name.png':{'target':self.alternative},
            '04_objects/eli/storyboard/previous-name.png':{'target':self.object},
        }}))
        keep = asset_storage.required(self.root)
        self.assertNotIn(self.alternative,keep)
        self.assertIn(self.object,keep)

    def test_exact_recorded_rename_preserves_existing_sampling_debt_but_not_new_enlargement(self):
        from render.edit import PrintQualityError
        doc=xml.read(self.path)
        doc.find("render/layer[@key='object']").set('scale','4')
        self.path.write_text(xml.serialize(doc))
        old=self.object;new='04_objects/eli/storyboard/p1w1-eli.png'
        (self.root/old).rename(self.root/new)
        (self.root/assets.RELOCATIONS).write_text(json.dumps({'version':1,'assets':{old:{'target':new}}}))
        before=self.path.read_bytes();doc=xml.parse(before)
        doc.find("render/layer[@key='object']").set('image',new)
        proposed=xml.serialize_preserving_snapshots(doc,before).encode()
        with locked(self.root):save_page(self.root,self.path,proposed,before=before)
        self.assertEqual(self.path.read_bytes(),proposed)
        doc.find("render/layer[@key='object']").set('scale','8')
        with locked(self.root),self.assertRaises(PrintQualityError):
            save_page(self.root,self.path,xml.serialize(doc).encode(),before=proposed)

    def test_collision_never_overwrites_and_leaves_every_file_intact(self):
        copy=self.root/assets.LOCAL/self.alternative;copy.parent.mkdir(parents=True)
        copy.write_bytes(b'conflicting local content')
        before=(self.root/self.alternative).read_bytes()
        with self.assertRaisesRegex(ValueError,'Both asset locations'):
            self.sync()
        self.assertEqual((self.root/self.alternative).read_bytes(),before)
        self.assertEqual(copy.read_bytes(),b'conflicting local content')

    def test_failed_index_publication_rolls_back_all_moves_and_page_save(self):
        before=self.path.read_bytes();doc=xml.parse(before);doc.find('story').text='Changed'
        with patch.object(asset_storage,'atomic',side_effect=OSError('full disk')):
            with self.assertRaises(OSError):
                save_page(self.root,self.path,xml.serialize(doc).encode(),before=before)
        self.assertEqual(self.path.read_bytes(),before)
        self.assertTrue((self.root/self.alternative).exists())
        self.assertFalse((self.root/assets.LOCAL/self.alternative).exists())

    def test_index_records_optional_asset_for_a_fresh_clone(self):
        self.sync();record=assets.local_record(self.root,self.alternative)
        self.assertEqual(record['sha256'],hashlib.sha256(assets.resolve(self.root,self.alternative).read_bytes()).hexdigest())
        (self.root/assets.LOCAL/self.alternative).unlink()
        self.assertIsNotNone(assets.local_record(self.root,self.alternative))
        self.assertFalse(assets.resolve(self.root,self.alternative).is_file())
        self.assertTrue(assets.occupied(self.root,self.alternative))

    def test_new_native_trial_is_published_directly_to_local_store(self):
        buffer=io.BytesIO();Image.new('RGBA',(20,20),'green').save(buffer,format='PNG')
        name='04_objects/eli/storyboard/new-trial.png'
        with locked(self.root):
            self.assertEqual(asset_storage.publish(self.root,name,buffer.getvalue()),name)
        self.assertFalse((self.root/name).exists())
        self.assertEqual(assets.resolve(self.root,name).read_bytes(),buffer.getvalue())
        with locked(self.root), self.assertRaises(FileExistsError):
            asset_storage.publish(self.root,name,b'different')

    def test_inactive_reference_can_still_be_an_actual_generation_input(self):
        self.sync()
        from orchestrator.images import inspect_reference
        ref=inspect_reference('/my-red-star/'+self.alternative,'eli','test',root=self.root)
        self.assertEqual(ref.manifest_path,'/my-red-star/'+self.alternative)
        self.assertEqual(ref.width,20)
        self.assertEqual(ref.sha256,assets.local_record(self.root,self.alternative)['sha256'])

    def test_completed_http_generation_archives_new_result_and_can_read_local_input(self):
        from server.tests import test_object_style as style_fixture
        helper=style_fixture.ObjectStyleTests('test_success_registers_new_cutout_and_native_evidence_only')
        helper.setUp();self.addCleanup(helper.doCleanups)
        config=helper.root/asset_storage.CONFIG;config.parent.mkdir(exist_ok=True)
        config.write_text(json.dumps({'version':1,'enabled':True,'pins':[]}))
        with locked(helper.root):asset_storage.synchronize(helper.root)
        self.assertFalse(helper.source.is_file())
        response=helper.client.post(helper.url,json=helper.body)
        self.assertEqual(response.status_code,201,response.text)
        name=helper.output.relative_to(helper.root).as_posix()
        self.assertFalse(helper.output.exists())
        self.assertTrue(assets.resolve(helper.root,name).is_file())
        self.assertEqual(assets.resolve(helper.root,helper.source).read_bytes(),helper.before)
        self.assertEqual(assets.local_record(helper.root,name)['sha256'],response.json()['sha256'])

    def test_page_failure_with_an_existing_index_keeps_it_exact(self):
        self.sync();index=(self.root/assets.INDEX).read_bytes()
        before=self.path.read_bytes();doc=xml.parse(before)
        doc.find("render/layer[@key='alternative']").set('disabled','false')
        with patch.object(asset_storage,'atomic',side_effect=OSError('full disk')):
            with self.assertRaises(OSError):
                save_page(self.root,self.path,xml.serialize(doc).encode(),before=before)
        self.assertEqual(self.path.read_bytes(),before)
        self.assertEqual((self.root/assets.INDEX).read_bytes(),index)
        self.assertFalse((self.root/self.alternative).exists())

    def test_running_worker_defers_archiving_until_it_releases_its_lease(self):
        from orchestrator.composition_jobs import worker_lease
        folder=self.root/'cache/composition-jobs'/('b'*32)
        folder.mkdir(parents=True);(folder/'job.json').write_text('{}')
        with worker_lease(folder):
            result=self.sync()
            self.assertTrue(result['archiving_deferred'])
            self.assertTrue((self.root/self.alternative).is_file())
        self.assertIn(self.alternative,self.sync()['archived'])

    def test_background_save_on_a_local_variant_keeps_its_logical_catalog_path(self):
        from orchestrator import object_background
        import yaml
        catalog=self.root/'04_objects/eli/eli.yaml'
        catalog.write_text(yaml.safe_dump({'styles':{'watercolor':{'other':{'image':self.alternative}}}}))
        self.sync();info=object_background.details(self.root,self.alternative)
        buffer=io.BytesIO();Image.new('RGBA',(20,20),'green').save(buffer,format='PNG');data=buffer.getvalue()
        directory=object_background.folder(self.root,'c'*32);directory.mkdir(parents=True)
        (directory/'result.png').write_bytes(data)
        (directory/'preview.json').write_text(json.dumps({**info,'result_revision':hashlib.sha256(data).hexdigest()}))
        result=object_background.save(self.root,{'image':self.alternative,'revision':info['revision'],'preview':'c'*32})
        self.assertEqual(result['image'],self.alternative)
        self.assertEqual(yaml.safe_load(catalog.read_text())['styles']['watercolor']['other']['image'],self.alternative)
        self.assertEqual(assets.resolve(self.root,self.alternative).read_bytes(),data)
        self.assertEqual(assets.local_record(self.root,self.alternative)['sha256'],result['revision'])
        self.sync()

    def test_traversal_and_local_store_escape_are_rejected(self):
        with self.assertRaises(ValueError):assets.resolve(self.root,'../04_objects/escape.png')
        link=self.root/assets.LOCAL/'04_objects';link.parent.mkdir(parents=True)
        link.symlink_to(self.root.parent,target_is_directory=True)
        with self.assertRaises(ValueError):assets.resolve(self.root,'04_objects/file.png')
