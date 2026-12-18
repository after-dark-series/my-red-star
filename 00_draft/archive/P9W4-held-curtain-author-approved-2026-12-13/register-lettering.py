from pathlib import Path
import copy,json,hashlib,yaml
from PIL import Image
from orchestrator.planning import locked
from orchestrator.asset_storage import atomic
from render import assets
R=Path.cwd();A=R/'00_draft/archive/P9W4-held-curtain-author-approved-2026-12-13';APP=str((A/'approval.json').relative_to(R));W='P9W4'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
with locked(R):
    ap=json.loads((A/'approval.json').read_text());old=__import__('xml.etree.ElementTree',fromlist=['ElementTree']).fromstring(__import__('gzip').decompress((A/'page9-before.xml.gz').read_bytes()));retired={q.get('image') for q in old.findall('render/layer') if q.get('window')==W and q.get('key') in ap['retired_active_layers']};p=R/'04_objects/bublina/bublina.yaml';raw=p.read_text();data=yaml.safe_load(raw);tree=yaml.compose(raw);edits=[];changed=[];added=[]
    def pair(n,k):return next((key,v) for key,v in n.value if key.value==k)
    fog=pair(pair(tree,'styles')[1],'foglar')[1]
    for key,value in data['styles']['foglar'].items():
        if not isinstance(value,dict) or value.get('image') not in retired:continue
        v=copy.deepcopy(value);touch=False
        for ref in v.get('referenced_in',[]):
            if ref.get('window')==W and ref.get('active') is not False:ref.update(active=False,role='retained-historical-lettering');touch=True
        if touch:
            kn,vn=pair(fog,key);a=raw.rfind('\n',0,kn.start_mark.index)+1;b=raw.rfind('\n',0,vn.end_mark.index)+1
            edits.append((a,b,''.join('    '+l+'\n' for l in yaml.safe_dump({key:v},allow_unicode=True,sort_keys=False,width=100).splitlines())));changed.append(key)
    for item in ap['published']:
        source=item['canonical']
        if not source.startswith('04_objects/bublina/'):continue
        key=Path(source).stem;assert key not in data['styles']['foglar'];file=assets.resolve(R,source);im=Image.open(file)
        entry=dict(image=source,sha256=sha(file),native_size=list(im.size),content='shape-only-speech-bodies' if 'body' in key else 'two-mouth-tail-only-native',generated=False,canonical=False,status='active-author-approved-lettering',referenced_in=[dict(page='02_pages/page9.xml',window=W,active=True,role='active-render-layer')],provenance=dict(type='direct-native-600PPI-geometric-rasterization',record='00_draft/archive/P9W4-relaxed-outside-sack-at-feet-2026-12-12/'+('placement.json' if 'spike-body' in key else 'placement-correction03.json' if 'body' in key else 'placement-correction05.json'),original_cache_source=item['source'],imagegen_used=False,text_in_png=False,native_png_unchanged=True,activation_model_calls=0),author_approval=dict(status='approved-for-current-window-use',record=APP,window=W,global_canon_promoted=False,production_print_approved=False),review=dict(active_in_pages=True,effective_ppi=600,production_print_approved=False))
        at=raw.rfind('\n',0,fog.end_mark.index)+1;edits.append((at,at,''.join('    '+l+'\n' for l in yaml.safe_dump({key:entry},allow_unicode=True,sort_keys=False,width=100).splitlines())));added.append(key)
    after=raw
    for a,b,v in sorted(edits,key=lambda x:(x[0],x[1]),reverse=True):after=after[:a]+v+after[b:]
    out=yaml.safe_load(after);assert {k:v for k,v in data.items() if k!='styles'}=={k:v for k,v in out.items() if k!='styles'}
    for st,entries in data['styles'].items():
        if not isinstance(entries,dict):assert out['styles'][st]==entries;continue
        for key,v in entries.items():
            if key not in changed:assert out['styles'][st][key]==v
            else:assert out['styles'][st][key]['provenance']==v['provenance']
    atomic(p,after.encode());record=dict(new_lettering_catalog_entries=added,retired_lettering_usage_flags=changed,actual_new_model_calls=0,all_global_fields_and_prior_creation_provenance_exact=True)
    atomic(A/'lettering-registration.json',(json.dumps(record,ensure_ascii=False,indent=2)+'\n').encode());print(json.dumps(record,ensure_ascii=False))
