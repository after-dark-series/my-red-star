"""Marker previews use the renderer; Save edits placements, never canon pixels."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from PIL import Image, ImageDraw

from importlib import import_module
object_module = import_module("render.object")
renderer = import_module("render.print")
from marker.backend.marker import Editor, Conflict, data_url, png_bytes
Page = import_module("render").Page


SOURCE = '''"""Český komentář zůstává zachovaný."""
from importlib import import_module
RenderObject = import_module("render").RenderObject
PAGE_SIZE = (100, 80)
DPI = 300

def draw():
    # P6W1: Two independent paint passes, with inherited metadata.
    first = (RenderObject("první").set_png("04_objects/test/blue.png")
             .set_position(10, 10).set_scale(1).set_clip([0, 0, 60, 80]).render())
    first.instance("copy").render()
    # P6W2: Unrelated draw inherits its source but has its own window.
    first.instance("other-window").set_position(70, 10).set_clip(None).render()
    # P6W1: Keep this inactive alternative.
    RenderObject("disabled").set_png("04_objects/test/blue.png").setDisabled().render()
    # P6: Frame is never a window layer.
    RenderObject("frame").set_png("04_objects/frames/frame.png").render()
'''


class MarkerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        for folder in ('render', '04_objects/test', '04_objects/frames'):
            (self.root / folder).mkdir(parents=True)
        Image.new('RGBA', (12, 12), (20, 40, 200, 150)).save(self.root / '04_objects/test/blue.png')
        frame = Image.new('RGBA', (100, 80))
        ImageDraw.Draw(frame).rectangle((0, 0, 99, 79), outline='black', width=2)
        frame.save(self.root / '04_objects/frames/frame.png')
        self.source = self.root / 'render/page6.py'
        self.source.write_text(SOURCE)
        self.addCleanup(patch.stopall)
        patch.object(object_module, 'ROOT', self.root).start()
        patch.object(renderer, 'ROOT', self.root).start()
        self.editor = Editor(self.root, {'page': 'page6', 'window': 1})
        self.canon = {p: p.read_bytes() for p in (self.root / '04_objects').rglob('*.png')}

    def overlay(self):
        marks = Image.new('RGBA', (100, 80))
        ImageDraw.Draw(marks).line((2, 70, 95, 70), fill=(220, 38, 38, 255), width=3)
        return data_url(png_bytes(marks))

    def request(self, transforms=None):
        return {'revision': self.editor.revision, 'transforms': transforms or {}, 'annotations': self.overlay()}

    def test_composition_preview_and_save_keep_png_in_stage04(self):
        composition = self.root / '03_composition/storyboard/006_007/P6W1.png'
        composition.parent.mkdir(parents=True)
        composition.write_bytes((self.root / '04_objects/test/blue.png').read_bytes())
        original = composition.read_bytes()
        self.source.write_text(SOURCE.replace('04_objects/test/blue.png',
                                              '03_composition/storyboard/006_007/P6W1.png'))
        self.editor = Editor(self.root, {'page': 'page6', 'window': 1})
        preview = self.editor.state({'0': {'position': [25, 30], 'scale': 2}})
        self.assertEqual(preview['layers'][0]['position'], [25, 30])
        self.editor.save(self.request({'0': {'position': [25, 30], 'scale': 2}}))
        self.assertIn('03_composition/storyboard/006_007/P6W1.png', self.source.read_text())
        self.assertTrue((self.root / '06_print/page6.png').is_file())
        self.assertEqual(composition.read_bytes(), original)

    def test_preview_filters_window_and_never_writes(self):
        state = self.editor.state()
        self.assertEqual([x['id'] for x in state['layers']], ['první', 'copy', 'disabled'])
        preview = self.editor.state({'0': {'position': [25, 30], 'scale': 2}}, state['revision'])
        self.assertEqual(preview['layers'][0]['position'], [25, 30])
        self.assertEqual(preview['layers'][1]['position'], [10, 10])
        self.assertEqual(self.source.read_text(), SOURCE)
        self.assertFalse((self.root / '06_print').exists())
        for p, data in self.canon.items():
            self.assertEqual(p.read_bytes(), data)

    def test_description_without_png_previews_and_survives_other_layer_save(self):
        # A frame drawn last is allowed to cover the description.
        frame_path = self.root / '04_objects/frames/frame.png'
        with Image.open(frame_path) as image:
            frame = image.convert('RGBA')
        ImageDraw.Draw(frame).rectangle((5, 40, 60, 75), fill='red')
        frame.save(frame_path)
        manifest = self.root / '03_windows/006_007/P6W1.yaml'
        manifest.parent.mkdir(parents=True)
        manifest.write_text('P6W1:\n  Objects:\n  - Name: description\n    Description: Čekání u vody.\n')
        source = SOURCE.replace('    # P6: Frame',
            '    RenderObject("P6W1-description").enableDescription()'
            '.set_clip([5, 40, 60, 75]).render()\n    # P6: Frame')
        self.source.write_text(source)
        self.editor = Editor(self.root, {'page': 'page6', 'window': 1})
        state = self.editor.state()
        self.assertNotIn('P6W1-description', [layer['id'] for layer in state['layers']])
        page, _ = self.editor.evaluate()
        self.assertEqual(page.canvas.getpixel((6, 41)), (255, 0, 0, 255))
        self.editor.save(self.request({'0': {'position': [20, 10], 'scale': 1}}))
        self.assertIn('.enableDescription()', self.source.read_text())
        with Image.open(self.root / '06_print/page6.png') as clean:
            self.assertEqual(clean.getpixel((6, 41)), (255, 0, 0, 255))
        with self.assertRaisesRegex(ValueError, 'not editable'):
            self.editor.state({'4': {'position': [20, 10], 'scale': 1}})

    def test_save_preserves_clones_effects_and_separates_red_marks(self):
        changes = {'0': {'position': [25.5, 30], 'scale': [1.5, 2]}}
        expected, snapshots = self.editor.evaluate(overrides=changes)
        self.editor.save(self.request(changes))
        source = self.source.read_text()
        self.assertIn('Český komentář zůstává zachovaný.', source)
        self.assertIn('.set_clip([0, 0, 60, 80])', source)
        namespace = {}
        exec(compile(source, str(self.source), 'exec'), namespace)
        with Page(size=(100, 80)) as page:
            namespace['draw']()
        self.assertEqual(page.canvas.tobytes(), expected.canvas.tobytes())
        self.assertEqual(page.drawn_objects[1].metadata['position'], [10, 10])
        self.assertEqual(page.drawn_objects[2].metadata['scale'], 1)
        with Image.open(self.root / '06_print/page6.png') as clean, Image.open(self.root / '06_print/output.png') as marked:
            self.assertEqual(clean.tobytes(), page.canvas.tobytes())
            self.assertEqual(marked.getpixel((50, 70)), (220, 38, 38, 255))
            self.assertNotEqual(clean.getpixel((50, 70)), marked.getpixel((50, 70)))
        for p, data in self.canon.items():
            self.assertEqual(p.read_bytes(), data)
        # A second Save is stable and does not append redundant setters.
        after = self.source.read_bytes()
        self.editor.save(self.request())
        self.assertEqual(self.source.read_bytes(), after)

    def test_save_adds_missing_setters_at_clone_only(self):
        self.editor.save(self.request({'1': {'position': [30, 40], 'scale': 2}}))
        self.assertIn('first.instance("copy").set_position(30, 40).set_scale(2).render()', self.source.read_text())
        _, objects = self.editor.evaluate()
        self.assertEqual(objects[0]['object'].metadata['position'], [10, 10])
        self.assertEqual(objects[2]['object'].metadata['scale'], 1)

    def test_rotation_preview_matches_saved_pixels_and_preserves_inherited_layers(self):
        changes = {'0': {'position': [25, 30], 'scale': 1, 'rotation_deg': 37}}
        preview = self.editor.state(changes)
        self.assertEqual(preview['layers'][0]['rotation_deg'], 37)
        self.assertEqual(preview['layers'][1]['rotation_deg'], 0)
        self.assertEqual(self.source.read_text(), SOURCE)
        expected, _ = self.editor.evaluate(overrides=changes)
        self.editor.save(self.request(changes))
        self.assertIn('.set_rotation(37)', self.source.read_text())
        actual, snapshots = self.editor.evaluate()
        self.assertEqual(actual.canvas.tobytes(), expected.canvas.tobytes())
        self.assertEqual([item['object'].metadata['rotation_deg'] for item in snapshots], [37, 0, 0, 0, 0])
        for path, data in self.canon.items():
            self.assertEqual(path.read_bytes(), data)

    def test_move_preserves_existing_rotation_and_replaces_final_rotation_setter(self):
        self.source.write_text(SOURCE.replace('.set_scale(1)', '.set_scale(1).set_rotation(15).set_rotation(25)'))
        self.editor = Editor(self.root, {'page': 6, 'window': 1})
        changes = {'0': {'position': [20, 20], 'scale': 1}}
        self.assertEqual(self.editor.state(changes)['layers'][0]['rotation_deg'], 25)
        changes['0']['rotation_deg'] = -45
        self.editor.save(self.request(changes))
        self.assertIn('.set_rotation(15).set_rotation(-45)', self.source.read_text())
        self.assertEqual(self.editor.state()['layers'][1]['rotation_deg'], 25)
        for angle in (float('nan'), float('inf'), 'bad'):
            with self.assertRaises(ValueError):
                self.editor.state({'0': {'position': [20, 20], 'scale': 1, 'rotation_deg': angle}})

    def test_stale_source_and_invalid_marks_do_not_write(self):
        payload = self.request({'0': {'position': [30, 40], 'scale': 2}})
        self.source.write_text(SOURCE + '\n# external edit\n')
        with self.assertRaises(Conflict):
            self.editor.save(payload)
        self.source.write_text(SOURCE)
        payload['annotations'] = data_url(png_bytes(Image.new('RGBA', (1, 1))))
        with self.assertRaisesRegex(ValueError, 'dimensions'):
            self.editor.save(payload)
        self.assertEqual(self.source.read_text(), SOURCE)
        self.assertFalse((self.root / '06_print').exists())

    def test_nonwindow_disabled_and_invalid_transforms_rejected(self):
        for key in ('2', '3', '4', 'missing'):
            with self.assertRaisesRegex(ValueError, 'not editable'):
                self.editor.state({key: {'position': [5, 5], 'scale': 1}})
        for scale in (0, -1, float('nan'), 100, [1, 0]):
            with self.assertRaises(ValueError):
                self.editor.state({'0': {'position': [5, 5], 'scale': scale}})
        with self.assertRaises(ValueError):
            self.editor.state({'0': {'position': [5, 5], 'scale': 1, 'image': '04_objects/other.png'}})

    def test_output_cannot_follow_symlink_into_canon(self):
        (self.root / '06_print').symlink_to(self.root / '04_objects', target_is_directory=True)
        with self.assertRaisesRegex(ValueError, 'real directory'):
            self.editor.save(self.request())
        self.assertEqual(self.source.read_text(), SOURCE)
        self.assertFalse((self.root / '04_objects/output.png').exists())

    def test_layer_outside_page_has_a_valid_viewport(self):
        self.source.write_text('from importlib import import_module\nRenderObject = import_module("render").RenderObject\nPAGE_SIZE = (100,80)\ndef draw():\n'
                               '    # P6W1: Off-canvas layer.\n'
                               '    RenderObject("outside").set_png("04_objects/test/blue.png").set_position(500,500).render()\n')
        editor = Editor(self.root, {'page': 6, 'window': 1})
        self.assertEqual(editor.state()['viewport'], [0, 0, 100, 80])

    def test_no_window_layers_keeps_readonly_page(self):
        editor = Editor(self.root, {'page': 6, 'window': 8})
        state = editor.state()
        self.assertEqual(state['layers'], [])
        self.assertEqual(state['viewport'], [0, 0, 100, 80])
        editor.save(self.request())
        self.assertEqual(self.source.read_text(), SOURCE)


if __name__ == '__main__':
    unittest.main()
