"""Small authored generation inputs. These nodes never paint into a page."""
import copy
import math
import re
import xml.etree.ElementTree as ET

KINDS={'composition','character','background','prop','group','lettering','layout'}
POSES={'standing','seated','walking','bending','kneeling','raised-arm','arms-crossed','waistband','detail','none'}
MAX_DRAFT=600
JOINTS={'head','neck',*(f'{part}_{side}' for part in ('shoulder','elbow','wrist','hip','knee','ankle','toe') for side in ('left','right'))}

def validate(value):
    if not isinstance(value,dict) or set(value)-{'version','kind','subject','state','draft','storyboard'}:
        raise ValueError('Podklad vyžaduje draft a storyboard; neznámá pole nejsou povolena.')
    if value.get('version')!=1 or value.get('kind') not in KINDS or value.get('state','derived') not in ('derived','authored'):
        raise ValueError('Neplatná verze, druh nebo původ podkladu.')
    draft=value.get('draft')
    if not isinstance(draft,str) or not 1<=len(draft.strip())<=MAX_DRAFT:
        raise ValueError(f'Draft musí mít 1–{MAX_DRAFT} znaků.')
    subject=value.get('subject','')
    if not isinstance(subject,str) or len(subject)>120:
        raise ValueError('Neplatný subjekt podkladu.')
    board=value.get('storyboard')
    if not isinstance(board,dict) or not {'width','height','entities'} <= set(board) or set(board)-{'width','height','entities','image'}:
        raise ValueError('Podklad vyžaduje width, height, entities a volitelný obrazový storyboard image.')
    if 'image' in board:
        from pathlib import PurePosixPath
        source=board['image']
        if not isinstance(source,str) or not source or '\\' in source or PurePosixPath(source).is_absolute() or '..' in PurePosixPath(source).parts or PurePosixPath(source).suffix.lower()!='.png':
            raise ValueError('Obrazový storyboard vyžaduje relativní cestu k existující kresbě PNG.')
        if PurePosixPath(source).parts[0] not in ('04_objects','03_composition'):
            raise ValueError('Obrazový storyboard vybírej z knihovny kreseb 04_objects nebo 03_composition; cache geometrických schémat není kresba.')
    for k in ('width','height'):
        if type(board[k]) not in (int,float) or not math.isfinite(board[k]) or not 1<=board[k]<=32768:
            raise ValueError('Neplatné rozměry storyboardu.')
    if not isinstance(board['entities'],list) or not 1<=len(board['entities'])<=64:
        raise ValueError('Storyboard vyžaduje 1–64 prvků.')
    ids=set()
    for e in board['entities']:
        if not isinstance(e,dict) or set(e)-{'id','kind','x','y','width','height','pose','facing','joints'}:
            raise ValueError('Neplatný prvek storyboardu.')
        if not isinstance(e.get('id'),str) or not re.fullmatch(r'[\w.:-]{1,120}',e['id']) or e['id'] in ids:
            raise ValueError('Prvky storyboardu vyžadují jedinečná ID.')
        ids.add(e['id'])
        if e.get('kind') not in ('character','background','prop','layout') or e.get('pose','none') not in POSES or e.get('facing','front') not in ('front','left','right','rear'):
            raise ValueError('Neplatný druh, póza nebo směr prvku.')
        for k in ('x','y','width','height'):
            if type(e.get(k)) not in (int,float) or not math.isfinite(e[k]) or (k in ('width','height') and e[k]<=0):
                raise ValueError('Prvek vyžaduje konečné souřadnice a kladnou velikost.')
        if e['x']<0 or e['y']<0 or e['x']+e['width']>board['width']+1e-6 or e['y']+e['height']>board['height']+1e-6:
            raise ValueError('Prvek storyboardu leží mimo plátno.')
        if 'joints' in e:
            joints=e['joints']
            if e['kind']!='character' or not isinstance(joints,dict) or not joints or set(joints)-JOINTS:
                raise ValueError('Klouby patří postavě a vyžadují známá jedinečná jména.')
            for point in joints.values():
                if not isinstance(point,list) or len(point)!=2 or any(type(v) not in (int,float) or not math.isfinite(v) for v in point):
                    raise ValueError('Kloub vyžaduje dvě konečné souřadnice.')
                if not 0<=point[0]<=board['width'] or not 0<=point[1]<=board['height']:
                    raise ValueError('Kloub storyboardu leží mimo plátno.')
    out=copy.deepcopy(value);out['draft']=draft.strip();out.setdefault('state','derived');out.setdefault('subject','')
    return out

def read(parent):
    node=parent.find('creation') if parent is not None else None
    if node is None:return None
    if len(parent.findall('creation'))!=1 or set(node.attrib)-{'version','kind','subject','state'} or [n.tag for n in node]!=['draft','storyboard']:
        raise ValueError('creation obsahuje právě draft a storyboard.')
    d=node.find('draft');s=node.find('storyboard')
    if d.attrib or len(d) or not {'width','height'} <= set(s.attrib) or set(s.attrib)-{'width','height','image'} or any(n.tag!='entity' for n in s):
        raise ValueError('Neplatné XML draftu/storyboardu.')
    entities=[]
    for e in s:
        if any(n.tag!='joint' for n in e) or not {'id','kind','x','y','width','height'} <= set(e.attrib):
            raise ValueError('Prvek storyboardu vyžaduje ID, druh a celý obdélník.')
        v=dict(e.attrib)
        for k in ('x','y','width','height'):v[k]=float(v[k])
        if len(e):
            joints={}
            for j in e:
                if len(j) or set(j.attrib)!={'id','x','y'} or j.get('id') in joints:
                    raise ValueError('Kloub vyžaduje jedinečné ID a souřadnice x/y.')
                joints[j.get('id')]=[float(j.get('x')),float(j.get('y'))]
            v['joints']=joints
        entities.append(v)
    board=dict(width=float(s.get('width')),height=float(s.get('height')),entities=entities)
    if s.get('image') is not None:board['image']=s.get('image')
    return validate(dict(version=int(node.get('version','0')),kind=node.get('kind'),subject=node.get('subject',''),state=node.get('state','derived'),draft=d.text or '',storyboard=board))

def write(parent,value):
    value=validate(value)
    for n in list(parent.findall('creation')):parent.remove(n)
    node=ET.SubElement(parent,'creation',version='1',kind=value['kind'],subject=value['subject'],state=value['state'])
    ET.SubElement(node,'draft').text=value['draft']
    board=value['storyboard'];s=ET.SubElement(node,'storyboard',width=f"{board['width']:g}",height=f"{board['height']:g}")
    if board.get('image'):s.set('image',board['image'])
    for e in board['entities']:
        entity=ET.SubElement(s,'entity',{k:f'{v:g}' if isinstance(v,(int,float)) else v for k,v in e.items() if k!='joints'})
        for name,point in e.get('joints',{}).items():
            ET.SubElement(entity,'joint',id=name,x=f'{point[0]:g}',y=f'{point[1]:g}')
    return node

def primitives(value):
    """Optional layout/joint diagram; this is not an illustrated storyboard."""
    value=validate(value);out=[]
    def line(points):out.append(('line',points))
    for e in value['storyboard']['entities']:
        x,y,w,h=(e[k] for k in ('x','y','width','height'));cx=x+w/2;pose=e.get('pose','none')
        if e['kind']!='character':
            out.append(('rect',(x,y,x+w,y+h)))
            if e['kind']=='background':line([(x,y+h*.68),(x+w,y+h*.68)])
        elif e.get('joints'):
            joints=e['joints']
            if 'head' in joints:
                hx,hy=joints['head'];r=min(h/16,w*.21)
                out.append(('ellipse',(hx-r,hy-r,hx+r,hy+r)))
            chains=[('head','neck'),('shoulder_left','shoulder_right'),('hip_left','hip_right')]
            for side in ('left','right'):
                chains.extend([('neck',f'shoulder_{side}',f'hip_{side}'),
                               (f'shoulder_{side}',f'elbow_{side}',f'wrist_{side}'),
                               (f'hip_{side}',f'knee_{side}',f'ankle_{side}',f'toe_{side}')])
            for chain in chains:
                points=[]
                for name in chain:
                    if name in joints:points.append(tuple(joints[name]))
                    else:
                        if len(points)>1:line(points)
                        points=[]
                if len(points)>1:line(points)
            for side,letter in [('left','L'),('right','R')]:
                for part,label in [('knee','K'),('ankle','A'),('toe','F')]:
                    point=joints.get(f'{part}_{side}')
                    if point:
                        px,py=point;out.append(('ellipse',(px-3,py-3,px+3,py+3)))
                        out.append(('label',(f"{e['id']} {letter} {label}",px+5,py-16)))
        elif pose=='detail':
            # A crop marker, never invented legs in a face/hand close-up.
            out.append(('rect',(x,y,x+w,y+h)))
            line([(x+w*.4,y+h*.5),(x+w*.6,y+h*.5)])
            line([(x+w*.5,y+h*.4),(x+w*.5,y+h*.6)])
        else:
            # A wide placement/crop box must not stretch an adult into a broad mascot.
            w=min(w,h*.5)
            r=min(h/16,w*.21);hy=y+r;shoulder=y+h*.24;hip=y+h*.53
            out.append(('ellipse',(cx-r,hy-r,cx+r,hy+r)))
            shift=w*.13 if pose=='bending' else 0
            line([(cx,y+2*r),(cx+shift,hip)])
            armleft=[(cx-w*.25,shoulder),(cx-w*.32,y+h*.47),(cx-w*.24,y+h*.63)]
            armright=[(cx+w*.25,shoulder),(cx+w*.32,y+h*.47),(cx+w*.24,y+h*.63)]
            if pose=='raised-arm':armleft=[(cx-w*.25,shoulder),(cx-w*.35,y+h*.11),(cx,y+h*.04)]
            if pose=='arms-crossed':armleft=[(cx-w*.25,shoulder),(cx-w*.34,y+h*.43),(cx+w*.2,y+h*.3)]
            if pose=='waistband':armleft=[(cx-w*.25,shoulder),(cx-w*.38,y+h*.4),(cx-w*.2,hip)];armright=[(cx+w*.25,shoulder),(cx+w*.38,y+h*.4),(cx+w*.2,hip)]
            if pose=='bending':armleft=[(cx-w*.25,shoulder),(cx,y+h*.48),(cx+w*.15,y+h*.7)];armright=[(cx+w*.25,shoulder),(cx+w*.3,y+h*.5),(cx+w*.3,y+h*.7)]
            line([(cx-w*.25,shoulder),(cx+w*.25,shoulder)]);line(armleft);line(armright)
            if pose in ('seated','kneeling'):
                line([(cx+shift,hip),(cx-w*.3,y+h*.65),(cx-w*.25,y+h*.94),(cx-w*.4,y+h*.98)])
                line([(cx+shift,hip),(cx+w*.3,y+h*.65),(cx+w*.25,y+h*.94),(cx+w*.4,y+h*.98)])
            else:
                off=w*.1 if pose=='walking' else 0
                line([(cx+shift,hip),(cx-w*.18-off,y+h*.94),(cx-w*.33-off,y+h*.98)])
                line([(cx+shift,hip),(cx+w*.18+off,y+h*.94),(cx+w*.33+off,y+h*.98)])
            if e.get('facing') in ('left','right'):
                d=-1 if e['facing']=='left' else 1;line([(cx+d*r*.4,hy),(cx+d*r*1.35,hy+r*.25)])
        out.append(('label',(e['id'],x+4,y+4)))
    return out

def svg(value):
    value=validate(value);b=value['storyboard'];root=ET.Element('svg',xmlns='http://www.w3.org/2000/svg',viewBox=f"0 0 {b['width']:g} {b['height']:g}")
    ET.SubElement(root,'rect',width='100%',height='100%',fill='white')
    group=ET.SubElement(root,'g',fill='none',stroke='#222',attrib={'stroke-width':str(max(b['width'],b['height'])/400),'stroke-linecap':'round','stroke-linejoin':'round'})
    for kind,p in primitives(value):
        if kind=='line':ET.SubElement(group,'polyline',points=' '.join(f'{x:g},{y:g}' for x,y in p))
        elif kind in ('rect','ellipse'):
            x,y,x1,y1=p
            if kind=='rect':ET.SubElement(group,'rect',x=str(x),y=str(y),width=str(x1-x),height=str(y1-y))
            else:ET.SubElement(group,'ellipse',cx=str((x+x1)/2),cy=str((y+y1)/2),rx=str((x1-x)/2),ry=str((y1-y)/2))
        else:
            t,x,y=p;ET.SubElement(root,'text',x=str(x),y=str(y+max(b['width'],b['height'])/70),fill='#555',attrib={'font-size':str(max(b['width'],b['height'])/70)}).text=t
    return ET.tostring(root,encoding='unicode')

def png(value):
    import io
    from PIL import Image,ImageDraw,ImageFont
    value=validate(value);b=value['storyboard'];s=min(1,1200/max(b['width'],b['height']));size=(max(1,round(b['width']*s)),max(1,round(b['height']*s)))
    im=Image.new('RGB',size,'white');d=ImageDraw.Draw(im);width=max(1,round(max(size)/400))
    for kind,p in primitives(value):
        if kind=='line':d.line([(round(x*s),round(y*s)) for x,y in p],fill='#222',width=width,joint='curve')
        elif kind in ('rect','ellipse'):
            box=tuple(round(v*s) for v in p);getattr(d,'rectangle' if kind=='rect' else 'ellipse')(box,outline='#222',width=width)
        else:
            t,x,y=p;d.text((round(x*s),round(y*s)),t,fill='#555',font=ImageFont.load_default(size=max(9,round(max(size)/70))))
    out=io.BytesIO();im.save(out,format='PNG');return out.getvalue()
