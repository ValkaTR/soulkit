"""Listens to recordings with speech recognition and prints length, pitch and what was heard: check.py [folder], default trials."""
import sys,pathlib,numpy as np,torch,librosa,warnings,logging
warnings.filterwarnings("ignore"); from transformers import pipeline,logging as L; L.set_verbosity_error()
P=pathlib.Path(__file__).resolve().parent
asr=pipeline("automatic-speech-recognition",model=str(P/"models/whisper-turbo"),device="cuda:0",dtype=torch.float16)
for f in sorted((P/(sys.argv[1] if sys.argv[1:] else "trials")).glob("*.wav")):
    a,_=librosa.load(f,sr=16000); f0=librosa.yin(a,fmin=80,fmax=600,sr=16000); r=librosa.feature.rms(y=a)[0]; n=min(len(f0),len(r)); v=f0[:n][r[:n]>r.max()*.25]
    print(f"{f.stem:20} {len(a)/16000:4.1f}s pitch~{np.median(v):3.0f}Hz peak {abs(a).max():.2f} | {asr({'raw':a,'sampling_rate':16000},generate_kwargs={'language':'russian' if f.stem.endswith('ru') else 'english'})['text'].strip()}",flush=True)
