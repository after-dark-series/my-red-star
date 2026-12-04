"""Read-only, approximate lettering for window previews, in page coordinates."""
from html import escape
import re
import unicodedata

from render.text import DEFAULT_FONT, font_path, load_font


def normalized(text):
    return ''.join(c for c in unicodedata.normalize('NFD', text.lower())
                   if not unicodedata.combining(c))


def wrap(text, width, font):
    lines = []
    for paragraph in text.split('\n'):
        line = ''
        for word in paragraph.split():
            candidate = (line + ' ' + word).strip()
            if line and font.getlength(candidate) > width:
                lines.append(line)
                line = ''
            if font.getlength(word) <= width:
                line = (line + ' ' + word).strip()
            else:
                # Also wrap long unbroken words rather than clipping their text.
                for char in word:
                    if font.getlength(line + char) > width and line:
                        lines.append(line)
                        line = ''
                    line += char
        lines.append(line)
    return lines


def span(points, top, bottom, margin):
    """A rectangle must fit the entire polygon band, including sloping sides."""
    levels = [top, bottom, *(y for _, y in points if top < y < bottom)]
    left, right = float('-inf'), float('inf')
    for level in levels:
        crossings = []
        for (ax, ay), (bx, by) in zip(points, points[1:] + points[:1]):
            if ay == by:
                if level == ay:
                    crossings.extend((ax, bx))
            elif min(ay, by) <= level <= max(ay, by):
                crossings.append(ax + (level - ay) * (bx - ax) / (by - ay))
        if not crossings:
            return None
        left, right = max(left, min(crossings) + margin), min(right, max(crossings) - margin)
    return left, right


def layout(items, window):
    x0, y0, x1, y1 = window['bounds']
    width, height = x1 - x0, y1 - y0
    base = min(32, min(width, height) * .043)
    for attempt in range(16):
        size = base * .88 ** attempt
        font = load_font(str(font_path(DEFAULT_FONT)), max(1, round(size * 4)))
        # Measure at 4x to retain precision for small test and preview canvases.
        padding, gap = size * .6, size * .45
        placed = []
        for item in items:
            bubble = item['kind'] == 'bubble'
            max_width = width * (.46 if width > height * 1.5 else .82)
            lines = wrap(item['text'], max(1, (max_width - padding * 2) * 4), font)
            box_width = max(font.getlength(line) / 4 for line in lines) + padding * 2
            box_height = len(lines) * size * 1.25 + padding * 2
            tail_height = size * .7 if bubble and item['tail'] else 0
            full_height = box_height + tail_height
            hint = normalized(item['placement'])
            right = bool(re.search(r'\b(right|vpravo|prav\w*)\b', hint))
            middle = bool(re.search(r'\b(middle|center|stred\w*)\b', hint))
            lower = bool(re.search(r'\b(lower|bottom|spodni\w*|dolni\w*|nizko)\b', hint))
            beneath = bool(re.search(r'\b(beneath|below|pod)\b', hint)) and not lower and placed
            first = placed[-1]['y'] + placed[-1]['height'] + gap if beneath else y0 + padding
            last = y1 - padding - full_height
            candidates = [first + i * max(size / 2, .1) for i in range(max(0, int((last - first) / max(size / 2, .1)) + 1))]
            if lower:
                candidates.reverse()
            position = None
            for y in candidates:
                band = span(window['points'], y, y + full_height, padding)
                if band is None or band[1] - band[0] < box_width:
                    continue
                left, edge = band
                x = edge - box_width if right else (left + edge - box_width) / 2 if middle else left
                if beneath:
                    x = max(left, min(placed[-1]['x'], edge - box_width))
                if any(x < p['x'] + p['width'] + gap and x + box_width + gap > p['x']
                       and y < p['y'] + p['height'] + gap and y + full_height + gap > p['y'] for p in placed):
                    continue
                position = {'x': x, 'y': y, 'width': box_width, 'height': full_height,
                            'body_height': box_height, 'size': size, 'padding': padding,
                            'lines': lines, 'item': item}
                break
            if position is None:
                break
            placed.append(position)
        if len(placed) == len(items):
            return placed
    return []


def svg(items, window):
    if not items:
        return ''
    shapes = []
    for box in layout(items, window):
        item = box['item']
        x, y, width, height, size, padding = (box[k] for k in ('x', 'y', 'width', 'body_height', 'size', 'padding'))
        bubble = item['kind'] == 'bubble'
        title = ' · '.join(s for s in (item['speaker'], item['placement'], item['tail']) if s)
        stroke = max(size * .045, .1)
        shape = f'<rect x="{x:g}" y="{y:g}" width="{width:g}" height="{height:g}" rx="{size if bubble else 0:g}" fill="white" stroke="#242829" stroke-width="{stroke:g}"/>'
        if bubble and item['tail']:
            left = bool(re.search(r'\b(left|vlevo|lev\w*)\b', normalized(item['tail'])))
            start = x + width * (.3 if left else .7)
            end = start + size * (-.7 if left else .7)
            shape += f'<path d="M {start:g} {y+height-stroke:g} l {size*.5:g} 0 L {end:g} {y+box["height"]:g} Z" fill="white" stroke="#242829" stroke-width="{stroke:g}"/>'
        anchor = x + width / 2 if bubble else x + padding
        text = ''.join(f'<tspan x="{anchor:g}" y="{y+padding+size+i*size*1.25:g}">{escape(line)}</tspan>'
                       for i, line in enumerate(box['lines']))
        shapes.append(f'<g data-lettering-kind="{item["kind"]}"><title>{escape(title)}</title>{shape}'
                      f'<text font-family="Arial, sans-serif" font-size="{size:g}" fill="#17191a" text-anchor="{"middle" if bubble else "start"}">{text}</text></g>')
    return '<g data-window-lettering="" visibility="visible" aria-label="Bubliny a popisky">' + ''.join(shapes) + '</g>'


def details(items):
    if not items:
        return ''
    rows = []
    for item in items:
        name = ('Bublina' + (f' · {item["speaker"]}' if item['speaker'] else '')) if item['kind'] == 'bubble' else 'Popisek'
        hints = ' · '.join(s for s in (item['placement'], item['tail']) if s)
        rows.append(f'<li><strong>{escape(name)}</strong><p>{escape(item["text"])}</p><small>{escape(hints)}</small></li>')
    return ('<details class="tool-section lettering-details"><summary>Bubliny a popisky</summary>'
            '<p class="caption">Orientační sazba podle slovního umístění v XML.</p><ol>' + ''.join(rows) + '</ol></details>')
