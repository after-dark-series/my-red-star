"""Isolated browser-test app: generated test rasters, no book data or API keys."""
import os
from pathlib import Path
import sys
import tempfile
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

from PIL import Image, ImageDraw
from starlette.responses import JSONResponse
import uvicorn

from orchestrator.service import PlanningService
from render import xml
from render.lazura_source import composition_hash, layers_hash
from server.app import create_app

PORT = int(os.environ.get('MRS_BROWSER_TEST_PORT', '8880'))
temporary = None
project = None
application = None


def reset():
    global temporary, project, application
    if temporary is not None:
        temporary.cleanup()
    temporary = tempfile.TemporaryDirectory(prefix='my-red-star-browser-')
    project = Path(temporary.name)
    source = '03_composition/foglar/012_013/P12W1.png'
    doc = ET.fromstring(f'''<page id="page12" version="2" width="200" height="100" dpi="300">
<story format="markdown">Browser regression fixture.</story>
<windows><window id="P12W1" version="1" renderMode="layers">
<geometry type="rectangle"><position x="0" y="0"/><size width="100" height="100"/><clip x0="0" y0="0" x1="100" y1="100"/></geometry>
<camera view="front"/><scene/>
<generation output="/my-red-star/{source}"><composition><instruction>Deterministic test scene.</instruction></composition></generation>
</window></windows><render/></page>''')
    render = doc.find('render')
    linework = Image.new('RGBA', (200, 200), 'white')
    ImageDraw.Draw(linework).line((30, 30, 120, 130), fill='black', width=3)
    for index, name in enumerate(('bedroom', 'window-glass', 'window', 'eli')):
        path = f'04_objects/{name}/foglar/P12W1-{name}.png'
        target = project/path; target.parent.mkdir(parents=True)
        image = linework.copy() if index == 0 else Image.new('RGBA', (200, 200))
        image.save(target, dpi=(600, 600))
        ET.SubElement(render, 'layer', key=name, id=f'P12W1-{name}', window='P12W1',
                      image=path, scale='0.5', disabled='false')
        obj = ET.SubElement(doc.find('windows/window/scene'), 'object', id=name, source='/my-red-star/'+path)
        ET.SubElement(obj, 'description').text = name
    target = project/source; target.parent.mkdir(parents=True); linework.save(target, dpi=(600, 600))
    ET.SubElement(render, 'layer', key='composition', id='P12W1-composition', window='P12W1',
                  image=source, scale='0.5', disabled='true', compositionRole='foglar')
    fingerprints = {'layers':layers_hash(project,doc,'P12W1'),
                    'composition':composition_hash(project,doc,'P12W1',source)}
    for mode in ('layers','composition'):
        for role, alpha in (('lazura-ai',50),('lazura-python',80)):
            suffix = '-python' if role == 'lazura-python' else ''
            path = f'03_composition/lazura/012_013/P12W1{suffix}-{mode}.png'
            target = project/path; target.parent.mkdir(parents=True,exist_ok=True)
            Image.new('RGBA',(200,200),(0,0,0,alpha)).save(target,dpi=(600,600))
            node = ET.SubElement(render,'layer',key=role+'-'+mode,id=role+'-'+mode,window='P12W1',
                image=path,scale='0.5',blendMode='multiply',compositionRole=role,
                disabled='false' if mode=='layers' and role=='lazura-python' else 'true',
                lazuraSourceMode=mode,lazuraSourceHash=fingerprints[mode])
            if mode=='composition':
                node.set('compositionSource',source)
                from orchestrator.layer_editor import revision
                node.set('compositionSourceHash',revision((project/source).read_bytes()))
    # Legacy diagonal panel without a Foglar or any separate object layers.
    legacy='03_composition/storyboard/012_013/P12W4-03.png'
    target=project/legacy;target.parent.mkdir(parents=True);Image.new('RGBA',(200,200),(180,180,180,255)).save(target,dpi=(600,600))
    panel=ET.fromstring(f'''<window id="P12W4" version="1" renderMode="composition">
<geometry type="diagonal"><position x="100" y="0"/><size width="100" height="100"/>
<clip x0="100" y0="0" x1="200" y1="100"/><clipPolygon><point x="100" y="0"/><point x="200" y="0"/><point x="100" y="100"/></clipPolygon></geometry>
<camera view="front"/><scene/><generation output="/my-red-star/{legacy}"><composition><instruction>Storyboard-only diagonal panel.</instruction></composition></generation></window>''')
    doc.find('windows').append(panel)
    layer=ET.SubElement(render,'layer',key='storyboard-only',id='P12W4-composition',window='P12W4',image=legacy,x='100',scale='0.5')
    import copy
    for tag in ('clip','clipPolygon'):layer.append(copy.deepcopy(panel.find('geometry/'+tag)))
    target = project/'02_pages/page12.xml'; target.parent.mkdir(); target.write_text(xml.serialize(doc))
    # An unbound green-key asset for the standalone Objects workspace.
    green = project/'04_objects/test-subject/foglar/P12W1-test-subject.png'
    green.parent.mkdir(parents=True)
    bitmap = Image.new('RGBA',(200,160),(0,254,0,255))
    ImageDraw.Draw(bitmap).ellipse((55,20,145,140),fill='white',outline='black',width=2)
    bitmap.save(green,dpi=(600,600))
    # Never load the real artifacts/.env. Missing credentials prevent any paid call.
    env = {'OPENAI_API_KEY':'','ORCHESTRATOR_MODEL':''}
    application = create_app(project,env,service=PlanningService(project,env),port=PORT)


def finish_drawing():
    """A real pending drawing job and disabled XML slot, without image API calls."""
    import copy
    import uuid
    from datetime import datetime, timezone
    from orchestrator.composition_jobs import write
    path=project/'02_pages/page12.xml';doc=xml.read(path)
    source='03_composition/foglar/012_013/P12W4-02.png'
    target=project/source;target.parent.mkdir(parents=True,exist_ok=True)
    Image.new('RGBA',(200,200),(40,80,120,255)).save(target,dpi=(600,600))
    layer=ET.SubElement(doc.find('render'),'layer',key='drawing-proposal',id='P12W4-02-composition',window='P12W4',
        image=source,x='100',scale='0.5',disabled='true')
    panel=doc.find("windows/window[@id='P12W4']")
    for tag in ('clip','clipPolygon'):layer.append(copy.deepcopy(panel.find('geometry/'+tag)))
    path.write_text(xml.serialize(doc))
    identifier=uuid.uuid4().hex;folder=project/'cache/composition-jobs'/identifier
    write(folder/'job.json',{'id':identifier,'page':12,'window':4,'style':'foglar',
        'created':datetime.now(timezone.utc).isoformat(),'previous':None,'component_mode':True})
    write(folder/'result.json',{'result':{'output':source}})


def finish_washes(wash_type='soft'):
    """Exercise real worker publication with deterministic PNGs, never an API call."""
    import io
    import uuid
    from datetime import datetime, timezone
    from orchestrator import lazura, lazura_assets
    from orchestrator.lazura_store import write, cleanup
    from orchestrator.layer_editor import revision
    from render.lazura_source import export_layers
    doc = xml.read(project/'02_pages/page12.xml')
    raw, placement = export_layers(project, doc, 'P12W1', 2)
    with Image.open(io.BytesIO(raw)) as image:
        size = list(image.size)
    manifest = {'source_mode':'layers', 'wash_type':wash_type, 'source':'layers:P12W1', 'source_sha256':revision(raw),
        'source_fingerprint':layers_hash(project,doc,'P12W1'), 'generation_ppi':600,
        'source_px':size, 'output_px':size, 'registration':placement, 'python_method':'smooth'}
    identifiers = [uuid.uuid4().hex, uuid.uuid4().hex]
    outcomes = []
    for index, (kind, style, alpha) in enumerate((('ai','lazura',100),('python','lazura-python',130))):
        folder = project/f'cache/lazura/{kind}-{identifiers[index]}'
        job = {'id':identifiers[index], 'page':12, 'window':1, 'style':style,
            'created':datetime.now(timezone.utc).isoformat(), 'previous':'layers:P12W1',
            'source_mode':'layers', 'wash_type':wash_type, 'storage':'xml', 'component_mode':True}
        if index:
            job.update(ai_job=identifiers[0], paired=True)
        stream = io.BytesIO()
        Image.new('RGBA',size,(0,0,0,alpha)).save(stream,format='PNG',dpi=(600,600))
        output = lazura_assets.install(project,12,1,stream.getvalue(),'layers',python=bool(index),wash_type=wash_type)
        result = {'output':output, 'wash_type':wash_type, 'sampling':{'sha256':revision(stream.getvalue()),
            'returned_px':size, 'samples_per_output_pixel':[1,1]}, 'generation_ppi':600,
            'output_px':size, 'source':manifest['source'], 'source_sha256':manifest['source_sha256']}
        if index:
            result['wash_sha256'] = result['sampling']['sha256']
        else:
            result.update(python_job=identifiers[1], python_method='smooth')
        write(folder/'job.json',job)
        write(folder/'inputs/manifest.json',manifest)
        if index:
            write(folder/'result.json',{'result':result})
        outcomes.append((folder,result))
    lazura.complete(project,outcomes[0][0],{'result':outcomes[0][1]})
    cleanup(project,outcomes[0][0])


async def app(scope, receive, send):
    if scope['type']=='http' and scope['path'].startswith('/__test__/'):
        if scope['path']=='/__test__/ordinary-daniel' and scope['method']=='POST':
            path=project/'02_pages/page12.xml';doc=xml.read(path)
            for folder,color in (('foglar','red'),('middle','orange'),('fat','blue')):
                source=f'04_objects/daniel/{folder}/pose.png'
                target=project/source;target.parent.mkdir(parents=True,exist_ok=True)
                Image.new('RGBA',(200,200),color).save(target,dpi=(600,600))
            node=doc.find("render/layer[@key='bedroom']")
            node.set('image','04_objects/daniel/foglar/pose.png');node.set('label','Daniel')
            fallback='04_objects/daniel/foglar/no-fat.png'
            image=Image.new('RGBA',(200,200));ImageDraw.Draw(image).rectangle((150,150,199,199),fill='green')
            image.save(project/fallback,dpi=(600,600))
            ET.SubElement(doc.find('render'),'layer',key='fallback',id='fallback',window='P12W1',image=fallback,scale='0.5')
            for node in doc.findall('render/layer'):
                if node.get('lazuraSourceMode'):node.set('disabled','true')
            path.write_text(xml.serialize(doc))
            (project/'02_pages/page13.xml').write_text(xml.serialize(doc).replace('page12','page13').replace('id="P12W','id="P13W').replace('window="P12W','window="P13W'))
        if scope['path']=='/__test__/reader-book' and scope['method']=='POST':
            for number,color in ((2,'lightblue'),(3,'lightcoral'),(4,'lightgreen')):
                source=f'04_objects/reader/page{number}.png'
                target=project/source;target.parent.mkdir(parents=True,exist_ok=True)
                Image.new('RGB',(100,140),color).save(target)
                (project/f'02_pages/page{number}.xml').write_text(f'''<page id="page{number}" version="2" width="100" height="140" dpi="300">
<story format="markdown">Reader text {number}.</story><windows><window id="P{number}W1" version="1">
<geometry type="rectangle"><position x="0" y="0"/><size width="100" height="140"/><clip x0="0" y0="0" x1="100" y1="140"/></geometry>
<description>Reader scene {number}.</description><scene/></window></windows>
<render><layer key="art" id="art" image="{source}"/></render></page>''')
        if scope['path']=='/__test__/export-book' and scope['method']=='POST':
            (project/'02_pages/page13.xml').write_text('''<page id="page13" version="2" width="200" height="100" dpi="300">
<story format="markdown"># Export test\n\nČerstvý příběh třinácté stránky.</story>
<windows><window id="P13W1" version="1"><geometry type="rectangle" anchor="top_left"><position x="0" y="0"/><size width="200" height="100"/><clip x0="0" y0="0" x1="200" y1="100"/></geometry><description>Aktuální scéna s háčky a čárkami.</description>
<scene/><generation><bubbles><bubble speaker="daniel"><text>Díky za pomoc.</text></bubble></bubbles></generation>
</window></windows><render><layer key="export-art" id="export-art" image="04_objects/bedroom/foglar/P12W1-bedroom.png"/></render></page>''')
        if scope['path']=='/__test__/layer-foglar' and scope['method']=='POST':
            import yaml
            path=project/'02_pages/page12.xml';doc=xml.read(path)
            node=doc.find("render/layer[@key='bedroom']")
            source='04_objects/bedroom/storyboard/P12W1-bedroom.png'
            target=project/source;target.parent.mkdir(parents=True)
            target.write_bytes((project/node.get('image')).read_bytes())
            node.set('image',source)
            (project/'04_objects/bedroom/bedroom.yaml').write_text(yaml.safe_dump({'styles':{
                'storyboard':{'P12W1-bedroom':{'image':source,'description':'Test room shell.'}},
                'foglar':{'P12W1-bedroom':{'image':'04_objects/bedroom/foglar/P12W1-bedroom.png'}}}}))
            path.write_text(xml.serialize(doc))
        if scope['path']=='/__test__/finish-layer-foglar' and scope['method']=='POST':
            import yaml
            from orchestrator import layer_foglar
            from orchestrator.composition_jobs import write
            from orchestrator.layer_editor import revision
            job_path,job=list(layer_foglar.records(project))[-1]
            source='04_objects/bedroom/foglar/P12W1-bedroom-02.png'
            target=project/source
            Image.new('RGBA',(400,400),(220,220,220,255)).save(target,dpi=(600,600))
            catalog=project/'04_objects/bedroom/bedroom.yaml';data=yaml.safe_load(catalog.read_text())
            data['styles']['foglar']['P12W1-bedroom-02']={'image':source,'status':'generated'}
            catalog.write_text(yaml.safe_dump(data))
            write(job_path.parent/'result.json',{'result':{'output':source,'sha256':revision(target.read_bytes())}})
        if scope['path']=='/__test__/mixed-scene-layers' and scope['method']=='POST':
            path=project/'02_pages/page12.xml';doc=xml.read(path)
            doc.find("windows/window[@id='P12W4']").set('renderMode','layers')
            doc.find("render/layer[@key='storyboard-only']").set('label','Astrid')
            source='04_objects/fluff/storyboard/P12W4-fluff.png'
            target=project/source;target.parent.mkdir(parents=True)
            image=Image.new('RGBA',(200,200));ImageDraw.Draw(image).ellipse((12,12,20,20),fill='black')
            image.save(target,dpi=(600,600))
            ET.SubElement(doc.find('render'),'layer',key='fluff',id='P12W4-fluff',window='P12W4',
                          image=source,x='100',scale='0.5')
            path.write_text(xml.serialize(doc))
        if scope['path']=='/__test__/text-proposal' and scope['method']=='POST':
            path=project/'02_pages/page12.xml';doc=xml.read(path)
            panel=doc.find("windows/window[@id='P12W4']");panel.set('renderMode','layers')
            composition=panel.find('generation/composition')
            ET.SubElement(composition,'instruction').text='Druhý odstavec s háčky a čárkami.'
            layer=doc.find("render/layer[@key='storyboard-only']")
            layer.attrib.pop('image');layer.set('description','true')
            path.write_text(xml.serialize(doc))
        if scope['path']=='/__test__/empty-composition' and scope['method']=='POST':
            path=project/'02_pages/page12.xml';doc=xml.read(path)
            doc.find("windows/window[@id='P12W4']").set('renderMode','composition')
            doc.find("render/layer[@key='storyboard-only']").set('disabled','true')
            path.write_text(xml.serialize(doc))
        if scope['path']=='/__test__/text-proposal-scene' and scope['method']=='POST':
            path=project/'02_pages/page12.xml';doc=xml.read(path)
            panel=doc.find("windows/window[@id='P12W4']")
            panel.find('camera').set('position','OLD_KNEE kamera se starou pózou.')
            actor=ET.SubElement(panel.find('scene'),'object',id='Daniel')
            ET.SubElement(actor,'box',x='0',y='0',width='20',height='20')
            ET.SubElement(actor,'description').text='OLD_KNEE pokrčené koleno ze starého plánu.'
            ET.SubElement(actor,'orientation',movement='OLD_KNEE pohyb.')
            path.write_text(xml.serialize(doc))
        if scope['path']=='/__test__/underpaints' and scope['method']=='POST':
            path = project/'02_pages/page12.xml'; doc = xml.read(path); render = doc.find('render')
            room = doc.find("render/layer[@key='bedroom']")
            Image.new('RGBA',(200,200),'black').save(project/room.get('image'))
            for subject,box in (('eli',(50,50,150,150)),('kitchen',(10,10,30,30))):
                name = f'05_masks/{subject}/foglar/P12W1-{subject}-mask.png'
                target = project/name;target.parent.mkdir(parents=True)
                mask = Image.new('RGBA',(200,200));ImageDraw.Draw(mask).rectangle(box,fill='white');mask.save(target)
                node = ET.Element('layer',key=subject+'-underpaint',id=subject+'-underpaint',window='P12W1',
                                  label=subject+' – podmalba',image=name,scale='0.5')
                render.insert(1,node)
            path.write_text(xml.serialize(doc))
        if scope['path']=='/__test__/group-layers' and scope['method']=='POST':
            import copy
            path = project/'02_pages/page12.xml'; doc = xml.read(path)
            first = doc.find("render/layer[@key='bedroom']")
            second = copy.deepcopy(first); second.set('key','bedroom-door'); second.set('id','P12W1-bedroom-door')
            for node,label,bounds in ((first,'Okno',(0,0,40,100)),(second,'Dveře',(40,0,100,100))):
                node.set('group','Pozadí');node.set('label',label)
                ET.SubElement(node,'clip',dict(zip(('x0','y0','x1','y1'),map(str,bounds))))
            doc.find('render').insert(1,second)
            path.write_text(xml.serialize(doc))
        if scope['path']=='/__test__/interleaved-washes' and scope['method']=='POST':
            path=project/'02_pages/page12.xml';doc=xml.read(path);render=doc.find('render')
            ai=render.find("layer[@key='lazura-ai-layers']")
            render.remove(ai);render.insert(1,ai)
            person=render.find("layer[@key='eli']")
            person.set('group','Pozadí');person.set('label','Postava')
            render.find("layer[@key='bedroom']").set('group','Pozadí')
            render.find("layer[@key='window-glass']").set('group','Pozadí')
            # A wash between same-named groups must remain visible between them.
            fingerprint=layers_hash(project,doc,'P12W1')
            for node in render:
                if node.get('lazuraSourceMode')=='layers':node.set('lazuraSourceHash',fingerprint)
            path.write_text(xml.serialize(doc))
        if scope['path']=='/__test__/foglar' and scope['method']=='POST':
            target=project/'03_composition/foglar/012_013/P12W4.png'
            Image.new('RGBA',(200,200),(80,80,80,255)).save(target,dpi=(600,600))
        if scope['path']=='/__test__/missing-composition' and scope['method']=='POST':
            (project/'03_composition/storyboard/012_013/P12W4-03.png').unlink()
        if scope['path']=='/__test__/finish-lazura' and scope['method']=='POST':
            finish_washes()
        if scope['path']=='/__test__/finish-drawing' and scope['method']=='POST':
            finish_drawing()
        if scope['path']=='/__test__/large-window-history' and scope['method']=='POST':
            path=project/'02_pages/page12.xml';doc=xml.read(path)
            from render import composition_snapshot
            panel=doc.find("windows/window[@id='P12W4']")
            output=project/panel.find('generation').get('output').removeprefix('/my-red-star/')
            frozen=composition_snapshot.capture(project,doc,'P12W4',xml.window_manifest(panel)['P12W4'],output)
            # The immutable history grows independently of the live description.
            frozen['Description']='Archivovaný podklad. '*4000
            frozen['Composition']=[frozen['Description']]
            frozen.pop('Camera',None)
            composition_snapshot.record(project,doc,'P12W4',output,frozen)
            path.write_text(xml.serialize(doc))
        if scope['path']=='/__test__/delete-composition-png' and scope['method']=='POST':
            doc=xml.read(project/'02_pages/page12.xml')
            source=doc.find("windows/window[@id='P12W4']/generation").get('output')
            (project/source.removeprefix('/my-red-star/')).unlink()
        if scope['path']=='/__test__/finish-splattered' and scope['method']=='POST':
            finish_washes('splattered')
        if scope['path']=='/__test__/failed-splattered' and scope['method']=='POST':
            import uuid
            from datetime import datetime, timezone
            from orchestrator.lazura_store import write
            identifier=uuid.uuid4().hex;folder=project/f'cache/lazura/ai-{identifier}'
            write(folder/'job.json',{'id':identifier,'page':12,'window':1,'style':'lazura',
                'created':datetime.now(timezone.utc).isoformat(),'previous':'layers:P12W1',
                'source_mode':'layers','wash_type':'splattered','storage':'xml'})
            write(folder/'result.json',{'error':{'message':'Generování lazury selhalo. OpenAI je dočasně přetížené.'}})
        if scope['path']=='/__test__/change-wash-source' and scope['method']=='POST':
            for name in ('04_objects/bedroom/foglar/P12W1-bedroom.png',
                         '03_composition/foglar/012_013/P12W1.png'):
                Image.new('RGBA',(200,200),'#eeeeee').save(project/name,dpi=(600,600))
        if scope['path']=='/__test__/composition-paper' and scope['method']=='POST':
            path=project/'02_pages/page12.xml';doc=xml.read(path)
            base=doc.find("render/layer[@key='composition']");base.set('blendMode','normal')
            paper=ET.Element('layer',key='composition-paper',id='paper',window='P12W1')
            ET.SubElement(paper,'rule',width='100',thickness='100',fill='#ffffff')
            doc.find('render').insert(list(doc.find('render')).index(base),paper)
            path.write_text(xml.serialize(doc))
        if scope['path']=='/__test__/legacy-washes' and scope['method']=='POST':
            path=project/'02_pages/page12.xml';doc=xml.read(path)
            for node in doc.findall("render/layer[@window='P12W1']"):
                node.set('disabled','true');node.set('layersDisabled','true')
            name='04_objects/eli/lazura/P12W1-eli-02.png'
            target=project/name;target.parent.mkdir(parents=True,exist_ok=True)
            Image.new('RGBA',(200,200),(0,0,0,90)).save(target,dpi=(600,600))
            ET.SubElement(doc.find('render'),'layer',key='legacy-ai',id='legacy-ai',
                window='P12W1',image=name,scale='0.5',label='Lazura AI – původní',
                disabled='true',layersDisabled='true')
            for index,(name,label) in enumerate((
                    ('04_objects/eli/lazura/P12W1-eli-shirt.png','Košile'),
                    ('03_composition/lazura/012_013/P12W1-old-shadow-layers.png','Stíny'))):
                target=project/name;target.parent.mkdir(parents=True,exist_ok=True)
                Image.new('RGBA',(200,200),(0,0,0,50+index*30)).save(target,dpi=(600,600))
                ET.SubElement(doc.find('render'),'layer',key=f'legacy-{index}',id=f'legacy-{index}',
                    window='P12W1',image=name,scale='0.5',group='Lazura Python 2',label=label,
                    blendMode='normal' if index==0 else 'multiply',disabled='false',layersDisabled='false')
            path.write_text(xml.serialize(doc))
        if scope['path']=='/__test__/reset' and scope['method']=='POST':
            reset()
        if scope['path']=='/__test__/state':
            doc = xml.read(project/'02_pages/page12.xml')
            data = {'layers':{node.get('key'):node.get('disabled')!='true' for node in doc.findall('render/layer')},
                    'xml_sha256':__import__('hashlib').sha256((project/'02_pages/page12.xml').read_bytes()).hexdigest(),
                    'positions':{n.get('key'):float(n.get('x',0)) for n in doc.findall('render/layer')},
                    'brightness':{n.get('key'):float(n.get('brightness',0)) for n in doc.findall('render/layer')},
                    'assets':{str(p.relative_to(project)):__import__('hashlib').sha256(p.read_bytes()).hexdigest()
                              for directory in ('03_composition','04_objects') for p in (project/directory).rglob('*.png')},
                    'usage_created':(project/'orchestrator/usage.json').exists()}
        else:
            data = {'ready':True}
        await JSONResponse(data)(scope,receive,send)
        return
    if scope['type']=='http' and scope['method']=='POST' and scope['path'].endswith('/layers/foglar'):
        # Exercise the real job submission, but never spawn an image worker in browser tests.
        from unittest.mock import Mock, patch
        with patch('orchestrator.layer_foglar.subprocess.Popen',return_value=Mock(pid=os.getpid())):
            await application(scope,receive,send)
        return
    await application(scope,receive,send)


if __name__=='__main__':
    reset()
    try:
        uvicorn.run(app,host='127.0.0.1',port=PORT,access_log=False)
    finally:
        temporary.cleanup()
