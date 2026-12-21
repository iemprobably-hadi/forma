"""Integration harness. Runs only on the isolated CI runner outside the shipped image."""
import sys, os, types, json
sys.path.insert(0,'/app/backend')
import gateway as g
from flask import request,send_file
app=g.app
class Store:
    def __init__(self):self.data=None
    def download_blob(self):
        if not self.data:raise g.ResourceNotFoundError('empty')
        return types.SimpleNamespace(readall=lambda:self.data,properties=types.SimpleNamespace(etag='a'))
    def upload_blob(self,body,**kwargs):self.data=body

db=Store()
g.counter=lambda:db
with app.test_client() as c:
    assert c.post('/convert/doc').status_code==403
    assert c.post('/convert/unknown').status_code==404
    for i in range(5):assert g.reserve('user') is None
    assert g.reserve('user')
    for i in range(25):assert g.reserve(str(i)) is None
    assert g.reserve('another')
    g.blocked_until=0
    db.data=json.dumps(dict(json.loads(db.data),monthly=500,daily=0)).encode()
    assert g.reserve('another')
    print('Authorization and quota limits passed',flush=True)
g.blocked_until=0
db.data=None
@app.get('/')
def index(): return send_file('/suite/index.html')
@app.post('/api/convert')
def bridge():
    assert request.headers['X-Forma']=='web'
    return g.convert(request.args['tool'])
g.authenticate=lambda:True
@app.before_request
def client():
    request.environ['HTTP_X_FORMA_CLIENT']=os.urandom(32).hex()
app.run(host='0.0.0.0',port=8765,debug=False)
