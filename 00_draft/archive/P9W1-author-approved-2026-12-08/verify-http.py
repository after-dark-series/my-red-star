"""Read only the existing local comic server and record exact PNG equality."""
from pathlib import Path
import hashlib,io,json,urllib.request
from PIL import Image,ImageChops
R=Path.cwd();A=R/'00_draft/archive/P9W1-author-approved-2026-12-08'
page=R/'02_pages/page9.xml';digest=hashlib.sha256(page.read_bytes()).hexdigest()
active=Image.open(R/'06_print/page9.png').convert('RGBA');http=[]
for path in ('/mac/page/9/window/1','/iphone/page/9/window/1','/mac/page/9/window/1/layers?style=foglar','/mac/page/9/window/1/composition?style=foglar','/page/9?format=png&max_size=0'):
 with urllib.request.urlopen('http://127.0.0.1:8770'+path,timeout=20) as response:
  data=response.read();item=dict(path=path,status=response.status,bytes=len(data));assert response.status==200
  if path.startswith('/page/'):
   assert ImageChops.difference(active,Image.open(io.BytesIO(data)).convert('RGBA')).getbbox(alpha_only=False) is None
   item['full_RGBA_exact']=True
  http.append(item)
with urllib.request.urlopen('http://my-red-star.localhost/mac/page/9/window/1',timeout=20) as response:
 assert response.status==200;http.append(dict(url=response.url,status=response.status))
assert hashlib.sha256(page.read_bytes()).hexdigest()==digest
(A/'http-proof.json').write_text(json.dumps(dict(page_sha256=digest,HTTP=http),ensure_ascii=False,indent=2)+'\n')
print('ALL_LOCAL_HTTP200_AND_FULL_RGBA_EXACT')
