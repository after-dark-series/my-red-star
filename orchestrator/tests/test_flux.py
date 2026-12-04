"""Flux window flattening, BFL protocol and transactional publication; no live API."""
import base64
from io import BytesIO
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch
import xml.etree.ElementTree as ET

from PIL import Image
from render import xml
from orchestrator import flux as f
from orchestrator.tests.test_composition import PAGE


class FluxTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.path = self.root/'02_pages/page1.xml'
        self.path.parent.mkdir()
        page = xml.parse(PAGE)
        layer = page.find('render/layer')
        layer.attrib.pop('description')
        layer.attrib.update(image='04_objects/water/storyboard/P1W1-water.png', x='10', y='20')
        for name, color in [(layer.get('image'), (100, 100, 100, 255)),
                            ('04_objects/frames/storyboard/frame.png', (0, 0, 0, 0))]:
            p = self.root/name
            p.parent.mkdir(parents=True)
            im = Image.new('RGBA', (64, 48), color)
            if 'frames/' in name:
                im.putpixel((0, 0), (0, 0, 0, 255))
            im.save(p)
        # A disabled alternative must not be sent or activated, even with a missing PNG.
        ET.SubElement(page.find('render'), 'layer', key='alt', id='alt', window='P1W1',
                      image='04_objects/missing.png', disabled='true')
        self.path.write_text(xml.serialize(page))
        self.output = self.root/'03_composition/watercolor/001/P1W1_Flux.png'
        self.env = {'FLUX_PAGE': '1', 'FLUX_WINDOW': '1', 'BFL_API_KEY': 'test'}
        self.factory = Mock()
        self.factory.return_value.edit.return_value = (f.png_bytes(Image.new('RGB', (128, 96), (80, 90, 100))), 'task-id')

    def run_flux(self, **kwargs):
        return f.run(self.root, self.env, client_factory=self.factory, **kwargs)

    def test_success_renders_actual_window_and_activates_only_flux(self):
        before = xml.read(self.path)
        result = self.run_flux()
        self.assertEqual(result['status'], 'integrated')
        image_data, prompt = self.factory.return_value.edit.call_args.args
        with Image.open(BytesIO(image_data)) as image:
            self.assertEqual(image.size, (64, 48))
            self.assertEqual(image.getpixel((0, 0)), (100, 100, 100, 255))  # no black frame
        self.assertIn('faceless', prompt)
        page = xml.read(self.path)
        self.assertEqual(page.findtext('story'), before.findtext('story'))
        self.assertEqual(page.find("render/layer[@key='slot']").get('disabled'), 'true')
        self.assertEqual(page.find("render/layer[@key='alt']").get('disabled'), 'true')
        self.assertEqual(page.find('windows/window/generation').get('output'), '/my-red-star/03_composition/watercolor/001/P1W1_Flux.png')
        self.assertEqual(page.find('windows/window/generation/composition').get('status'), 'generated')
        self.assertEqual(ET.tostring(page.find("render/layer[@key='frame']")), ET.tostring(before.find("render/layer[@key='frame']")))
        with Image.open(self.root/result['print']) as image:
            self.assertEqual(image.getpixel((10, 20)), (0, 0, 0, 255))
            self.assertEqual(image.getpixel((11, 21)), (80, 90, 100, 255))
            self.assertEqual(image.getpixel((74, 21)), (255, 255, 255, 255))
        with Image.open(self.output) as image:
            self.assertEqual(image.size, (64, 48))
        self.assertFalse((self.root/'orchestrator/usage.json').exists())

    def test_existing_output_blocks_before_credentials_or_client(self):
        self.output.parent.mkdir(parents=True)
        self.output.write_bytes(b'keep')
        before = self.path.read_bytes()
        self.env.pop('BFL_API_KEY')
        with self.assertRaisesRegex(ValueError, 'Prompt engineer'):
            self.run_flux()
        self.factory.assert_not_called()
        self.assertEqual(self.output.read_bytes(), b'keep')
        self.assertEqual(self.path.read_bytes(), before)

    def test_regular_composition_does_not_block_new_flux_destination(self):
        regular = self.output.with_name('P1W1.png')
        regular.parent.mkdir(parents=True)
        regular.write_bytes(b'original')
        self.run_flux()
        self.assertEqual(regular.read_bytes(), b'original')

    def test_dry_run_no_client_or_canonical_writes(self):
        before = self.path.read_bytes()
        result = self.run_flux(dry_run=True)
        self.factory.assert_not_called()
        self.assertFalse(self.output.exists())
        self.assertFalse((self.root/'06_print/page1.png').exists())
        self.assertEqual(self.path.read_bytes(), before)
        self.assertTrue((self.root/result['audit']/'input.png').exists())

    def test_api_failure_retains_original(self):
        before = self.path.read_bytes()
        self.factory.return_value.edit.side_effect = ValueError('API failed')
        with self.assertRaisesRegex(ValueError, 'API failed'):
            self.run_flux()
        self.assertEqual(self.path.read_bytes(), before)
        self.assertFalse(self.output.exists())

    def test_concurrent_xml_and_asset_edits_are_retained(self):
        for change_asset in (False, True):
            with self.subTest(asset=change_asset):
                target = self.root/'04_objects/water/storyboard/P1W1-water.png' if change_asset else self.path
                original = target.read_bytes()
                def edit(*args):
                    target.write_bytes(original+b'\n')
                    return f.png_bytes(Image.new('RGB', (64, 48))), 'task'
                self.factory.return_value.edit.side_effect = edit
                with self.assertRaisesRegex(ValueError, 'changed'):
                    self.run_flux()
                self.assertEqual(target.read_bytes(), original+b'\n')
                self.assertFalse(self.output.exists())
                target.write_bytes(original)

    def test_corrupt_response_and_changed_ratio_do_not_publish(self):
        for data in (b'bad PNG', f.png_bytes(Image.new('RGB', (64, 64)))):
            with self.subTest(data=data[:10]):
                self.factory.return_value.edit.return_value = data, 'task'
                before = self.path.read_bytes()
                with self.assertRaises((ValueError, OSError)):
                    self.run_flux()
                self.assertEqual(self.path.read_bytes(), before)
                self.assertFalse(self.output.exists())

    def test_print_failure_rolls_back_xml_and_png(self):
        before = self.path.read_bytes()
        write = f.atomic_bytes
        def fail(path, data):
            if path.suffix == '.png':
                raise OSError('full disk')
            write(path, data)
        with patch.object(f, 'atomic_bytes', side_effect=fail):
            with self.assertRaisesRegex(OSError, 'full disk'):
                self.run_flux()
        self.assertEqual(self.path.read_bytes(), before)
        self.assertFalse(self.output.exists())

    def test_lock_blocks_duplicate_paid_request(self):
        with f.window_lock(self.root, 'P1W1'):
            with self.assertRaisesRegex(ValueError, 'another make flux'):
                self.run_flux()
        self.factory.assert_not_called()

    def test_interleaved_frame_fails_before_api(self):
        page = xml.read(self.path)
        layer = ET.fromstring(ET.tostring(page.find('render/layer')))
        layer.set('key', 'late')
        layer.set('id', 'late')
        page.find('render').append(layer)
        self.path.write_text(xml.serialize(page))
        with self.assertRaisesRegex(ValueError, 'interleave'):
            self.run_flux()
        self.factory.assert_not_called()

    def test_competing_destination_is_not_overwritten(self):
        def edit(*args):
            self.output.parent.mkdir(parents=True)
            self.output.write_bytes(b'competing result')
            return f.png_bytes(Image.new('RGB', (64, 48))), 'task'
        self.factory.return_value.edit.side_effect = edit
        before = self.path.read_bytes()
        with self.assertRaisesRegex(ValueError, 'already exists'):
            self.run_flux()
        self.assertEqual(self.output.read_bytes(), b'competing result')
        self.assertEqual(self.path.read_bytes(), before)

    def test_crossing_artwork_fails_before_api(self):
        page = xml.read(self.path)
        layer = page.find('render/layer')
        layer.remove(layer.find('clip'))
        layer.set('x', '0')
        self.path.write_text(xml.serialize(page))
        with self.assertRaisesRegex(ValueError, 'crosses'):
            self.run_flux()
        self.factory.assert_not_called()

    def test_placeholder_fails_before_api(self):
        page = xml.read(self.path)
        page.find('render/layer').set('description', 'true')
        self.path.write_text(xml.serialize(page))
        with self.assertRaisesRegex(ValueError, 'placeholders'):
            self.run_flux()
        self.factory.assert_not_called()


class BFLTests(unittest.TestCase):
    def test_submit_poll_download_protocol(self):
        client = f.BFLClient('secret')
        with patch.object(client, 'request', side_effect=[
            {'id': 'task', 'polling_url': 'https://api.eu.bfl.ai/v1/get_result?id=task'},
            {'status': 'Pending'}, {'status': 'Ready', 'result': {'sample': 'https://cdn.example/image'}}, b'png'
        ]) as request, patch.object(f.time, 'sleep'):
            self.assertEqual(client.edit(b'image', 'paint'), (b'png', 'task'))
        calls = request.call_args_list
        self.assertEqual(calls[0].args[1]['input_image'], base64.b64encode(b'image').decode())
        self.assertEqual(calls[1].args[0], 'https://api.eu.bfl.ai/v1/get_result?id=task')
        self.assertEqual(calls[-1].kwargs, {'authenticated': False})

    def test_terminal_failures_stop(self):
        for status in ['Failed', 'Error', 'Request Moderated', 'Content Moderated', 'Task not found', 'unexpected']:
            client = f.BFLClient('secret')
            with patch.object(client, 'request', side_effect=[{'polling_url': 'https://api.bfl.ai/poll'}, {'status': status}]) as request:
                with self.assertRaisesRegex(ValueError, 'failed'):
                    client.edit(b'image', 'paint')
                self.assertEqual(request.call_count, 2)

    def test_polling_timeout(self):
        client = f.BFLClient('secret', timeout=1)
        with patch.object(client, 'request', return_value={'polling_url': 'https://api.bfl.ai/poll'}) as request, patch.object(f.time, 'monotonic', side_effect=[0, 2]):
            with self.assertRaisesRegex(ValueError, 'timed out'):
                client.edit(b'image', 'paint')
            self.assertEqual(request.call_count, 1)

    def test_credentials_never_sent_to_external_polling_url(self):
        client = f.BFLClient('secret')
        with patch.object(client.opener, 'open') as network:
            for url in ['https://bfl.ai.evil.test/poll', 'http://api.bfl.ai/poll']:
                with self.assertRaises(ValueError):
                    client.request(url)
            network.assert_not_called()

    def test_download_request_has_no_api_key(self):
        client = f.BFLClient('secret')
        with patch.object(client.opener, 'open') as network:
            network.return_value.__enter__.return_value.read.return_value = b'png'
            self.assertEqual(client.request('https://cdn.example/image', authenticated=False), b'png')
            self.assertNotIn('X-key', dict(network.call_args.args[0].header_items()))
