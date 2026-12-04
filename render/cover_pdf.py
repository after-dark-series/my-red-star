"""Export a physical cover from the canonical XML, with honest source preflight.

Plain opaque suffix text stays vector; earlier paint/effects are flattened.
No resampling is treated as an improvement to original asset resolution.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path

from PIL import Image, ImageCms, ImageDraw, ImageFont, ImageStat, ImageChops
from . import xml, text
from .cover_spec import read_spec
from .print import ROOT, render_object, _transform_layer, _parse_anchor, _parse_scale


def contains(outer, inner, epsilon=0.0):
    return all((inner[i] >= outer[i]-epsilon if i < 2 else inner[i] <= outer[i]+epsilon)
               for i in range(4))


def intersects(a, b):
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def vector_text(obj):
    if not obj.text_enabled:
        return False
    m = obj.to_metadata()
    return (not obj.text_spec['ink_wear'] and m.get('opacity',1)==1
            and not any(m.get(k) for k in ('gaussian_blur_px','blur_under_px','flip_x','flip_y','clip_polygon','clip_feather_px','effect'))
            and m.get('blend_mode','normal')=='normal')


def text_bounds(obj):
    m = obj.to_metadata()
    raster, anchor = _transform_layer(text.rasterize(obj.text_spec), m)
    x,y = m['position']
    ox,oy = round(x-anchor[0]),round(y-anchor[1])
    b = raster.getbbox()
    return (ox+b[0],oy+b[1],ox+b[2],oy+b[3])


def preflight(page, snapshots, spec):
    dpi=float(page.get('dpi','300')); factor=dpi/25.4
    report={'production_ready':True, 'physical_mm':[spec.width,spec.height],
            'pixel_size':[int(page.get('width')),int(page.get('height'))],
            'regions_mm':spec.regions, 'rasters':[], 'text':[], 'failures':[]}
    safe=[spec.regions[k] for k in ('back_safe','spine_safe','front_safe')]
    for item in snapshots:
        obj=item['object']; node=item['node']
        if obj.disabled: continue
        if not obj.text_enabled and not obj.rule_enabled:
            path=ROOT/obj.png_path
            with Image.open(path) as im: size=im.size
            sx,sy=_parse_scale(obj.to_metadata()['scale'])
            entry={'layer':node.get('key'),'path':str(obj.png_path), 'native_px':size,
                   'effective_dpi':[dpi/sx,dpi/sy],
                   'required_native_px_at_300':[math.ceil(size[0]*sx*300/dpi),math.ceil(size[1]*sy*300/dpi)],
                   'sha256':hashlib.sha256(path.read_bytes()).hexdigest()}
            report['rasters'].append(entry)
            if min(entry['effective_dpi'])<300-0.01:
                report['failures'].append(f"Low source resolution: {obj.png_path} ({min(entry['effective_dpi']):.1f} DPI)")
        if obj.text_enabled:
            bounds=[v/factor for v in text_bounds(obj)]
            sx,sy=_parse_scale(obj.to_metadata()['scale'])
            pt=obj.text_spec['font_size']*min(sx,sy)*72/dpi
            decorative=obj.to_metadata().get('opacity',1)<0.2
            entry={'layer':node.get('key'),'font_size_pt':pt,'ink_bounds_mm':bounds,'decorative':decorative}
            report['text'].append(entry)
            if not decorative:
                if pt<7: report['failures'].append(f'Text below 7 pt: {node.get("key")}')
                if not any(contains(b,bounds) for b in safe): report['failures'].append(f'Text outside safe regions: {node.get("key")}')
                if intersects(bounds,spec.regions['barcode']): report['failures'].append(f'Text overlaps barcode: {node.get("key")}')
    report['production_ready']=not report['failures']
    return report


class ColorConversion:
    def __init__(self, profile):
        self.profile=ImageCms.getOpenProfile(str(profile))
        if self.profile.profile.xcolor_space.strip()!='CMYK':
            raise ValueError('A CMYK output ICC profile is required')
        self.srgb=ImageCms.createProfile('sRGB')
        self.forward=ImageCms.buildTransform(self.srgb,self.profile,'RGB','CMYK',
            renderingIntent=ImageCms.Intent.RELATIVE_COLORIMETRIC,flags=ImageCms.Flags.BLACKPOINTCOMPENSATION)
        self.reverse=ImageCms.buildTransform(self.profile,self.srgb,'CMYK','RGB',
            renderingIntent=ImageCms.Intent.RELATIVE_COLORIMETRIC,flags=ImageCms.Flags.BLACKPOINTCOMPENSATION)

    def convert(self,image):
        return ImageCms.applyTransform(image.convert('RGB'),self.forward)

    def color(self,hexvalue):
        return tuple(v/255 for v in self.convert(Image.new('RGB',(1,1),hexvalue)).getpixel((0,0)))


def draw_vector_text(pdf,obj,dpi,colors):
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    spec=obj.text_spec; m=obj.to_metadata()
    name=spec['font']
    if name not in pdfmetrics.getRegisteredFontNames():
        pdfmetrics.registerFont(TTFont(name,str(text.font_path(name))))
    size,offset,options,glyphs=text.layout(spec)
    font=options['font']; ax,ay=_parse_anchor(m,*size)
    sx,sy=_parse_scale(m['scale']); x,y=m['position']; unit=72/dpi
    # PDF is y-up. Local coordinates below are in source glyph pixels.
    pdf.saveState()
    if m.get('clip'):
        x0,y0,x1,y1=m['clip']; path=pdf.beginPath()
        path.rect(x0*unit,-y1*unit,(x1-x0)*unit,(y1-y0)*unit)
        pdf.clipPath(path,stroke=0,fill=0)
    pdf.translate(x*unit,-y*unit)
    pdf.rotate(m.get('rotation_deg',0));pdf.scale(sx*unit,sy*unit)
    pdf.translate(-ax,ay)
    if glyphs is None:
        # Reproduce Pillow BASIC placement, line step and kerning, not PDF defaults.
        draw=ImageDraw.Draw(Image.new('L',(1,1)))
        step=(draw.multiline_textbbox((0,0),'A\nA',**options)[3]
              -draw.multiline_textbbox((0,0),'A',**options)[3])
        lines=spec['content'].split('\n'); widths=[font.getlength(s) for s in lines]
        glyphs=[]
        for row,line in enumerate(lines):
            start=(max(widths)-widths[row])*{'left':0,'center':.5,'right':1}[spec['align']]
            for i,ch in enumerate(line):
                # Include pair adjustment with the following glyph just as BASIC.
                xx=font.getlength(line[:i+1])-font.getlength(ch)
                glyphs.append(((start+xx,row*step),ch))
    pdf.setFillColorCMYK(*colors.color(spec['fill']))
    pdf.setStrokeColorCMYK(*colors.color(spec['stroke_fill']))
    pdf.setLineWidth(2*spec['stroke_width']);pdf.setLineJoin(1)
    ascent=font.getmetrics()[0]
    # Stroke first, fill second: PDF fill-and-stroke paints the pale outline over
    # thin stems, unlike Pillow, and would make this small text unreadable.
    for mode in ([1,0] if spec['stroke_width'] else [0]):
        for (gx,gy),ch in glyphs:
            t=pdf.beginText(gx+offset[0],-(gy+offset[1]+ascent))
            t.setFont(name,spec['font_size']);t.setTextRenderMode(mode)
            t.textOut(ch);pdf.drawText(t)
    pdf.restoreState()


def proof_guide(image,spec,dpi,path):
    out=image.copy();d=ImageDraw.Draw(out);f=dpi/25.4
    palette={'trim':'#d52035','spine':'#dd7700','back_safe':'#007eaf',
             'front_safe':'#007eaf','spine_safe':'#008353','barcode':'#b500ba'}
    for name,color in palette.items():
        d.rectangle(tuple(round(v*f) for v in spec.regions[name]),outline=color,width=5)
    box=spec.regions['barcode'];font=ImageFont.truetype(str(text.font_path('LiberationSans-Regular.ttf')),32)
    d.text((box[0]*f+12,box[1]*f+12),'AMAZON BARCODE\n50.8 × 30.48 mm',font=font,fill='#b500ba',stroke_width=2,stroke_fill='white')
    out.thumbnail((1800,1800))
    guide=Image.new('RGB',(out.width,out.height+110),'white');guide.paste(out)
    d=ImageDraw.Draw(guide);font=ImageFont.truetype(str(text.font_path('LiberationSans-Regular.ttf')),19)
    d.text((15,out.height+12),'RED: trim   ORANGE: spine   BLUE: front/back safe   GREEN: spine safe   MAGENTA: barcode',fill='#222222',font=font)
    d.text((15,out.height+41),'310.986 × 216.35 mm | exact A5 | 136 pages, cream | spine 8.636 mm | bleed 3.175 mm',fill='#222222',font=font)
    d.text((15,out.height+70),'CONTROL PREVIEW — source resolution and production status: see preflight.json.',fill='#9b251c',font=font)
    guide.save(path)


def export(source,output,profile):
    from reportlab.pdfgen.canvas import Canvas
    from reportlab.lib.utils import ImageReader
    page,_,snapshots=xml.page_documents(ROOT,source)
    spec=read_spec(page)
    if spec is None: raise ValueError('Source requires printCover metadata')
    report=preflight(page,snapshots,spec)
    active=[s['object'] for s in snapshots if not s['object'].disabled]
    split=len(active)
    while split and vector_text(active[split-1]): split-=1
    dpi=float(page.get('dpi','300')); size=report['pixel_size']
    base=Image.new('RGBA',size,'white')
    for obj in active[:split]: render_object(base,obj)
    complete=base.copy()
    for obj in active[split:]:render_object(complete,obj)
    complete=complete.convert('RGB');output.mkdir(parents=True,exist_ok=True)
    complete.save(output/'cover.png',dpi=(size[0]*25.4/spec.width,size[1]*25.4/spec.height))
    proof_guide(complete,spec,dpi,output/'cover-check.png')
    colors=ColorConversion(profile);cmyk=colors.convert(base)
    # Flattened, lossless DeviceCMYK image; no alpha or embedded ICC in PDF.
    cmyk.info.clear()
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    initial_font = 'SpecialElite-Regular.ttf'
    pdfmetrics.registerFont(TTFont(initial_font,str(text.font_path(initial_font))))
    pdf=Canvas(str(output/'cover-kdp.pdf'),initialFontName=initial_font,pagesize=(spec.width*72/25.4,spec.height*72/25.4),
               pageCompression=1,pdfVersion=(1,3),invariant=1)
    pdf.setTitle('Spící krása — Antoni Winter');pdf.setAuthor('Antoni Winter')
    pdf.setSubject('KDP cover layout proof; see preflight.json for source-resolution limitations')
    pdf.translate(0,spec.height*72/25.4)
    # A pixel is exactly 1/dpi inch; fractional outermost pixels are clipped by MediaBox.
    pdf.drawImage(ImageReader(cmyk),0,-size[1]*72/dpi,width=size[0]*72/dpi,height=size[1]*72/dpi)
    for obj in active[split:]:draw_vector_text(pdf,obj,dpi,colors)
    pdf.showPage();pdf.save()
    rgb_preview=complete.copy();rgb_preview.thumbnail((1800,1800))
    soft=ImageCms.applyTransform(colors.convert(rgb_preview),colors.reverse)
    soft.save(output/'cover-cmyk-softproof.png')
    comparison=Image.new('RGB',(rgb_preview.width*2,rgb_preview.height+40),'white')
    comparison.paste(rgb_preview,(0,40));comparison.paste(soft,(rgb_preview.width,40))
    draw=ImageDraw.Draw(comparison)
    draw.text((10,10),'RGB reference',fill='black');draw.text((rgb_preview.width+10,10),'CMYK round-trip soft proof',fill='black')
    comparison.save(output/'color-comparison.png')
    report.update({'vector_layers':[o.id for o in active[split:]],
        'cmyk_profile':ImageCms.getProfileDescription(colors.profile).strip(),
        'cmyk_profile_sha256':hashlib.sha256(profile.read_bytes()).hexdigest(),
        'cmyk_intent':'relative colorimetric + black point compensation; profile not embedded',
        'softproof_mean_absolute_rgb_difference':ImageStat.Stat(ImageChops.difference(rgb_preview,soft)).mean,
        'source_xml':str(source.relative_to(ROOT)),
        'source_xml_sha256':hashlib.sha256(source.read_bytes()).hexdigest()})
    (output/'preflight.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({'output':str(output),'production_ready':report['production_ready'],'failures':report['failures']},ensure_ascii=False,indent=2))
    return report


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source',type=Path,default=Path('02_pages/page0.xml'))
    parser.add_argument('--output',type=Path,default=Path('06_print/kdp-cover'))
    parser.add_argument('--cmyk-profile',type=Path,required=True)
    parser.add_argument('--allow-low-resolution-proof',action='store_true',help='Explicitly permit export of geometry proof from insufficient sources')
    args=parser.parse_args()
    page,_,snapshots=xml.page_documents(ROOT,args.source)
    spec=read_spec(page)
    if spec is None:parser.error('Source requires printCover')
    report=preflight(page,snapshots,spec)
    if any(not failure.startswith('Low source resolution:') for failure in report['failures']):
        parser.error('Layout preflight failed: '+ '; '.join(report['failures']))
    if report['failures'] and not args.allow_low_resolution_proof:
        parser.error('Original raster resolution is insufficient. Supply quality sources or explicitly use --allow-low-resolution-proof.')
    export(args.source.resolve(),args.output.resolve(),args.cmyk_profile.resolve())


if __name__=='__main__':main()
