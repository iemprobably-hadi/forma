"""One private Northbound API. Only the Vercel project can submit conversions."""
import datetime, functools, io, json, os, re, signal, subprocess, sys, tempfile, threading, time
from pathlib import Path
from flask import Flask, request, jsonify, Response
import jwt
from azure.identity import ManagedIdentityCredential
from azure.storage.blob import BlobClient
from azure.core import MatchConditions
from azure.core.exceptions import ResourceNotFoundError, ResourceExistsError

ISSUER='https://oidc.vercel.com/iemprobably-hadis-projects'
audience='https://vercel.com/iemprobably-hadis-projects'
keys=jwt.PyJWKClient(ISSUER+'/.well-known/jwks', timeout=5)
app=Flask(__name__,static_folder=None)
app.config.update(MAX_CONTENT_LENGTH=4100000, MAX_FORM_MEMORY_SIZE=131072,MAX_FORM_PARTS=12)
allowed=set('compress fix protect unlock redact doc topdf ocr video audio frompdf img photo data'.split())
lock=threading.Lock()
last=0
blocked_until=0
def authenticate():
    token=request.headers.get('Authorization','').removeprefix('Bearer ')
    if not token or len(token)>8192: return False
    try:
        kid=jwt.get_unverified_header(token)['kid']
        key=next(k for k in keys.get_signing_keys() if k.key_id==kid)
        c=jwt.decode(token,key.key,algorithms=['RS256'],issuer=ISSUER,audience=audience,options={'require':['exp','iat']})
        return (c.get('owner_id')=='team_KQ7qefX5KYJczL1EhAliqoq5' and
                c.get('project_id')=='prj_RjGlbKJuumNXGNWhPmhnBPg0E51Q' and
                c.get('environment')=='production')
    except Exception:
        return False

@functools.lru_cache(maxsize=1)
def counter():
    cred=ManagedIdentityCredential(client_id=os.environ['METER_CLIENT_ID'])
    return BlobClient('https://'+os.environ['METER_ACCOUNT']+'.blob.core.windows.net',
        'forma-meter','counts.json',credential=cred,retry_total=0,connection_timeout=4,read_timeout=5)

def reserve(client):
    # One conditional write charges each attempt before any conversion starts.
    # Neither the file nor its name goes into the meter.
    global blocked_until
    now=datetime.datetime.now(datetime.timezone.utc)
    day=now.strftime('%Y-%m-%d')
    hour=now.strftime('%Y-%m-%dT%H')
    month=day[:7]
    blob=counter()
    try:
        data=blob.download_blob()
        etag=data.properties.etag
        counts=json.loads(data.readall())
    except ResourceNotFoundError:
        counts={}
        etag=None
    if counts.get('month')!=month:counts={'month':month,'monthly':0}
    if counts.get('day')!=day:counts.update(day=day,daily=0)
    if counts.get('hour')!=hour:counts.update(hour=hour,visitors={})
    used=counts['visitors'].get(client,0)
    if counts['monthly']>=500 or counts['daily']>=30:
        blocked_until=time.time()+min(600,86400-time.time()%86400)
        return 'Cloud allowance reached. Browser tools still work.'
    if used>=5:return 'Five cloud files per hour per connection. Try again next hour.'
    counts['visitors'][client]=used+1
    counts['daily']+=1
    counts['monthly']+=1
    opts={'overwrite':True,'etag':etag,'match_condition':MatchConditions.IfNotModified} if etag else {'overwrite':False}
    blob.upload_blob(json.dumps(counts).encode(),**opts)
    return None

def process(kind,body,content_type):
    with tempfile.TemporaryDirectory() as tmp:
        env={'PATH':'/usr/local/bin:/usr/bin:/bin','HOME':tmp,'LANG':'C.UTF-8','TMPDIR':tmp,
             'OMP_THREAD_LIMIT':'1','OPENBLAS_NUM_THREADS':'1','SAL_USE_VCLPLUGIN':'svp'}
        proc=subprocess.Popen([sys.executable,'-B',str(Path(__file__).with_name('worker.py').resolve()),kind,content_type],
            cwd=tmp,env=env,start_new_session=True,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL)
        try:
            out,_=proc.communicate(body,timeout=32)
        except subprocess.TimeoutExpired:
            return jsonify(error='Conversion took too long. Try a smaller file.'),408
        finally:
            try: os.killpg(proc.pid,signal.SIGKILL)
            except ProcessLookupError: pass
            proc.wait()
        if proc.returncode or not out:return jsonify(error='Conversion failed. Check the format and file size.'),422
        meta,_,result=out.partition(b'\n')
        info=json.loads(meta)
        if info['status']!=200:
            return jsonify(error=info.get('error','Unsupported input.')),422
        if not 0<len(result)<=4000000:return jsonify(error='Output exceeds 4 MB. Try a smaller file.'),413
        return Response(result,mimetype='application/octet-stream',headers={
            'X-File':info['name'],'Cache-Control':'no-store','Content-Disposition':'attachment'})

@app.post('/convert/<kind>')
def convert(kind):
    global last
    if kind not in allowed:return '',404
    if not authenticate():return '',403
    client=request.headers.get('X-Forma-Client','')
    if not re.fullmatch('[0-9a-f]{64}',client):return '',403
    if request.mimetype!='multipart/form-data' or not 0<(request.content_length or 0)<=4100000:return '',413
    if time.time()<blocked_until:return jsonify(error='Cloud allowance reached. Try again later.'),429
    if not lock.acquire(False):return jsonify(error='Another conversion is running. Retry shortly.'),429
    try:
        if last and time.monotonic()-last<1:return jsonify(error='Wait a moment between jobs.'),429
        last=time.monotonic()
        try: reason=reserve(client)
        except Exception:return jsonify(error='Quota check unavailable. No conversion started.'),503
        if reason:return jsonify(error=reason),429
        return process(kind,request.get_data(),request.content_type)
    finally:
        lock.release()

if __name__=='__main__':
    from waitress import serve
    serve(app,host='0.0.0.0',port=8765,threads=3,max_request_body_size=4100000,connection_limit=16,channel_timeout=45)
