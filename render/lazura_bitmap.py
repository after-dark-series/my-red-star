"""Deterministic watercolor breakup of an existing pigment bitmap.

This is a material filter, not a new scene or a segmentation pass. Source
shading and registration remain the guide; the original file is never edited.
"""
import hashlib
import math
from pathlib import Path
import random
import xml.etree.ElementTree as ET

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageOps

from .lazura import noise, number


def _drop(layer, x, y, radius, opacity, rng, *, stretch=1):
    """One wet, uneven drop, with a denser drying edge and soft paper contact."""
    extent = math.ceil(radius*stretch*1.6+3)
    size = extent*2+1
    mask = Image.new('L', (size*3, size*3))
    angle = rng.random()*math.tau
    variation = .22 if radius >= 4 else .08
    lobes = [rng.uniform(1-variation, 1+variation) for _ in range(7)]
    points = []
    for i in range(56):
        part = i*len(lobes)/56
        index = int(part)
        mix = (1-math.cos((part-index)*math.pi))/2
        lobe = lobes[index]*(1-mix)+lobes[(index+1)%len(lobes)]*mix
        theta = i*math.tau/56
        a, b = math.cos(theta)*radius*lobe*stretch, math.sin(theta)*radius*lobe
        points.append(((extent+a*math.cos(angle)-b*math.sin(angle))*3,
                       (extent+a*math.sin(angle)+b*math.cos(angle))*3))
    ImageDraw.Draw(mask).polygon(points, fill=255)
    mask = mask.resize((size,size), Image.Resampling.LANCZOS).filter(ImageFilter.GaussianBlur(.28))
    rim = ImageChops.subtract(mask,mask.filter(ImageFilter.MinFilter(3)))
    body = mask.point(lambda v:round(v*opacity*.84))
    pooling = noise((size,size),max(2,radius*.6),rng).filter(ImageFilter.GaussianBlur(1))
    pooling = pooling.point(lambda v:round(195+v*60/255))
    body = ImageChops.multiply(body,pooling)
    pigment = ImageChops.add(body,rim.point(lambda v:round(v*opacity*.16)))
    bleed = pigment.filter(ImageFilter.GaussianBlur(.8)).point(lambda v:round(v*.24))
    pigment = ImageChops.lighter(pigment,bleed)
    x0, y0 = round(x)-extent, round(y)-extent
    bounds = (max(0,x0),max(0,y0),min(layer.width,x0+size),min(layer.height,y0+size))
    if bounds[0] >= bounds[2] or bounds[1] >= bounds[3]:
        return
    pigment = pigment.crop((bounds[0]-x0,bounds[1]-y0,bounds[2]-x0,bounds[3]-y0))
    layer.paste(ImageChops.lighter(layer.crop(bounds),pigment), bounds[:2])


def splatter(density, splashes, *, seed):
    """Agent-placed impact clusters, never a uniform spray over the whole scene."""
    layer = Image.new('L',density.size)
    rng = random.Random(f'{seed}:splashes')
    for splash in splashes:
        x, y = number(splash['x'],0,density.width-1), number(splash['y'],0,density.height-1)
        radius = number(splash['radius'],.5,100)
        reach = number(splash['reach'],1,500)
        opacity = number(splash['opacity'],0,1)
        drops = splash['drops']
        if type(drops) is not int or not 0 <= drops <= 100:
            raise ValueError('splash drops must be an integer in [0, 100]')
        # Empty or white inputs cannot acquire invented pigment. The recipe
        # selects real painted neighbourhoods; registration stays in source px.
        nearby = density.crop((max(0,int(x-reach)),max(0,int(y-reach)),
                               min(density.width,math.ceil(x+reach+1)),
                               min(density.height,math.ceil(y+reach+1))))
        if nearby.getextrema()[1] < 20:
            continue
        _drop(layer,x,y,radius,opacity,rng,stretch=rng.uniform(1,1.45))
        direction = rng.random()*math.tau
        for i in range(drops):
            # A directional fan mixed with a few stray satellites. Distances,
            # sizes and tones vary independently, with occasional larger drops.
            angle = direction+rng.gauss(0,.65) if i%4 else rng.random()*math.tau
            distance = radius*1.8+reach*rng.random()**.75
            r = rng.uniform(.9,2.8) if i%5 else rng.uniform(3,5.5)
            r *= max(.7,min(1.6,radius/7))
            _drop(layer,x+math.cos(angle)*distance,y+math.sin(angle)*distance,
                  r,opacity*rng.uniform(.4,1),rng,stretch=rng.uniform(1,1.4))
    return layer


def shadow_blooms(density, regions, *, seed):
    """Spread actual shadow pigment into connected, uneven wet passages."""
    layer = Image.new('L',density.size)
    rng = random.Random(f'{seed}:shadow-blooms')
    for region in regions:
        diffusion = number(region['diffusion'],1,100)
        strength = number(region['strength'],0,2)
        points = [(number(x,0,density.width-1),number(y,0,density.height-1))
                  for x,y in region['points']]
        if len(points) < 3:
            raise ValueError('A bloom needs at least three polygon points')
        padding = math.ceil(diffusion*3)
        bounds = (max(0,math.floor(min(x for x,y in points))-padding),
                  max(0,math.floor(min(y for x,y in points))-padding),
                  min(density.width,math.ceil(max(x for x,y in points))+padding+1),
                  min(density.height,math.ceil(max(y for x,y in points))+padding+1))
        source = density.crop(bounds)
        mask = Image.new('L',source.size)
        ImageDraw.Draw(mask).polygon([(x-bounds[0],y-bounds[1]) for x,y in points],fill=255)
        guide = ImageChops.multiply(source,mask).point(lambda v:max(0,v-18))
        if guide.getbbox() is None or not strength:
            continue
        # Work on a coarse flow field, retaining native source detail in the
        # original wash. Two propagation distances and a smooth water field
        # avoid both a uniform halo and detached round splatter marks.
        # Propagate where the shadow is wet, rather than spreading its darkest
        # pixel across the whole region. The latter creates dark airbrush blobs.
        coverage = guide.point(lambda v:255 if v >= 25 else 0)
        small = coverage.resize((max(1,math.ceil(source.width/4)),
                                 max(1,math.ceil(source.height/4))),Image.Resampling.BOX)
        near_size = max(3,round(diffusion/4)*2+1)
        far_size = max(5,round(diffusion/2)*2+1)
        near = small.filter(ImageFilter.MaxFilter(near_size)).resize(source.size,Image.Resampling.BICUBIC)
        far = small.filter(ImageFilter.MaxFilter(far_size)).resize(source.size,Image.Resampling.BICUBIC)
        water = noise(source.size,diffusion*1.2,rng).filter(ImageFilter.GaussianBlur(diffusion*.2))
        water = ImageOps.autocontrast(water,cutoff=1)
        flow = Image.composite(far,near,water)
        flow = flow.point(lambda v:round(255*max(0,min(1,(v-90)/70))))
        soft_edge = flow.filter(ImageFilter.GaussianBlur(diffusion*.24))
        dry_edge = flow.filter(ImageFilter.GaussianBlur(max(.7,diffusion*.045)))
        flow = Image.composite(soft_edge,dry_edge,water)
        # Dilute the actual selected pigment; let the existing wash retain all
        # its deeper shadows. Only the new wet passage receives this thin tone.
        histogram = guide.histogram()
        count = sum(histogram[1:])
        tone = min(95,sum(i*n for i,n in enumerate(histogram))/count*.65*strength)
        pigment = ImageChops.multiply(flow,water.point(lambda v:round(tone*(.58+.42*v/255))))
        paper = noise(source.size,max(3,diffusion*.2),rng).filter(ImageFilter.GaussianBlur(1.1))
        pigment = ImageChops.multiply(pigment,paper.point(lambda v:round(210+v*45/255)))
        pooling = ImageChops.subtract(flow,flow.filter(ImageFilter.GaussianBlur(1.8)))
        flow = ImageChops.add(pigment,pooling.point(lambda v:round(v*tone*.18/255)))
        layer.paste(ImageChops.lighter(layer.crop(bounds),flow),bounds[:2])
    return layer


def watercolor(image, *, blur=3, breakup=.55, bleed=1.5, droplets=85, seed=121451,
               splashes=(), blooms=()):
    """Diffuse pigment density, lift irregular dry passages and add sparse drops."""
    blur = number(blur, 0, 20)
    breakup = number(breakup, 0, 1)
    bleed = number(bleed, 0, 12)
    if type(droplets) is not int or not 0 <= droplets <= 1000:
        raise ValueError('droplets must be an integer in [0, 1000]')
    source = image.convert('RGBA')
    # Effective black pigment: opaque white and transparent RGB add no paint.
    density = ImageChops.multiply(source.getchannel('A'), ImageOps.invert(source.convert('L')))
    rng = random.Random(seed)
    soft = Image.blend(density, density.filter(ImageFilter.GaussianBlur(blur)), .82)
    broad = noise(source.size, 46, rng).filter(ImageFilter.GaussianBlur(9))
    medium = noise(source.size, 12, rng).filter(ImageFilter.GaussianBlur(2))
    wet = ImageOps.autocontrast(Image.blend(broad, medium, .35), cutoff=1)
    # Moderate broad pigment variation. Irregular lifted islands interrupt the
    # wash; narrow contour bands would make artificial veins across the scene.
    modulation = wet.point(lambda v: round(255 * (1-breakup*.58) + v*breakup*.58))
    painted = ImageChops.multiply(soft, modulation)
    dry_field = noise(source.size,4.5,rng).filter(ImageFilter.GaussianBlur(.8))
    dry_field = ImageOps.autocontrast(dry_field,cutoff=1)
    dry = dry_field.point(lambda v: round(255*max(0,min(1,(74-v)/34))*breakup*.38))
    dry_clusters = wet.point(lambda v:round(255*max(0,min(1,(115-v)/35))))
    dry = ImageChops.multiply(dry,dry_clusters)
    dry = dry.filter(ImageFilter.GaussianBlur(.55))
    painted = ImageChops.multiply(painted, ImageOps.invert(dry))
    drying_rim = ImageChops.subtract(dry.filter(ImageFilter.GaussianBlur(2.3)),dry)
    painted = ImageChops.add(painted,ImageChops.multiply(soft,drying_rim).point(lambda v:min(255,v*3)))
    grain = noise(source.size, .9, rng).filter(ImageFilter.GaussianBlur(.3))
    grain = grain.point(lambda v: round(255*(1-breakup*.24)+v*breakup*.24))
    painted = ImageChops.multiply(painted, grain)
    # Preserve the source's overall tonal weight while redistributing pigment.
    # Without this compensation a material filter merely whitens the picture.
    gain = 1/(1-breakup*.37)
    painted = painted.point(lambda v:min(255,round(v*gain)))
    if bleed:
        spread = soft.filter(ImageFilter.GaussianBlur(bleed*2))
        painted = ImageChops.lighter(painted, spread.point(lambda v: round(v*.18)))
    # Satellites stay near substantial changes of the original pigment. No
    # arbitrary spray over empty paper, facial features or new scene geometry.
    edge = ImageChops.subtract(density.filter(ImageFilter.MaxFilter(9)),
                               density.filter(ImageFilter.MinFilter(9)))
    paint = ImageDraw.Draw(painted)
    placed = 0
    for _ in range(droplets*160):
        if placed >= droplets:
            break
        x, y = rng.randrange(source.width), rng.randrange(source.height)
        if density.getpixel((x,y)) < 44 or edge.getpixel((x,y)) < 16:
            continue
        angle, distance = rng.random()*math.tau, rng.uniform(3, 15+bleed*2)
        x, y = round(x+math.cos(angle)*distance), round(y+math.sin(angle)*distance)
        if not (0 <= x < source.width and 0 <= y < source.height):
            continue
        radius = rng.uniform(1, 4) if placed % 7 else rng.uniform(3, 6)
        alpha = rng.randrange(40, 96)
        if painted.getpixel((x,y)) > alpha*.8:
            continue
        paint.ellipse((x-radius,y-radius,x+radius,y+radius), fill=alpha)
        placed += 1
    output = Image.new('RGBA', source.size, (0,0,0,0))
    if splashes:
        # A separate seed leaves the original filtered shading byte-identical
        # wherever the new splashes do not land. Splashes only add pigment.
        painted = ImageChops.lighter(painted,splatter(density,splashes,seed=seed))
    if blooms:
        painted = ImageChops.lighter(painted,shadow_blooms(density,blooms,seed=seed))
    output.putalpha(painted)
    return output


def generate(plan_path, output, *, root):
    from . import xml
    plan_path, output, root = Path(plan_path), Path(output), Path(root).resolve()
    raw = plan_path.read_bytes()
    plan = xml.parse(raw)
    if plan.tag != 'lazuraFilter' or plan.get('version') != '1':
        raise ValueError('Expected lazuraFilter version 1')
    xml.check(plan, {'version','id','image','sha256','blur','breakup','bleed','droplets','seed'}, {'notes','splash','bloom'})
    for note in plan.findall('notes'):
        xml.check(note)
    import re
    prefix = plan.get('id', '')
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9-]*', prefix):
        raise ValueError('Invalid filtered lazura ID')
    source = xml.confined(root, plan.get('image', ''))
    digest = hashlib.sha256(source.read_bytes()).hexdigest()
    if digest != plan.get('sha256'):
        raise ValueError('Source pigment changed: review the filter first')
    settings = {k:float(plan.get(k, default)) for k,default in
                [('blur','3'),('breakup','.55'),('bleed','1.5')]}
    settings.update(droplets=int(plan.get('droplets','85')),seed=int(plan.get('seed','121451')))
    splashes = []
    for node in plan.findall('splash'):
        xml.check(node,{'x','y','radius','reach','drops','opacity'})
        splash = {key:float(node.get(key,'')) for key in ('x','y','radius','reach','opacity')}
        splash['drops'] = int(node.get('drops',''))
        splashes.append(splash)
    blooms = []
    for node in plan.findall('bloom'):
        xml.check(node,{'diffusion','strength'},{'point'})
        for point in node:
            xml.check(point,{'x','y'})
        blooms.append({'diffusion':float(node.get('diffusion','')),
                       'strength':float(node.get('strength','')),
                       'points':[(float(p.get('x','')),float(p.get('y',''))) for p in node]})
    with Image.open(source) as image:
        painted = watercolor(image, **settings, splashes=splashes, blooms=blooms)
        dpi = image.info.get('dpi')
    output.mkdir(parents=True,exist_ok=True)
    target = output/f'{prefix}.png'
    painted.save(target, **({'dpi':dpi} if dpi else {}))
    manifest = ET.Element('lazuraFilterOutput',version='1',image=target.name,
        width=str(painted.width),height=str(painted.height),
        method=('watercolor-shadow-connected-blooms-v1' if blooms else
                'watercolor-breakup-with-clustered-splashes-v1' if splashes
                else 'watercolor-breakup-from-existing-pigment-v1'),
        generatorSha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        source=plan.get('image'),sourceSha256=digest,
        planSha256=hashlib.sha256(raw).hexdigest(),
        sha256=hashlib.sha256(target.read_bytes()).hexdigest())
    ET.SubElement(manifest,'settings',**{k:str(v) for k,v in settings.items()})
    for splash in splashes:
        ET.SubElement(manifest,'splash',**{k:str(v) for k,v in splash.items()})
    for bloom in blooms:
        node = ET.SubElement(manifest,'bloom',diffusion=str(bloom['diffusion']),strength=str(bloom['strength']))
        for x,y in bloom['points']:
            ET.SubElement(node,'point',x=str(x),y=str(y))
    ET.indent(manifest)
    (output/f'{prefix}-manifest.xml').write_bytes(ET.tostring(manifest,encoding='utf-8',xml_declaration=True))
    return manifest
