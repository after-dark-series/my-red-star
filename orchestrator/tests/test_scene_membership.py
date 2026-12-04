"""Disabled XML members stay authored but never enter generation inputs."""
import copy
import os
import unittest
from unittest.mock import patch
import test_pipeline as fixtures
from render import xml

pipeline, gen = fixtures.pipeline, fixtures.gen


class SceneMembershipTests(unittest.TestCase):
    setUp = fixtures.PipelineTests.setUp
    save = fixtures.PipelineTests.save

    def test_disabled_reference_relationships_and_empty_layers_are_excluded(self):
        self.data['Objects'][1].update(Disabled=True, Source='/my-red-star/04_objects/does-not-exist.png')
        self.data['Objects'][0].update(Gaze={'Target': 'Front'}, Contacts=[
            {'Part': 'hand', 'Target': 'Front', 'TargetPart': 'arm', 'Type': 'grip'}])
        before = copy.deepcopy(self.data)
        entry = gen.validate_entry(self.manifest, self.name, self.data)
        self.assertEqual([obj.name for obj in entry.objects], ['Back'])
        self.assertEqual(entry.references, [])
        self.assertNotIn('Gaze', entry.objects[0].raw)
        self.assertEqual(entry.objects[0].raw['Contacts'], [])
        self.assertEqual([layer['Id'] for layer in gen.validate_decomposition(self.name, self.data)['Layers']], ['back'])
        self.assertEqual(self.data, before)
        self.assertNotIn('does-not-exist.png', gen.build_prompt(entry))
        self.data['Objects'][1]['Disabled'] = False
        enabled = gen.validate_entry(self.manifest, self.name, self.data, resolve_sources=False)
        self.assertEqual([obj.name for obj in enabled.objects], ['Back', 'Front'])
        self.assertEqual(enabled.objects[0].raw['Gaze'], {'Target': 'Front'})

    def test_mixed_extraction_group_keeps_only_enabled_members(self):
        self.data['Objects'][1]['Disabled'] = True
        group = self.data['Decomposition']['Layers'][0]
        group['Members'] = ['Back', 'Front']
        self.data['Decomposition']['Layers'] = [group]
        entry = gen.validate_entry(self.manifest, self.name, self.data)
        projected = gen.validate_decomposition(self.name, entry.raw)['Layers'][0]
        self.assertEqual(projected['Members'], ['Back'])
        prompt = pipeline.extraction_prompt(entry, projected, (64,48), [0,0,64,48], '')
        self.assertIn('"Name": "Back"', prompt)
        self.assertNotIn('"Name": "Front"', prompt)
        self.assertEqual(group['Members'], ['Back', 'Front'])

    def test_disabled_reference_is_protected_from_output_overwrite(self):
        self.data['Objects'][1].update(Disabled=True,
            Source=self.data['Decomposition']['Layers'][0]['Output'])
        with self.assertRaisesRegex(gen.AppError, 'collides'):
            gen.validate_entry(self.manifest, self.name, self.data)

    def test_all_disabled_and_invalid_switch_fail_before_generation(self):
        for obj in self.data['Objects']:
            obj['Disabled'] = True
        with self.assertRaisesRegex(gen.AppError, 'enabled object'):
            gen.validate_entry(self.manifest, self.name, self.data)
        self.data['Objects'][0]['Disabled'] = 'false'
        with self.assertRaisesRegex(gen.AppError, 'boolean'):
            gen.validate_entry(self.manifest, self.name, self.data)

    def test_xml_round_trip_and_selected_object_respect_switch(self):
        self.data['Objects'][1]['Disabled'] = True
        window = xml.write_window(self.name, self.data)
        self.assertEqual(window.find("scene/object[@id='Front']").get('disabled'), 'true')
        self.assertEqual(xml.window_manifest(xml.parse(xml.serialize(window)))[self.name], self.data)
        window.find("scene/object[@id='Front']").set('disabled', 'maybe')
        with self.assertRaises(ValueError):
            xml.window_manifest(window)
        self.save()
        with patch.dict(os.environ, OPENAI_OBJECT='Front', OPENAI_OBJECT_OUTPUT='04_objects/front/storyboard/P1W1-front.png'):
            with self.assertRaises(gen.AppError):
                pipeline.selected_object_entry()

    def test_real_decomposition_projects_before_building_client(self):
        self.data['Objects'][1]['Disabled'] = True
        self.save()
        with patch.object(gen, 'import_openai_client', side_effect=AssertionError('dry run called API')):
            run = pipeline.decompose(type('Args', (), {'dry_run': True, 'overwrite': False})())
        self.assertTrue(run.is_dir())
        self.assertEqual(gen.validate_decomposition(self.name, self.data)['Layers'][0]['Members'], ['Back'])
