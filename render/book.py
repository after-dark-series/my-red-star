"""Print the authored XML book without generation settings or saved page selectors."""
import argparse
from pathlib import Path
import re
import xml.etree.ElementTree as ET

from . import xml
from . import print as renderer


def build(selection='all'):
    root = Path(renderer.ROOT).resolve()
    source = root/'02_pages'
    if selection == 'all':
        paths = sorted((p for p in source.glob('page*.xml') if re.fullmatch(r'page(?:0|[1-9][0-9]*)', p.stem)),
                       key=lambda p: int(p.stem[4:]))
    else:
        name = selection if selection.startswith('page') else 'page' + selection
        if not re.fullmatch(r'page(?:0|[1-9][0-9]*)', name):
            raise ValueError('Vyber all nebo číslo stránky, například 12 či page12.')
        paths = [source/f'{name}.xml']
    if not paths:
        raise ValueError('V 02_pages nejsou žádné stránky XML.')
    result = {'printed': [], 'skipped': [], 'failed': []}
    # Keep a consistent book while authoring/generation operations use the same lock.
    from orchestrator.planning import locked
    with locked(root):
        for path in paths:
            name = path.stem
            try:
                doc = xml.read(path)
                enabled = [n for n in doc.findall('render/layer') if n.get('disabled') != 'true']
                if not enabled and name != 'page0':
                    result['skipped'].append(name)
                    print(f'PŘESKOČENO {name}: stránka zatím nemá aktivní renderové vrstvy.')
                    continue
                output, _ = renderer.render_page(name=name, source_dir='02_pages',
                                                  output_dir='06_print', preflight='strict')
                result['printed'].append(name)
                print(f'VYTIŠTĚNO {name}: {output.relative_to(root)}')
            except (ValueError, RuntimeError, OSError, ET.ParseError) as exc:
                result['failed'].append(name)
                print(f'CHYBA {name}: {exc}')
    print(f"Tisk: {len(result['printed'])} vytvořeno, {len(result['skipped'])} plánovaných přeskočeno, {len(result['failed'])} chyb.")
    if result['failed']:
        print('Nevyhovující stránky: ' + ', '.join(result['failed']) + '. Jejich staré PNG nejsou výsledkem tohoto tisku.')
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--page', default='all')
    args = parser.parse_args()
    try:
        result = build(args.page)
    except (ValueError, RuntimeError, OSError, ET.ParseError) as exc:
        raise SystemExit(str(exc)) from None
    if result['failed']:
        raise SystemExit(2)


if __name__ == '__main__':
    main()
