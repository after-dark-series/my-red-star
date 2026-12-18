from pathlib import Path
import hashlib,io,json,urllib.request
from PIL import Image
R=Path.cwd();A=R/'00_draft/archive/P9W1-canon-briefs-author-approved-2026-12-13';rows=[]
for url in ('http://127.0.0.1:8770/page/9?format=png&max_size=0','http://127.0.0.1:8770/mac/page/9/window/1'):
 with urllib.request.urlopen(url,timeout=45) as response:
  data=response.read();row=dict(url=url,status=response.status,content_type=response.headers.get('Content-Type'),sha256=hashlib.sha256(data).hexdigest())
  if row['content_type'].startswith('image/'):
   actual=Image.open(io.BytesIO(data)).convert('RGBA');proof=Image.open(R/'06_print/page9.png').convert('RGBA');row['print_RGBA_exact']=actual.size==proof.size and actual.tobytes()==proof.tobytes();assert row['print_RGBA_exact']
   reviewed=Image.open(R/'cache/codex/P9W1-Daniel-pulling-briefs-up-thighs-2026-12-13/P9W1-canon-briefs-original-balloons-preview02.png').convert('RGBA');row['approved_P9W1_window_RGBA_exact']=actual.crop((66,75,856,820)).tobytes()==reviewed.tobytes();assert row['approved_P9W1_window_RGBA_exact']
  rows.append(row)
(A/'http-proof.json').write_text(json.dumps(rows,indent=2)+'\n');print(json.dumps(rows))
