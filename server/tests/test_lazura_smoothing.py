"""Gentle bitmap filtering preserves paper, native sampling and the AI original."""
import json
import unittest
from unittest.mock import patch

from PIL import Image, ImageChops

from orchestrator import lazura, lazura_smoothing
from orchestrator.lazura_store import write, read, wash_path, exists
from server.tests.test_lazura import LazuraTests


class SmoothingTests(unittest.TestCase):
    def test_filter_is_repeatable_alpha_only_bounded_and_preserves_unpainted_paper(self):
        image = Image.new('RGBA', (31, 29), (95, 95, 95, 0))
        for y in range(4, 25):
            for x in range(4, 27):
                image.putpixel((x, y), (95, 95, 95, 90 + (x * y % 5) * 22))
        before = image.tobytes()
        result, settings = lazura_smoothing.smooth(image)
        again, _ = lazura_smoothing.smooth(image)
        self.assertEqual(result.size, image.size)
        self.assertEqual(result.convert('RGB').tobytes(), image.convert('RGB').tobytes())
        self.assertEqual(result.tobytes(), again.tobytes())
        self.assertEqual(image.tobytes(), before)
        delta = ImageChops.difference(image.getchannel('A'), result.getchannel('A'))
        self.assertEqual(delta.getextrema(), (0, 6))
        for old, new in zip(image.getchannel('A').tobytes(), result.getchannel('A').tobytes()):
            if old == 0:
                self.assertEqual(new, 0)
        self.assertEqual(settings['filtered_fraction'], .2)
        self.assertEqual(settings['method'], lazura_smoothing.METHOD)
        with self.assertRaisesRegex(ValueError, '600'):
            lazura_smoothing.smooth(image, 300)


class SmoothingJobTests(unittest.TestCase):
    setUp = LazuraTests.setUp
    launch = LazuraTests.launch
    generate = LazuraTests.generate

    def test_default_uses_one_image_call_and_no_text_model_then_filters_without_ai(self):
        del self.body['pythonMethod']
        self.env.pop('ORCHESTRATOR_MODEL')
        folder = self.launch()
        result = self.generate(folder)
        self.assertEqual(result['python_method'], 'smooth')
        self.assertIn('python_job', result)
        paired_folder = lazura.job_folder(self.root, result['python_job'])
        paired_job = read(paired_folder/'job.json')
        self.assertTrue(paired_job['paired'])
        self.assertEqual([j['style'] for j in lazura.jobs(self.root, 1, 1)], ['lazura'])
        self.assertNotIn('python_plan_sha256', result)
        self.assertFalse((folder/'inputs/plan-python.xml').exists())
        write(folder/'result.json', {'result':result})
        self.assertEqual([j['style'] for j in lazura.jobs(self.root, 1, 1)], ['lazura', 'lazura-python'])
        job = read(folder/'job.json')
        ai_bytes = wash_path(self.root, folder).read_bytes()
        usage = (self.root/'orchestrator/usage.json').read_bytes()
        with patch.object(lazura, 'openai_request', side_effect=AssertionError('No paid call')):
            filtered = lazura_smoothing.run(self.root, 1, 1,
                {'revision':self.body['revision'], 'job':job['id']})
        self.assertEqual(filtered['status'], 'generated')
        self.assertEqual(filtered['method'], lazura_smoothing.METHOD)
        self.assertEqual(filtered['sampling']['returned_px'], result['sampling']['returned_px'])
        self.assertEqual(filtered['sampling']['samples_per_output_pixel'], result['sampling']['samples_per_output_pixel'])
        self.assertEqual(filtered['ai_wash_sha256'], lazura.revision(ai_bytes))
        with Image.open(self.root/filtered['output']) as image:
            self.assertEqual(list(image.size), result['output_px'])
            self.assertAlmostEqual(image.info['dpi'][0], 600, places=1)
        self.assertEqual(wash_path(self.root, folder).read_bytes(), ai_bytes)
        self.assertEqual((self.root/'orchestrator/usage.json').read_bytes(), usage)
        self.assertEqual((self.page.read_bytes(), self.source.read_bytes()), self.original)
        info = lazura_smoothing.source_info(self.root, 1, 1, folder, result)
        self.assertTrue(info['available'])
        wash_path(self.root, folder).write_bytes(ai_bytes+b'changed')
        info = lazura_smoothing.source_info(self.root, 1, 1, folder, result)
        self.assertFalse(info['available'])
        self.assertIn('změnila', info['reason'])

    def test_python_failure_keeps_paid_ai_image_usable_without_another_paid_call(self):
        del self.body['pythonMethod']
        folder = self.launch()
        with patch.object(lazura_smoothing, 'smooth', side_effect=OSError('local filter failed')):
            result = self.generate(folder)
        self.assertIn('local filter failed', result['python_error'])
        self.assertNotIn('python_job', result)
        write(folder/'result.json', {'result':result})
        jobs = lazura.jobs(self.root, 1, 1)
        self.assertEqual(jobs[0]['status'], 'ready')
        self.assertEqual(jobs[1]['status'], 'failed')
        self.assertTrue(wash_path(self.root, folder).exists())
        self.assertTrue(exists(folder/'ai-result.json'))
        self.assertEqual((self.page.read_bytes(), self.source.read_bytes()), self.original)


del LazuraTests
