"""Marker edits selected XML layer attributes, with whole-page conflict detection."""
import base64
import copy
from io import BytesIO
import json
import os
from pathlib import Path
import tempfile
from PIL import Image
from render import xml
from .marker import Editor, Conflict, digest, positive_id, object_module, renderer, Page, png_bytes


class XmlEditor(Editor):
    def __init__(self, root, config):
        self.root=Path(root).resolve()
        self.page_number=positive_id(config.get('page'),'page','MARKER_PAGE',allow_zero=True)
        self.window=positive_id(config.get('window'),'window','MARKER_WINDOW')
        self.page_name=f'page{self.page_number}'
        source=xml.confined(self.root,config.get('source') or xml.default_source(self.root))
        self.path=xml.confined(self.root,str((source/f'{self.page_name}.xml').relative_to(self.root)))
        if source==self.root or self.path.is_symlink():raise ValueError('Invalid XML page source')
        object_module.ROOT=renderer.ROOT=self.root
        _,documents,_=xml.page_documents(self.root,self.path)
        self.documents={p:p.read_text() for p in documents}
        self.text=self.documents[self.path]
        self.revision=self.revision_for(self.documents)

    def revision_for(self,documents):
        return digest(json.dumps({str(p.relative_to(self.root)):s for p,s in sorted(documents.items())},sort_keys=True))

    def check_revision(self,revision):
        if revision!=self.revision or any(not p.is_file() or p.read_text()!=s for p,s in self.documents.items()):
            raise Conflict('Page or window XML changed outside Marker. Reload before saving your edits.')

    def evaluate(self,text=None,overrides=None,paint=True,documents=None):
        page,_,items=xml.page_documents(self.root,self.path,documents or self.documents)
        canvas=Page(self.page_name,(xml.number(page.attrib['width']),xml.number(page.attrib['height'])),xml.number(page.get('dpi','300')))
        if canvas.size[0]*canvas.size[1]>40_000_000:raise ValueError('Page is too large for Marker')
        with canvas:
            for item in items:
                obj=item['object'];values=(overrides or {}).get(item['key'])
                if values:
                    obj.set_position(*values['position']).set_scale(values['scale'])
                    obj.set_rotation(values.get('rotation_deg',obj.metadata['rotation_deg']))
                if paint:obj.render()
        return canvas,items

    def save(self,payload):
        self.check_revision(payload.get('revision'))
        _,baseline=self.evaluate(paint=False)
        updates=self.validate_transforms(payload.get('transforms',{}),baseline)
        _,trees,items=xml.page_documents(self.root,self.path,self.documents)
        touched=set()
        for item in items:
            if item['key'] not in updates:continue
            values=updates[item['key']];node=item['node'];obj=item['object']
            if all(obj.metadata[k]==v for k,v in values.items()):continue
            node.set('x',xml.text(values['position'][0]));node.set('y',xml.text(values['position'][1]))
            for field in ('scale','scaleX','scaleY'):node.attrib.pop(field,None)
            if isinstance(values['scale'],list):
                node.set('scaleX',xml.text(values['scale'][0]));node.set('scaleY',xml.text(values['scale'][1]))
            else:node.set('scale',xml.text(values['scale']))
            node.set('rotation',xml.text(values['rotation_deg']));touched.add(item['path'])
        documents=dict(self.documents)
        documents.update({p:xml.serialize(trees[p]) for p in touched})
        from render.edit import validate_page_change
        validate_page_change(self.root,self.path,documents[self.path],before=self.documents[self.path])
        page,_=self.evaluate(documents=documents)
        marks=payload.get('annotations','')
        if not isinstance(marks,str) or not marks.startswith('data:image/png;base64,'):
            raise ValueError('annotations must be a transparent PNG data URL')
        try:
            with Image.open(BytesIO(base64.b64decode(marks.split(',',1)[1],validate=True))) as im:
                if im.format!='PNG' or im.mode!='RGBA' or im.size!=page.size:raise ValueError('Annotations must match page dimensions and RGBA mode')
                overlay=im.copy()
        except (ValueError,OSError) as exc:raise ValueError(f'Invalid annotations: {exc}') from exc
        output=self.root/'06_print'
        if output.is_symlink() or output.resolve()!=output:raise ValueError('06_print must be a real directory')
        output.mkdir(exist_ok=True)
        clean=output/f'{self.page_name}.png';marked=output/'output.png'
        writes={clean:png_bytes(page.canvas,page.dpi),marked:png_bytes(Image.alpha_composite(page.canvas,overlay),page.dpi),**{p:documents[p].encode() for p in touched}}
        if any(p.is_symlink() for p in writes):raise ValueError('Cannot save through symlinks')
        backups={p:p.read_bytes() if p.exists() else None for p in writes};staged={};installed=[]
        try:
            for p,data in writes.items():
                fd,name=tempfile.mkstemp(prefix='.marker-',dir=p.parent)
                staged[p]=Path(name)
                with os.fdopen(fd,'wb') as stream:stream.write(data)
                if p.exists():os.chmod(name,p.stat().st_mode)
            self.check_revision(payload.get('revision'))
            try:
                for p,temp in staged.items():os.replace(temp,p);installed.append(p)
            except Exception:
                for p in reversed(installed):
                    if backups[p] is None:p.unlink(missing_ok=True)
                    else:p.write_bytes(backups[p])
                raise
        finally:
            for temp in staged.values():temp.unlink(missing_ok=True)
        self.documents=documents;self.text=documents[self.path];self.revision=self.revision_for(documents)
        return {'revision':self.revision,'source':', '.join(str(p.relative_to(self.root)) for p in sorted(touched)) or str(self.path.relative_to(self.root)),
                'clean':str(clean.relative_to(self.root)),'output':'06_print/output.png'}
