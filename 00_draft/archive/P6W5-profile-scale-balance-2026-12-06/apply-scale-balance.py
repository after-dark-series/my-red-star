"""Install the author's requested whole-layer scale correction; no new drawing."""
from pathlib import Path
import copy
import hashlib
import io
import json
import math
import re
import xml.etree.ElementTree as ET

import yaml
from PIL import Image, ImageChops

from render import xml
from render.edit import signature, save_page, validate_page_change, working_placement_fingerprint
from render.quality import asset_node, read_policy
from render.resolution import audit_page
from orchestrator.planning import locked, atomic
from orchestrator.proof_cache import page_proof
from orchestrator.composition_transforms import _serialize, _append_catalogs


ROOT = Path.cwd()
REL = '00_draft/archive/P6W5-profile-scale-balance-2026-12-06'
ARCHIVE = ROOT / REL
PAGE = ROOT / '02_pages/page6.xml'
EXPORT = ROOT / 'exports/P6W5-profile-scale-balance-2026-12-06'
PREVIOUS = '03_composition/foglar/006_007/P6W5-approved-profile-independent-nurse-LOCAL08.png'
OUTPUT = '03_composition/foglar/006_007/P6W5-profile-balanced-Daniel-nurse-LOCAL09.png'
NEWKEY = 'P6W5-profile-balanced-Daniel-nurse-LOCAL09'
RECORD = REL + '/assembly09.json'
TOKEN = 'P6W5-profile-scale-balance-20261206'
FROZEN = rb'<snapshot\b[^>]*?/>|<snapshot\b[^>]*>.*?</snapshot>'


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def encoded(value):
    return (json.dumps(value, ensure_ascii=False, indent=2) + '\n').encode()


def equal(a, b):
    return a.size == b.size and ImageChops.difference(a.convert('RGBA'), b.convert('RGBA')).getbbox(alpha_only=False) is None


def patch(raw, key, *, status=None, layout=None):
    pattern = rb'(?m)^    ' + re.escape(key.encode()) + rb':\n.*?(?=^    [^ \n][^\n]*:\n|^  [^ \n]|\Z)'
    matches = list(re.finditer(pattern, raw, re.S))
    assert len(matches) == 1, (key, len(matches))
    match = matches[0]
    block = match[0]
    if status:
        block, count = re.subn(rb'(?m)^      status: [^\n]+', ('      status: ' + status).encode(), block, count=1)
        assert count == 1
    if layout:
        assert b'      current_layout:' not in block
        block += ''.join('      ' + line + '\n' for line in yaml.safe_dump({'current_layout': layout}, allow_unicode=True, sort_keys=False).splitlines()).encode()
    return raw[:match.start()] + block + raw[match.end():]


with locked(ROOT):
    before = (ARCHIVE / 'before-page6.xml').read_bytes()
    assert PAGE.read_bytes() == before, 'Page changed during review'
    assert not (ROOT / OUTPUT).exists(), 'Output already exists'
    old = xml.parse(before)
    doc = xml.parse((ARCHIVE / 'staged-page6.xml').read_bytes())
    transforms = json.loads((ARCHIVE / 'transforms.json').read_text())
    baseline_image, dpi = page_proof(ROOT, PAGE, before)
    other_pages = {p: sha(p.read_bytes()) for p in (ROOT / '02_pages').rglob('*.xml') if p != PAGE}
    immutable = [ROOT / 'orchestrator/usage.json', ROOT / 'docs/ink-white-base-profile.json']
    immutable += list((ROOT / '00_draft/archive/P6W5-profile-nurse-2026-12-06').rglob('*'))
    immutable += list((ROOT / '00_draft/archive/P6W5-nurse-profile-author-approved-2026-12-06').rglob('*'))
    immutable = {p: sha(p.read_bytes()) for p in immutable if p.is_file()}
    panel = doc.find("windows/window[@id='P6W5']")
    assert panel.get('renderMode') == 'layers'
    views = [n for n in doc.find('render') if n.get('window') == 'P6W5' and n.get('disabled') != 'true' and not n.get('image', '').startswith('04_objects/frames/')]
    assert len(views) == 7
    sources = {n.get('image'): sha((ROOT / n.get('image')).read_bytes()) for n in views if n.get('image')}
    assert len(sources) == 6
    art = copy.deepcopy(doc)
    art.find('render')[:] = copy.deepcopy(views)
    art_image, _ = page_proof(ROOT, PAGE, _serialize(art, before))
    context = art_image.crop((82, 1651, 840, 2364))
    buffer = io.BytesIO()
    context.save(buffer, format='PNG', dpi=(300, 300))
    png = buffer.getvalue()
    digest = sha(png)
    density = [0.705234159779614, 0.705234159779614]
    receipt = {'operation': 'LOCAL native XML assembly after whole Daniel scale -16.36percent and whole nurse scale +20percent',
               'page': '02_pages/page6.xml', 'window': 'P6W5', 'record': RECORD,
               'output': OUTPUT, 'sha256': digest, 'native_size': [758, 713],
               'raster_views': 6, 'unique_native_rasters': 6, 'TTF_operations': 1,
               'actual_model_calls': 0, 'actual_direct_image_uses': 0,
               'native_raster_edits': 0, 'white_base_operations': 0,
               'frame_paper_excluded': True, 'context_samples_per_output_pixel': density,
               'source_hashes': sources, 'views': [ET.tostring(n, encoding='unicode') for n in views],
               'whole_transforms': transforms, 'nurse_mouth_page_unchanged': [476.35, 2063.7],
               'source_appearance_previously_author_approved': True,
               'exact_new_layout_author_reviewed': False, 'production_print_approved': False}
    receipt_bytes = encoded(receipt)
    metadata = _append_catalogs(ROOT, PREVIOUS, OUTPUT, digest, 'P6W5', views,
                                {**receipt, 'encoded': receipt_bytes}, TOKEN)
    current = {'date': '2026-12-06', 'record': RECORD, 'page': '02_pages/page6.xml', 'window': 'P6W5',
               'author_requested_whole_scale_correction': True, 'native_pixels_alpha_unchanged': True,
               'source_appearance_previously_author_approved': True,
               'exact_new_layout_author_reviewed': False, 'global_canon_promoted': False,
               'production_print_approved': False}
    catalog_keys = {p: yaml.safe_load(p.read_bytes()) for p in metadata if p.suffix == '.yaml'}
    assert len(catalog_keys) == 5
    for path in catalog_keys:
        raw = metadata[path]
        raw = patch(raw, Path(PREVIOUS).stem, status='approved-retained-profile-nurse-context')
        raw = patch(raw, NEWKEY, status='active-working-balanced-profile-nurse-context', layout=current)
        source_key = ('P6W5-Daniel15-RIGHT-profile-upperbody-native01-white-LOCAL01' if path.parent.name == 'daniel'
                      else 'P6W5-nurse14-profile-Daniel-flank-independent-native01-white-LOCAL01' if path.parent.name == 'nurse' else None)
        if source_key:
            raw = patch(raw, source_key, layout={**current, 'whole_placement': transforms['after']['P6W5-daniel' if path.parent.name == 'daniel' else 'P6W5-nurse14-review']})
        previous_catalog = catalog_keys[path]
        revised_catalog = yaml.safe_load(raw)
        for name, entry in previous_catalog['styles']['foglar'].items():
            assert revised_catalog['styles']['foglar'][name].get('provenance') == entry.get('provenance')
            assert revised_catalog['styles']['foglar'][name].get('current_use_approval') == entry.get('current_use_approval')
        for k, v in previous_catalog.items():
            if k != 'styles':
                assert revised_catalog[k] == v
        metadata[path] = raw
    metadata_baselines = {p: p.read_bytes() for p in metadata}
    graph_path = ROOT / '04_objects/daniel/lineage.xml'
    old_graph = ET.fromstring(metadata_baselines[graph_path])
    new_graph = ET.fromstring(metadata[graph_path])
    for tag in ('nodes', 'edges', 'evidence'):
        new_items = {n.get('id'): n for n in new_graph.find(tag)}
        assert all(signature(n) == signature(new_items[n.get('id')]) for n in old_graph.find(tag))
    assert len(new_graph.find('edges')) - len(old_graph.find('edges')) == 6
    assert signature(old_graph.find('drawingPolicy')) == signature(new_graph.find('drawingPolicy'))

    render = doc.find('render')
    previous_card = render.find("layer[@key='P6W5-profile-independent-nurse-LOCAL08']")
    card = copy.deepcopy(previous_card)
    card.set('key', NEWKEY)
    card.set('id', NEWKEY)
    card.set('image', OUTPUT)
    card.set('label', 'Kontext — vyrovnané měřítko profilu Daniela a samostatné sestry')
    assert card.get('disabled') == card.get('layersDisabled') == 'true'
    render.insert(list(render).index(previous_card) + 1, card)
    generation = panel.find('generation')
    generation.set('output', '/my-red-star/' + OUTPUT)
    composition = generation.find('composition')
    composition.set('status', 'generated')
    composition.find("selected[@style='foglar']").set('source', '/my-red-star/' + OUTPUT)
    snapshot = ET.SubElement(composition, 'snapshot', source='/my-red-star/' + OUTPUT, sha256=digest)
    snapshot.append(copy.deepcopy(panel.find('geometry')))
    ET.SubElement(snapshot, 'description').text = 'LOCAL whole-layer scale correction of SIX retained native raster views and ONE editable TTF; original alpha/grid unchanged, frame/paper excluded, no MODEL. ' + RECORD
    scene = ET.SubElement(snapshot, 'scene')
    for n in views:
        if n.get('image'):
            ET.SubElement(scene, 'object', id=n.get('key'), type='reference', source='/my-red-star/' + n.get('image'))
    ET.SubElement(snapshot, 'generation', output='/my-red-star/' + OUTPUT)
    doc.find('printQuality').append(asset_node(digest, {'path': OUTPUT, 'output_px': [758, 713],
        'samples_per_output_pixel': density, 'operation': 'observed', 'evidence': RECORD}))
    old_sentence = 'Přesná kresba profilu i nynější sestra v současném umístění jsou autorem přijaté. Schválení se vztahuje na zobrazené použití v P6W5 a nemění globální kánony ani tiskovou připravenost.'
    new_sentence = 'Přesné zdrojové kresby profilu i nynější sestry jsou autorem přijaté. Na následnou připomínku k poměru postav je celý Daniel zmenšen z0.55 na0.46 a celá sestra zvětšená z0.4 na0.48; obě vrstvy jsou posunuté pro navazující dotyk rukavic na pravé paži a boku. Ústa sestry zůstávají na stejném místě u původního ocásku bubliny. Nové vzájemné měřítko je vyžádaná pracovní korekce bez nového schválení globálních kánonů nebo tiskové připravenosti.'
    for n in (panel.find('description'), doc.find('story')):
        assert n.text.count(old_sentence) == 1
        n.text = n.text.replace(old_sentence, new_sentence)
    proposed = _serialize(doc, before)
    retained_frozen = [raw for raw in re.findall(FROZEN, proposed, re.S)
                       if ET.fromstring(raw).get('source') != '/my-red-star/' + OUTPUT]
    assert retained_frozen == re.findall(FROZEN, before, re.S)
    assert len(re.findall(FROZEN, proposed, re.S)) == 89
    for n in old.find('render'):
        changed = render.find("layer[@key='%s']" % n.get('key'))
        if n.get('key') not in transforms['after']:
            assert signature(n) == signature(changed), n.get('key')
        else:
            check = copy.deepcopy(changed)
            for name, value in transforms['before'][n.get('key')].items():
                check.set(name, value)
            assert signature(n) == signature(check)
    for old_window in old.find('windows'):
        if old_window.get('id') != 'P6W5':
            assert signature(old_window) == signature(doc.find("windows/window[@id='%s']" % old_window.get('id')))
    atomic(ROOT / OUTPUT, png)
    atomic(ARCHIVE / 'assembly09.json', receipt_bytes)
    native_approvals = json.loads((ROOT / '00_draft/archive/P6W5-profile-nurse-2026-12-06/working-placement-receipt.json').read_text())['native_working_placements']
    for approval in native_approvals.values():
        approval['reason'] = 'Author requests correcting the relative scale of existing approved character layers in this same working crop. Original background sources/placements and disclosed211.57PPI limit unchanged; no print approval.'
    validate_page_change(ROOT, PAGE, proposed, before=before, working_approvals=native_approvals)
    native_image, _ = page_proof(ROOT, PAGE, proposed)
    assert equal(native_image.crop((66, 1635, 856, 2380)), Image.open(EXPORT / 'scale-balance02.png'))
    difference = ImageChops.difference(baseline_image.convert('RGBA'), native_image.convert('RGBA'))
    difference.paste((0, 0, 0, 0), (66, 1635, 856, 2380))
    assert difference.getbbox(alpha_only=False) is None
    composed = copy.deepcopy(doc)
    for n in composed.findall("render/layer[@window='P6W5']"):
        if not n.get('image', '').startswith('04_objects/frames/'):
            n.set('disabled', 'true')
    composed.find("windows/window[@id='P6W5']").set('renderMode', 'composition')
    flat = composed.find("render/layer[@key='%s']" % NEWKEY)
    flat.set('disabled', 'false')
    composition_approval = {NEWKEY: {'reason': 'Same author-requested working scale correction; honest unchanged background sampling below300 is retained, no print approval.',
        'source_sha256': digest, 'minimum_effective_ppi': 211.5702479338843,
        'fingerprint': working_placement_fingerprint(composed, flat, digest)}}
    composed_bytes = _serialize(composed, before)
    validate_page_change(ROOT, PAGE, composed_bytes, before=before, working_approvals=composition_approval)
    composed_image, _ = page_proof(ROOT, PAGE, composed_bytes)
    assert equal(native_image, composed_image), 'Layers/Composition differ'
    native_audit = audit_page(ROOT, PAGE, documents={PAGE: proposed})
    assert len(native_audit['failures']) == 3 and not native_audit['metadata_failures']
    assert read_policy(doc)['minimum'] == 300 and read_policy(doc)['reserve'] == 600
    atomic(ARCHIVE / 'quality-native.json', encoded(native_audit))

    import render.print as renderer
    renderer_root = renderer.ROOT
    renderer.ROOT = ROOT
    try:
        _, _, objects = xml.page_documents(ROOT, PAGE, {PAGE: proposed})
        paints = {}
        for item in objects:
            if item['node'].get('key') in transforms['after']:
                image = Image.new('RGBA', native_image.size)
                renderer.render_object(image, item['object'])
                paints[item['node'].get('key')] = image.getchannel('A')
        overlap = ImageChops.multiply(*(paints[k].point(lambda x: 255 if x >= 200 else 0) for k in ('P6W5-daniel', 'P6W5-nurse14-review')))
        contact_rois = {'support_fingers': (660, 2083, 704, 2177), 'support_palm': (628, 2161, 685, 2222), 'cloth': (704, 2221, 761, 2315)}
        contact_counts = {k: sum(overlap.crop(box).histogram()[1:]) for k, box in contact_rois.items()}
        assert all(contact_counts.values()), contact_counts
    finally:
        renderer.ROOT = renderer_root
    for path, raw in metadata_baselines.items():
        assert path.read_bytes() == raw
    assert PAGE.read_bytes() == before
    save_page(ROOT, PAGE, proposed, before=before, working_approvals=native_approvals)
    for path, data in metadata.items():
        atomic(path, data)
    native_image.save(ROOT / '06_print/page6.png', dpi=(300, 300))
    native_image.crop((66, 1635, 856, 2380)).save(EXPORT / 'P6W5-scale-corrected.png', dpi=(300, 300))
    atomic(ARCHIVE / 'working-placement-receipt.json', encoded({'native_working_placements': native_approvals, 'composition_working_placement': composition_approval, 'strict_print_pass': False}))
    atomic(ARCHIVE / 'registration.json', encoded({'whole_transforms': transforms, 'contact_ROIs': contact_rois, 'overlap_alpha200plus_pixels': contact_counts, 'mouth_page_unchanged': [476.35, 2063.7], 'source_appearance_approved': True, 'exact_new_layout_author_reviewed': False}))
    for path, digest_before in immutable.items():
        assert sha(path.read_bytes()) == digest_before
    for path, digest_before in other_pages.items():
        assert sha(path.read_bytes()) == digest_before
    assert all(sha((ROOT / name).read_bytes()) == digest_before for name, digest_before in sources.items())
    note = ('CURRENT P6W5 PROFILE SCALE BALANCE ACTIVE LOCAL09 2026-12-06: Author flags Daniel too large/nurse too small. SAME approved native Dprofile/Nwhite pixels-alpha exact, WHOLE D0.55→0.46 at470,1760 (-16.36percent), WHOLE N0.4→0.48 at172.03,1839.06 (+20percent), no partstretch/mirror/headpaste/newMODEL/whitening. Nnative mouth634,468 stayspage476.35,2063.7, originalbubble/TTF/words exact; both ownhandcontacts positivealphaoverlap/manualvisualQA. OriginalBG/curtain/chair/frame/paper/flags/clips/order/W6allOFF and allotherwindows-pages exact; 88oldfrozenRAW exact+ONEnewhonest6raster/1TTF LOCALsnapshot09, Layers=Composition. Bothsourceappearances remainaccepted; prior08review retained, newwholeplacement authorrequestedworking/notyetpixelreviewed/no globalcanon orproductionprintapproval. ExistingBG211.57PPI/strictFAIL3/300-600policy/honest0.705234flatdensity unchanged. FIVEsharedcatalogs andtrueLOCAL6parentgraph edges only, ZEROnewMODEL/inputuses/nativepixeloperations/usagechanges. Evidence' + REL + '/verification-final.json and assembly09.json. SupersedesONLYcurrentrelativeD-Nscale/LOCAL08selection, notsourceapproval/originalcreation/history.\n\n')
    agents = ROOT / 'AGENTS.md'
    atomic(agents, note.encode() + agents.read_bytes())
    plot = ROOT / '00_draft/plot.md'
    plot_note = ('2026-12-06 — OPRAVA VZÁJEMNÉHO MĚŘÍTKA P6W5: Po připomínce, že Daniel je příliš velký a sestra malá, je celá Danielova vrstva zmenšená asi o16procent a celá sestra zvětšená o20procent. Obě původní schválené kresby zůstávají beze změny pixelů a nezávislé; posuny udržují rukavice na pravé paži a boku. Ústa sestry, původní bublina a text zůstávají na místě. Aktuální LOCAL09 je pracovní oprava rozložení; starší schválení zdrojových kreseb zůstává. Evidence: archive/P6W5-profile-scale-balance-2026-12-06/verification-final.json.\n\n')
    atomic(plot, plot_note.encode() + plot.read_bytes())
    readme = ROOT / 'README.md'
    text = readme.read_text()
    old_text = 'Both figures remain separate editable layers; the original dialogue is retained in a new geometric balloon.'
    new_text = 'Both figures remain separate editable layers; their whole-layer scales have been corrected to reduce Daniel by16percent and enlarge the nurse by20percent, retaining hand contact. The original dialogue and balloon remain unchanged.'
    assert text.count(old_text) == 1
    atomic(readme, text.replace(old_text, new_text).encode())
    verification = {'page_before_sha256': sha(before), 'page_after_sha256': sha(proposed),
        'Daniel_scale_before_after': [.55, .46], 'nurse_scale_before_after': [.4, .48],
        'native_source_pixels_alpha_unchanged': True, 'uniform_whole_transforms_only': True,
        'nurse_mouth_page_unchanged': True, 'balloon_editable_words_font_exact': True,
        'both_hand_contacts_overlap_alpha200plus': contact_counts,
        'old_frozen_snapshots_RAW_exact': 88, 'new_LOCAL_snapshots': 1,
        'raster_views': 6, 'TTF_operations': 1, 'Layers_equals_Composition_RGBA': True,
        'outside_W5_frame_RGBA_exact': True, 'all_other_render_nodes_exact': True,
        'other_windows_pages_exact': True, 'W6_fully_OFF': True,
        'old_catalog_provenance_approvals_and_graph_nodes_edges_exact': True,
        'new_MODEL_calls': 0, 'new_model_input_uses': 0, 'native_raster_edits': 0,
        'usage_registry_and_300_600_policy_unchanged': True,
        'working_guard': 'PASS', 'strict_print_pass': False,
        'print_failures_unchanged': native_audit['failures'],
        'source_appearance_approval_retained': True, 'exact_new_layout_author_reviewed': False,
        'production_print_approved': False, 'preview': 'exports/P6W5-profile-scale-balance-2026-12-06/P6W5-scale-corrected.png'}
    atomic(ARCHIVE / 'verification-final.json', encoded(verification))
    print(json.dumps({'status': 'saved', 'output': OUTPUT, 'contacts': contact_counts,
                      'Layers_equals_Composition_RGBA': True, 'new_MODEL_calls': 0}, ensure_ascii=False))
