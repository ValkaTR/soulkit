"""Soul's voice. Reads one JSON request per line {"text", "out", "epic"} and answers {"out", "seconds", "rings"}, rings: how long the echo of an epic one goes on after that, or {"error"}. Started by live.py:  server.py <voice.wav> <what is heard in it, word for word>"""
import json, os, pathlib, re, sys
answers = os.fdopen(os.dup(1), "w", buffering=1)
os.dup2(2, 1)  # libraries print to stdout; keep the answers clean
os.environ["HF_HUB_OFFLINE"] = "1"
import soundfile as sf, torch
from qwen_tts import Qwen3TTSModel
import aloud, cathedral, pauses, quick

HERE = pathlib.Path(__file__).resolve().parent
SAY = json.loads((HERE / "pronounce.json").read_text())
NAMES = {json.loads(p.read_text()).get(k) for k in ("latin", "full_name") for p in (HERE.parent / "characters").glob("[a-z]*/character.json")}  # these are said the same way in every language


def spoken(text, before="Russian"):
    """Returns the text as it should be read aloud, and its language. before: the language of the sentence before."""
    russian = bool(re.search("[а-яё]", text, re.I))
    for word, how in SAY.items():
        if russian or word in NAMES:
            text = re.sub(rf"(?<!\w){re.escape(word)}(?!\w)", how, text)
    text = re.sub(r"\*[^*]+\*", " ", text)  # stage directions such as *squeaks*
    text = aloud.formulas(text, before)  # before the signs are swept away
    text = re.sub(r"[*_#`~<>‹›\[\]{}|«»\"“”]", " ", text)
    text = "".join(c for c in text if ord(c) < 0x2190)  # emoji cannot be read aloud
    text, language = aloud.words(text, before)
    return re.sub(r"\s+", " ", text).strip(), language


def main():
    m = Qwen3TTSModel.from_pretrained(str(HERE / "models" / (sys.argv[3] if len(sys.argv) > 3 and sys.argv[3] else "0.6B-Base")), device_map="cuda:0", dtype=torch.bfloat16)
    if not quick.speed_up(m):
        print("speaking slowly: this version of the model works differently", file=sys.stderr)
    voice = m.create_voice_clone_prompt(ref_audio=sys.argv[1], ref_text=sys.argv[2])

    def speak(text, language):
        # 12.5 steps make one second; the limit stops a runaway sentence
        w, rate = m.generate_voice_clone(text=text, language=language, voice_clone_prompt=voice, max_new_tokens=40 + len(text) * 2, temperature=.6)
        return pauses.even(w[0], rate, pauses.SPELLED if aloud.slow(text) else pauses.INSIDE), rate
    speak("Привет!", "Russian")  # warm up
    print(json.dumps({"ready": True}), file=answers)
    language = "Russian"
    for line in sys.stdin:
        try:
            q = json.loads(line)
            text, language = spoken(q["text"], language)
            if not re.search(r"\w", text):
                print(json.dumps({"out": None}), file=answers)
                continue
            w, rate = speak(text, language)
            seconds = len(w) / rate
            if q.get("epic"):
                w = cathedral.echo(w, rate)
            sf.write(q["out"], w, rate, **({"format": "WAV", "subtype": "PCM_16"} if q["out"].endswith(".wav") else {"format": "OGG", "subtype": "VORBIS"}))
            print(json.dumps({"out": q["out"], "seconds": seconds, "rings": len(w) / rate - seconds}), file=answers)
        except Exception as e:  # one bad sentence must not end her voice
            torch.cuda.empty_cache()
            print(json.dumps({"error": repr(e)[:300]}), file=answers)


if __name__ == "__main__":
    main()
