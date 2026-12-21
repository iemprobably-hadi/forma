// Only the production Vercel function may invoke the conversion worker.
const {createHash}=require('node:crypto')
const {isIP}=require('node:net')
const backend='https://forma-api.lemonbush-e09c7ad8.germanywestcentral.azurecontainerapps.io'
const kinds=new Set('compress fix protect unlock redact doc topdf ocr video audio frompdf img photo data'.split(' '))
const rates=new Map()
function take(key,max){
 const minute=Math.floor(Date.now()/60000)
 if(rates.size>2048)rates.clear()
 const r=rates.get(key)
 if(!r||r.minute!==minute)rates.set(key,{minute,count:1})
 else if(++r.count>max)return false
 return true
}
module.exports=async(req,res)=>{
 res.setHeader('Cache-Control','private, no-store')
 res.setHeader('X-Content-Type-Options','nosniff')
 const fail=(status,error)=>res.status(status).json({error})
 const token=req.headers['x-vercel-oidc-token']
 if(!token)return fail(503,'Missing service identity')
 if(req.method==='GET'){
   // Report only non-secret readiness flags. Never forward a token to the visitor.
   const p=JSON.parse(Buffer.from(token.split('.')[1],'base64url'))
   return res.json({service:p.project_id==='prj_RjGlbKJuumNXGNWhPmhnBPg0E51Q'&&p.environment==='production',issuer:p.iss,audience:p.aud})
 }
 if(req.method!=='POST')return fail(405,'Use POST')
 if(req.headers.origin!=='https://forma-hadi.vercel.app'||req.headers['x-forma']!=='web')return fail(403,'Open Forma to convert files.')
 const op=new URL(req.url,'https://forma-hadi.vercel.app').searchParams.get('tool')
 if(!kinds.has(op))return fail(400,'Unknown tool.')
 const type=req.headers['content-type']||''
 if(!/^multipart\/form-data;\s*boundary=[A-Za-z0-9_\-]{1,90}$/i.test(type))return fail(415,'Invalid upload format.')
 const size=Number(req.headers['content-length'])
 if(!size||size>4100000)return fail(413,'Keep the upload below 4 MB.')
 const ip=(req.headers['x-vercel-forwarded-for']||req.headers['x-forwarded-for']||'').split(',')[0].trim()
 if(!isIP(ip))return fail(403,'Could not verify the connection.')
 const id=createHash('sha256').update(ip+'|'+new Date().toISOString().slice(0,13)).digest('hex')
 if(!take(id,4)||!take('all',12))return fail(429,'Please wait a minute before retrying.')
 try{
   const chunks=[]
   let n=0
   for await(const part of req){n+=part.length;if(n>4100000)return fail(413,'Upload too large.');chunks.push(part)}
   if(n!==size)return fail(400,'Incomplete upload.')
   const response=await fetch(backend+'/convert/'+op,{method:'POST',redirect:'error',signal:AbortSignal.timeout(53000),
     headers:{Authorization:'Bearer '+token,'X-Forma-Client':id,'Content-Type':type},body:Buffer.concat(chunks)})
   if(!response.ok){
      const info=await response.json().catch(()=>null)
      return fail(response.status,info?.error||'Conversion unavailable. Please try again later.')
   }
   const bytes=Buffer.from(await response.arrayBuffer())
   if(!bytes.length||bytes.length>4000000)return fail(413,'Result exceeds 4 MB. Use a smaller file.')
   res.setHeader('Content-Disposition','attachment')
   res.setHeader('Content-Type','application/octet-stream')
   res.setHeader('X-File',response.headers.get('x-file')||'result')
   res.end(bytes)
 }catch{ return fail(503,'Cloud conversion is unavailable. Please try again later.') }
}
