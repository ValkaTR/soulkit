"""How the voices were made ("2_calm" is the female one, HIS the male ones), and the place to try new ones. A voice must stay clearly adult.
  .venv/bin/python design.py design [him]    makes reference clips from the descriptions below; him: the male ones
  .venv/bin/python design.py speak [him]     lets the model they really speak with use them
Results go to trials/. To use one, copy trials/ref/<voice>_ru.wav to characters/<id>/voice.wav, and REF below into "voice_text" in character.json, or into voice.txt beside it."""
import pathlib, sys, torch, librosa, numpy as np, soundfile as sf
from qwen_tts import Qwen3TTSModel
HERE = pathlib.Path(__file__).resolve().parent
D = HERE / "trials"
(D / "ref").mkdir(parents=True, exist_ok=True)
load = lambda kind: Qwen3TTSModel.from_pretrained(str(HERE / "models" / kind), device_map="cuda:0", dtype=torch.bfloat16)
REF = "Так, посмотрим. Я всю ночь записывала наблюдения, и знаешь, что получилось? Кажется, у дождя есть свой ритм. Давай проверим это вместе!"
BASE = "A grown woman of about thirty with a low alto voice, deep chest resonance, clearly adult and mature, not high, not girlish. "
VOICES = {
    "1_curious": BASE + "A young scientist excited about her discovery. Low pitch, warm natural voice, lively and curious intonation, clear diction, a smile in her voice.",
    "2_calm": BASE + "A thoughtful researcher. Low, soft, slightly husky alto voice, calm and unhurried, intelligent, warm and attentive.",
    "3_witty": BASE + "A clever young inventor with dry humour. Low pitch, confident, crisp articulation, playful irony, relaxed conversational pace.",
    "4_cosy": BASE + "A gentle young professor explaining something fascinating at night by a lamp. Low warm velvety voice, quiet wonder, kind and slightly breathy.",
}
SAY = [("ru", "Russian", "Привет! Меня зовут Душа. Я маленькая зверушка и немного учёный: наблюдаю за дождём, задаю странные вопросы и всё записываю в дневник."),
       ("ru2", "Russian", "Ого, вот это интересно! Подожди, а почему так? Расскажи ещё раз, только медленно."),
       ("en", "English", "Hi! I'm a small critter and a bit of a scientist. I watch the rain, ask odd questions, and write everything down.")]
TARGET = 205  # Hz
if "him" in sys.argv:
    TARGET, REF = 118, REF.replace("записывала", "записывал")
    BASE = "A grown man of about thirty with a natural baritone voice, chest resonance, clearly adult and masculine, not boyish, not elderly. "
    VOICES = {  # HIS: brothers of the ones above
        "him_1_curious": BASE + "A young scientist excited about his discovery. Warm natural voice, lively and curious intonation, clear diction, a smile in his voice.",
        "him_2_calm": BASE + "A thoughtful researcher. Low, soft, slightly husky voice, calm and unhurried, intelligent, warm and attentive.",
        "him_3_witty": BASE + "A clever young inventor with dry humour. Confident, crisp articulation, playful irony, relaxed conversational pace.",
        "him_4_cosy": BASE + "A gentle young professor explaining something fascinating at night by a lamp. Low warm velvety voice, quiet wonder, kind and slightly husky.",
    }
    SAY[0] = ("ru", "Russian", "Привет! Меня зовут Дух. Я маленький зверёк и немного учёный: наблюдаю за дождём, задаю странные вопросы и всё записываю в дневник.")
def pitch(x, r):
    a = librosa.resample(np.asarray(x, dtype="float32"), orig_sr=r, target_sr=16000); f = librosa.yin(a, fmin=60, fmax=600, sr=16000); e = librosa.feature.rms(y=a)[0]
    k = min(len(f), len(e)); return float(np.median(f[:k][e[:k] > e.max() * .25]))
if sys.argv[1] == "design":
    m = load("1.7B-VoiceDesign"); torch.manual_seed(12)
    for n, how in VOICES.items():
        takes = []
        for _ in range(2):
            w, r = m.generate_voice_design(text=[REF] * 3, language=["Russian"] * 3, instruct=[how] * 3); takes += w; torch.cuda.empty_cache()
        f = [pitch(x, r) for x in takes]
        i = min(range(len(f)), key=lambda k: abs(f[k] - TARGET)); print(n, "pitches", [round(x) for x in f], "->", round(f[i]), flush=True)
        sf.write(D / f"ref/{n}_ru.wav", takes[i], r)
else:
    m = load("0.6B-Base")
    for n in VOICES:
        p = m.create_voice_clone_prompt(ref_audio=str(D / f"ref/{n}_ru.wav"), ref_text=REF); torch.manual_seed(5)
        out = {k: m.generate_voice_clone(text=t, language=l, voice_clone_prompt=p, temperature=.6, max_new_tokens=40 + 2 * len(t)) for k, l, t in SAY}
        r = out["ru"][1]; g = np.zeros(int(.6 * r))
        sf.write(D / f"{n}_ru.wav", np.concatenate([out["ru"][0][0], g, out["ru2"][0][0]]), r); sf.write(D / f"{n}_en.wav", out["en"][0][0], r)
