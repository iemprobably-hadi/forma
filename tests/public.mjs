import {chromium} from 'playwright'
import assert from 'node:assert/strict'
import {mkdir} from 'node:fs/promises'
await mkdir('test-results',{recursive:true})
const browser=await chromium.launch()
try{
const p=await browser.newPage({viewport:{width:1380,height:900},acceptDownloads:true})
p.on('pageerror',e=>{throw e})
p.on('requestfailed',r=>!r.url().startsWith('blob:')&&console.log('failed',r.url().slice(0,110),r.failure().errorText))
p.setDefaultTimeout(15000)
const go=async k=>{await p.goto('http://127.0.0.1:8765/#'+k);await p.waitForTimeout(280)}
const snap=async k=>await p.screenshot({path:'test-results/'+k+'.jpg',type:'jpeg',quality:93})
await go('home');await p.mouse.move(901,255);await p.mouse.move(91,166);await p.waitForTimeout(300);await snap('forma')
await p.setViewportSize({width:390,height:844});await snap('formaM')
for(const k of ['img','photo','merge','pages','video','privacy','about','doc','compress','split','data','audio']){
 await go(k);await p.mouse.move(314,207);await p.waitForTimeout(80)
 if(['img','pages','about','privacy'].includes(k))await snap('forma'+k)
 assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),k)
}
await p.setViewportSize({width:1366,height:768})
const file=(name,s)=>({name,mimeType:'application/octet-stream',buffer:Buffer.from(s)})
async function job(k,files,options={},index=0){
 await p.goto('http://127.0.0.1:8765/#'+k);await p.reload();await p.waitForSelector('#go')
 await p.locator('#files').setInputFiles(files)
 for(const [name,v] of Object.entries(options)){const ctl=p.locator('[name="'+name+'"]');if(await ctl.evaluate(a=>a.tagName==='SELECT'))await ctl.selectOption(v);else await ctl.fill(v)}
 if(k==='sign')await p.locator('[name="signature"]').setInputFiles({name:'sign.png',mimeType:'image/png',buffer:png})
 if(await p.locator('#desktopHelp').isVisible())await p.waitForTimeout(1100)
 await p.click('#go');await p.waitForFunction(()=>!document.querySelector('#go').disabled)
 const a=p.locator('#results a').nth(index)
 if(!await a.count())throw Error(k+' '+await p.locator('#info').textContent())
 const [d]=await Promise.all([p.waitForEvent('download'),a.click()]);let bytes=[]
 for await(const b of await d.createReadStream())bytes.push(b)
 let result=Buffer.concat(bytes)
 console.log(k,d.suggestedFilename(),result.length)
 if(['pages','data','raster'].includes(k))await snap('done'+k)
 return result
}
const str=file('test.csv','id,word\r\n001,"x,y"\r\n002,"hello"')
assert.equal(JSON.parse((await job('data',str,{data:'json'})).toString())[0].id,'001')
let xml=await job('data',str,{data:'xml'})
assert.equal(JSON.parse((await job('data',file('example.xml',xml),{data:'json'})).toString())[0].word,'x,y')
let png=await p.locator('#scene').screenshot()
const pic=file('art.png',png)
assert.equal((await job('img',pic,{format:'webp',width:'420'})).subarray(8,12).toString(),'WEBP')
let pdf=await job('photo',[pic,pic]);assert.equal(pdf.subarray(0,4).toString(),'%PDF')
const f=file('two.pdf',pdf)
for(const [k,o] of Object.entries({pages:{pages:'2,1',angle:'90'},split:{},merge:{},rotate:{},sign:{},crop:{},number:{},water:{word:'Test'},remove:{pages:'2'},extract:{pages:'1'},annotate:{word:'hello'},raster:{}})){
 const result=await job(k,k==='merge'?[f,f]:f,o,k==='split'||k==='raster'?1:0)
 assert.equal(result.subarray(0,4).toString('hex'),k==='raster'?'89504e47':'25504446')
}
const fs=await import('node:fs')
const sample=n=>file(n,fs.readFileSync('samples/'+n))
const doc=sample('source.pdf')
const pdfcheck=bytes=>assert.equal(bytes.subarray(0,4).toString(),'%PDF')
for(const [key,options] of Object.entries({compress:{quality:'55'},fix:{},ocr:{},redact:{word:'PRIVATE'}})){
 const result=await job(key,doc,options)
 pdfcheck(result)
 if(key==='compress')assert(result.length<doc.buffer.length)
}
const password='sample-pass'
const protectedFile=await job('protect',doc,{password})
pdfcheck(protectedFile)
pdfcheck(await job('unlock',file('locked.pdf',protectedFile),{password}))
const word=await job('doc',file('test.txt','Forma test'),{doc:'docx'})
assert.equal(word.subarray(0,2).toString(),'PK')
pdfcheck(await job('topdf',file('sample.docx',word)))
assert.equal((await job('audio',sample('tone.wav'),{audio:'ogg'})).subarray(0,4).toString(),'OggS')
assert.equal((await job('video',sample('clip.mp4'),{video:'gif'})).subarray(0,3).toString(),'GIF')
const body=await job('text',doc,{text:'txt'})
assert.ok(body.toString().includes('Lahore'))
assert.equal((await job('frompdf',doc,{output:'xlsx'})).subarray(0,2).toString(),'PK')
const zipped=await job('zip',[pic,str])
assert.equal((await job('unzip',file('art.zip',zipped),{},1)).length,png.length)
await p.emulateMedia({reducedMotion:'reduce'});await go('home');await p.mouse.move(895,344);assert.equal(await p.locator('.lens').evaluate(e=>getComputedStyle(e).opacity),'0')
await p.click('#theme');await snap('dark')
console.log('All browser checks passed')
}finally{await browser.close()}