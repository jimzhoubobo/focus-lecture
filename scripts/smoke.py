"""Exercise local inference without downloading a video or using the service port."""
import os, sys, subprocess, tempfile, re
from pathlib import Path
import numpy as np
import soundfile as sf

os.chdir(Path(__file__).resolve().parents[1]/'engine')
sys.path.insert(0,os.getcwd())
import server  # also loads Demucs and checks the weight
import dub

with tempfile.TemporaryDirectory() as tmp:
    tmp=Path(tmp)
    wav=tmp/'silence.wav'
    sf.write(wav,np.zeros(32000),16000)
    subprocess.run(['whisper-cli','-ng','-np','-m','../tts/model/whisper.bin',
                    '-l','en','-oj','-f',str(wav)],check=True,timeout=90)
    if not wav.with_suffix('.wav.json').is_file():
        raise RuntimeError('Whisper 未输出 JSON')
    print('Demucs 已加载，Whisper 已运行',flush=True)
    cue=dict(at=0,original='The area of a circle depends on its radius.')
    plan=dict(lang='en',start=0,end=8,cues=[cue])
    dub.translate(plan)
    if not re.search('[一-鿿]',cue['text']):
        raise RuntimeError('未生成中文')
    print(cue['text'],flush=True)
    dub.render(plan,tmp)
    samples,rate=sf.read(tmp/'0.wav')
    if rate!=24000 or not np.isfinite(samples).all() or np.max(np.abs(samples))<0.002:
        raise RuntimeError('配音为空或格式不正确')
    print('本地翻译、Serena 配音和 FFmpeg 混音通过')
