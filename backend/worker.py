"""Process one job with no service credentials, no IP sockets and bounded resources."""
import ctypes as ct
import errno, json, os, resource, sys, warnings
from pathlib import Path

def isolate():
    for key,cap in ((resource.RLIMIT_CPU,26),(resource.RLIMIT_FSIZE,48*1024**2),
                    (resource.RLIMIT_NOFILE,256),(resource.RLIMIT_CORE,0),
                    (resource.RLIMIT_NPROC,96)):
        resource.setrlimit(key,(cap,cap))
    lib=ct.CDLL('libseccomp.so.2')
    lib.seccomp_init.restype=ct.c_void_p
    ctx=ct.c_void_p(lib.seccomp_init(0x7fff0000))
    if not ctx:raise RuntimeError('Cannot create worker sandbox')
    class Arg(ct.Structure):
        _fields_=[('index',ct.c_uint),('op',ct.c_int),('a',ct.c_uint64),('b',ct.c_uint64)]
    for name in ['socket','ptrace','process_vm_readv','process_vm_writev','pidfd_getfd',
                 'mount','unshare','setns','io_uring_setup','bpf','keyctl','setsid','setpgid']:
        number=lib.seccomp_syscall_resolve_name(name.encode())
        # LibreOffice uses local Unix sockets between its own processes.
        args=[1,Arg(0,1,1,0)] if name=='socket' else [0]
        if number<0 or lib.seccomp_rule_add(ctx,0x50000|errno.EPERM,number,*args)!=0:
            raise RuntimeError('Sandbox rule rejected')
    if lib.seccomp_load(ctx)!=0:raise RuntimeError('Cannot isolate worker')
    lib.seccomp_release(ctx)

isolate()
import socket
try:
    socket.socket(socket.AF_INET,socket.SOCK_STREAM)
except PermissionError:
    pass
else:
    raise RuntimeError('Isolation unavailable')
from server import app,Image
app.config.update(MAX_FORM_PARTS=12,MAX_FORM_MEMORY_SIZE=131072,MAX_CONTENT_LENGTH=4100000)
warnings.simplefilter('error',Image.DecompressionBombWarning)
kind,mime=sys.argv[1:]
body=sys.stdin.buffer.read(4100001)
result=sys.stdout.buffer
sys.stdout=sys.stderr
with app.test_client() as client:
    r=client.post('/convert/'+kind,data=body,content_type=mime,headers={'X-Forma':'local'})
    info={'status':r.status_code,'name':r.headers.get('X-File','result')}
    if r.status_code!=200:
        info['error']=(r.get_json(silent=True) or {}).get('error','Unsupported input.')
    result.write(json.dumps(info).encode()+b'\n')
    if r.status_code==200:result.write(r.data)
