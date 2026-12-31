"""Soul's ear for sounds: what a recording may be, and what it is like.   voice/.venv/bin/python sounds/analyse.py FILE [WAV]   -> one line of JSON

A tagger (AST, 527 kinds of sounds from AudioSet) guesses what is heard, and plain measurements say how it sounds. Entirely on this PC, on the processor.
WAV: where to leave the first minutes as 16 kHz sound, for her speech recognition. Only the first MOST seconds are listened to."""
import json, os, pathlib, subprocess, sys, tempfile
os.environ.update(CUDA_VISIBLE_DEVICES="", HF_HUB_OFFLINE="1")
import librosa, numpy as np, soundfile as sf, torch
from transformers import AutoFeatureExtractor, ASTForAudioClassification

HERE = pathlib.Path(__file__).resolve().parent
MODEL = HERE / "models/ast-audioset"  # huggingface.co/MIT/ast-finetuned-audioset-10-10-0.4593, revision f826b80d28226b62986cc218e5cec390b1096902
MOST, LOOKS, WINDOW = 180, 10, 163840  # seconds; how many parts of about ten seconds the tagger hears; their length in samples
RATE = 32000


def load(file):
    """Any kind of sound file, as one channel. ffmpeg may only read files, so that a playlist cannot make it fetch something."""
    with tempfile.TemporaryDirectory() as d:
        subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-protocol_whitelist", "file", "-i", str(file), "-map", "0:a:0", "-t", str(MOST), "-ac", "1", "-ar", str(RATE), f"{d}/x.wav"],
                       check=True, timeout=60, capture_output=True)
        x = sf.read(f"{d}/x.wav", dtype="float32")[0]
    r = subprocess.run(["ffprobe", "-v", "error", "-protocol_whitelist", "file", "-show_entries", "format=duration", "-of", "csv=p=0", str(file)], capture_output=True, text=True, timeout=20).stdout.strip()
    try:
        return x, max(float(r), len(x) / RATE)
    except ValueError:
        return x, len(x) / RATE


def tags(x16):
    """[[name, how sure on the whole, how sure at the best moment]], the surest first."""
    torch.set_num_threads(4)
    ear, m = AutoFeatureExtractor.from_pretrained(MODEL), ASTForAudioClassification.from_pretrained(MODEL).eval()
    n = min(LOOKS, max(1, int(np.ceil(len(x16) / WINDOW))))
    parts = [x16[int(s):int(s) + WINDOW] for s in np.linspace(0, max(0, len(x16) - WINDOW), n)]
    with torch.inference_mode():
        p = torch.cat([torch.sigmoid(m(**ear([q], sampling_rate=16000, return_tensors="pt")).logits) for q in parts]).numpy()
    best = np.argsort(-np.maximum(p.mean(0), p.max(0) * .6))[:25]
    return [[m.config.id2label[int(i)], round(float(p.mean(0)[i]), 3), round(float(p.max(0)[i]), 3)] for i in best]


def measures(x):
    """How it sounds, in numbers. Loudness in dB below the loudest a file can hold."""
    db = lambda v: float(20 * np.log10(max(v, 1e-6)))
    level = librosa.feature.rms(y=x, frame_length=2048, hop_length=512)[0]
    loud = level[level > max(level.max() * .03, 1e-4)]  # the pauses say nothing about the sound itself
    s = abs(librosa.stft(x, n_fft=2048, hop_length=512))
    on = level[:s.shape[1]] > max(level.max() * .03, 1e-4)
    power, freq = (s[:, on] ** 2).mean(1), librosa.fft_frequencies(sr=RATE, n_fft=2048)
    band = power[(freq > 60) & (freq < 12000)] + 1e-12
    strikes = librosa.onset.onset_detect(y=x, sr=RATE, hop_length=512, units="time", delta=.07)
    parts = [db(float(np.sqrt((q ** 2).mean()))) for q in np.array_split(x, 6) if len(q)]
    return {"loud": round(db(float(np.sqrt((loud ** 2).mean()))), 1), "swing": round(db(np.percentile(level, 95)) - db(np.percentile(level, 10)), 1), "pauses": round(float(1 - on.mean()), 2),
            "middle_hz": round(float((freq * power).sum() / power.sum())), "noisy": round(float(np.exp(np.log(band).mean()) / band.mean()), 3),
            "strikes": round(len(strikes) / (len(x) / RATE), 2), "course": [round(p, 1) for p in parts]}


def main(file, wav=None):
    x, seconds = load(file)
    out = {"seconds": round(seconds, 1), "heard": round(len(x) / RATE, 1)}
    if len(x) < RATE * .1 or abs(x).max() < .001:
        return {**out, "silent": True}
    x16 = librosa.resample(x, orig_sr=RATE, target_sr=16000)
    x16 *= max(1, .5 / abs(x16).max())  # a faint sound is turned up for the tagger, which mishears it otherwise; how loud it was is measured from x
    if wav:
        sf.write(wav, x16, 16000)
    return {**out, **measures(x), "tags": tags(x16)}


if __name__ == "__main__":
    print(json.dumps(main(*sys.argv[1:3]), ensure_ascii=False))
