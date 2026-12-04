"""Style variants keep authored paths and use the right drawing contract."""
import unittest
from unittest.mock import patch
from pathlib import Path
from render.composition import select_entry, style_instruction, validate_style


class CompositionStyleTests(unittest.TestCase):
    def test_legacy_style_name_resolves_to_foglar(self):
        self.assertEqual(validate_style('corbusier'), 'foglar')
        result = select_entry({'Output': '/my-red-star/03_composition/storyboard/001/P1W1.png'}, 'corbusier')
        self.assertEqual(result['Output'], '/my-red-star/03_composition/foglar/001/P1W1.png')

    def test_foglar_variant_preserves_original_and_suffix(self):
        original = {'Output': '/my-red-star/03_composition/watercolor/001/P1W1-02.png',
                    'Decomposition': {'Layers': [{'Output': '/my-red-star/04_objects/max/watercolor/P1W1-max-02.png'}]}}
        result = select_entry(original, 'foglar')
        self.assertEqual(result['Output'], '/my-red-star/03_composition/foglar/001/P1W1-02.png')
        self.assertIn('/foglar/', result['Decomposition']['Layers'][0]['Output'])
        self.assertIn('/watercolor/', original['Output'])
        self.assertIn('/watercolor/', original['Decomposition']['Layers'][0]['Output'])

    def test_objects_and_compositions_share_foglar_contract(self):
        authored = (Path(__file__).resolve().parents[2] / 'prompts/foglar.md').read_text().strip()
        for output in ('03_composition/foglar/001/P1W1.png', '/my-red-star/04_objects/max/foglar/P1W1-max.png'):
            prompt = style_instruction(output)
            self.assertIn(authored.splitlines()[0], prompt)
            self.assertIn('stav obličeje zůstávají závazné', prompt)
        self.assertIn(authored, style_instruction('/my-red-star/04_objects/max/foglar/P1W1-max.png'))
        self.assertEqual(style_instruction('04_objects/max/watercolor/P1W1-max.png'), '')
        self.assertIn('akvarel', style_instruction('03_composition/watercolor/001/P1W1.png'))

    def test_unrecognized_style_remains_invalid(self):
        with self.assertRaises(ValueError):
            validate_style('../foglar')

    def test_complete_scene_keeps_ink_language_without_cutout_conversion_rules(self):
        scene = style_instruction('03_composition/foglar/012_013/P12W3.png')
        cutout = style_instruction('04_objects/eli/foglar/P12W3-eli.png')
        self.assertIn('Hair, ears, hands and clothing', scene)
        self.assertIn('selective irregular hatching', scene)
        self.assertIn('Warm aged paper is a separate', scene)
        self.assertNotIn('Le Corbusier', scene)
        self.assertIn('XML scene, shared camera and contacts', scene)
        self.assertNotIn('BACKGROUND / CHROMA KEY:', scene)
        self.assertNotIn('RGB (0, 255, 0)', scene)
        self.assertNotIn('Do not redesign, beautify, re-pose', scene)
        self.assertNotIn('XML scene, shared camera and contacts', cutout)
        self.assertNotIn('chroma-key cutout', cutout)

    def test_czech_sections_keep_authored_style_and_scope_the_attachment_rules(self):
        authored = '''# Libovolný nový název stylu

Převeď první přiložený obrázek; zachovej jeho geometrii.

**První obrázek je závaznou obsahovou předlohou.**

## VLASTNÍ RUKOPIS

Autorsky změněný výtvarný požadavek musí zůstat přesně takto.

## VOLITELNÉ — DRUHÝ OBRÁZEK JAKO STYLOVÁ REFERENCE

Druhý obrázek má zvláštní úlohu.

## ZELENÉ POZADÍ PRO CHROMA KEY

RGB (0, 255, 0), HEX #00FF00.

Celé pozadí nahraď zelenou bez textury.'''
        with patch('render.composition.Path.read_text', return_value=authored):
            assembled = style_instruction('03_composition/foglar/001/P1W1.png')
            converted = style_instruction('03_composition/foglar/001/P1W1.png', preserve_scene=True)
            cutout = style_instruction('04_objects/eli/foglar/P1W1-eli.png')
        for prompt in (assembled, converted, cutout):
            self.assertIn('Autorsky změněný výtvarný požadavek musí zůstat přesně takto.', prompt)
        self.assertNotIn('První obrázek je závaznou', assembled)
        self.assertNotIn('Druhý obrázek má zvláštní úlohu.', assembled)
        self.assertIn('První obrázek je závaznou', converted)
        for prompt in (assembled, converted):
            self.assertNotIn('#00FF00', prompt)
            self.assertNotIn('Celé pozadí nahraď zelenou', prompt)
        self.assertIn(authored, cutout)
