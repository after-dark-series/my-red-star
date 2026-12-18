"""Text-only planning: validate model XML, merge narrowly, and skip completed work."""
from __future__ import annotations
import argparse
import copy
from contextlib import contextmanager
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import tempfile
import uuid
import xml.etree.ElementTree as ET
import yaml

from render import xml
from . import images as gen
from .openai_usage import request as openai_request
from . import layout

ROOT = Path(__file__).resolve().parents[1]
DONE = {'generated', 'approved'}


class ResourceConflict(ValueError):
    def __init__(self, code, message, pages=()):
        super().__init__(message)
        self.code = code
        self.pages = list(pages)


def chapter_members(pages, source, chapter):
    """Exact source metadata, with conservative detection of legacy prose copies.

    Text matches detect existing work, not a complete reconstructed chapter split.
    Never infer completion or rewrite provenance from these matches.
    """
    normalized = ' '.join(chapter.split())
    result = {}
    for number, (_, page) in pages.items():
        story = page.find('story')
        if story.get('source') == source:
            result[number] = 'source'
        elif not story.get('source'):
            text = ' '.join((story.text or '').split())
            if text and f' {text} ' in f' {normalized} ':
                result[number] = 'text'
    return result


def check_creation(kind, root, env):
    """Create-only application contract, checked again under the planning lock."""
    if flag(env, 'ORCHESTRATOR_FORCE'):
        raise ValueError('Create-only operace nepovoluje force.')
    if kind == 'windows':
        number = page_number(env['ORCHESTRATOR_PAGE'])
        path = xml.confined(root, f'02_pages/page{number}.xml')
        if not path.is_file():
            raise FileNotFoundError(f'Chybí stránka {number}.')
        page = xml.read(path)
        if len(page.find('windows')) or len(page.find('render')):
            raise ResourceConflict('page_windows_exist',
                                   f'Stránka {number} už obsahuje okna nebo render vrstvy.', [number])
        return
    chapter = chapter_path(root, env['ORCHESTRATOR_CHAPTER'])
    source = chapter.relative_to(root).as_posix()
    pages = read_pages(root)
    owned = chapter_members(pages, source, chapter.read_text())
    if owned:
        raise ResourceConflict('chapter_pages_exist', 'Kapitola už má vytvořené stránky.', sorted(owned))
    start = env.get('ORCHESTRATOR_START_PAGE', 'auto')
    if start != 'auto':
        start = positive(start, 'ORCHESTRATOR_START_PAGE')
        count = positive(env.get('ORCHESTRATOR_PAGE_COUNT', '1'), 'ORCHESTRATOR_PAGE_COUNT')
        collisions = [n for n, (_, page) in pages.items()
                      if n < start + count and int(page.get('throughPage', n)) >= start]
        if collisions:
            raise ResourceConflict('page_range_exists', 'Požadovaný rozsah stránek už existuje.', sorted(collisions))


def digest(value):
    return hashlib.sha256(value.encode() if isinstance(value, str) else value).hexdigest()


def flag(env, key):
    value = env.get(key, 'false').strip().lower()
    if value not in ('true', 'false'): raise ValueError(f'{key} must be true or false')
    return value == 'true'


def positive(value, name):
    if not re.fullmatch(r'[1-9][0-9]*', str(value)): raise ValueError(f'{name} must be a positive integer')
    return int(value)


def page_number(value):
    return positive(re.sub(r'^page|\.xml$', '', value), 'ORCHESTRATOR_PAGE')


def chapter_path(root, value):
    if re.fullmatch(r'[1-9][0-9]*', value): value = f'chapter{value}.md'
    if '/' not in value: value = '01_chapters/' + value
    path = xml.confined(root, value)
    if path.parent != root/'01_chapters' or not re.fullmatch(r'chapter[1-9][0-9]*\.md', path.name):
        raise ValueError('ORCHESTRATOR_CHAPTER must name 01_chapters/chapterN.md')
    if not path.is_file(): raise ValueError(f'Missing chapter: {path}')
    return path


def read_pages(root):
    pages = {}
    for path in sorted((root/'02_pages').glob('page*.xml')):
        page = xml.read(path); xml.page_documents(root, path)
        if path.stem != page.get('id'): raise ValueError(f'Page filename/id mismatch: {path}')
        first = int(page.get('id')[4:]); last = int(page.get('throughPage', first))
        if any(set(range(first, last+1)) & set(range(n, int(p.get('throughPage', n))+1)) for n, (_, p) in pages.items()):
            raise ValueError('Existing page ranges overlap')
        pages[first] = (path, page)
    return pages


def snapshot(root):
    paths = [*(root/'02_pages').glob('page*.xml'), *(root/'01_chapters').glob('chapter*.md'),
             *(root/'04_objects').glob('*/*.yaml')]
    return {p: p.read_bytes() for p in paths}


def atomic(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(prefix='.planning-', dir=path.parent)
    try:
        with os.fdopen(fd, 'wb') as stream: stream.write(data)
        os.replace(name, path)
    finally:
        if os.path.exists(name): os.unlink(name)


def install(root, changes, before, audit):
    if snapshot(root) != before: raise ValueError('Inputs changed during planning; nothing written. Run again.')
    for path, data in changes.items():
        if data is not None:
            xml.page_documents(root, path, {path: data})
            from render.edit import validate_page_change
            validate_page_change(root,path,data,before=before.get(path))
        if path.exists(): atomic(audit/'before'/path.name, path.read_bytes())
        if data is not None: atomic(audit/'proposed'/path.name, data)
    written = []
    try:
        for path, data in changes.items():
            # Check immediately before each write as well as the full snapshot above.
            if (path.read_bytes() if path.exists() else None) != before.get(path):
                raise ValueError(f'Concurrent page edit: {path}')
            if data is None: path.unlink()
            else: atomic(path, data)
            written.append(path)
    except Exception:
        for path in reversed(written):
            if path in before: atomic(path, before[path])
            else: path.unlink(missing_ok=True)
        raise


@contextmanager
def locked(root):
    from render.cache import lock_path
    path = lock_path(root, 'planning.lock')
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('a') as stream:
        try: fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise ResourceConflict('planning_busy', 'Another planning command is running') from None
        try: yield
        finally: fcntl.flock(stream, fcntl.LOCK_UN)


def ask(root, kind, context, env, audit, client_factory=None):
    instructions = (ROOT/f'orchestrator/prompts/{kind}.md').read_text()
    request = {'model': env.get('ORCHESTRATOR_MODEL', '').strip(), 'instructions': instructions,
               'input': json.dumps(context, ensure_ascii=False), 'store': False,
               'max_output_tokens': positive(env.get('ORCHESTRATOR_MAX_OUTPUT_TOKENS', '24000'), 'ORCHESTRATOR_MAX_OUTPUT_TOKENS')}
    atomic(audit/'request.json', (json.dumps(request, ensure_ascii=False, indent=2)+'\n').encode())
    if flag(env, 'ORCHESTRATOR_DRY_RUN'): return None
    if not request['model']: raise ValueError('Set ORCHESTRATOR_MODEL to an OpenAI text model; no request sent')
    key = env.get('OPENAI_API_KEY', '').strip()
    if not key: raise ValueError('OPENAI_API_KEY is missing; no request sent')
    if client_factory is None:
        from openai import OpenAI
        client_factory = OpenAI
    # One deliberate attempt. Failed/invalid output never completes a stage.
    client = client_factory(api_key=key, max_retries=0, timeout=180)
    try: response = openai_request(root, client.responses.create, **request)
    except Exception as exc:
        raise ValueError(f'OpenAI request failed ({type(exc).__name__}); XML unchanged, no automatic retry') from exc
    finally: client.close()
    if hasattr(response, 'model_dump_json'):
        atomic(audit/'response.json', response.model_dump_json(indent=2).encode())
    if response.status != 'completed': raise ValueError('Model response incomplete; page XML unchanged')
    if any(getattr(c, 'type', '') == 'refusal' for item in response.output for c in getattr(item, 'content', [])):
        raise ValueError('Model refused the request; page XML unchanged')
    raw = response.output_text
    atomic(audit/'response.xml', raw.encode())
    if not raw.strip(): raise ValueError('Model returned no XML')
    return xml.parse(raw)


def empty_template(page):
    return (not (page.find('story').text or '').strip() and not len(page.find('render'))
            and all(w.find('scene/object') is None and not any((i.text or '').strip()
                for i in w.findall('generation/composition/instruction')) for w in page.find('windows')))


def split_complete(pages, source, chapter, start, count):
    related = [(n, p) for n, (_, p) in sorted(pages.items()) if p.find('story').get('source') == source]
    if not related: return False
    stories = [p.find('story') for _, p in related]
    first = stories[0]
    expected = int(first.get('parts', '0'))
    if not (expected == len(stories) and (count is None or count == expected)
            and first.get('startPage') == str(start) and related[0][0] == start): return False
    if len({s.get('batch') for s in stories}) != 1 or not first.get('batch'): return False
    next_number = start
    for part, ((n, page), story) in enumerate(zip(related, stories), 1):
        if (n != next_number or story.get('status') not in DONE or story.get('sourceHash') != digest(chapter)
                or story.get('part') != str(part) or story.get('parts') != str(expected)
                or story.get('startPage') != str(start)): return False
        next_number = int(page.get('throughPage', n)) + 1
    return '\n'.join(s.text or '' for s in stories).split() == chapter.split()


def plan_pages(root, env, audit, client_factory, *, create_only=False):
    source = chapter_path(root, env.get('ORCHESTRATOR_CHAPTER', ''))
    chapter = source.read_text(); name = source.relative_to(root).as_posix()
    if not chapter.strip(): raise ValueError('Chapter is empty')
    pages = read_pages(root)
    start_value = env.get('ORCHESTRATOR_START_PAGE', '1')
    if start_value == 'auto':
        owned = [n for n, (_, page) in pages.items() if page.find('story').get('source') == name]
        start_value = min(owned) if owned else max(
            (int(page.get('throughPage', n)) for n, (_, page) in pages.items()), default=0) + 1
    start = positive(start_value, 'ORCHESTRATOR_START_PAGE')
    count = positive(env['ORCHESTRATOR_PAGE_COUNT'], 'ORCHESTRATOR_PAGE_COUNT') if env.get('ORCHESTRATOR_PAGE_COUNT') else None
    if count is not None and count > 100: raise ValueError('At most 100 page documents per chapter run')
    before = snapshot(root); force = flag(env, 'ORCHESTRATOR_FORCE')
    if split_complete(pages, name, chapter, start, count) and not force:
        return {'status':'skipped', 'reason':'chapter stories already complete', 'changed':[]}
    related = {n: item for n, item in pages.items() if item[1].find('story').get('source') == name}
    if related and not force: raise ValueError('Chapter split is stale or partial. Use ORCHESTRATOR_FORCE=true to replan text-only pages.')
    if force and any(len(p.find('windows')) or len(p.find('render')) for _, p in related.values()):
        raise ValueError('Cannot repartition a chapter with existing windows/render layers; preserve downstream work')
    templates = {} if create_only else {n:item for n,item in pages.items() if empty_template(item[1])}
    occupied = {i for n, (_, p) in pages.items() if n not in related and n not in templates for i in range(n, int(p.get('throughPage', n))+1)}
    if start in occupied: raise ValueError(f'Page {start} already belongs to existing work; choose ORCHESTRATOR_START_PAGE')
    if count and set(range(start, start+count)) & occupied: raise ValueError('Requested page range collides with existing pages')
    context = {'chapter': chapter, 'source':name, 'startPage':start, 'pageCount':count,
               'reservedPages':sorted(occupied), 'existingTemplates':{str(n):p.attrib for n,(_,p) in templates.items()},
               'neighborStories':{str(n):p.find('story').text for n, (_, p) in pages.items() if n in (start-1,start-2)}}
    response = ask(root, 'pages', context, env, audit, client_factory)
    if response is None: return {'status':'dry-run', 'changed':[]}
    if response.tag != 'pages': raise ValueError('Expected <pages>')
    xml.check(response, [], ['page'])
    if not 1 <= len(response) <= 100 or (count and len(response) != count): raise ValueError('Wrong page count')
    documents = {}; stories = []; next_number = start; batch = uuid.uuid4().hex
    for index, item in enumerate(response, 1):
        xml.check(item, ['number','throughPage'], ['story'])
        n = positive(item.get('number'), 'page number'); last = positive(item.get('throughPage', str(n)), 'throughPage')
        if n != next_number or last not in (n, n+1) or (last != n and n % 2): raise ValueError('Invalid page/spread sequence')
        if set(range(n,last+1)) & occupied: raise ValueError('Model page range collides with existing work')
        story = xml.unique(item, 'story')
        if story is None: raise ValueError('Missing page story')
        xml.check(story)
        if not (story.text or '').strip(): raise ValueError('Empty page story')
        stories.append(story.text)
        page = ET.Element('page', id=f'page{n}', version='2', width=str(layout.A5_WIDTH * (2 if last != n else 1)), height=str(layout.A5_HEIGHT), dpi=str(layout.DPI), status='planned')
        if last != n: page.set('throughPage',str(last))
        ET.SubElement(page, 'story', format='markdown', status='generated', source=name, sourceHash=digest(chapter),
                      batch=batch, part=str(index), parts=str(len(response)), startPage=str(start)).text = story.text
        ET.SubElement(page, 'windows', status='planned'); ET.SubElement(page, 'render')
        if n in templates or n in related:
            existing = copy.deepcopy(pages[n][1])
            if int(existing.get('throughPage',n)) != last: raise ValueError('Model changed an existing page range')
            new_story = page.find('story'); old_story = existing.find('story')
            index = list(existing).index(old_story); existing.remove(old_story); existing.insert(index,new_story)
            page = existing
        if any(n < t <= last for t in templates): raise ValueError('Model spread consumes another template')
        path = root/f'02_pages/page{n}.xml'; documents[path] = xml.serialize(page).encode()
        next_number = last + 1
    if '\n'.join(stories).split() != chapter.split(): raise ValueError('Model changed, omitted or duplicated chapter text')
    for path, _ in related.values():
        if path not in documents: documents[path] = None
    install(root, documents, before, audit)
    return {'status':'generated', 'changed':[str(p.relative_to(root)) for p in documents]}


def library(root):
    assets = {}; frames = {}
    for path in sorted((root/'04_objects').glob('*/*.yaml')):
        data = yaml.safe_load(path.read_text()) or {}
        for style, entries in data.get('styles', {}).items():
            for identifier, entry in entries.items():
                image = entry.get('image')
                if not image or not xml.confined(root, image).is_file(): continue
                record = {k:entry[k] for k in ('image','description','native_size','insets','clip_polygon','resizing') if k in entry}
                record.update(subject=path.parent.name, style=style, id=identifier)
                assets[image] = record
                if path.parent.name == 'frames': frames[image] = record
    return assets, frames


def frame_aperture(root, layer, catalog, width, height):
    xml.check(layer, ['key','id','window','image','x','y','scale','anchor'], ['nineSlice','creation'])
    if layer.get('anchor', 'top_left') != 'top_left': raise ValueError('Planned frames must use top_left')
    xml.layer_object(layer)
    item = catalog.get(layer.get('image'))
    if item is None: raise ValueError('Unknown frame PNG')
    x,y = [xml.number(layer.get(k,'0')) for k in ('x','y')]
    scale = xml.number(layer.get('scale','1'))
    w,h = item['native_size']; borders = item['insets']; polygon = item.get('clip_polygon')
    nine = xml.unique(layer, 'nineSlice')
    if nine is not None:
        if item.get('resizing') != 'nine-slice' or scale != 1 or polygon: raise ValueError('Frame cannot use this nine-slice transform')
        if [xml.number(nine.get(k)) for k in ('left','top','right','bottom')] != borders: raise ValueError('Frame insets changed')
        w,h = [xml.number(nine.get(k)) for k in ('width','height')]
    else:
        w,h = w*scale,h*scale; borders = [v*scale for v in borders]
    if min(x,y)<0 or min(w,h)<=0 or x+w>width or y+h>height: raise ValueError('Frame outside page')
    l,t,r,b = borders; clip = [x+l,y+t,x+w-r,y+h-b]
    if clip[0]>=clip[2] or clip[1]>=clip[3]: raise ValueError('Empty frame aperture')
    poly = [[x+px*scale,y+py*scale] for px,py in polygon] if polygon else None
    return clip,poly,(x,y,x+w,y+h)


def validate_plan(root, page, frames, assets, path):
    manifests = xml.manifest_document(page)
    if not 1 <= len(manifests) <= 30: raise ValueError('Plan needs 1–30 windows')
    number = int(page.get('id')[4:]); expected = [f'P{number}W{i}' for i in range(1,len(manifests)+1)]
    if list(manifests) != expected: raise ValueError('Window IDs must be consecutive in story order')
    frame_nodes = list(page.find('render'))
    if len(frame_nodes) != len(manifests) or {f.get('window') for f in frame_nodes} != set(expected):
        raise ValueError('Exactly one independent frame is required per window')
    clips = {}; boxes = []; outputs = set(); sources = set()
    for layer in frame_nodes:
        clip,poly,box = frame_aperture(root,layer,frames,int(page.get('width')),int(page.get('height')))
        # New auto-layouts use separated frame bounding boxes; intentional crossings remain manual.
        if any(min(box[2],other[2])>max(box[0],other[0]) and min(box[3],other[3])>max(box[1],other[1]) for other in boxes):
            raise ValueError('Frame rectangles overlap')
        boxes.append(box); clips[layer.get('window')] = (clip,poly)
    layout.validate(page, boxes)
    old_root = gen.ROOT; gen.ROOT = root
    try:
        for identifier, raw in manifests.items():
            entry = gen.validate_entry(path, identifier, raw)
            if 'Description' not in raw:
                gen.validate_decomposition(identifier, raw)
                if not raw.get('Camera') or not raw['Camera'].get('View'): raise ValueError('Every planned window needs a camera view')
            clip,poly = clips[identifier]
            if list(entry.clip) != clip or entry.clip_polygon != poly: raise ValueError('Scene clip does not match the frame aperture')
            if list(entry.position) != clip[:2] or [entry.width,entry.height] != [clip[2]-clip[0],clip[3]-clip[1]]:
                raise ValueError('Scene canvas must match the frame aperture')
            spread = '001' if number==1 else f'{number-number%2:03d}_{number-number%2+1:03d}'
            from .creation_inputs import enabled
            from render.creation import read as read_creation
            planned_style='foglar' if enabled(root) else 'storyboard'
            if enabled(root) and read_creation(page.find(f"windows/window[@id='{identifier}']")) is None:
                raise ValueError('Nový plán vyžaduje draft a storyboard každého okna.')
            if entry.output_path != root/f'03_composition/{planned_style}/{spread}/{identifier}.png': raise ValueError('Composition output does not belong to this window')
            for obj in raw['Objects']:
                if 'Description' not in raw and not obj.get('Description'): raise ValueError('Scene objects need descriptions')
                if obj.get('Source'):
                    source = obj['Source'].removeprefix('/my-red-star/')
                    if source not in assets or source in frames: raise ValueError('Scene source is not a cataloged subject PNG')
                    sources.add(root/source)
            for dest in [entry.output_path, *[gen.resolve_project_path(l['Output'],'layer output') for l in raw.get('Decomposition',{}).get('Layers',[])]]:
                if dest in outputs: raise ValueError('Output collision across windows')
                outputs.add(dest)
            window = page.find(f"./windows/window[@id='{identifier}']")
            for tag in ('composition','decomposition'):
                group = window.find(f'generation/{tag}')
                if group is not None: group.set('status','planned')
    finally: gen.ROOT = old_root
    if outputs & sources: raise ValueError('An output overwrites a source reference')
    # Include outputs belonging to other page documents, even when not yet generated.
    for other in (root/'02_pages').glob('page*.xml'):
        if other == path: continue
        for raw in xml.manifest_document(xml.read(other)).values():
            references = [raw.get('Output'), *[l.get('Output') for l in raw.get('Decomposition',{}).get('Layers',[])]]
            for reference in references:
                if reference and xml.confined(root,reference.removeprefix('/my-red-star/')) in outputs:
                    raise ValueError('Output collides with another page plan')
    xml.page_documents(root,path,{path:xml.serialize(page)})
    return clips


def validate_existing(root, path, page):
    old_root = gen.ROOT; gen.ROOT = root
    try:
        manifests = xml.manifest_document(page)
        if not manifests: raise ValueError('No windows')
        for identifier, raw in manifests.items(): gen.validate_entry(path, identifier, raw)
    except (ValueError, gen.AppError) as exc:
        raise ValueError('Existing windows are partial; explicitly replan with ORCHESTRATOR_FORCE=true') from exc
    finally: gen.ROOT = old_root


def lowercase_scene_ids(windows):
    """Normalize only newly generated scene identities and their structured references."""
    for window in windows.findall('window'):
        objects = window.findall('scene/object')
        mapping = {}
        used = set()
        for obj in objects:
            old = obj.get('id', '')
            new = old.lower()
            if not re.fullmatch(r'[a-z][a-z0-9-]*', new):
                raise ValueError(f'{window.get("id")}: object ID must be a lowercase catalog-style slug: {old!r}')
            if new in used:
                raise ValueError(f'{window.get("id")}: object IDs collide after lowercasing: {new}')
            mapping[old] = new
            used.add(new)
        for obj in objects:
            obj.set('id', mapping[obj.get('id')])
            for node in [*obj.findall('gaze'), *obj.findall('contacts/contact')]:
                target = node.get('target')
                if target in mapping:
                    node.set('target', mapping[target])
        for member in window.findall('generation/decomposition/layer/member'):
            target = member.get('ref')
            if target in mapping:
                member.set('ref', mapping[target])


def plan_windows(root, env, audit, client_factory):
    n = page_number(env.get('ORCHESTRATOR_PAGE',''))
    pages = read_pages(root)
    if n not in pages: raise ValueError(f'Missing 02_pages/page{n}.xml')
    path, original = pages[n]; before = snapshot(root)
    story = original.find('story').text or ''
    if not story.strip(): raise ValueError('Page story is empty; run make pages first')
    group = original.find('windows'); source_hash = digest(story)
    force = flag(env,'ORCHESTRATOR_FORCE')
    meaningful = any(w.find('scene/object') is not None or any((i.text or '').strip() for i in w.findall('generation/composition/instruction')) for w in group)
    if not force and group.get('status') in DONE:
        if group.get('sourceHash') != source_hash or not meaningful: raise ValueError('Window plan is stale or empty; explicitly replan with ORCHESTRATOR_FORCE=true')
        validate_existing(root, path, original)
        return {'status':'skipped','reason':'windows already complete','changed':[]}
    if meaningful and not force:
        # Adopt complete older plans without calling the model. Partial plans need an
        # explicit replan rather than being mistaken for finished work.
        validate_existing(root, path, original)
        if flag(env, 'ORCHESTRATOR_DRY_RUN'):
            return {'status':'dry-run', 'reason':'would mark existing complete windows generated without API', 'changed':[]}
        group.attrib.update(status='generated', sourceHash=source_hash)
        install(root,{path:xml.serialize(original).encode()},before,audit)
        return {'status':'skipped','reason':'existing complete windows registered without API', 'changed':[str(path.relative_to(root))]}
    if len(original.find('render')):
        if not force: raise ValueError('Page already has render layers; explicitly replan a text-only layout')
        if any(l.get('description')!='true' and not l.get('image','').startswith('04_objects/frames/') for l in original.find('render')):
            raise ValueError('Cannot replace a layout with placed artwork; edit the existing XML explicitly')
    assets,frames = library(root)
    if not frames: raise ValueError('No frame catalog assets available')
    context = {'page':original.attrib,'story':story,'assets':list(assets.values()),
               'layoutPolicy':layout.policy() if layout.applies(original) else None,
               'neighborStories':{str(i):p.find('story').text for i,(_,p) in pages.items() if i in (n-1,n+1)},
               'creationPolicy':__import__('orchestrator.creation_inputs',fromlist=['policy']).policy(root),
               'xmlFormat':(ROOT/'docs/xml-format.md').read_text(), 'attributes':(ROOT/'docs/xml-attributes.md').read_text()}
    response = ask(root,'windows',context,env,audit,client_factory)
    if response is None: return {'status':'dry-run','changed':[]}
    if response.tag != 'plan': raise ValueError('Expected <plan>')
    xml.check(response,[],['windows','render'])
    new_windows = xml.unique(response,'windows'); new_render = xml.unique(response,'render')
    if new_windows is None or new_render is None: raise ValueError('Plan needs windows and render')
    xml.check(new_windows,[],['window']); xml.check(new_render,[],['layer'])
    if new_windows.find('.//snapshot') is not None:
        raise ValueError('Snapshot kompozice zapisuje aplikace až po generování PNG, nikoli plánovací model.')
    lowercase_scene_ids(new_windows)
    page = copy.deepcopy(original)
    for tag,new in [('windows',new_windows),('render',new_render)]:
        old=page.find(tag); index=list(page).index(old);page.remove(old);page.insert(index,copy.deepcopy(new))
    clips = validate_plan(root,page,frames,assets,path)
    for identifier,(clip,poly) in reversed(list(clips.items())):
        layer = ET.Element('layer',key=identifier+'-description',window=identifier,id=identifier+'-composition',description='true')
        ET.SubElement(layer,'clip',dict(zip(('x0','y0','x1','y1'),map(str,clip))))
        from .creation_inputs import enabled
        if enabled(root):
            from render.creation import read as read_creation,write as write_creation
            value=copy.deepcopy(read_creation(page.find(f"windows/window[@id='{identifier}']")))
            value['kind']='layout'
            for e in value['storyboard']['entities']:e['kind']='layout'
            write_creation(layer,value)
        if poly:
            group_poly=ET.SubElement(layer,'clipPolygon')
            for x,y in poly:ET.SubElement(group_poly,'point',x=str(x),y=str(y))
        page.find('render').insert(0,layer)
    page.find('windows').attrib.update(status='generated', sourceHash=source_hash)
    changes={path:xml.serialize(page).encode()}
    install(root,changes,before,audit)
    return {'status':'generated','changed':[str(path.relative_to(root))]}


def run(kind, root=ROOT, env=None, client_factory=None, *, create_only=False):
    root=Path(root).resolve(); env=dict(os.environ if env is None else env)
    if kind not in ('pages','windows'): raise ValueError('Unknown planning stage')
    with locked(root):
        if create_only:
            check_creation(kind, root, env)
        audit_parent = root/'cache/orchestrator'
        audit_parent.mkdir(parents=True, exist_ok=True)
        audit=Path(tempfile.mkdtemp(prefix=kind+'-',dir=audit_parent))
        try:
            if kind == 'pages':
                result = plan_pages(root, env, audit, client_factory, create_only=create_only)
            else:
                result = plan_windows(root, env, audit, client_factory)
            result['audit']=str(audit.relative_to(root))
            atomic(audit/'result.json',(json.dumps(result,indent=2)+'\n').encode())
            return result
        except Exception as exc:
            atomic(audit/'result.json',json.dumps({'status':'failed','error':type(exc).__name__}).encode())
            raise


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('stage',choices=['pages','windows'])
    args=parser.parse_args(argv)
    try: print(json.dumps(run(args.stage),ensure_ascii=False,indent=2))
    except (ValueError, OSError, ET.ParseError, KeyError, TypeError, gen.AppError) as exc:
        parser.exit(1,f'ERROR: {exc}\n')


if __name__=='__main__': main()
