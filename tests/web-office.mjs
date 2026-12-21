import {chromium} from 'playwright'
import {PDFDocument,rgb} from 'pdf-lib'
import {writeFileSync} from 'node:fs'
import JSZip from 'jszip'
const pdf=await PDFDocument.create()
for(const [i,t] of ['FORMA   /   Slide check','02   /   All systems go'].entries()){
 const page=pdf.addPage([800,450])
 page.drawRectangle({width:800,height:450,color:i?rgb(.04,.24,.3):rgb(.18,.08,.41)})
 page.drawText(t,{x:38,y:294,size: fifty(),color:rgb(1,1,1)})
 page.drawText(i?'Lahore     001      42.50':'Muhammad Hadi     •     01 / 02',{x:40,y:184,size:24,color:rgb(1,1,1)})
 page.drawRectangle({x:40,y:56,width:i?664:340,height:32,color:rgb(.49,.96,.75)})
}
function fifty(){return 48}
const b=await chromium.launch()
try{const p=await b.newPage()
await p.goto((process.env.URL||'http://127.0.0.1:8155/')+'#frompdf')
await p.locator('#files').setInputFiles({name:'proof.pdf',mimeType:'application/pdf',buffer:Buffer.from(await pdf.save())})
for(let fmt of ['pptx','docx','editable']){
 await p.selectOption('[name=output]',fmt==='pptx'?fmt:'docx')
 if(fmt==='editable')await p.selectOption('[name=layout]','editable')
 await p.click('#go')
 await p.waitForFunction(()=>!document.querySelector('#go').disabled)
 const a=p.locator('#results a').first()
 if(!await a.count())throw Error(await p.locator('#info').innerText())
 let [dl]=await Promise.all([p.waitForEvent('download'),a.click()])
 await dl.saveAs('proof.'+fmt)
 const zip=await JSZip.loadAsync((await import('fs')).readFileSync('proof.'+fmt),{checkCRC32:true})
 console.log(fmt,Object.keys(zip.files).filter(x=>x.match(/media.*png/)).length,fmt==='editable'?(await zip.file('word/document.xml').async('string')).includes('Lahore'):'')
}
await p.goto((process.env.URL||'http://127.0.0.1:8155/')+'#text')
for(const fmt of ['txt','html','md']){
 await p.selectOption('[name=text]',fmt);await p.click('#go');await p.waitForSelector('#results a')
 let [dl]=await Promise.all([p.waitForEvent('download'),p.locator('#results a').first().click()])
 if(!(await import('fs')).readFileSync(await dl.path(),'utf8').includes('Lahore'))throw Error(fmt)
 console.log(fmt,'passed')
}
}finally{await b.close()}