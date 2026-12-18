"""Book-wide paper display preference; native artwork never contains this tint."""
import json
from pathlib import Path

SOURCE = '04_objects/backgrounds/foglar/paper-warm.png'
CONFIG = 'orchestrator/paper-filter.json'


def enabled(root):
    path = Path(root)/CONFIG
    if not path.is_file():
        return True
    value = json.loads(path.read_text())
    if type(value) is not dict or set(value) != {'version','enabled'} or value['version'] != 1 or type(value['enabled']) is not bool:
        raise ValueError('Neplatné nastavení společného žlutého filtru.')
    return value['enabled']
