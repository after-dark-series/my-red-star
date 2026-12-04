"""Artistic wash types, independent of source mode and AI/Python processing."""
from pathlib import Path

TYPES = ('soft', 'splattered')
LABELS = {'soft': 'Jemná', 'splattered': 'Rozprskaná'}
REFERENCE = 'prompts/references/lazura/splattered.png'


def validate(value='soft'):
    if value not in TYPES:
        raise ValueError('Typ lazury musí být soft nebo splattered.')
    return value


def of(record):
    return validate(record.get('lazuraType', 'soft') if hasattr(record, 'attrib')
                    else record.get('wash_type', 'soft'))


def prompt_path(wash_type):
    name = 'lazura-ai.md' if validate(wash_type) == 'soft' else 'lazura-splattered.md'
    return Path(__file__).resolve().parents[1] / 'prompts' / name
