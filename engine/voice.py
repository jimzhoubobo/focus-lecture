"""Persistent offline MLX worker. Stdout is a private line protocol."""
import contextlib, json, os, sys
from pathlib import Path
os.environ['HF_HUB_OFFLINE']='1'
with contextlib.redirect_stdout(sys.stderr):
    import mlx.core as mx
    from mlx_audio.tts.utils import load_model
    import numpy as np
    import soundfile as sf
    profile=json.loads(Path('../tts/preferred_voice.json').read_text())
    mx.set_default_device(mx.gpu)
    model=load_model(Path('../tts/model').resolve())

for request in sys.stdin:
    try:
        text,path=json.loads(request)
        mx.random.seed(profile['seed_base'])
        with contextlib.redirect_stdout(sys.stderr):
            chunks=[np.array(x.audio,dtype=np.float32).flatten() for x in
                    model.generate_custom_voice(text=text,**profile['generate_custom_voice'])]
        samples=np.concatenate(chunks)
        if not np.isfinite(samples).all() or len(samples)>=33.6*24000 or np.max(abs(samples))<.002:
            raise ValueError('invalid speech')
        sf.write(path,samples,24000,subtype='FLOAT')
        print('ok',flush=True)
    except Exception as err:
        print(type(err).__name__,flush=True)
