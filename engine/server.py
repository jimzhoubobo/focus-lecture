import base64, io, json, subprocess, time, os, re, threading, functools, hashlib
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse
import torch, soundfile as sf
from demucs.pretrained import get_model
from demucs.apply import apply_model, TensorChunk

os.chdir(Path(__file__).resolve().parent)
import dub
torch.set_num_threads(6)
assert hashlib.sha256(Path('955717e8-8726e21a.th').read_bytes()).hexdigest()=='8726e21a993978c7ba086d3872e7608d7d5bfca646ca4aca459ffda844faa8b4'
model=get_model('955717e8',repo=Path('.')).eval()
sr=44100
size=int(sr*model.segment)
step=int(size*.75)
weight=torch.cat([torch.arange(1,size//2+1),torch.arange(size-size//2,0,-1)]).float()
weight/=weight.max()
lock=threading.Lock()
bv='BV1ob411y7L9'
def fetch(url):
    return subprocess.check_output(['curl','-fsS','--max-time','60','-A','Mozilla/5.0','-e','https://www.bilibili.com/video/'+bv+'/',url])
@functools.lru_cache(1)
def track(page):
    path=Path(f'{page}.mp4')
    if path.exists():
        raw=path.read_bytes()
    else:
        pages=json.loads(fetch('https://api.bilibili.com/x/player/pagelist?bvid='+bv))['data']
        cid=pages[page-1]['cid']
        data=json.loads(fetch(f'https://api.bilibili.com/x/player/playurl?bvid={bv}&cid={cid}&qn=64&fnval=16&fourk=1'))['data']
        stream=max(data['dash']['audio'],key=lambda x:x['bandwidth'])
        for url in [stream['baseUrl']]+(stream.get('backupUrl') or []):
            if urlparse(url).scheme!='https' or not (urlparse(url).hostname or '').endswith(('.bilivideo.com','.bilivideo.cn')):continue
            try:
                raw=fetch(url)
                break
            except subprocess.CalledProcessError:continue
        else:raise RuntimeError('音轨不可用')
    pcm=subprocess.check_output(['ffmpeg','-v','error','-i','pipe:0','-ac','2','-ar','44100','-f','s16le','-'],input=raw)
    x=torch.frombuffer(bytearray(pcm),dtype=torch.int16).view(-1,2).T.contiguous().float()/32768
    mean=x.mean()
    std=x.mean(0).std()
    return (x-mean)/std,mean,std

@functools.lru_cache(8)
def window(p,i):
    x,_,_=track(p)
    segment=TensorChunk(x[None],step*i,size)
    return apply_model(model,segment,split=False,shifts=0)[0,model.sources.index('vocals')].clone()

@torch.inference_mode()
def render(p,i):
    x,mean,std=track(p)
    start=i*step
    if start>=x.shape[-1]:raise ValueError()
    v=window(p,i)[:,:step].clone()
    if i:
        prev=window(p,i-1)[:,step:]
        n=prev.shape[-1]
        a,b=weight[:n],weight[step:step+n]
        v[:,:n]=(prev*b+v[:,:n]*a)/(a+b)
    y=(v*std*.95+(x[:,start:start+step]*std+mean)*.05)
    out=io.BytesIO()
    sf.write(out,y.T.numpy(),sr,format='WAV',subtype='PCM_16')
    return out.getvalue()

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path=='/health' and self.headers.get('Host')=='127.0.0.1:18633':
            if self.headers.get('X-Focus')!=key:
                return self.send_error(403)
            body=b'focus-lecture ready'
            self.send_response(200)
            self.send_header('Cache-Control','no-store')
            self.send_header('Content-Length',str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        m=re.fullmatch(r'/([1-9]|1[0-2])/(\d{1,3})',self.path)
        job=re.fullmatch(r'/dub/(b/BV[A-Za-z0-9]{10}|y/[A-Za-z0-9_-]{11})/([1-9]\d{0,3})/(\d{1,9})',self.path)
        if self.headers.get('Host')!='127.0.0.1:18633' or self.headers.get('X-Focus')!=key or not (m or job):
            return self.send_error(403)
        try:
            if job:
                pair,page,ms=job.groups()
                data=json.dumps(dub.poll((*pair.split('/'),page,ms))).encode()
                self.send_response(200)
                self.send_header('Content-Type','application/json')
                self.send_header('Cache-Control','no-store')
                self.send_header('Content-Length',str(len(data)))
                self.end_headers()
                self.wfile.write(data)
                return
            with lock:
                t=time.monotonic()
                data=base64.b64encode(render(*map(int,m.groups())))
                print(m.groups(),round(time.monotonic()-t,3),'秒',flush=True)
            self.send_response(200)
            self.send_header('Cache-Control','no-store')
            self.send_header('Content-Length',str(len(data)))
            self.end_headers()
            self.wfile.write(data)
        except (BrokenPipeError,ConnectionResetError):pass
        except Exception as e:
            print(type(e).__name__,flush=True)
            self.send_error(502)

if __name__=='__main__':
    key=Path('../extension/key.js').read_text().split('"')[1]
    server=ThreadingHTTPServer(('127.0.0.1',18633),Handler)
    print('专注听课已就绪，请保持窗口开启。按 Control+C 退出。',flush=True)
    try:server.serve_forever()
    except KeyboardInterrupt:pass
