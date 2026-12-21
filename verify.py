import sys,os,io,json,subprocess,wave,tempfile,shutil
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent/'backend'))
from server import app,pdf,Image,imageio_ffmpeg,load_workbook
client=app.test_client()
def convert(k,source,ext='pdf',expect=200,**options):
    r=client.post('/convert/'+k,data={'settings':json.dumps(options),'file':(io.BytesIO(source),'test.'+ext)},headers={'X-Forma':'local'})
    print(k,options.get(k,''),r.status_code,len(r.data),r.data[:125] if r.status_code!=200 else '',flush=True)
    assert r.status_code==expect
    return r.data
def opened(b):return pdf.open(stream=b,filetype='pdf')
d=pdf.open()
p=d.new_page()
p.insert_text((52,55),'PRIVATE EXAMPLE',fontsize=23)
for x in [40,180,320]:p.draw_line((x,100),(x,200))
for y in [100,150,200]:p.draw_line((40,y),(320,y))
for i,s in enumerate(['City','ID','Lahore','001']):p.insert_text((62+i%2*140,126+i//2*50),s)
png=io.BytesIO();Image.new('RGB',(900,1000),'red').save(png,'PNG')
p.insert_image((45,230,245,460),stream=png.getvalue())
s=d.tobytes()
assert len(opened(convert('compress',s,quality=55)))==1
assert len(opened(convert('fix',s)))==1
assert 'PRIVATE' not in opened(convert('redact',s,word='PRIVATE'))[0].get_text()
enc=convert('protect',s,password='sample')
assert opened(enc).needs_pass
convert('unlock',enc,password='incorrect',expect=400)
assert 'PRIVATE' in opened(convert('unlock',enc,password='sample'))[0].get_text()
assert b'Lahore' in convert('text',s,text='md')
for fmt in ['pptx','xlsx','docx']:
    data=convert('frompdf',s,output=fmt)
    assert data[:2]==b'PK'
    if shutil.which('soffice'):
        rendered=opened(convert('topdf',data,fmt))
        assert len(rendered)>=1
        if fmt in {'pptx','docx'}:
            assert len(rendered)==1
            if fmt=='docx':
                from docx import Document
                assert 'PRIVATE EXAMPLE' in ' '.join(x.text for x in Document(io.BytesIO(data)).paragraphs)
                assert 'Lahore' in rendered[0].get_text()
            else:
                from pptx import Presentation
                pres=Presentation(io.BytesIO(data))
                assert len(pres.slides)==1 and len(pres.slides[0].shapes)==1
                assert abs(pres.slide_width/pres.slide_height-p.rect.width/p.rect.height)<.01
            if os.getenv('FORMA_PROOFS'):
                rendered[0].get_pixmap(dpi=65).save(fmt+'.jpg')
                Path('example.'+fmt).write_bytes(data)
                Path('example-'+fmt+'.pdf').write_bytes(rendered.tobytes())
                p.get_pixmap(dpi=65).save('original.jpg')
if shutil.which('soffice'):
    fixed=convert('frompdf',s,output='docx',layout='facsimile')
    proof=opened(convert('topdf',fixed,'docx'))
    assert len(proof)==1 and proof[0].get_images()
    if os.getenv('FORMA_PROOFS'):
        proof[0].get_pixmap(dpi=65).save('facsimile.jpg')
if shutil.which('tesseract'):assert 'PRIVATE' in opened(convert('ocr',s))[0].get_text()
for fmt in ['bmp','heic','tiff','avif']:
    assert Image.open(io.BytesIO(convert('img',png.getvalue(),'png',format=fmt,width=125,quality=75))).width==125
book=convert('data',b'id,word\n001,"x,y"','csv',data='xlsx')
assert json.loads(convert('data',book,'xlsx',data='json'))==[{'id':'001','word':'x,y'}]
records=convert('data',book,'xlsx',data='xml')
assert b'001' in records and convert('data',records,'xml',data='xlsx')[:2]==b'PK'
if shutil.which('soffice'):assert convert('doc',b'hello forma','txt',doc='docx')[:2]==b'PK'
a=io.BytesIO()
with wave.open(a,'wb') as w:w.setparams((1,2,16000,16000,'NONE','NONE'));w.writeframes(bytes(32000))
for fmt in ['mp3','ogg','aac','flac','wav']:assert len(convert('audio',a.getvalue(),'wav',audio=fmt))>25
with tempfile.TemporaryDirectory() as td:
    sample=Path(td)/'movie.mp4'
    subprocess.run([shutil.which('ffmpeg') or imageio_ffmpeg.get_ffmpeg_exe(),'-loglevel','error','-f','lavfi','-i','color=size=128x80:duration=0.3',str(sample)],check=True)
    for fmt in ['mov','webm','gif','mp4']:assert len(convert('video',sample.read_bytes(),'mp4',video=fmt))>100
missing = [name for name in ('soffice','tesseract') if not shutil.which(name)]
if missing:
    print('Skipped dependency checks for ' + ', '.join(missing))
    if '--full' in sys.argv:
        sys.exit('Install missing tools and rerun verify.py --full')
    print('Available service checks passed')
else:
    print('Service fixtures passed')