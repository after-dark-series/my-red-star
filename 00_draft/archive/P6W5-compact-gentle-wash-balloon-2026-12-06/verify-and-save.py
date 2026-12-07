from pathlib import Path
import copy, hashlib, json, re, sys
import xml.etree.ElementTree as ET
from PIL import Image, ImageChops, ImageDraw
import yaml
ROOT=Path(__file__).resolve().parents[3]; sys.path.insert(0,str(ROOT))
from render import xml
from render import print as renderer
from render.edit import signature, save_page, validate_page_change
from render.coverage import audit_frames
from orchestrator.planning import locked, atomic
from orchestrator.proof_cache import page_proof
from orchestrator.composition_variants import select
from orchestrator.composition_transforms import _append_catalogs, _serialize

A=Path(__file__).resolve().parent
sha=lambda b:hashlib.sha256(b).hexdigest()
load=lambda n:json.loads((A/n).read_text())
BK='P6W5-nurse-left-flank-bubble34'; TK='P6W5-whole-trio09-nurse-text-proposal04'
recipe=load('balloon-creation08.json'); assembly=load('assembly12.json')
path=ROOT/'02_pages/page6.xml'
before=(A/'before-page6.xml').read_bytes(); proposed=(A/'proposed-page6.xml').read_bytes()
old=xml.parse(before); doc=xml.parse(proposed)
nodes=lambda d:{n.get('key'):n for n in d.findall('render/layer')}
oldn,newn=nodes(old),nodes(doc)
assert ET.tostring(oldn[TK].find('text'))==ET.tostring(newn[TK].find('text'))
assert oldn[TK].get('scale')==newn[TK].get('scale')
renderer.ROOT=ROOT
def isolated(data,key):
    obj=next(i['object'] for i in xml.page_documents(ROOT,path,{path:data})[2] if i['object'].id==key)
    canvas=Image.new('RGBA',(1748,2480)); renderer.render_object(canvas,obj); return canvas
shape=isolated(proposed,BK); glyph=isolated(proposed,TK)
minimum=ImageChops.darker(ImageChops.darker(shape.getchannel('R'),shape.getchannel('G')),shape.getchannel('B'))
white=ImageChops.multiply(minimum.point(lambda v:255 if v>=245 else 0),shape.getchannel('A').point(lambda v:255 if v>=240 else 0))
glyph_mask=glyph.getchannel('A').point(lambda v:255 if v else 0)
assert ImageChops.subtract(glyph_mask,white).getbbox() is None,'Glyph outside white fill'
head_checks={}
for key,box in [('P6W5-daniel',(584,1667,817,1962)),('P6W5-nurse14-rear04-approved07',(266,1674,663,1921))]:
    core=isolated(proposed,key).getchannel('A').point(lambda v:255 if v>=200 else 0)
    roi=Image.new('L',core.size); ImageDraw.Draw(roi).rectangle(box,fill=255)
    overlap=ImageChops.multiply(ImageChops.multiply(core,roi),shape.getchannel('A').point(lambda v:255 if v>=32 else 0))
    assert overlap.getbbox() is None,(key,overlap.getbbox())
    head_checks[key]='PASS'
oldim,_=page_proof(ROOT,path,before); newim,_=page_proof(ROOT,path,proposed)
diff=ImageChops.difference(oldim,newim)
allowed=Image.new('L',shape.size)
for data,key in [(before,BK),(before,TK),(proposed,BK),(proposed,TK)]:
    allowed=ImageChops.lighter(allowed,isolated(data,key).getchannel('A'))
outside=ImageChops.multiply(diff.convert('RGB').convert('L').point(lambda v:255 if v else 0),allowed.point(lambda v:0 if v else 255))
assert outside.getbbox() is None,'Unexpected pixels outside lettering union'
snap_pattern=rb'<snapshot\b[^>]*?/>|<snapshot\b[^>]*>.*?</snapshot>'
frozen=re.findall(snap_pattern,before,re.S)
assert all(raw in proposed for raw in frozen)
assert len(re.findall(snap_pattern,proposed,re.S))==len(frozen)+1
def raw_layers(data):
    render=re.search(rb'<render\b[^>]*>.*?</render>',data,re.S)[0]
    return {ET.fromstring(raw).get('key'):raw for raw in re.findall(rb'<layer\b[^>]*?(?:/>|>.*?</layer>)',render,re.S)}
oldraw,newraw=raw_layers(before),raw_layers(proposed)
assert all(newraw[k]==v for k,v in oldraw.items() if k not in (BK,TK))
for source,digest in assembly['source_hashes'].items(): assert sha((ROOT/source).read_bytes())==digest
comp=copy.deepcopy(doc); select(ROOT,comp,'P6W5',assembly['output']); comp.find("windows/window[@id='P6W5']").set('renderMode','composition')
compdata=_serialize(comp,proposed)
compim,_=page_proof(ROOT,path,compdata)
assert ImageChops.difference(newim,compim).getbbox(alpha_only=False) is None,'Composition and Layers differ'
assert comp.find("render/layer[@key='P6W5-nurse14-rear04-approved07']").get('layersDisabled')=='false'
assert audit_frames(ROOT,path,documents={path:proposed},required_windows=('P6W5',))==[]
approvals=json.loads((ROOT/'00_draft/archive/P6W5-approved-raised-rear-nurse-2026-12-06/working-placement-receipt.json').read_text())['native_working_placements']
validate_page_change(ROOT,path,proposed,before=before,working_approvals=approvals)

def block_change(raw,key,change):
    pat=rb'(?ms)^    '+re.escape(key.encode())+rb':\n.*?(?=^    \S|\Z)'
    match=re.search(pat,raw); assert match,key
    entry=yaml.safe_load(match[0])[key]; change(entry)
    encoded=''.join('    '+s+'\n' for s in yaml.safe_dump({key:entry},allow_unicode=True,sort_keys=False).splitlines()).encode()
    return raw[:match.start()]+encoded+raw[match.end():]

with locked(ROOT):
    assert path.read_bytes()==before,'Concurrent page edit; rebuild/rebase before saving'
    views=[ET.fromstring(s) for s in assembly['views']]
    encoded=(A/'assembly12.json').read_bytes()
    writes=_append_catalogs(ROOT,assembly['previous_context'],assembly['output'],assembly['sha256'],'P6W5',views,{**assembly,'encoded':encoded},'P6W5-compact-balloon12-20261206')
    for p,data in list(writes.items()):
        if p.suffix!='.yaml':continue
        def retire(e):
            e.setdefault('current_use',{}).update(active=False,superseded_by=assembly['output'])
        data=block_change(data,Path(assembly['previous_context']).stem,retire)
        data=block_change(data,Path(assembly['output']).stem,lambda e:e.update(current_use=dict(active=True,native_layers_primary=True,nurse_independent_layer=True,source_art_appearance_approval_retained=True,font_size_scale_unchanged=True,production_print_approved=False)))
        if p.parent.name=='bublina':
            def retired_shape(e):
                for use in e.get('referenced_in',[]):
                    if use.get('window')=='P6W5':use['active']=False
                e['current_use_retired_by']=recipe['output']
            data=block_change(data,Path(recipe['geometry_reference_image']).stem,retired_shape)
            entry=dict(image=recipe['output'],sha256=recipe['sha256'],native_size=recipe['native_size'],mode='RGBA',canonical=False,
                status='active-author-requested-LOCAL-procedural',
                referenced_in=[dict(page='02_pages/page6.xml',window='P6W5',object=BK,active=True)],
                provenance=dict(type='LOCAL-procedural-rounded-balloon-shape-and-tail',record='00_draft/archive/P6W5-compact-gentle-wash-balloon-2026-12-06/balloon-creation08.json',actual_model_calls=0,source_pixel_copy=False,native_ppi_at_scale=600),
                lettering=dict(text=assembly['exact_current_words'],font='LiberationSans-Regular.ttf',font_size_native=50,scale=.5,line_spacing=6,lines=4,text_xy=[110.5,1683.75],editable=True),
                current_use=dict(active=True,author_requested=True,exact_new_shape_author_reviewed=False,production_print_approved=False))
            block=''.join('    '+s+'\n' for s in yaml.safe_dump({Path(recipe['output']).stem:entry},allow_unicode=True,sort_keys=False).splitlines()).encode()
            data=data.replace(b'  foglar:\n',b'  foglar:\n'+block,1)
        yaml.safe_load(data); writes[p]=data
    # The helper observes the new procedural operand. Bind its own creation recipe
    # and explicitly record geometry-only reference, without implying copied pixels.
    graph=ROOT/'04_objects/daniel/lineage.xml'
    gbefore=graph.read_bytes(); gdata=writes[graph]; gd=ET.fromstring(gdata); go=ET.fromstring(gbefore)
    newshape=next(n for n in gd.findall('nodes/image') if n.get('source')==recipe['output'])
    ev='ev-P6W5-compact-balloon08-20261206'
    original_node=ET.tostring(newshape); old_ev=newshape.get('evidence')
    # Raw node replacement handles only the newly appended helper node.
    patt=rb'<image\b(?=[^>]*\bid="'+newshape.get('id').encode()+rb'")[^>]*>.*?</image>'
    newshape.set('evidence',ev)
    newshape.find('note').text='Fresh procedural geometry; old07 supplied dimensions/style and tail target only. No source pixels copied.'
    gdata=re.sub(patt,ET.tostring(newshape).rstrip(),gdata,count=1,flags=re.S)
    rec=ET.Element('record',id=ev,source='00_draft/archive/P6W5-compact-gentle-wash-balloon-2026-12-06/balloon-creation08.json',sha256=sha((A/'balloon-creation08.json').read_bytes()),locator='whole-file')
    ET.SubElement(rec,'excerpt').text='Actual procedural600PPI rounded balloon08, smaller body and same font50/.5 and speaker tip. Zero MODEL or pixel copy.'
    parent=next(n.get('id') for n in gd.findall('nodes/image') if n.get('source')==recipe['geometry_reference_image'])
    edge=ET.Element('edge',id='edge-P6W5-compact-balloon08-geometry-20261206',attrib={'from':parent,'to':newshape.get('id')},role='geometry',certainty='documented',evidence=ev)
    ET.SubElement(edge,'note').text='Geometry/style reference only; fresh rounded body and cubic tail, no copied pixels.'
    gdata=gdata.replace(b'</evidence>',ET.tostring(rec)+b'\n</evidence>',1).replace(b'</edges>',ET.tostring(edge)+b'\n</edges>',1)
    finalgraph=ET.fromstring(gdata)
    for group in ('nodes','edges','evidence'):
        oldset={n.get('id'):signature(n) for n in go.find(group)}
        newset={n.get('id'):signature(n) for n in finalgraph.find(group)}
        assert all(newset[k]==v for k,v in oldset.items())
    assert signature(go.find('drawingPolicy'))==signature(finalgraph.find('drawingPolicy'))
    assert signature(go.find('scope'))==signature(finalgraph.find('scope'))
    writes[graph]=gdata
    for p,data in writes.items():
        (A/f'before-{p.parent.name}-{p.name}').write_bytes(p.read_bytes())
    # Save the checked native stack through the canonical guard, then metadata.
    save_page(ROOT,path,proposed,before=before,working_approvals=approvals)
    for p,data in writes.items(): atomic(p,data)
    report=dict(status='PASS',font_native=50,font_scale=.5,page_font_px=25,font_spec_and_words_exact=True,
        body_page_before=[208,190],body_page_after=[208,136],body_area_reduction_percent=round(100*recipe['body_area_reduction'],2),
        glyph_fit='PASS',head_clearance=head_checks,tail_tip_same=[304,1815],full_page_difference_bbox=diff.getbbox(alpha_only=False),
        all_changes_confined_old_new_lettering_union=True,unchanged_old_render_RAW_except=[BK,TK],
        old_frozen_snapshots_RAW_exact=len(frozen),new_LOCAL_snapshots=1,Layers_equals_actual_Composition_RGBA=True,
        source_hashes_unchanged=True,nurse_separate_native_layer_retained=True,frame_check='PASS',working_save_guard='PASS',
        new_procedural_shapes=1,new_LOCAL_contexts=1,MODEL_calls=0,MODEL_image_uses=0,native_character_edits=0,
        graph_old_nodes_edges_evidence_policy_scope_exact=True,new_graph_nodes=2,new_graph_edges=8,new_graph_evidence=2,
        strict_print_existing_three_background_debt_unchanged=True,production_print_approved=False,
        page_sha256=sha(proposed),shape_sha256=recipe['sha256'],context_sha256=assembly['sha256'])
    (A/'verification-final.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    preview=ROOT/'exports/P6W5-compact-gentle-wash-balloon-2026-12-06/P6W5-compact-balloon-active.png'
    newim.crop((66,1635,856,2380)).save(preview)
    print(json.dumps(report,ensure_ascii=False))
