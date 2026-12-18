"""One authored description per window, with technical object/reference records."""
import xml.etree.ElementTree as ET


def text(panel):
    from .creation import read
    creation=read(panel)
    if creation is not None:return creation['draft']
    description = panel.find('description')
    if description is not None:
        return description.text or ''
    return '\n'.join(node.text or '' for node in panel.findall('generation/composition/instruction'))


def simplify(panel, value=None):
    """Migrate only live inputs; immutable PNG snapshots remain untouched."""
    value = text(panel) if value is None else value
    if not isinstance(value, str) or not value.strip():
        raise ValueError('Zadej neprázdný popis okna.')
    from .creation import read,write
    creation=read(panel)
    if creation is not None:
        creation.update(draft=value.strip(),state='authored')
        write(panel,creation)
        for node in list(panel.findall('description')):panel.remove(node)
        return panel
    for node in list(panel):
        if node.tag in ('camera', 'description', 'notes'):
            panel.remove(node)
    description = ET.Element('description')
    description.text = value.strip()
    geometry = panel.find('geometry')
    panel.insert(list(panel).index(geometry)+1 if geometry is not None else 0, description)
    for obj in panel.findall('scene/object'):
        for child in list(obj):
            obj.remove(child)
        obj.text = None
    generation = panel.find('generation')
    if generation is not None:
        for node in generation.findall('decomposition'):
            generation.remove(node)
        for group in generation.findall('composition'):
            for node in group.findall('instruction'):
                group.remove(node)
    return panel
