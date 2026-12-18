"""Object-style application service, independent of HTTP and process-global settings.

Create a new catalog variant from one existing PNG; never activate page layers.
"""
from __future__ import annotations

import base64
import hashlib
import io
import json
import math
import os
import re
from pathlib import Path
import subprocess
import tempfile
from contextlib import ExitStack

from PIL import Image, UnidentifiedImageError
import yaml

from . import planning
from .background import catalog_path
from .image_resolution import choose_size, require_no_upscale
from .openai_usage import request as openai_request
from .foglar import style_bundle
from render.xml import confined, read
from render.assets import resolve as asset_path
from render.assets import occupied as asset_occupied

ROOT = Path(__file__).resolve().parents[1]
PROMPT = ROOT / 'prompts/foglar.md'
STYLE = 'foglar'
SOURCE_STYLES = {'storyboard', 'watercolor', 'realistic'}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def safe_path(root, relative):
    # Reject even links pointing back inside the project, before resolving paths.
    path = root
    for part in Path(relative).parts:
        path /= part
        if path.is_symlink():
            raise ValueError('Cesta nesmí obsahovat symbolický odkaz.')
    return confined(root, relative)


def png(data):
    try:
        with Image.open(io.BytesIO(data)) as image:
            if image.format != 'PNG' or getattr(image, 'n_frames', 1) != 1:
                raise ValueError('Zdroj musí být statický PNG.')
            image.load()
            return image.convert('RGBA')
    except (OSError, UnidentifiedImageError, Image.DecompressionBombError) as exc:
        raise ValueError('PNG nelze přečíst.') from exc


def require_unbound_output(root, output_rel):
    for path in (root / '02_pages').glob('page*.xml'):
        for layer in read(path).findall('render/layer'):
            if layer.get('image') == output_rel and layer.get('disabled') != 'true':
                raise planning.ResourceConflict('object_variant_referenced',
                    'Výstup už odkazuje aktivní vrstva stránky; převod by ji nepřímo změnil.')


class ObjectStyleService:
    def __init__(self, root, env, client_factory=None):
        self.root = Path(root).resolve()
        self.env = dict(env)
        self.client_factory = client_factory

    def convert(self, object_id, body, *, variant=False, generation_ppi=600, expected_source=None, context_image=None, creation=None):
        if not isinstance(body, dict) or set(body) - {'type', 'name', 'width_mm', 'dry_run'} or not {'type', 'name', 'width_mm'} <= body.keys():
            raise ValueError('Zadej type, name, width_mm a volitelně dry_run.')
        if not isinstance(body['type'], str) or body['type'] not in (SOURCE_STYLES | ({STYLE} if variant else set())):
            raise ValueError('Zdrojový type musí být storyboard, watercolor nebo realistic.')
        width = body['width_mm']
        if type(width) not in (float, int) or not math.isfinite(width) or not 0 < width <= 420:
            raise ValueError('width_mm musí být konečné číslo větší než 0 a nejvýše 420.')
        dry = body.get('dry_run', False)
        if type(dry) is not bool:
            raise ValueError('dry_run musí být boolean.')
        if not math.isfinite(generation_ppi) or generation_ppi < 600:
            raise ValueError('Generování vyžaduje alespoň 600 PPI.')
        with planning.locked(self.root):
            return self._convert(object_id, body, width, dry, variant, generation_ppi, expected_source, context_image, creation)

    def _convert(self, object_id, body, width, dry, variant=False, generation_ppi=600, expected_source=None, context_image=None, creation=None):
        root = self.root
        source = catalog_path(root, object_id, body)
        output_rel = f'04_objects/{object_id}/{STYLE}/{source.name}'
        output = safe_path(root, output_rel)
        catalog = safe_path(root, f'04_objects/{object_id}/{object_id}.yaml')
        if not catalog.is_file():
            raise FileNotFoundError('Chybí YAML katalog objektu.')
        source_bytes, catalog_bytes = asset_path(root, source).read_bytes(), catalog.read_bytes()
        if expected_source is not None and digest(source_bytes) != expected_source:
            raise planning.ResourceConflict('source_changed', 'Zdrojový PNG se změnil před převodem; nic nebylo odesláno.')
        try:
            data = yaml.safe_load(catalog_bytes)
            styles = data['styles']
            originals = styles.get(body['type'], {})
            matches = [v for v in originals.values() if isinstance(v, dict) and v.get('image') == source.relative_to(root).as_posix()]
            target_entries = styles.get(STYLE, {})
            if not isinstance(target_entries, dict):
                raise ValueError('Neplatný katalog cílového stylu.')
        except (KeyError, TypeError, AttributeError, yaml.YAMLError) as exc:
            raise ValueError('Neplatný YAML katalog objektu.') from exc
        if not matches:
            raise ValueError('Zdrojový PNG není zaregistrovaný ve svém stylu katalogu.')
        if data.get('kind') == 'character':
            identity = data.get('identity_reference')
            parts = Path(identity or '').parts
            if len(parts) != 4 or parts[:2] != ('04_objects', object_id):
                raise ValueError('Postava vyžaduje vlastní hlavní avatar ve svém katalogu; nelze použít avatar jiné postavy.')
            if parts[2] != STYLE and identity != source.relative_to(root).as_posix():
                raise ValueError('Nejdřív převeď vlastní hlavní avatar této postavy do Foglaru; potom její další pózy.')
        if variant:
            # A layer conversion always creates a free variant, including when
            # the library already has a Foglar of this source or its siblings.
            occupied = {p.name for p in output.parent.glob('*.png')} | set(target_entries)
            occupied |= {Path(v.get('image', '')).name for v in target_entries.values() if isinstance(v, dict)}
            for page in (root/'02_pages').glob('page*.xml'):
                occupied |= {Path(n.get('image', '')).name for n in read(page).findall('render/layer')
                             if n.get('image', '').startswith(f'04_objects/{object_id}/{STYLE}/')}
            match = re.fullmatch(r'(.+?)-(\d+)', source.stem)
            stem = match[1] if match else source.stem
            number = int(match[2]) + 1 if match else 2
            while output.name in occupied or output.stem in occupied:
                output = safe_path(root, f'04_objects/{object_id}/{STYLE}/{stem}-{number:02d}.png')
                number += 1
            output_rel = output.relative_to(root).as_posix()
        if asset_occupied(root, output) or output.stem in target_entries or any(v.get('image') == output_rel for v in target_entries.values() if isinstance(v, dict)):
            raise planning.ResourceConflict('object_variant_exists', 'Varianta Foglar už existuje; nepřepisuje se.')
        require_unbound_output(root, output_rel)
        run, result, returned_size = self._raster(source, output, source_bytes, width, dry,
                                                 generation_ppi, object_id, catalog_bytes,
                                                 identity_source=data.get('identity_reference'), identity_notes=data.get('identity_notes', ''), context_image=context_image, creation=creation)
        if dry:
            return result
        request = json.loads((run / 'request.json').read_text())
        clean = png((run / 'output.png').read_bytes())
        alpha = clean.getchannel('A')
        output_bytes = (run / 'output.png').read_bytes()
        audit = result['audit']
        record = {'image': output_rel, 'description': 'Foglar: ' + str(matches[0].get('description', object_id)),
                  'status': 'generated', 'native_size': list(clean.size), 'sha256': digest(output_bytes),
                  'alpha_bounds': alpha.getbbox(), 'alpha_extrema': alpha.getextrema(),
                  'provenance': {'type': 'object-style-conversion', 'source_image': request['source'],
                                 'source_sha256': request['source_sha256'], 'prompt_sha256': request['prompt_sha256'],
                                 'audit': audit, 'width_mm': width, 'generation_ppi': generation_ppi}}
        record['provenance'].update(style_version=request['style_version'],
                                    style_manifest_sha256=request['style_manifest_sha256'],
                                    references=request['references'])
        if request.get('recipe') == 'draft-storyboard-v1':
            record['provenance'].update(type='draft-storyboard-generation', creation=request['creation'],
                                        previous_artwork=request['previous_artwork'])
        for field in ('face', 'coverage', 'content', 'members'):
            if field in matches[0]:
                record[field] = matches[0][field]
        styles.setdefault(STYLE, {})[output.stem] = record
        new_catalog = yaml.safe_dump(data, allow_unicode=True, sort_keys=False, width=110).encode()
        if (catalog_path(root, object_id, body) != source or asset_path(root, source).read_bytes() != source_bytes or
                safe_path(root, str(catalog.relative_to(root))) != catalog or catalog.read_bytes() != catalog_bytes or
                safe_path(root, output_rel) != output):
            raise planning.ResourceConflict('conversion_inputs_changed', 'Zdroj nebo katalog se mezitím změnil; nic nebylo publikováno.')
        require_unbound_output(root, output_rel)
        output.parent.mkdir(parents=True, exist_ok=True)
        # Hard-link publication is create-only, including a file created by another author mid-request.
        try:
            os.link(run / 'output.png', output)
        except FileExistsError:
            raise planning.ResourceConflict('object_variant_exists', 'Výstup byl mezitím vytvořen; nebyl přepsán.') from None
        try:
            if catalog.read_bytes() != catalog_bytes:
                raise planning.ResourceConflict('conversion_inputs_changed', 'Katalog se mezitím změnil.')
            planning.atomic(catalog, new_catalog)
            from render.resolution import record_generated
            record_generated(root, output, returned_size, operation='fit')
        except Exception:
            if output.is_file() and output.read_bytes() == output_bytes:
                output.unlink()
            if catalog.read_bytes() == new_catalog:
                planning.atomic(catalog, catalog_bytes)
            raise
        result = self._result(run, dict(result, status='generated', sha256=record['sha256']))
        from .asset_storage import synchronize
        synchronize(root)
        return result

    def convert_composition(self, source_rel, output_rel, width_mm, *, generation_ppi=600,
                            expected_source=None, dry_run=False):
        """Convert an existing complete raster without recasting it as a library object.

        Shares the registered object conversion pipeline. Publication is create-only;
        snapshot inheritance and guarded page activation belong to the caller.
        """
        root = self.root
        src, dst = Path(source_rel), Path(output_rel)
        if (len(src.parts) != 4 or src.parts[0] != '03_composition'
                or src.parts[1] not in SOURCE_STYLES | {STYLE} or src.suffix != '.png'
                or len(dst.parts) != 4 or dst.parts[:2] != ('03_composition', STYLE)
                or dst.parts[2] != src.parts[2] or dst.suffix != '.png'):
            raise ValueError('Převod kompozice vyžaduje původní scénu a nový Foglar PNG stejné dvojstrany.')
        if (type(width_mm) not in (int, float) or not math.isfinite(width_mm) or not 0 < width_mm <= 420
                or not math.isfinite(generation_ppi) or generation_ppi < 600 or type(dry_run) is not bool):
            raise ValueError('Neplatná tisková šířka, dry_run nebo generování pod 600 PPI.')
        with planning.locked(root):
            source, output = safe_path(root, source_rel), safe_path(root, output_rel)
            original = asset_path(root, source).read_bytes()
            if expected_source is not None and digest(original) != expected_source:
                raise planning.ResourceConflict('source_changed', 'Zdroj kompozice se změnil před převodem.')
            if asset_occupied(root, output):
                raise planning.ResourceConflict('composition_variant_exists', 'Výstup kompozice už existuje.')
            require_unbound_output(root, output_rel)
            run, result, returned_size = self._raster(source, output, original, width_mm, dry_run,
                                                      generation_ppi, 'compositions')
            if dry_run:
                return result
            if asset_path(root, source).read_bytes() != original:
                raise planning.ResourceConflict('source_changed', 'Zdroj se během převodu změnil; výsledek zůstal v auditu.')
            require_unbound_output(root, output_rel)
            output.parent.mkdir(parents=True, exist_ok=True)
            try:
                os.link(run / 'output.png', output)
            except FileExistsError:
                raise planning.ResourceConflict('composition_variant_exists', 'Výstup byl mezitím vytvořen.') from None
            from render.resolution import record_generated
            record_generated(root, output, returned_size, operation='fit')
            return self._result(run, dict(result, status='generated', sha256=digest(output.read_bytes())))

    def _raster(self, source, output, source_bytes, width, dry, generation_ppi, object_id,
                catalog_bytes=None, *, identity_source=None, identity_notes='', context_image=None, creation=None):
        """One registered API request and deterministic key cleanup; no activation."""
        root = self.root
        output_rel = output.relative_to(root).as_posix()
        from . import creation_inputs
        fresh = creation_inputs.enabled(root)
        previous_artwork = None
        inputs = None
        if fresh:
            recipe = creation_inputs.for_source(root, source.relative_to(root).as_posix(), creation)
            if recipe['kind'] not in ('composition','character','background','prop'):
                raise ValueError('Tato jednotka není samostatné obrazové zadání; uprav její draft/storyboard.')
            inputs = creation_inputs.bundle(root, recipe)
            previous_artwork = {'source': source.relative_to(root).as_posix(), 'sha256': digest(source_bytes)}
            source = inputs['references'][0].local_path
            source_bytes = source.read_bytes()
            context_image = identity_source = None
        image = png(source_bytes)
        if image.getchannel('A').getbbox() is None:
            raise ValueError('Zdroj je zcela průhledný.')
        cutout = inputs['creation']['kind'] in ('character','prop') if fresh else image.getchannel('A').getextrema()[0] < 255
        aspect = (inputs['creation']['storyboard']['height']/inputs['creation']['storyboard']['width']
                  if fresh else image.height/image.width)
        target = (math.ceil(width / 25.4 * generation_ppi), math.ceil(width / 25.4 * generation_ppi * aspect))
        model = self.env.get('OPENAI_IMAGE_MODEL', 'gpt-image-2.5-sunburst').strip()
        quality = self.env.get('OPENAI_IMAGE_QUALITY', 'high').strip()
        if not model or quality not in {'low', 'medium', 'high', 'xhigh', 'max', 'auto'}:
            raise ValueError('Neplatný image model nebo quality.')
        api_size = choose_size((target[0] + 32, target[1] + 32), model, self.env.get('OPENAI_IMAGE_SIZE', ''))
        canvas_size = tuple(map(int, api_size.split('x')))
        left, top = ((canvas_size[i] - target[i]) // 2 for i in range(2))
        box = (left, top, left + target[0], top + target[1])
        style_prompt = (creation_inputs.prompt(recipe,inputs['references'],output_rel,
                       resolution={'output_px':list(target),'achieved_ppi':generation_ppi})
                       if fresh else PROMPT.read_text())
        if fresh:
            config = (root/creation_inputs.POLICY).read_bytes()
            bundle = {'version':'draft-storyboard-v1','manifest_sha256':digest(config)}
            references = [{'source': ref.manifest_path.removeprefix('/my-red-star/'), 'sha256':ref.sha256,
                           'role':ref.object_name, 'instruction':'Role je uvedena v hlavním draftu.', 'data':ref.local_path.read_bytes()}
                          for ref in inputs['references'][1:]]
            if any(digest(ref['data']) != ref['sha256'] for ref in references):
                raise ValueError('Styl nebo vlastní avatar se změnil před zmrazením příloh; nic nebylo odesláno.')
        else:
            bundle = style_bundle()
            references = list(bundle['references'])
        for relative, role, instruction in (
                (identity_source, 'object-identity', 'Vlastní hlavní reference tohoto objektu, nikoli jiná postava. Určuje totožnost a charakteristické proporce; Vlastní avatar drží identitu; rukopis určuje hlavní stylová předloha Foglar. Pózu, stav oblečení, výřez a kontakty zachovej z přílohy 1; nekopíruj pózu ani jiné oblečení avatara. '+str(identity_notes)),
                (context_image, 'scene-context', 'Pouze měřítko, kontakty a okolí v celém okně. Nevkládej okolní objekty, osoby ani rám do samostatného objektu.')):
            if relative is not None:
                if not isinstance(relative, str):
                    raise ValueError('Reference identity a kontextu musí být relativní cesty PNG.')
                relative = relative.removeprefix('/my-red-star/')
                raw = asset_path(root, safe_path(root, relative)).read_bytes()
                png(raw)
                references.append({'source': relative, 'sha256': digest(raw), 'role': role,
                                   'instruction': instruction, 'data': raw})
        reference_roles = '\n'.join(f'Attachment {i}: {ref["role"]}. {ref["instruction"]}'
                                    for i, ref in enumerate(references, start=2))
        background = ('Preserve the source cutout role: outside the subject and in existing gaps use flat #00FF00; '
                      'retain opaque subject interiors: white areas stay white, dark hair and clothing keep their dark ink mass. Keep expressive ink overshoots as part of the cutout.'
                      if cutout else 'The source is an opaque rectangular illustration: keep the ENTIRE target rectangle opaque, '
                      'with pure white negative space and black ink. Do not cut holes into this rectangle.')
        prompt = (style_prompt + f'\n\nCONVERSION OUTPUT CONTRACT (takes precedence for canvas/background):\n'
                  f'Attachment 1 is the binding source, uniformly shown within rectangle {list(box)} '
                  f'on a {api_size} canvas. Preserve its placement, proportions, crop and attached content. '
                  f'Return that same canvas. The area outside this rectangle is flat RGB #00FF00. '
                  f'{background}\nVisual style version: {bundle["version"]}.\n{reference_roles}\n'
                  'These references supply style, identity or context only, never additional depicted content. '
                  'Do not add people, frames, labels or scenery. '
                  f'Preserve the source facial state: keep faceless heads completely blank, without eyes, nose or mouth. '
                  f'Planned full-canvas print width: {width:g} mm; required output: {target[0]} x {target[1]} native pixels '
                  f'at at least {generation_ppi:g} PPI. Draw legible selective pen strokes for this physical size. Do not add detail just to fill pixels.\n')
        if fresh:
            prompt = (style_prompt + f'\nVÝSTUPNÍ PLÁTNO: {api_size}, cílový obdélník {list(box)}. '
                      f'Storyboard v příloze 1 vymezuje stejné souřadnice. '
                      'Mimo cílový obdélník plná zelená RGB #00FF00. '
                      + ('Také kolem samostatné postavy/rekvizity plná zelená pro následný výřez; bílé vnitřní plochy jsou neprůhledné. ' if cutout else 'Celý cílový obdélník je neprůhledný bílý s černou kresbou. ')
                      + f'Požadovaná nativní kresba v cílovém obdélníku: {target[0]} × {target[1]} px.')
        parent = root / 'cache/openai/object-styles' / object_id
        parent.mkdir(parents=True, exist_ok=True)
        run = Path(tempfile.mkdtemp(prefix='foglar-', dir=parent))
        audit = run.relative_to(root).as_posix()
        request = {'source': source.relative_to(root).as_posix(), 'source_sha256': digest(source_bytes),
                   'catalog_sha256': digest(catalog_bytes) if catalog_bytes is not None else None,
                   'prompt_sha256': digest(prompt.encode()),
                   'style_prompt_sha256': digest(style_prompt.encode()), 'style': STYLE,
                   'output': output_rel, 'width_mm': width, 'height_mm': width * image.height / image.width,
                   'generation_ppi': generation_ppi, 'output_px': list(target), 'api_size': api_size, 'source_box': list(box),
                   'model': model, 'quality': quality, 'dry_run': dry}
        if fresh:
            request.update(creation=inputs['creation'], previous_artwork=previous_artwork, recipe='draft-storyboard-v1')
        request.update(style_version=bundle['version'], style_manifest_sha256=bundle['manifest_sha256'],
                       references=[{k: v for k, v in ref.items() if k != 'data'} for ref in references])
        (run / 'source.png').write_bytes(source_bytes)
        for i, ref in enumerate(references, start=2):
            (run/f'attachment-{i:02d}.png').write_bytes(ref['data'])
        if catalog_bytes is not None:
            (run / 'before-catalog.yaml').write_bytes(catalog_bytes)
        (run / 'prompt.txt').write_text(prompt)
        (run / 'request.json').write_text(json.dumps(request, ensure_ascii=False, indent=2) + '\n')
        result = {k: request[k] for k in ('source', 'output', 'style', 'width_mm', 'height_mm', 'generation_ppi', 'output_px')}
        result.update(audit=audit, integration='not-activated', visual_review_required=True)
        if dry:
            return run, self._result(run, dict(result, status='dry-run')), None
        key = self.env.get('OPENAI_API_KEY', '').strip()
        if not key:
            raise ValueError('OPENAI_API_KEY není nastaven; požadavek nebyl odeslán.')
        reference = Image.new('RGBA', canvas_size, (0, 255, 0, 255))
        reference.alpha_composite(image.resize(target, Image.Resampling.LANCZOS), (left, top))
        # Enlarging a reference is only a geometry guide, never output sampling evidence.
        reference.save(run / 'reference.png')
        factory = self.client_factory
        if factory is None:
            from openai import OpenAI
            factory = OpenAI
        client = factory(api_key=key, max_retries=0)
        try:
            with ExitStack() as stack:
                attachments = [stack.enter_context((run/'reference.png').open('rb'))]
                attachments.extend(stack.enter_context((run/f'attachment-{i:02d}.png').open('rb'))
                                   for i in range(2, len(references)+2))
                response = openai_request(root, client.images.edit, model=model, quality=quality,
                                          size=api_size, image=attachments, prompt=prompt, n=1, output_format='png')
        except Exception as exc:
            from .service import ImageGenerationError
            error = {'status': 502, 'message': 'OpenAI převod selhal; zdroje zůstaly zachované.', 'audit': audit}
            if type(getattr(exc, 'status_code', None)) is int:
                error['upstream_status'] = exc.status_code
            self._result(run, {'error': error})
            raise ImageGenerationError(error) from None
        finally:
            client.close()
        if not getattr(response, 'data', None) or not getattr(response.data[0], 'b64_json', None):
            raise ValueError('OpenAI nevrátil PNG; zdroje zůstaly zachované.')
        try:
            raw = base64.b64decode(response.data[0].b64_json, validate=True)
        except ValueError as exc:
            raise ValueError('OpenAI vrátil neplatná obrazová data.') from exc
        (run / 'response.raw.png').write_bytes(raw)
        returned = png(raw)
        require_no_upscale(returned.size, canvas_size)
        if abs(returned.width / returned.height - canvas_size[0] / canvas_size[1]) > 1 / canvas_size[1]:
            raise ValueError('OpenAI změnil poměr stran; výstup nebyl publikován.')
        # Same registration as the input; only downsampling an actually larger response is allowed.
        normalized = returned.resize(canvas_size, Image.Resampling.LANCZOS)
        normalized.save(run / 'key.png')
        clean_path = run / 'clean.png'
        with (run / 'background.log').open('w') as log:
            completed = subprocess.run(['make', 'background', f'BACKGROUND_INPUT_IMAGE={run / "key.png"}',
                                        f'BACKGROUND_OUTPUT_IMAGE={clean_path}', f'PROJECT_ROOT={root}'],
                                       cwd=ROOT, stdout=log, stderr=subprocess.STDOUT)
        if completed.returncode or not clean_path.is_file():
            raise ValueError('Odstranění zeleného pozadí selhalo; výstup nebyl publikován.')
        clean = png(clean_path.read_bytes()).crop(box)
        alpha = clean.getchannel('A')
        if alpha.getbbox() is None or alpha.getextrema()[1] != 255:
            raise ValueError('Výsledek nemá platný neprůhledný obsah.')
        if cutout and alpha.getextrema()[0] != 0:
            raise ValueError('Výsledek postrádá průhledné okolí objektu.')
        if not cutout:
            # Key cleanup may remove a few border pixels where the padded green
            # canvas meets the illustration. An opaque source owns its entire
            # white rectangle, including negative space; retain that fill.
            paper = Image.new('RGBA', clean.size, 'white')
            paper.alpha_composite(clean)
            clean = paper
        # Foglar is grayscale. Remove residual key-colored edge pixels while
        # retaining the cleaned alpha and native raster grid exactly.
        gray = clean.convert('L')
        clean = Image.merge('RGBA', (gray, gray, gray, clean.getchannel('A')))
        clean.save(run / 'output.png', dpi=(generation_ppi, generation_ppi))
        return run, result, returned.size

    @staticmethod
    def _result(run, result):
        (run / 'result.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
        return result
