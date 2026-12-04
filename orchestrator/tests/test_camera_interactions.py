"""Structured camera/relationships survive scene, isolated and extraction routes."""
import copy
import os
import re
import unittest
from unittest.mock import patch
import yaml
import test_pipeline as fixtures

pipeline, gen = fixtures.pipeline, fixtures.gen


class CameraInteractionTests(unittest.TestCase):
    setUp = fixtures.PipelineTests.setUp
    save = fixtures.PipelineTests.save

    def contract(self):
        self.data['Camera'] = {'View': 'birds_eye', 'PitchDownDegrees': 70,
                               'RollDegrees': -10, 'LookingToward': 'end of pier'}
        self.data['Objects'][0].update(
            Orientation={'Torso': 'toward Front', 'Head': 'tilted back'},
            Gaze={'Target': 'Front', 'TargetPart': 'head', 'Direction': 'up into the air'},
            Contacts=[{'Part': 'reader-left hand', 'Target': 'Front',
                       'TargetPart': 'shoulder', 'Type': 'resting'}])

    def validate(self):
        return gen.validate_entry(self.manifest, self.name, self.data, resolve_sources=False)

    def test_legacy_manifest_needs_no_new_fields(self):
        contract = gen.prompt_contract(self.validate())
        self.assertNotIn('Camera', contract)
        self.assertNotIn('Gaze', contract['Objects'][0])

    def test_one_description_ignores_stale_structured_constraints_and_can_describe_a_scene_without_members(self):
        self.contract()
        self.data['Camera']['Position'] = 'OLD_KNEE camera'
        self.data['Objects'][0]['Description'] = 'OLD_KNEE pose'
        self.data['Composition'] = ['OLD_KNEE previous prompt']
        self.data['Description'] = 'Zezadu. Daniel má obě nohy ve vodě.'
        contract = gen.prompt_contract(self.validate())
        self.assertEqual(contract['Description'],self.data['Description'])
        self.assertNotIn('Camera',contract); self.assertNotIn('Composition',contract)
        self.assertNotIn('OLD_KNEE',gen.build_prompt(self.validate()))
        self.assertTrue(all(set(obj) <= {'Name','Source','Type'} for obj in contract['Objects']))
        self.data['Objects'] = []
        self.data.pop('Decomposition',None)
        prompt = gen.build_prompt(self.validate())
        self.assertIn(self.data['Description'],prompt)
        self.assertNotIn('RENDERUJ POUZE OBJEKTY',prompt)

    def test_single_description_is_used_for_selected_object_with_explicit_isolation(self):
        self.data['Description'] = 'Back se dotýká Front; pohled zezadu.'
        self.save()
        with patch.dict(os.environ, OPENAI_OBJECT='Back',
                        OPENAI_OBJECT_OUTPUT='04_objects/back/storyboard/P1W1-back.png'):
            entry = pipeline.selected_object_entry()
        self.assertEqual([obj.name for obj in entry.objects],['Back'])
        prompt = gen.build_prompt(entry)
        self.assertIn('pouze vybraný objekt',prompt)
        self.assertIn('#00FF00',prompt)
        self.assertIn(self.data['Description'],prompt)

    def test_composition_prompt_preserves_structured_values(self):
        self.contract()
        prompt = gen.build_prompt(self.validate())
        contract = yaml.safe_load(re.search(r'```yaml\n(.*?)\n```', prompt, re.S)[1])
        self.assertEqual(contract['Camera'], self.data['Camera'])
        for key in gen.INTERACTION_KEYS:
            self.assertEqual(contract['Objects'][0][key], self.data['Objects'][0][key])
        self.data['Objects'][0]['Contacts'] = []
        self.assertEqual(gen.prompt_contract(self.validate())['Objects'][0]['Contacts'], [])

    def test_invalid_camera_rejected(self):
        for value in (None, {}, {'View': ''}, {'View': 'high', 'Pitch': 70},
                      {'View': 'high', 'Position': []}):
            with self.subTest(camera=value), self.assertRaises(gen.AppError):
                self.data['Camera'] = value
                self.validate()
        for field, angles in [('PitchDownDegrees', [91, -91, True, '70', float('nan'), float('inf')]),
                              ('RollDegrees', [181, -181, False, float('-inf')])]:
            for angle in angles:
                with self.subTest(field=field, angle=angle), self.assertRaises(gen.AppError):
                    self.data['Camera'] = {'View': 'high', field: angle}
                    self.validate()
        for pitch in [-90, 0, 90]:
            self.data['Camera'] = {'View': 'angle', 'PitchDownDegrees': pitch, 'RollDegrees': 180}
            self.validate()

    def test_selected_medium_has_final_priority_over_legacy_appearance(self):
        self.data['Objects'][0]['Appearance'] = 'Photorealistic hair and ears.'
        for style in ('storyboard', 'watercolor', 'foglar'):
            with self.subTest(style=style):
                self.data['Output'] = f'/my-red-star/03_composition/{style}/001/P1W1.png'
                prompt = gen.build_prompt(self.validate())
                ending = prompt.split('```')[-1]
                self.assertIn('Dodrž cílové médium z úvodu', ending)
                self.assertNotIn('Zachovej médium, barevnost', ending)
                if style == 'foglar':
                    self.assertIn('Hair, ears, hands and clothing', prompt)
                    self.assertNotIn('BACKGROUND / CHROMA KEY:', prompt)

    def test_invalid_interactions_rejected(self):
        cases = [('Orientation', {}), ('Orientation', {'Head': 42}),
                 ('Orientation', {'Heading': 'left'}), ('Gaze', {}),
                 ('Gaze', {'Target': 'front'}), ('Gaze', {'Target': 'Front', 'TargetPart': ''}),
                 ('Gaze', {'Target': 'Front', 'Unexpected': 'field'}),
                 ('Contacts', None), ('Contacts', ['touch']),
                 ('Contacts', [{'Part': 'hand', 'Target': 'Front', 'Type': 'grip'}]),
                 ('Contacts', [{'Part': 'hand', 'Target': 'Missing', 'TargetPart': 'arm', 'Type': 'grip'}]),
                 ('Contacts', [{'Part': 'hand', 'Target': 'Front', 'TargetPart': 'arm', 'Type': 3}])]
        original = copy.deepcopy(self.data)
        for field, value in cases:
            with self.subTest(field=field, value=value), self.assertRaises(gen.AppError):
                self.data = copy.deepcopy(original)
                self.data['Objects'][0][field] = value
                self.validate()

    def test_object_retains_camera_and_external_targets_without_loading_them(self):
        self.contract()
        self.data['Objects'][1]['Source'] = '/my-red-star/04_objects/missing.png'
        self.data['Composition'] = ['This unrelated scene text must not enter the isolated prompt.']
        self.save()
        with patch.dict(os.environ, OPENAI_OBJECT='Back',
                        OPENAI_OBJECT_OUTPUT='04_objects/back/storyboard/P1W1-back.png'):
            entry = pipeline.selected_object_entry()
        contract = gen.prompt_contract(entry)
        self.assertEqual(contract['Camera'], self.data['Camera'])
        self.assertEqual([o['Name'] for o in contract['Objects']], ['Back'])
        self.assertEqual(contract['Objects'][0]['Gaze']['Target'], 'Front')
        self.assertEqual(contract['Objects'][0]['Contacts'][0]['Target'], 'Front')
        self.assertEqual(entry.references, [])
        self.assertNotIn('unrelated scene text', gen.build_prompt(entry))
        self.data['Objects'][0]['Gaze']['Target'] = 'Missing'
        self.save()
        with patch.dict(os.environ, OPENAI_OBJECT='Back',
                        OPENAI_OBJECT_OUTPUT='04_objects/back/storyboard/P1W1-back.png'):
            with self.assertRaisesRegex(gen.AppError, 'existing Objects.Name'):
                pipeline.selected_object_entry()

    def test_extraction_carries_relationships_without_requesting_target_layer(self):
        self.contract()
        entry = self.validate()
        layer = self.data['Decomposition']['Layers'][0]
        prompt = pipeline.extraction_prompt(entry, layer, (64, 48), [0, 0, 64, 48], '')
        self.assertIn('"PitchDownDegrees": 70', prompt)
        self.assertIn('"Target": "Front"', prompt)
        self.assertNotIn('"Name": "Front"', prompt)
        self.assertIn('do not re-pose', prompt)
