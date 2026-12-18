"""Serialise MLX work and let Chrome poll without keeping its worker awake."""
import base64, hashlib, json, os, select, subprocess, threading, time
from pathlib import Path
import soundfile as sf
import numpy as np
from language import untranslated

version=hashlib.sha256(b''.join(Path(f).read_bytes() for f in (
    'source.py','language.py','translate.py','voice.py','dub.py','../tts/preferred_voice.json'))).hexdigest()[:16]
guard=threading.Lock()
active=None
failures={}
class Worker:
    def __init__(self, env, script):
        self.cmd=[f'../.venv-{env}/bin/python',script]
        self.process=None

    def call(self, payload):
        if self.process is None or self.process.poll() is not None:
            self.process=subprocess.Popen(self.cmd,stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
        p=self.process
        p.stdin.write(json.dumps(payload)+'\n')
        p.stdin.flush()
        if not select.select([p.stdout],[],[],100)[0]:
            p.kill()
            p.wait()
            raise TimeoutError()
        return p.stdout.readline().strip()

voice=Worker('tts','voice.py')
translator=Worker('mt','translate.py')

def translate(plan):
    cues=[c for c in plan['cues'] if plan['lang']!='zh' or untranslated(c['text'])]
    if not cues:return
    lines=json.loads(translator.call([c['original'] for c in cues]))
    if not isinstance(lines,list) or len(lines)!=len(cues) or any(map(untranslated,lines)):
        raise ValueError('译文不完整')
    for c,line in zip(cues,lines):
        c['text']=line

def render(plan, folder):
    if any(untranslated(c['text']) for c in plan['cues']):
        raise ValueError('检测到未翻译的英文')
    sr=24000
    mix=np.zeros(round((plan['end']-plan['start'])*sr),np.float32)
    cues=plan['cues']
    for i,c in enumerate(cues):
        if not c['text'].strip():continue
        start=round((c['at']-plan['start'])*sr)
        end=round(((cues[i+1]['at'] if i+1<len(cues) else plan['end'])-plan['start'])*sr)
        if end<=start:continue
        raw=folder/(hashlib.sha256(c['text'].encode()).hexdigest()+'.wav')
        if not raw.exists():
            temp=raw.with_suffix('.part.wav')
            if voice.call([c['text'],str(temp)])!='ok':
                raise RuntimeError('配音生成失败')
            temp.replace(raw)
        tempo=max(1,sf.info(raw).frames/max(1,end-start-int(.08*sr)))
        c['tempo']=round(tempo,2)
        # Preserve pitch when the translation exceeds the space before the next cue.
        data=subprocess.check_output(['ffmpeg','-v','error','-i',str(raw),'-af',
             f'atempo={tempo},loudnorm=I=-19:TP=-2:LRA=8','-ar','24000','-f','f32le','-'],timeout=20)
        clip=np.frombuffer(data,dtype='<f4')[:end-start].copy()
        n=min(len(clip)//2,240)
        if n:
            clip[-n:]*=np.linspace(1,0,n)
        mix[start:start+len(clip)]=clip
    path=folder/f'{plan["start"]}.wav'
    sf.write(path,mix,sr)
    meta=path.with_suffix('.json')
    tmp=meta.with_suffix('.tmp')
    tmp.write_text(json.dumps(plan,ensure_ascii=False))
    tmp.replace(meta)

def build(job, folder):
    global active
    try:
        t=time.monotonic()
        out=subprocess.check_output(['../.venv-dub/bin/python','source.py',*job],timeout=180)
        plan=json.loads(out)
        translate(plan)
        print(job,plan['lang'],'字幕/识别与翻译',round(time.monotonic()-t,1),flush=True)
        render(plan,folder)
        print(job,'配音完成',round(time.monotonic()-t,1),flush=True)
    except Exception as e:
        print('配音异常',type(e).__name__,flush=True)
        with guard: failures[job]=time.monotonic()
    finally:
        with guard:active=None

def poll(job):
    global active
    site,video,page,ms=job
    t=int(ms)/1000
    key=(site,video,page,str(t))
    folder=Path('cache')/f'{site}-{video}-{page}'/version
    folder.mkdir(exist_ok=True,parents=True)
    meta=folder.parent/'source.json'
    if meta.is_file() and t>=json.loads(meta.read_text())['duration']:
        return {'error':'已到可用音轨末尾'}
    for path in folder.glob('*.json'):
        if not t-25<=float(path.stem)<=t:continue
        plan=json.loads(path.read_text())
        if plan['start']<=t<plan['end'] and not any(untranslated(c['text']) for c in plan['cues']):
            return dict(plan,wav=base64.b64encode(path.with_suffix('.wav').read_bytes()).decode())
    with guard:
        if key in failures:
            if time.monotonic()-failures.pop(key)<60:
                return {'error':'取轨或本地配音失败，请检查视频权限和服务终端'}
        if active is None:
            active=key
            threading.Thread(target=build,args=(key,folder),daemon=True).start()
        return {'pending':True}
