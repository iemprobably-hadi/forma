"""Forma desktop service. Local use with trusted documents only."""
import hmac
import csv, io, json, os, shutil, subprocess, tempfile, threading, webbrowser, sys
from pathlib import Path
from xml.etree import ElementTree as ET
from defusedxml.ElementTree import parse as safe_xml
from urllib.parse import quote
from flask import Flask, request, jsonify, send_file, abort
from PIL import Image, ImageOps
import pymupdf as pdf
import pillow_heif
from openpyxl import load_workbook, Workbook
from docx import Document
from pptx import Presentation
import imageio_ffmpeg

pillow_heif.register_heif_opener()
app = Flask(__name__, static_folder=None)
# Azure is an owner-only instance. Never accept anonymous conversion jobs.
cloud = os.getenv('FORMA_CLOUD') == '1'
password = os.environ.pop('FORMA_PASSWORD', '') if cloud else ''
hostname = os.getenv('FORMA_HOST', '').strip().lower()
if cloud and (len(password) < 32 or not hostname.endswith('.azurecontainerapps.io')):
    raise RuntimeError('Set FORMA_HOST and a strong FORMA_PASSWORD before startup')
limit = (20 if cloud else 180) * 1024**2
app.config.update(MAX_CONTENT_LENGTH=limit, TRUSTED_HOSTS=[hostname] if cloud else ['127.0.0.1','localhost'])

@app.before_request
def authorize():
    if not cloud:
        return
    if request.host.lower() != hostname:
        abort(400)
    credentials = request.authorization
    if not (credentials and credentials.type == 'basic' and credentials.username == 'hadi'
            and hmac.compare_digest((credentials.password or '').encode(), password.encode())):
        return 'Sign in to Forma', 401, {'WWW-Authenticate':'Basic realm="Forma"'}
    if request.method == 'POST' and request.origin != 'https://' + hostname:
        abort(403)

@app.after_request
def private_response(response):
    if cloud:
        response.headers.update({'Cache-Control':'no-store','X-Frame-Options':'DENY',
            'X-Content-Type-Options':'nosniff','Referrer-Policy':'no-referrer'})
    return response
ROOT = Path(__file__).resolve().parent.parent
lock = threading.Lock()
Image.MAX_IMAGE_PIXELS=40000000

def check(test, message='Unsupported option.'):
    if not test:
        raise ValueError(message)

def choice(value, names):
    check(value in names.split())
    return value

def run(args, timeout=120):
    result=subprocess.run([str(x) for x in args],cwd=str(Path(args[-1]).parent),stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=timeout)
    check(result.returncode==0,'Could not process this format. Check the input, codec and local dependencies.')

def office(src, dest, work):
    exe=shutil.which('libreoffice') or shutil.which('soffice')
    if not exe:
        for p in [r'C:\Program Files\LibreOffice\program\soffice.exe','/Applications/LibreOffice.app/Contents/MacOS/soffice']:
            if Path(p).exists(): exe=p
    check(exe,'Install LibreOffice to convert Office documents.')
    target=work/'converted'
    target.mkdir()
    args=[exe,'-env:UserInstallation='+(work/'profile').as_uri(),'--headless','--nologo','--norestore','--convert-to',dest.suffix[1:],'--outdir',target,src]
    run(args)
    generated = target/(src.stem+dest.suffix)
    check(generated.is_file(),'LibreOffice could not convert this file.')
    generated.replace(dest)

def data(src,dest):
    a,b=src.suffix[1:],dest.suffix[1:]
    if a=='xlsx':
        wb=load_workbook(src,read_only=True,data_only=True)
        rows=[list(r) for r in wb.active.values]
        wb.close()
    elif a=='xml':
        records=[{v.get('name',v.tag):v.text for v in entry} for entry in safe_xml(src).getroot()]
        keys=list(dict.fromkeys(k for r in records for k in r))
        rows=[keys]+[[r.get(k) for k in keys] for r in records]
    elif a in ['json','ndjson']:
        s=src.read_text(encoding='utf-8-sig')
        obj=json.loads(s) if a=='json' else [json.loads(l) for l in s.splitlines() if l.strip()]
        check(isinstance(obj,list) and all(isinstance(r,dict) for r in obj),'Use an array of records.')
        h=list(dict.fromkeys(k for r in obj for k in r))
        rows=[h]+[[r.get(k) for k in h] for r in obj]
    else:
        with src.open(encoding='utf-8-sig',newline='') as f:
            rows=list(csv.reader(f,delimiter='\t' if a=='tsv' else ','))
    check(rows and len(rows[0]) and len(rows)<200001,'Empty or oversized sheet.')
    h=[str(v) if v is not None else '' for v in rows[0]]
    check(all(h) and len(h)==len(set(h)) and all(len(r)==len(h) for r in rows),'Check headers and row widths.')
    if b=='xlsx':
        book=Workbook()
        for r,values in enumerate(rows,1):
            for c,v in enumerate(values,1):
                if isinstance(v,(dict,list)): v=json.dumps(v,ensure_ascii=False)
                cell=book.active.cell(r,c,v)
                if isinstance(v,str): cell.data_type='s'
        book.save(dest)
    elif b=='xml':
        root=ET.Element('records')
        for r in rows[1:]:
            entry=ET.SubElement(root,'record')
            for key,val in zip(h,r): ET.SubElement(entry,'field',name=key).text='' if val is None else str(val)
        ET.ElementTree(root).write(dest,encoding='utf-8')
    elif b in ['json','ndjson']:
        items=[dict(zip(h,r)) for r in rows[1:]]
        encode=lambda x:json.dumps(x,ensure_ascii=False,default=str)
        dest.write_text(encode(items) if b=='json' else '\n'.join(map(encode,items)),encoding='utf8')
    else:
        with dest.open('w',encoding='utf8',newline='') as f:
            csv.writer(f,delimiter='\t' if b=='tsv' else ',').writerows(rows)

def export(doc,dest,layout=None):
    fmt=dest.suffix
    if fmt=='.pptx':
        deck=Presentation()
        p=doc[0].rect
        deck.slide_width=9144000
        deck.slide_height=int(deck.slide_width*p.height/p.width)
        for page in doc:
            pic=page.get_pixmap(dpi=144).tobytes('png')
            slide=deck.slides.add_slide(deck.slide_layouts[6])
            r=page.rect
            scale=min(deck.slide_width/r.width,deck.slide_height/r.height)
            w,h=int(r.width*scale),int(r.height*scale)
            slide.shapes.add_picture(io.BytesIO(pic),(deck.slide_width-w)//2,(deck.slide_height-h)//2,w,h)
        deck.save(dest)
    elif fmt=='.docx':
        word=Document()
        if layout=='facsimile':
            from docx.shared import Pt
            s=word.sections[0]
            s.page_width=Pt(doc[0].rect.width)
            s.page_height=Pt(doc[0].rect.height)
            s.left_margin=s.right_margin=s.top_margin=s.bottom_margin=Pt(0)
            for i,p in enumerate(doc):
                par=word.add_paragraph()
                par.paragraph_format.page_break_before=bool(i)
                par.paragraph_format.space_before=par.paragraph_format.space_after=Pt(0)
                par.alignment=1
                run=par.add_run()
                run.font.size=Pt(1)
                scale=min((s.page_width.pt-1)/p.rect.width,(s.page_height.pt-6)/p.rect.height)
                run.add_picture(io.BytesIO(p.get_pixmap(dpi=144).tobytes('png')),width=Pt(p.rect.width*scale))
            word.save(dest)
            return
        check(any(p.get_text().strip() for p in doc),'No text found. Run OCR first.')
        for i,p in enumerate(doc):
            if i: word.add_page_break()
            for block in p.get_text('blocks',sort=True):
                if block[6]==0: word.add_paragraph(block[4].strip())
        word.save(dest)
    elif fmt=='.xlsx':
        wb=Workbook()
        wb.remove(wb.active)
        for i,p in enumerate(doc):
            for j,t in enumerate(p.find_tables().tables):
                ws=wb.create_sheet(f'Page {i+1} table {j+1}')
                for r,row in enumerate(t.extract(),1):
                    for c,v in enumerate(row,1):
                        if v is not None: ws.cell(r,c,v).data_type='s'
        check(len(wb.sheetnames),'No tables detected. Try text export instead.')
        wb.save(dest)
    else:
        fmtname='html' if fmt=='.html' else 'text'
        text='\n\n'.join((f'## Page {i+1}\n\n' if fmt=='.md' else '')+p.get_text(fmtname,sort=True) for i,p in enumerate(doc))
        check(any(p.get_text().strip() for p in doc),'No text found. Run OCR first.')
        dest.write_text(text,encoding='utf-8')

def pdfwork(k,src,dest,o):
    with pdf.open(src) as doc:
        check(doc.is_pdf and len(doc)>0,'Invalid PDF.')
        pwd=o.get('password','')
        params=dict(garbage=4,deflate=True)
        if k=='unlock':
            check(doc.needs_pass and pwd and doc.authenticate(pwd),'A matching password is required.')
            params['encryption']=pdf.PDF_ENCRYPT_NONE
        else:
            check(not doc.needs_pass,'Open this document with its password first.')
        if k=='protect':
            check(0<len(pwd.encode())<=40,'Use a password of 1 to 40 bytes.')
            params.update(encryption=pdf.PDF_ENCRYPT_AES_256,user_pw=pwd,owner_pw=pwd)
        elif k=='redact':
            phrase=o.get('word','')
            check(bool(phrase.strip()),'Type a phrase.')
            count=0
            for p in doc:
                for rect in p.search_for(phrase):
                    p.add_redact_annot(rect,fill=(0,0,0))
                    count+=1
                p.apply_redactions()
            check(count,'No matching text found.')
            doc.scrub(metadata=True,embedded_files=True,hidden_text=True)
        elif k=='compress':
            doc.rewrite_images(dpi_threshold=155,dpi_target=144,quality=max(1,min(100,int(o['quality']))))
            params.update(use_objstms=1,deflate_images=True,deflate_fonts=True)
        elif k in ['frompdf','text']: return export(doc,dest,o.get('layout'))
        elif k=='ocr':
            exe=shutil.which('tesseract')
            check(exe,'Install Tesseract with English data and add it to PATH.')
            with pdf.open() as result:
                for i,p in enumerate(doc):
                    pic=dest.parent/f'page{i}.png'
                    p.get_pixmap(dpi=200).save(pic)
                    subprocess.run([exe,str(pic),str(pic.with_suffix('')),'-l','eng','pdf'],check=True,timeout=90,capture_output=True)
                    with pdf.open(pic.with_suffix('.pdf')) as one: result.insert_pdf(one)
                result.save(dest,**params)
            return
        doc.save(dest,**params)
        if k=='compress' and dest.stat().st_size>=src.stat().st_size:
            raise ValueError('The original is already smaller. Keep it or try lower quality.')

@app.get('/')
def home():
    if not cloud:
        return send_file(ROOT/'index.html')
    return (ROOT/'index.html').read_text(encoding='utf-8').replace('data-azure="off"', 'data-azure="on"', 1)

@app.post('/convert/<k>')
def convert(k):
    if request.headers.get('X-Forma')!='local' or (not cloud and request.headers.get('Origin') not in (None,request.host_url.rstrip('/'))):
        abort(403)
    with lock,tempfile.TemporaryDirectory() as td:
        work=Path(td)
        try:
            options=json.loads(request.form['settings'])
            files=request.files.getlist('file')
            check(files and (k=='photo' or len(files)==1))
            inputs={'img':'jpg jpeg png webp gif avif heic heif bmp tiff tif','data':'csv json ndjson tsv xml xlsx','doc':'doc docx odt rtf txt html htm md','topdf':'doc docx odt rtf txt html htm csv xls xlsx ppt pptx ods odp','audio':'mp3 wav ogg m4a aac mp4 webm mkv mov avi flac','video':'mp4 webm mkv mov avi'}
            inputs['photo']=inputs['img']
            outputs={'img':('format','png jpg webp bmp avif heic tiff'),'doc':('doc','html pdf rtf docx txt odt'),'frompdf':('output','pptx xlsx docx'),'data':('data',inputs['data']),'audio':('audio','mp3 ogg flac aac wav'),'video':('video','gif mp4 webm mov'),'text':('text','txt md html')}
            if k in outputs:
                field,values=outputs[k];fmt=choice(options[field],values)
            else:
                choice(k,'topdf photo unlock protect compress redact fix ocr');fmt='pdf'
            dest=work/('result.'+fmt)
            sources=[]
            for i,f in enumerate(files):
                suffix=choice(Path(f.filename).suffix[1:].lower(),inputs.get(k,'pdf'))
                src=work/f'in{i}.{suffix}'
                f.save(src)
                sources.append(src)
            if k in ['doc','topdf']: office(src,dest,work)
            elif k=='data': data(src,dest)
            elif k in ['audio','video']:
                exe=shutil.which('ffmpeg') or imageio_ffmpeg.get_ffmpeg_exe()
                args=['-vn'] if k=='audio' else ['-vf','fps=15,scale=min(720\\,iw):-2'] if fmt=='gif' else ['-vf','pad=ceil(iw/2)*2:ceil(ih/2)*2','-pix_fmt','yuv420p']
                run([exe,'-nostdin','-v','error','-protocol_whitelist','file,pipe','-i',src,*args,dest])
            elif k=='img':
                with Image.open(src) as im:
                    pic=ImageOps.exif_transpose(im)
                    w=int(options.get('width') or pic.width)
                    h=max(1,round(w*pic.height/pic.width))
                    check(0<w<=10000 and w*h<40000000,'Image too large.')
                    pic=pic.resize((w,h),Image.Resampling.LANCZOS)
                    if fmt in ['jpg','heic','bmp']: pic=pic.convert('RGB')
                    pic.save(dest,quality=max(1,min(100,int(options['quality']))))
            elif k=='photo':
                pics=[]
                for path in sources:
                    with Image.open(path) as im: pics.append(ImageOps.exif_transpose(im).convert('RGB'))
                pics[0].save(dest,save_all=True,append_images=pics[1:])
            else: pdfwork(k,src,dest,options)
            check(dest.is_file() and dest.stat().st_size>0,'No output produced.')
            name=Path(files[0].filename).stem[:90]+'-forma.'+fmt
            response=send_file(io.BytesIO(dest.read_bytes()),download_name=name,as_attachment=True,mimetype='application/octet-stream')
            response.headers['X-File']=quote(name)
            response.headers['Cache-Control']='no-store'
            return response
        except ValueError as e: return jsonify(error=str(e)[:170]),400
        except subprocess.TimeoutExpired:return jsonify(error='Conversion timed out.'),408
        except Exception:return jsonify(error='Could not read or convert this file. Check its format and required software.'),422

if __name__=='__main__':
    from waitress import serve
    print('Forma running at http://127.0.0.1:8765',flush=True)
    if '--open' in sys.argv:threading.Timer(1,webbrowser.open,args=['http://127.0.0.1:8765']).start()
    serve(app,host='0.0.0.0' if '--container' in sys.argv else '127.0.0.1',port=8765,max_request_body_size=limit)
