import io, os, secrets, sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'backend'))
host = 'test.example.azurecontainerapps.io'
password = secrets.token_hex(24)
os.environ.update(FORMA_CLOUD='1', FORMA_PASSWORD=password, FORMA_HOST=host)
from server import app
client = app.test_client()
base = 'http://' + host
auth = ('hadi',password)
assert client.get('/',base_url=base).status_code == 401
assert client.get('/',base_url=base,auth=('hadi','bad')).status_code == 401
assert client.get('/',auth=auth).status_code == 400
assert b'data-azure="on"' in client.get('/',base_url=base,auth=auth).data
assert 'FORMA_PASSWORD' not in os.environ
def job(origin):
    return client.post('/convert/data',base_url=base,auth=auth,
        headers={'Origin':origin,'X-Forma':'local'},
        data={'settings':'{"data":"json"}','file':(io.BytesIO(b'id,city\n001,Lahore'),'sample.csv')})
assert job('https://other.example').status_code == 403
response = job('https://'+host)
assert response.status_code == 200 and b'Lahore' in response.data
assert response.headers['Cache-Control']=='no-store'
print('Cloud auth, host, origin and conversion checks passed')
