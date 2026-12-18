"""Complete post-save metadata after roof rule was mistaken for first art layer.
Never reruns deployment or creates a new page revision/snapshot/model call.
"""
from pathlib import Path
from collections import Counter
import json,hashlib,gzip,re,io,copy
import yaml
import xml.etree.ElementTree as ET
from PIL import Image,ImageChops,ImageDraw
from render import xml,assets
from orchestrator.planning import locked
from orchestrator.asset_storage import atomic
from orchestrator.object_lineage import load_lineage
R=Path.cwd();T='P9W1-closed-tent-author-approved-2026-12-12';A=R/'00_draft/archive'/T;C=R/'cache/codex/P9W1-closed-tent-original-reassurance-2026-12-12'
S='03_composition/foglar/008_009/P9W1-original-wide-closed-tent-native01.png';K=Path(S).stem;P=R/'02_pages/page9.xml';APP=str((A/'approval.json').relative_to(R))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
write=lambda p,d:atomic(p,(json.dumps(d,ensure_ascii=False,indent=2)+'\n').encode())
def rgba(path):return Image.open(path).convert('RGBA')
before=gzip.decompress((A/'page9-before.xml.gz').read_bytes());current=P.read_bytes();doc=xml.parse(current)
art=[n for n in doc.findall('render/layer') if n.get('window')=='P9W1' and n.get('image')==S and n.get('disabled')!='true'];assert len(art)==1;art=art[0]
assert sha(R/S)=='d8b99c7ce21bb4745142fba1f8a057c788628192ff57645d06406ab62e2f276e'
actual=rgba(R/'06_print/page9.png');review=rgba(C/'page9-P9W1-closed-tent-preview.png');assert actual.size==review.size and actual.tobytes()==review.tobytes()
assert actual.crop((66,75,856,820)).tobytes()==rgba(C/'P9W1-original-speech-and-thought-closed-tent-preview.png').tobytes()
snap=rb'<snapshot\b[^>]*?/>|<snapshot\b[^>]*>.*?</snapshot>';assert Counter(m[0] for m in re.finditer(snap,before,re.S))==Counter(m[0] for m in re.finditer(snap,current,re.S))
base=json.loads((A/'baseline.json').read_text());assert all(sha(R/p)==h for p,h in base['pages'].items() if p!='02_pages/page9.xml')
assert all(sha(assets.resolve(R,p))==h for p,h in base['available_render_sources'].items())
with locked(R):
 assert P.read_bytes()==current
 ap=json.loads((A/'approval.json').read_text());oldkey=ap['layer'];newkey=art.get('key');assert oldkey=='P9W1-approved-white-lettering-roof' and newkey=='P9W1-approved-original-wide-closed-tent-whole01'
 ap['layer']=newkey;write(A/'approval.json',ap)
 changed=[]
 def val(n,k):return next(v for key,v in n.value if key.value==k)
 for who in ('daniel','petra','nurse','tent'):
  p=R/'04_objects'/who/(who+'.yaml');raw=p.read_text();data=yaml.safe_load(raw);entry=data['styles']['foglar'][K];assert entry['current_page_use']['layer']==oldkey
  tree=yaml.compose(raw);node=val(val(val(val(val(tree,'styles'),'foglar'),K),'current_page_use'),'layer')
  after=raw[:node.start_mark.index]+newkey+raw[node.end_mark.index:];new=yaml.safe_load(after);expected=copy.deepcopy(data);expected['styles']['foglar'][K]['current_page_use']['layer']=newkey;assert new==expected
  atomic(p,after.encode());changed.append(str(p.relative_to(R)))
 p=R/'04_objects/tent/lineage.xml';raw=p.read_text();recid='P9W1-closed-tent-approved-20261212-approval'
 pattern=r'(<record\b[^>]*\bid="'+re.escape(recid)+r'"[^>]*\bsha256=")[^"]+("[\s>])'
 after,count=re.subn(pattern,lambda m:m[1]+sha(A/'approval.json')+m[2],raw);assert count==1;atomic(p,after.encode())
 checked=load_lineage(R,p);assert not checked['warnings'],checked['warnings']
 reg=json.loads((A/'registration.json').read_text());reg['post_registration_main_layer_correction']=dict(from_layer=oldkey,to_layer=newkey,catalogs=changed,approval_hash_bound_lineage_record=recid);reg['lineage_warnings']=checked['warnings'];reg['status']='PASS';write(A/'registration.json',reg)
 write(A/'activation.json',dict(status='author-approved-active',page_sha256=sha(P),source=S,primary_mode='layers',source_native_byteexact=True,approved_fullpage_RGBA_exact=True,approved_window_RGBA_exact=True,Layers_equals_actual_Composition=True,outside_P9W1_aperture_pixels_exact=True,all_old_frozen_RAW_exact=True,new_snapshots=0,frame_and_both_saveguards='PASS',art_effective_ppi=300/float(art.get('scale')),global_character_canons_changed=False,production_print_approved=False))
 write(A/'activation-metadata-correction.json',dict(reason='Post-save evidence attempted float(None) on first added white roof rule; page and exact approved PNG had already been saved and passed Layers/Composition/frame/guards/source checks. Correct only main-art metadata and complete final evidence without rerunning page deployment.',old_metadata_layer=oldkey,new_metadata_layer=newkey,page_XML_changed_by_correction=False,page_RGBA_changed_by_correction=False,new_model_calls=0,new_snapshots=0,approval_hash_bound_lineage_updated=True,lineage_warnings=[]))
 assert P.read_bytes()==current
print('Completed activation metadata; actual approved artwork/lettering/page PNG unchanged. Four own catalog references now point to real art layer, lineage hash valid/no warnings.')
