"""The actual API entry routes consume XML and publish XML decomposition proposals."""
import os
from pathlib import Path
import unittest
import yaml
from render import xml
import test_pipeline as fixtures
import test_object_generation as object_fixtures

pipeline, gen = fixtures.pipeline, fixtures.gen

class XmlGenerationTests(unittest.TestCase):
    setUp = fixtures.PipelineTests.setUp
    save = fixtures.PipelineTests.save
    run_object = object_fixtures.ObjectGenerationTests.run_object
    configure = object_fixtures.ObjectGenerationTests.configure
    response = fixtures.PipelineTests.response
    run_decompose = fixtures.PipelineTests.run_decompose

    def convert(self):
        self.manifest.unlink()
        self.manifest=self.manifest.with_suffix('.xml')
        self.manifest.write_text(xml.serialize(xml.write_window(self.name,self.data)))

    def test_single_object_reads_xml_camera_and_gaze_without_other_assets(self):
        self.configure()
        self.data['Camera']={'View':'overhead','PitchDownDegrees':70}
        self.data['Objects'][0]['Orientation']={'Head':'tilted back'}
        self.data['Objects'][0]['Gaze']={'Target':'Front','TargetPart':'head'}
        self.data['Objects'][1]['Source']='/my-red-star/04_objects/missing.png'
        self.convert()
        run, client, _=self.run_object()
        prompt=client.images.generate.call_args.kwargs['prompt']
        self.assertIn('PitchDownDegrees: 70',prompt)
        self.assertIn('Target: Front',prompt)
        self.assertNotIn('Name: Front',prompt)
        self.assertTrue((run/'source-manifest.xml').exists())
        self.assertTrue((self.root/os.environ['OPENAI_OBJECT_OUTPUT']).is_file())

    def test_decomposition_proposes_same_canvas_xml_layers(self):
        self.convert()
        run,_,_=self.run_decompose()
        proposal=xml.read(run/'P1W1.xml')
        self.assertFalse((run/'P1W1.py').exists())
        layers=proposal.findall('./render/layer')
        self.assertEqual(len(layers),2)
        self.assertEqual([xml.layer_object(x).metadata['position'] for x in layers],[[10,20],[10,20]])
        self.assertTrue((run/'manifest.xml').exists())
