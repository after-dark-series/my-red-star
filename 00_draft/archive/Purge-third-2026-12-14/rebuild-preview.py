"""Rebuild a retired cache preview from preserved XML and original source bytes."""
import argparse
import gzip
import hashlib
import json
import os
import shutil
import tempfile
import zipfile
from pathlib import Path

from render import xml, Page
from render import print as renderer

root = Path.cwd()
manifest = json.loads(Path(__file__).with_name('reproducible-preview-recipes.json').read_text())
parser = argparse.ArgumentParser()
parser.add_argument('--number', required=True)
parser.add_argument('--output', type=Path, required=True)
args = parser.parse_args()
retired = next((r for r in manifest.get('retired_matches', []) if r['number'] == args.number.zfill(2)), None)
if retired is not None:
    raise SystemExit('Obnova tohoto historického náhledu byla na výslovný pokyn autora zrušena při úplném úklidu Petry. Zdrojové varianty se neobnovují. Viz ' + retired['retired_by'])
row = next(r for r in manifest['matches'] if r['number'] == args.number.zfill(2))
output = args.output.resolve()
if not output.is_relative_to(root) or output.exists():
    raise ValueError('Choose a new output path inside this project.')
sha = lambda b: hashlib.sha256(b).hexdigest()
recipe = row['recipe']
source = root / recipe['xml']
raw = gzip.decompress(source.read_bytes()) if source.suffix == '.gz' else source.read_bytes()
assert sha(raw) == recipe['raw_xml_sha256']
tmp = root / 'cache/codex/rebuild-retired-preview/tmp'
tmp.mkdir(parents=True, exist_ok=True)
for key in ('TMPDIR', 'TMP', 'TEMP'):
    os.environ[key] = str(tmp)
with tempfile.TemporaryDirectory(prefix='render-', dir=tmp) as folder:
    stage = Path(folder)
    doc = xml.parse(raw)
    page_path = stage / '02_pages' / (doc.get('id') + '.xml')
    page_path.parent.mkdir(parents=True)
    page_path.write_bytes(raw)
    for item in recipe['sources']:
        path = root / item['path']
        if item['storage'] == 'zip':
            assert sha(path.read_bytes()) == item['archive_sha256']
            with zipfile.ZipFile(path) as archive:
                encoded = archive.read(item['member'])
        else:
            encoded = path.read_bytes()
        assert sha(encoded) == item['sha256']
        target = stage / item['logical_image']
        if not target.resolve().is_relative_to(stage):
            raise ValueError('Invalid logical source path.')
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(encoded)
    _, _, objects = xml.page_documents(stage, page_path)
    previous = renderer.ROOT
    try:
        renderer.ROOT = stage
        with Page(size=tuple(recipe['page_size']), dpi=recipe['dpi']) as canvas:
            for item in objects:
                canvas.draw(item['object'])
        assert sha(canvas.canvas.tobytes()) == recipe['RGBA_sha256']
        output.parent.mkdir(parents=True, exist_ok=True)
        canvas.canvas.save(output, dpi=(recipe['dpi'], recipe['dpi']))
    finally:
        renderer.ROOT = previous
print('Recreated with exact full RGBA:', output)
