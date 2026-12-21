import sys, io, wave, subprocess
from pathlib import Path
import pymupdf as pdf
from PIL import Image
root=Path('/samples')
d=pdf.open()
p=d.new_page()
p.insert_text((52,55),'PRIVATE EXAMPLE',fontsize=23)
for x in [40,180,320]:p.draw_line((x,100),(x,200))
for y in [100,150,200]:p.draw_line((40,y),(320,y))
for i,s in enumerate(['City','ID','Lahore','001']):p.insert_text((62+i%2*140,126+i//2*50),s)
png=io.BytesIO()
Image.new('RGB',(900,1000),'red').save(png,'PNG')
p.insert_image((45,230,245,460),stream=png.getvalue())
d.save(root/'source.pdf')
with wave.open(str(root/'tone.wav'),'wb') as w:
    w.setparams((1,2,16000,16000,'NONE','NONE'))
    w.writeframes(bytes(32000))
subprocess.run(['ffmpeg','-nostdin','-v','error','-f','lavfi','-i','color=size=128x80:duration=0.3',str(root/'clip.mp4')],check=True)
