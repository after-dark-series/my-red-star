"""Lossless working comic PDF from the current, ordered canonical page proofs."""
import argparse
import hashlib
from io import BytesIO
import json
import math
from pathlib import Path
import re

import PIL

from render import xml
from render.text import FONTS
from .planning import ResourceConflict, atomic, locked
from .proof_cache import engine_revision, page_proof
from .text_export import TextExport


def toolchain():
    import reportlab
    return {'renderer': engine_revision(),
            'exporter': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            'reportlab': reportlab.Version, 'pillow': PIL.__version__}


class PdfExport:
    def __init__(self, root):
        self.root = Path(root).resolve()

    def _sources(self, documents, *, current=False):
        sources, assets = {}, set()
        from render.paper import CONFIG
        paper_setting = self.root / CONFIG
        sources[CONFIG] = hashlib.sha256(paper_setting.read_bytes()).hexdigest() if paper_setting.is_file() else None
        from render.filmstrip import CONFIG as FRAME_CONFIG
        frame_setting = self.root / FRAME_CONFIG
        sources[FRAME_CONFIG] = hashlib.sha256(frame_setting.read_bytes()).hexdigest() if frame_setting.is_file() else None
        for path, raw, page in documents:
            sources[path.relative_to(self.root).as_posix()] = hashlib.sha256(
                path.read_bytes() if current else raw).hexdigest()
            for node in page.findall('render/layer'):
                for key in ('image', 'compositionSource'):
                    if node.get(key):
                        assets.add(node.get(key))
        for name in sorted(assets):
            path = xml.confined(self.root, name)
            sources[name] = hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None
        # Include fallback fonts used by planning descriptions as well as lettering.
        for path in sorted(FONTS.iterdir()):
            if path.suffix.lower() in ('.ttf', '.otf'):
                sources['render/fonts/' + path.name] = hashlib.sha256(path.read_bytes()).hexdigest()
        return sources

    @staticmethod
    def validate_options(options=None):
        options = {} if options is None else options
        if not isinstance(options, dict) or set(options) - {'page_from', 'page_to'}:
            raise ValueError('PDF exportuje celé stránky. Vyber platný rozsah stránek.')
        if any(type(value) is not int or not 0 <= value <= 100000 for value in options.values()):
            raise ValueError('Neplatná hranice rozsahu PDF.')
        return options

    def download(self, options=None, *, progress=None):
        options = self.validate_options(options)
        report = progress or (lambda **values: None)
        # Optional import keeps text-only commands usable without print extras.
        from reportlab.lib.utils import ImageReader
        from reportlab.pdfgen.canvas import Canvas

        with locked(self.root):
            pages, _ = TextExport(self.root)._read()
            selected, first, last = TextExport._selection(pages, options.get('page_from'),
                                                         options.get('page_to'), 'number')
            report(completed=0, total=len(selected), message='Kontroluji podklady…')
            documents = []
            for item in selected:
                path = xml.confined(self.root, f'02_pages/page{item["number"]}.xml')
                raw = path.read_bytes()
                page, _, snapshots = xml.page_documents(self.root, path, {path: raw})
                if not any(not s['object'].disabled for s in snapshots) and item['number'] != 0:
                    raise ValueError(f'Stránka {item["number"]} zatím nemá žádné viditelné vrstvy.')
                # Recreate derived masks before taking the input fingerprint.
                for entry in snapshots:
                    obj = entry['object']
                    image = entry['node'].get('image', '')
                    if not obj.disabled and image.startswith('05_masks/'):
                        if not (self.root / image).is_file():
                            from render.masks import ensure
                            ensure(self.root, image)
                documents.append((path, raw, page))
            sources = self._sources(documents)
            versions = toolchain()
            source_sha = hashlib.sha256(json.dumps({'inputs': sources, 'toolchain': versions},
                sort_keys=True, separators=(',', ':')).encode()).hexdigest()
            output = BytesIO()
            pdf = Canvas(output, pageCompression=1, invariant=1)
            pdf.setTitle('My Red Star')
            pdf.setCreator('My Red Star comic export')
            pdf.setSubject('Working comic proof; source SHA-256 ' + source_sha)
            exported = []
            for item, (path, raw, page) in zip(selected, documents):
                report(completed=len(exported), total=len(selected),
                       message=f'Připravuji stránku {item["number"]}…')
                try:
                    image, dpi = page_proof(self.root, path, raw)
                except (OSError, ValueError, RuntimeError) as exc:
                    raise ValueError(f'Stránku {item["number"]} se nepodařilo vykreslit: {exc}') from exc
                try:
                    if not math.isfinite(dpi) or dpi <= 0:
                        raise ValueError('Stránka má neplatné DPI.')
                    width, height = image.size
                    size = width * 72 / dpi, height * 72 / dpi
                    pdf.setPageSize(size)
                    pdf.bookmarkPage(f'page{item["number"]}')
                    pdf.addOutlineEntry(item['title'], f'page{item["number"]}', level=0)
                    # ImageReader(PIL) embeds Flate-compressed RGB, not lossy JPEG.
                    rgb = image.convert('RGB')
                    try:
                        pdf.drawImage(ImageReader(rgb), 0, 0, width=size[0], height=size[1])
                    finally:
                        rgb.close()
                    pdf.showPage()
                    exported.append({'number': item['number'], 'size_px': [width, height],
                                     'dpi': dpi, 'size_pt': list(size)})
                finally:
                    image.close()
            report(completed=len(exported), total=len(selected), message='Dokončuji PDF…')
            pdf.save()
            # Also catch manual edits which do not acquire the planning lock.
            current_names = sorted(p.name for p in (self.root / '02_pages').glob('page*.xml')
                                   if re.fullmatch(r'page(?:0|[1-9][0-9]*)\.xml', p.name))
            if (current_names != sorted(f'page{p["number"]}.xml' for p in pages)
                    or self._sources(documents, current=True) != sources):
                raise ResourceConflict('export_changed', 'Komiks se během exportu změnil. Zkus export znovu.')
            data = output.getvalue()
        digest = hashlib.sha256(data).hexdigest()
        return {'data': data, 'filename': f'my-red-star-stranky-{first}-{last}.pdf',
                'sha256': digest, 'source_sha256': source_sha, 'page_count': len(exported),
                'manifest': {'kind': 'working-comic-pdf', 'sha256': digest,
                             'source_sha256': source_sha, 'pages': exported, 'inputs': sources,
                             'toolchain': versions, 'production_print_approved': False}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--page-from', type=int)
    parser.add_argument('--page-to', type=int)
    parser.add_argument('--output', default='exports/my-red-star.pdf')
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    try:
        target = xml.confined(root, args.output)
        if not target.is_relative_to(root / 'exports') or target.suffix.lower() != '.pdf':
            raise ValueError('PDF ukládej jako .pdf do exports/.')
        result = PdfExport(root).download({k: v for k, v in
            [('page_from', args.page_from), ('page_to', args.page_to)] if v is not None})
        atomic(target, result['data'])
        atomic(target.with_suffix('.json'), (json.dumps(result['manifest'], ensure_ascii=False,
                                                       indent=2) + '\n').encode())
    except (OSError, ValueError, RuntimeError, ResourceConflict) as exc:
        raise SystemExit(f'PDF nebylo vytvořeno: {exc}') from None
    print(f'PDF: {target}\nStránek: {result["page_count"]}\nSHA-256: {result["sha256"]}')


if __name__ == '__main__':
    main()
