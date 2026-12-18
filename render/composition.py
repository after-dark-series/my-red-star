"""Composition media and paths, shared by readers, generators and HTTP views.

XML generation@output selects the default variant. Explicit style selection only
changes the style directory, never the scene's identity or an authored suffix.
Old paths remain readable for isolated legacy imports; new plans use styled paths.
"""
from copy import deepcopy
from pathlib import Path, PurePosixPath
import re
import unicodedata

STYLES = ('storyboard', 'watercolor', 'foglar')
OBJECT_STYLES = (*STYLES, 'realistic')
PREFIX = '/my-red-star/'


def scene_basename(identifier, entry):
    """Page, window and depicted people; style is already in the directory."""
    if not re.fullmatch(r'P[0-9]+W[0-9]+', identifier):
        raise ValueError('Neplatná adresa okna.')
    entities = entry.get('Creation', {}).get('storyboard', {}).get('entities', [])
    names = [e['id'] for e in entities if e.get('kind') == 'character']
    if not names:
        names = [o['Name'] for o in entry.get('Objects', []) if o.get('Type') == 'character']
    normalized = []
    for name in names:
        value = unicodedata.normalize('NFKD', name).encode('ascii', 'ignore').decode().lower()
        value = re.sub(r'[^a-z0-9]+', '-', value).strip('-')
        if value and value not in normalized:
            normalized.append(value)
    return identifier.lower() + '-' + '-'.join(normalized or ['pozadi'])


def validate_style(style):
    if style == 'corbusier':
        style = 'foglar'
    if not isinstance(style, str) or style not in STYLES:
        raise ValueError('style musí být ' + ', '.join(STYLES) + '.')
    return style


def path_style(value):
    path = PurePosixPath(str(value).removeprefix(PREFIX))
    if path.parts and path.parts[0] == '03_composition':
        if len(path.parts) == 4:
            return validate_style(path.parts[1])
    return None


def select_path(value, style=None):
    if not isinstance(value, str):
        raise ValueError('Chybí cesta kompozice.')
    prefix = PREFIX if value.startswith(PREFIX) else ''
    path = PurePosixPath(value.removeprefix(PREFIX))
    if (path.is_absolute() or '..' in path.parts or len(path.parts) not in (3, 4)
            or path.parts[0] != '03_composition' or path.suffix != '.png'):
        raise ValueError('Kompozice musí být PNG v 03_composition/<style>/<spread>/.')
    path_style(value)  # Validate an existing style even when another is requested.
    if style is None:
        return value
    style = validate_style(style)
    return prefix + str(PurePosixPath('03_composition', style, *path.parts[-2:]))


def select_entry(entry, style=None):
    """Return an independent scene contract and style-specific extraction outputs."""
    result = deepcopy(entry)
    result['Output'] = select_path(result.get('Output'), style)
    selected = path_style(result['Output'])
    if selected:
        for layer in result.get('Decomposition', {}).get('Layers', []):
            value = layer.get('Output', '')
            path = PurePosixPath(value.removeprefix(PREFIX))
            if len(path.parts) != 4 or path.parts[0] != '04_objects':
                raise ValueError('Výstup dekompozice musí být 04_objects/<subject>/<style>/<id>.png.')
            prefix = PREFIX if value.startswith(PREFIX) else ''
            layer['Output'] = prefix + str(PurePosixPath(path.parts[0], path.parts[1], selected, path.name))
    return result


def _scene_style(prompt, *, preserve_scene):
    """Separate drawing language from object-cutout and attachment instructions.

    The authored Czech Markdown stays intact. Legacy English paragraph labels
    remain readable, while Markdown sections are removed as complete sections.
    """
    sections = re.split(r'(?m)(?=^#{1,6}\s+)', prompt)
    kept = []
    for section in sections:
        heading = section.splitlines()[0] if section else ''
        label = ''.join(c for c in unicodedata.normalize('NFKD', heading.lower())
                        if not unicodedata.combining(c))
        if 'chroma key' in label or 'chroma-key' in label:
            continue
        if not preserve_scene and ('druhy obrazek' in label or 'second image' in label):
            continue
        paragraphs = []
        for paragraph in section.split('\n\n'):
            text = paragraph.lstrip('*').strip()
            if text.startswith(('SCOPE / CONVERSION:', 'BACKGROUND / CHROMA KEY:')):
                continue
            if not preserve_scene and text.startswith(('Převeď první přiložený obrázek',
                                                       'První obrázek je závaznou obsahovou předlohou')):
                continue
            paragraphs.append(paragraph)
        kept.append('\n\n'.join(paragraphs))
    return ''.join(kept).strip()


def style_instruction(value, *, preserve_scene=False):
    style = path_style(value)
    path = PurePosixPath(str(value).removeprefix(PREFIX))
    if len(path.parts) == 4 and path.parts[0] == '04_objects' and path.parts[2] == 'foglar':
        style = 'foglar'
    if style is None:
        return ''
    if style == 'foglar':
        prompt = (Path(__file__).resolve().parents[1] / 'prompts/foglar.md').read_text()
        if path.parts[0] == '03_composition':
            # Conversion-only geometry/background rules conflict with assembling a
            # complete scene. Keep the same drawing language for both workflows.
            prompt = _scene_style(prompt, preserve_scene=preserve_scene)
            introduction = ('Převeď celý přiložený hotový obraz do Foglaru. '
                            'Předloha určuje kompozici, perspektivu, pózy, kontakty a překryvy. '
                            'Zachovej všechny objekty, bílé plochy a stav obličeje; měň pouze výtvarný rukopis.\n\n'
                            if preserve_scene else
                            'Compose one complete classic adventure-comic BLACK-AND-WHITE pen-and-ink drawing. '
                      'Use the XML scene, shared camera and contacts for placement '
                      'and pose; references preserve identities and important shapes. Blank faces must remain '
                      'completely blank. Use one consistent ink hand across architecture AND figures. '
                      'Hair, ears, hands and clothing need the same lively, slightly broken ink strokes '
                      'and selective irregular hatching as the room. Avoid polished vector-like contours, '
                      'uniform surface rendering and soft graphite modelling. Warm aged paper is a separate '
                      'page layer; keep this raster neutral with opaque white interiors. Background '
                      'comes from the XML scene; never replace the complete scene with a chroma-key cutout.\n\n')
            prompt = introduction + prompt
        return ('Cílový styl je Foglar. Následující požadavky na médium mají přednost '
                'před médiem referencí, starším Appearance a označením storyboard ve starších pokynech; '
                'identita, geometrie a stav obličeje zůstávají závazné.\n'
                + prompt + '\n')
    medium = ('černobílý storyboard s čistými konturami a minimem stínování'
              if style == 'storyboard' else
              'šedotónový akvarel s jemnými lazurami, tonálními přechody a strukturou papíru')
    return (f'Cílový styl kompozice je {style}: {medium}. '
            'Tento požadavek na médium má přednost před odlišným médiem v referencích a starších pokynech. '
            'Zachovej identitu, geometrii, oblečení, kompozici a stav obličeje; faceless postavy zůstávají bez rysů.\n')
