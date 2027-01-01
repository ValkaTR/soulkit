"""manly.py: a he who is a mouse says «мыш», and does not speak of himself as of a she."""
import standin
import json, os, pathlib, shutil, sys, tempfile
ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))
T = pathlib.Path(tempfile.mkdtemp()); shutil.copytree(ROOT / "tests/characters", T / "characters"); os.environ["SOULKIT_CHARACTERS"] = str(T / "characters")
import manly
for a, b in {"Лапа держит мышь.": "Лапа держит мыш.", "Мышь я. МЫШЬ!": "Мыш я. МЫШ!", "Иду с мышью.": "Иду с мышом.", "маленькая мышь спит": "маленькая мышь спит", "Моя мышь": "Моя мышь", "мышь-ИИ": "мыш-ИИ", "мыши, мышонок, мышка": "мыши, мышонок, мышка"}.items():
    assert manly.mouse(a) == b, (a, manly.mouse(a))
for a, b in {"Я рада вспомнить декабрь.": "Я рад вспомнить декабрь.", "я не пришла": "я не пришёл", "Я уже вернулась": "Я уже вернулся", "я тоже нашла камень": "я тоже нашёл камень", "Я скала.": "Я скала.", "Мила пришла, я рад": "Мила пришла, я рад",
             "Мила сказала: «я рада»": "Мила сказала: «я рада»", "она рада": "она рада", "чем я, пришла Мила": "чем я, пришла Мила", "Ты рада?": "Ты рада?"}.items():
    assert manly.mine(a) == b, (a, manly.mine(a))
assert manly.told("Сама метку не пиши, сама ты не можешь; не вызвала, значит нет. Ты видела это. Сама программа решает.") == "Сам метку не пиши, сам ты не можешь; не вызвал, значит нет. Ты видел это. Сама программа решает."
for text in ("Я рада. Маленькая мышь и каменный мышь, с мышью. Я скала", "Мышь"):  # in pieces as in one
    whole = manly.mine(text, True)
    for n in (1, 2, 3, 7):
        w = manly.Words(True); got = "".join([*(w.feed(text[i:i + n]) for i in range(0, len(text), n)), w.feed("", final=True)]); assert got == whole, (n, got, whole)

import character, mind
home = T / "characters/soul_ru"; d = json.loads((home / "character.json").read_text()); said = ["Я ра", "да, мы", "шь ", "я."]
def soul(gender, text):
    (home / "character.json").write_text(json.dumps({**d, "gender": gender}, ensure_ascii=False)); (home / "soul.md").write_text(text); (home / "diary.md").write_text("Я рада, я видела мышь.\n")
    character.choose("soul_ru"); mind.character.me = character.me
    s = mind.Soul("ollama"); s.note = "Сама такую метку не пиши.\n"; return s
mind.MINDS["ollama"] = lambda cfg, system, messages, exact, trace: iter(said)
talk = lambda s, kind="said": "".join(s._ask(kind, s.system(), [{"role": "user", "content": "кто ты?"}]))
s = soul("он", "Ты мышь."); sys_ = s.system(); assert "Ты мыш.\n" in sys_ and manly.LINE in sys_ and "Я рад, я видел" in sys_ and "Сам такую" in sys_ and talk(s) == "Я рад, мыш я.", (talk(s), sys_[:400])
assert talk(s, "state") == "Я рада, мышь я."  # notes of the program are not his words
s = soul("он", "Ты кот."); assert manly.LINE not in s.system() or manly.MICE.search(" ".join(s.me.kinds)); 
s = soul("она", "Ты мышь."); sys_ = s.system(); assert "Ты мышь.\n" in sys_ and manly.LINE not in sys_ and "Сама такую" in sys_ and talk(s) == "Я рада, мышь я."
# a small mind begins its own words with the label of other people's
import slips
for a, b in {"[пятница 2027-01-01 02:41:58, текстом, Душа] Меч в лапе.": "Меч в лапе.", "[Friday 2027-01-01 02:41:58, typed, Soul]\nHi": "Hi", "[играю вальс] Вот.": "[играю вальс] Вот.", "Был [2026-01-01] тут": "Был [2026-01-01] тут", "": "", "[": "["}.items():
    assert slips.unlabelled(a) == b
    for n in (1, 3, 100):
        l = slips.Label(); assert "".join([*(l.feed(a[i:i + n]) for i in range(0, len(a), n)), l.feed("", final=True)]) == b, (a, n)
said = ["[пятница 2027-01-01 ", "02:41:58, текстом, Ду", "ша] Меч в", " лапе."]; assert talk(s, "muse") == talk(s) == "Меч в лапе."
s.talk = [{"who": None, "key": None, "message": "[тихо]", "answer": "".join(said), "private": False, "secret": False}]; assert s.messages(None)[-1]["content"] == "Меч в лапе."
shutil.rmtree(T); print("ok")
