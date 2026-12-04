"""Current page stories and window scripts as an inclusive UTF-8 text export."""
from pathlib import Path
import hashlib
import re
import xml.etree.ElementTree as ET

from render import xml
from render.scene_description import text as scene_text
from .planning import locked


class TextExport:
    def __init__(self, root):
        self.root = Path(root).resolve()

    def _read(self):
        pages, windows = [], []
        paths = [p for p in (self.root / '02_pages').glob('page*.xml')
                 if re.fullmatch(r'page(?:0|[1-9][0-9]*)\.xml', p.name)]
        for path in sorted(paths, key=lambda p: int(p.stem[4:])):
            identifier = path.stem
            path = xml.confined(self.root, path.relative_to(self.root).as_posix())
            try:
                document = xml.read(path)
            except ET.ParseError as exc:
                raise ValueError(f'Neplatné XML stránky: {path.name}.') from exc
            if document.tag != 'page' or document.get('version') != '2' or document.get('id') != identifier:
                raise ValueError(f'Neplatná kanonická stránka: {path.name}.')
            number = int(identifier[4:])
            story = document.findtext('story', '').strip()
            heading = re.search(r'^#[ \t]+(.+)$', story, re.MULTILINE)
            title = ('Obálka' if number == 0 else f'Stránka {number}')
            through = int(document.get('throughPage', number))
            if through != number:
                title += f'–{through}'
            if heading:
                title += ' · ' + heading[1].strip()
            headings = dict(re.findall(r'^#{2,6}[ \t]+(P[0-9]+W[0-9]+)[ \t]*[—–-]?[ \t]*([^\n]*?)\r?$',
                                       story, re.MULTILINE))
            identifiers = []
            for window in document.findall('windows/window'):
                identifier = window.get('id', '')
                match = re.fullmatch(rf'P{number}W([1-9][0-9]*)', identifier)
                if not match or identifier in identifiers:
                    raise ValueError(f'Neplatné nebo duplicitní okno ve stránce {number}.')
                identifiers.append(identifier)
                label = f'{number}.{int(match[1])}'
                if headings.get(identifier):
                    label += ' · ' + headings[identifier]
                windows.append({'id': identifier, 'page': number, 'title': label, 'element': window})
            pages.append({'number': number, 'title': title, 'window_ids': identifiers, 'story': story})
        return pages, windows

    def index(self):
        with locked(self.root):
            pages, windows = self._read()
        return {'pages': [{k: p[k] for k in ('number', 'title', 'window_ids')} for p in pages],
                'windows': [{k: w[k] for k in ('id', 'page', 'title')} for w in windows]}

    @staticmethod
    def _selection(items, first, last, key):
        if not items:
            raise ValueError('Ve vybraném rozsahu nejsou žádné stránky nebo okna.')
        values = [item[key] for item in items]
        first = values[0] if first is None else first
        last = values[-1] if last is None else last
        if first not in values or last not in values:
            raise ValueError('Počáteční nebo koncová stránka či okno neexistuje. Obnov seznam.')
        start, end = values.index(first), values.index(last)
        if start > end:
            raise ValueError('Konec rozsahu musí být stejný nebo pozdější než začátek.')
        return items[start:end + 1], first, last

    def download(self, options=None):
        options = {} if options is None else options
        if not isinstance(options, dict) or set(options) - {'page_from', 'page_to', 'window_from', 'window_to'}:
            raise ValueError('Neplatný výběr exportu.')
        by_window = any(k in options for k in ('window_from', 'window_to'))
        if by_window and any(k in options for k in ('page_from', 'page_to')):
            raise ValueError('Výběr stránek a oken nelze kombinovat.')
        for key, value in options.items():
            if key.startswith('page_'):
                valid = type(value) is int and 0 <= value <= 100000
            else:
                valid = isinstance(value, str) and re.fullmatch(r'P(?:0|[1-9][0-9]*)W[1-9][0-9]*', value)
            if not valid:
                raise ValueError('Neplatná hranice rozsahu exportu.')
        # Capture the complete response while holding the same lock as planning.
        # Downloads never reread a mutable shared output file or stale print PNG.
        with locked(self.root):
            pages, windows = self._read()
            unit = 'window' if by_window else 'page'
            selected, first, last = self._selection(windows if by_window else pages,
                options.get(unit + '_from'), options.get(unit + '_to'), 'id' if by_window else 'number')
            sections = ['My Red Star']
            for item in selected:
                if not by_window:
                    sections.append(item['title'] + '\n\n' + item['story'])
                    continue
                window = item['element']
                sections.append(item['id'] + ' — ' + item['title'] + '\n\n' +
                                scene_text(window).strip())
                lines = []
                for bubble in window.findall('generation/bubbles/bubble'):
                    text = bubble.findtext('text', '').strip()
                    if text:
                        speaker = bubble.get('speaker', '')
                        lines.append((speaker + ': ' if speaker else '') + text)
                for label in window.findall('generation/labels/label'):
                    text = label.findtext('text', '').strip()
                    if text:
                        lines.append('Popisek: ' + text)
                for node in window.findall('generation/sound/text'):
                    sound = (node.text or '').strip()
                    if sound:
                        lines.append('Zvuk: ' + sound)
                if lines:
                    sections.append('Dialogy a popisky\n' + '\n'.join(lines))
            data = ('\n\n'.join(part.rstrip() for part in sections) + '\n').encode('utf-8')
        kind = 'okna' if by_window else 'stranky'
        return {'data': data, 'filename': f'my-red-star-{kind}-{first}-{last}.txt',
                'sha256': hashlib.sha256(data).hexdigest()}
