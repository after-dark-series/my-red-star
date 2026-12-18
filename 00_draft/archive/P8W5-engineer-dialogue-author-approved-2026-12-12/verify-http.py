from pathlib import Path
import hashlib,io,json,urllib.request
from PIL import Image
root=Path.cwd();archive=root/'00_draft/archive/P8W5-engineer-dialogue-author-approved-2026-12-12';results=[]
for url in ('http://127.0.0.1:8770/page/8?format=png&max_size=0','http://127.0.0.1:8770/mac/page/8/window/5'):
    with urllib.request.urlopen(url,timeout=30) as response:
        data=response.read();record=dict(url=url,status=response.status,content_type=response.headers.get('Content-Type'),sha256=hashlib.sha256(data).hexdigest())
        if record['content_type'].startswith('image/'):
            actual=Image.open(io.BytesIO(data)).convert('RGBA');printed=Image.open(root/'06_print/page8.png').convert('RGBA')
            record['print_RGBA_exact']=actual.size==printed.size and actual.tobytes()==printed.tobytes()
            assert record['print_RGBA_exact']
        results.append(record)
(archive/'http-proof.json').write_text(json.dumps(results,indent=2)+'\n')
print(json.dumps(results,indent=2))
