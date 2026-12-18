"""Public tracks only. Called by the loopback service with validated video IDs."""
from pathlib import Path
import json, html, re, subprocess, sys, tempfile
import numpy as np
import yt_dlp

def url_for(site, video, page):
    if site == 'b' and re.fullmatch(r'BV[A-Za-z0-9]{10}', video):
        return f'https://www.bilibili.com/video/{video}/?p={int(page)}'
    if site == 'y' and re.fullmatch(r'[a-zA-Z0-9_-]{11}', video):
        return 'https://www.youtube.com/watch?v='+video
    raise ValueError('bad video')

def captions(track, ydl):
    if 'data' in track:
        body = track['data']
    else:
        with ydl.urlopen(track['url']) as response:
            body = response.read(8000000).decode()
    if track['ext']=='json3':
        for e in json.loads(body)['events']:
            text = ''.join(s['utf8'] for s in e.get('segs',[])).strip()
            if text:
                yield e['tStartMs']/1000, (e['tStartMs']+e.get('dDurationMs',2000))/1000, text
    else:
        def seconds(t):
            h,m,s=t.replace(',','.').split(':')
            return 3600*int(h)+60*int(m)+float(s)
        for block in re.split(r'\n\s*\n',body.replace('\r','')):
            lines = block.strip().splitlines()
            if len(lines)>=3 and ' --> ' in lines[1]:
                a,b=lines[1].split(' --> ')
                yield seconds(a),seconds(b),' '.join(lines[2:])

def acquire(url, folder):
    meta=folder/'source.json'
    if meta.exists():
        return json.loads(meta.read_text())
    opts=dict(quiet=True, noprogress=True, no_warnings=True, noplaylist=True, writesubtitles=True,
              writeautomaticsub=True, subtitleslangs=['zh-Hans','en'], socket_timeout=12,
              retries=1, format='bestaudio/best', outtmpl=str(folder/'audio.%(ext)s'),
              max_filesize=300_000_000, cachedir=False)
    with yt_dlp.YoutubeDL(opts) as ydl:
        info=ydl.extract_info(url,download=False)
        if info.get('is_live') or not info.get('duration'):
            raise ValueError('not a recorded video')
        source={'duration':float(info['duration'])}
        for typ,lang in [('subtitles','zh'),('subtitles','en'),('automatic_captions','en')]:
            tracks=info.get(typ) or {}
            for code in (['zh-Hans','zh-CN','zh','zh-Hant','zh-TW'] if lang=='zh' else ['en-orig','en','en-US','en-GB']):
                for f in tracks.get(code,[]):
                    if f['ext'] not in ('srt','json3'):continue
                    try:
                        cues=sorted(captions(f,ydl))
                    except Exception:
                        continue
                    if cues:
                        source.update(lang=lang,cues=cues)
                        meta.write_text(json.dumps(source,ensure_ascii=False))
                        return source
        ydl.params.update(writesubtitles=False,writeautomaticsub=False)
        ydl.process_info(info)
        path=Path(ydl.prepare_filename(info))
        if not path.is_file(): raise ValueError('audio unavailable')
        source.update(lang='asr',file=path.name)
        meta.write_text(json.dumps(source))
        return source

def run(*cmd):
    return subprocess.check_output(cmd,stderr=subprocess.DEVNULL, timeout=60)

def boundary(source, folder, n):
    # Both neighbours choose the same quiet interval around each 18-second mark.
    t=n*18
    if t==0:return 0
    if t>=source['duration']-3:return source['duration']
    if 'cues' in source:
        return min([a for a,b,x in source['cues'] if abs(a-t)<=3], key=lambda a:abs(a-t),default=t)
    pcm=run('ffmpeg','-v','error','-ss',str(t-3),'-i',str(folder/source['file']),
            '-t','6','-ac','1','-ar','8000','-f','s16le','-')
    x=np.frombuffer(pcm,dtype='<i2').astype(float)
    if len(x)<2400:return t
    energy=np.mean(x[:len(x)//160*160].reshape(-1,160)**2,axis=1)
    score=np.convolve(energy,np.ones(15)/15,'valid')
    return round(t-3+.15+.02*int(np.argmin(score+np.abs(np.arange(len(score))-142)*.05)),3)

def recognize(src, folder, start, end):
    with tempfile.TemporaryDirectory() as tmp:
        wav=Path(tmp)/'speech.wav'
        run('ffmpeg','-v','error','-ss',str(start),'-i',str(folder/src['file']),
            '-t',str(end-start),'-ar','16000','-ac','1',str(wav))
        run('whisper-cli','-ng','-np','-m','../tts/model/whisper.bin','-l','en','-oj','-f',str(wav))
        for row in json.loads(Path(str(wav)+'.json').read_text())['transcription']:
            a,b=(start+row['offsets'][k]/1000 for k in ('from','to'))
            yield a,min(end,b),row['text']

def plan(src, folder, t):
    n=int(t//18)
    if t<boundary(src,folder,n):n-=1
    if t>=boundary(src,folder,n+1):n+=1
    start,end=[boundary(src,folder,i) for i in (n,n+1)]
    if end<=start or not start<=t<end:raise ValueError('out of range')
    cues=src['cues'] if 'cues' in src else recognize(src,folder,start,end)
    groups=[]
    for a,b,text in cues:
        text=html.unescape(re.sub(r'<[^>]+>|\[[^]]+\]','',text)).strip()
        if not text or not start<=a<end:continue
        if groups and len(groups[-1][2])+len(text)<(70 if src["lang"]=="zh" else 320) and (a-groups[-1][0]<4 or (a-groups[-1][0]<14 and not re.search('[.!?。！？]$',groups[-1][2]))) and a-groups[-1][1]<1.5:
            groups[-1][1]=min(end,b)
            groups[-1][2]+=' '+text
        else:groups.append([a,min(b,end),text])
    return dict(start=start,end=end,lang=src['lang'],duration=src['duration'],
                cues=[dict(at=a,until=b,original=x,text=x) for a,b,x in groups])

if __name__=='__main__':
    site,video,page,t=sys.argv[1:]
    url=url_for(site,video,page)
    folder=Path('cache')/f'{site}-{video}-{page}'
    folder.mkdir(parents=True,exist_ok=True)
    print(json.dumps(plan(acquire(url, folder),folder,float(t)),ensure_ascii=False))
