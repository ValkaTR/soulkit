"""She saw a sword that was not there. Once the person says so, the word has to leave everything she reads. And: what counts as a secret among people, and how old she is. No model needed."""
import standin
import datetime, json, math, pathlib, re, shutil, sys, tempfile, types
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import character, live, mind, mistakes as X, people, state, tongue
E = tongue.family("en")

saw = "Florus stands holding a long white glowing sword across his body. Spiky magenta hair, blue scarf, a dragon. Держит меч, синий шарф, рядом кошка"
for t, w in {"I do not have a sword. I'm a white and black dragon with Blue-Purple lines.": ["sword"], "Again, Don't have a sword.": ["sword"], "у меня нет меча": ["меча"], "меча у меня нет": ["меча"], "это не кошка, а дракон": ["кошка"], "я не ношу синий шарф": ["шарф"], "it's not a sword, it's my tail": ["sword"],
             "I don't know what to say": [], "do I have no sword?": [], "no": [], "I like your body": [], "нет": [], "не знаю": []}.items(): assert X.denied(t, saw) == w, (t, X.denied(t, saw))
# everyday words are no things, however often they stand in her notes (his talk of 2026-12-28..30)
lot = saw + " так помню сейчас почти понял что его небо чай находишься приходит it what now that them"
for t in ("Ты сейчас находишься не на Камчатке", "ты не понял", "Да, но что-то пока никто не приходит", "чтобы я выпил чай и не забыл его", "я его не помню", "это не так", "I did not know what it was", "do not do that now"): assert X.denied(t, lot) == [], (t, X.denied(t, lot))
assert not any(map(X.plain, "меч меча шарф небо шерсть пони крокодил букет силуэт кровать стрела гусь sword scarf wings hat".split())) and all(map(X.plain, "так помню сейчас почти понял что его её".split()))
assert X.owned("now I have a sword!", ["sword"]) == ["sword"] and not X.owned("why do you say I have a sword?", ["sword"]) and not X.owned("I don't have a sword", ["sword"])
assert X.without("Black dragon; blue lines that glow so bright; no sword", ["sword"]) == "Black dragon; blue lines that glow so bright" and X.without("He has no sword, though I mistook something for one. Arkady came by.", ["sword"]) == "Arkady came by." and X.without("У него меч.", ["меча"]) == ""

class Who:
    def __init__(self, name, uid=None, host=False): self.name, self.uid, self.host = name, uid, host
def scene(M, words):
    """The night of 2026-12-28 in short. words: what is said, in this language."""
    home = pathlib.Path(tempfile.mkdtemp()); (home / "album").mkdir()
    for f in ("soul.md", "config.json"): shutil.copy(character.source(f), home)
    seen, reply = [], [""]
    word = lambda x: re.search(r"\b" + w["sword"] + r"(?:а|у|ом|s)?\b", str(x))  # and not «мечта»
    def fake(cfg, system, messages, exact=False, trace=None): seen.append((system, messages)); yield reply[0]
    M.mind.MINDS["ollama"] = fake; i = M.mind.Soul("ollama", home); L = Who("Florus", "U-L"); w = words
    def say(text, answer, shot=None):
        reply[0] = answer; "".join(i.say(f"[x] {text}", L, **({"picture": "QUJD", "shot": shot} if shot else {})))
        if shot: i.album.add(shot, L, "U-L", "Coffee", text, answer, False); i.talk[-1]["file"] = pathlib.Path(shot["file"]).name
        return seen[-1][0] + json.dumps(seen[-1][1], ensure_ascii=False)
    (home / "album/a.jpg").write_bytes(b"jpeg")
    say("(shows)", w["first"], {"file": str(home / "album/a.jpg"), "people": [{"name": "Florus", "id": "U-L", "host": False}], "alone": True, "others": [], "me": False, "shower": True, "selfie": True})
    reply[0] = w["note"]; e = i.album.unsigned()[0]; i.album.change({"a.jpg": i.look_again(e, "QUJD")}); assert w["sword"] in i.album.entries()[0]["view"]
    reply[0] = w["look"]; i.remember_look(); assert w["sword"] in L_(i)
    d = i.state.load(); d["thought"] = {"text": w["thought"], "at": state.now().isoformat()}; i.state.save(d)
    p = say(w["no"], w["sorry"])
    # he has said it: only his own words still hold it
    hold = lambda p: p.replace(w["no"], "").replace(json.dumps(w["no"], ensure_ascii=False)[1:-1], "")
    m = word(hold(p)); assert not m, hold(p)[max(0, m.start() - 200):][:400]
    assert not word(L_(i)) and not word(i.state.load()) and [e["file"] for e in i.album.unsigned()] == ["a.jpg"] and i.looks.waiting(home / "album") == ("U-L", "a.jpg")
    # she looks again with his words, and even if her eyes insist, the word does not come back
    e = i.album.unsigned()[0]; reply[0] = w["note"]; done = i.look_again(e, "QUJD"); assert w["no"] in seen[-1][1][0]["content"] and (not done or not word(done["view"]))
    reply[0] = w["look"]; i.remember_look(); assert w["no"] in seen[-1][1][0]["content"] and not word(L_(i)) and w["mark"] in L_(i)
    reply[0] = w["thought_line"]; i.feel(); assert not word(i.state.load())
    reply[0] = w["diary"]; i.write_diary(); assert not word((home / "diary.md").read_text()) and w["kept"] in (home / "diary.md").read_text()
    # words that got in before the fix do nothing, and a reminder is left as it was asked for
    old = i.looks.of("U-L")["wrong"]; i.looks.change("U-L", wrong=[*old, {"word": "его", "at": "2026-12-30 03:45"}, {"word": "what", "at": "2026-12-30 03:45"}]); assert i.looks.wrong("U-L") == [x["word"] for x in old]
    reply[0] = w["sword"]; assert i._note("reminder", "", "", lambda: False, of=["U-L"]) == w["sword"] and i._note("profile", "", "", lambda: False, of=["U-L"]) == ""
    # a thing that is missing in some world, with no picture in the talk, or one she has not spoken of, is no mistake of her eyes
    talk, known = i.talk[:], i.looks.wrong("U-L"); e = i.album.entries()[0]; i.album.change({"a.jpg": {"view": w["sky"][0]}})
    i.talk = [{"key": "U-L", "who": L, "message": "", "file": None, "sight": None, "answer": w["sky"][0]}]; i.corrected(L, w["sky"][1]); assert i.looks.wrong("U-L") == known
    i.talk = [{"key": "U-L", "who": L, "message": "", "file": "a.jpg", "sight": None, "answer": "!"}]; i.corrected(L, w["sky"][1]); assert i.looks.wrong("U-L") == known
    i.talk = [{"key": "U-L", "who": L, "message": "", "file": "a.jpg", "sight": None, "answer": w["sky"][0]}]; i.corrected(L, w["sky"][1]); assert len(i.looks.wrong("U-L")) == len(known) + 1
    i.talk = talk; i.looks.change("U-L", wrong=old)
    # one day he gets one
    i.people.pending.clear(); say(w["yes"], "!"); assert i.looks.wrong("U-L") == []
    shutil.rmtree(home)
L_ = lambda i: str(i.looks.of("U-L")["known"])
scene(mind and types.SimpleNamespace(mind=mind), {"sword": "меч", "first": "Ого! У тебя розовые волосы и этот великолепный меч.", "note": "Вид: Florus стоит на снегу, в руках длинный белый меч. У него розовые волосы.\nЗапомнилось: мне понравился меч", "look": "Облик: новый\nПриметы: Чёрный дракон с розовыми волосами. В руке сияющий меч.\nСпросить: нет", "mark": "дракон",
      "thought": "может быть, меч это след света", "no": "У меня нет меча. Я белый дракон с синими линиями.", "sorry": "Ой, прости! Значит, меча нет совсем. Ты красивый дракон.", "thought_line": "мысль: три раза сказала ему про меч\nнастроение: тёплое", "diary": "Florus показывает свой аватар. У него нет меча, это я ошиблась.", "kept": "аватар", "yes": "а теперь у меня есть меч!", "sky": ("Над ним огромное небо.", "Там нет неба.")})
scene(E, {"sword": "sword", "first": "Oh! Magenta hair and that magnificent sword.", "note": "View: Florus stands in the snow holding a long white sword. He has magenta hair.\nStuck with me: I liked the sword", "look": "Look: new\nMarks: A black dragon with magenta hair. He holds a glowing sword.\nAsk: none", "mark": "dragon",
      "thought": "maybe the sword is a trail of light", "no": "I do not have a sword. I'm a white and black dragon.", "sorry": "Oh! So no sword at all. You are a lovely dragon.", "thought_line": "thought: three times I told him no sword\nmood: warm", "diary": "Florus shows me his avatar. He has no sword, though I mistook something for one.", "kept": "avatar", "yes": "now I have a sword!", "sky": ("A huge sky above him.", "There is no sky.")})

# where others hear it, only a plain request makes a secret, and it covers these words alone
home = pathlib.Path(tempfile.mkdtemp()); shutil.copy(character.source("soul.md"), home); shutil.copy(character.source("config.json"), home)
mind.MINDS["ollama"] = lambda *a, **k: iter(["Ага"]); i = mind.Soul("ollama", home); K = Who("Kot", "U-K"); by = [True]; i.apart = lambda who: by[0]
def said(text): "".join(i.say(f"[x] {text}", K, True)); return i.talk[-1]["secret"], i.talk[-1]["alone"]
assert said("скажу по секрету: у меня три хвоста") == (True, True) and said("и один рыжий")[0]
by[0] = False; assert said("какая погода?") == (False, False) and said("в чём твой секрет?") == (False, False) and said("по секрету: я люблю сыр")[0] and not said("а что там?")[0]
assert E.people.KEEP.search("between us, I like cheese") and not E.people.KEEP.search("what is your secret?")
shutil.rmtree(home)
# she is on her own with somebody only if nobody at all stands near, not even the host
L = object.__new__(live.Life); L.ids = {"root": "R"}; L.isk = types.SimpleNamespace(home=pathlib.Path("/x")); at = {"host": 3, "U-B": 40}
v = lambda x: {"x": x, "y": 0, "z": 0}
class W:
    def call(self, tool, **k): return {"global": {"position": v(0)}} if tool == "get_slot_transform" else {"users": [{"name": "V", "id": "U-V", "isLocal": True, "isHost": False, "present": True, "headPosition": v(at["host"])}, {"name": "Kot", "id": "U-K", "isLocal": False, "isHost": False, "present": True, "headPosition": v(1)}]}
L.w = W(); L.others = lambda who: [at["U-B"]] if at["U-B"] else []
kot, me = live.Who("Kot", "U-K"), live.Who("V", "U-V", True)
assert not L.apart(kot) and L.apart(me); at["host"] = 100; assert L.apart(kot); at["U-B"] = 12; assert not L.apart(kot) and not L.apart(me); at["U-B"] = 0; assert L.apart(kot)

# now and then her mind writes a plus before every line
P = people.People(pathlib.Path(tempfile.mkdtemp()), "V"); P.met(K); P.heard(K, "я дегу", "Ух"); P.learn(lambda s, t: "+ зверь: дегу\n+ любит сыр"); d = P.load("U-K"); assert d["species"] == ["дегу"] and [f["text"] for f in d["facts"]] == ["любит сыр"]

# her age
c, D = character.Character("soul_ru"), datetime.date; c.data["born"] = "2026-12-26"
assert "первый день" in c.born(D(2026, 12, 26)) and "уже 2 дн." in c.born(D(2026, 12, 28)) and "не твой день рождения" in c.born(D(2026, 12, 28)) and "Сегодня твой день рождения" in c.born(D(2027, 12, 26)) and c.born(D(2026, 1, 1)) == ""
c.data["born"] = "?"; assert c.born() == ""; del c.data["born"]; assert c.born() == ""
print("MISTAKES OK")
