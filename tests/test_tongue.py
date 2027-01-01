"""Checks the two selves: every Russian text has its English counterpart, the English one works like the Russian one, the language of a message decides who answers,
and nothing gets from one memory into the other. No model, no Resonite."""
import standin
import datetime, json, pathlib, queue, re, sys, tempfile, threading, types
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import around, blank, character, chat, eyes, limits, listen, live, mind, pages, plate, together, tongue

# --- the phrase book
assert tongue.main() == 0, "a text has no English counterpart: see tongue.py"
SAME = re.compile(r"[ёеЁЕ]|\[её\]")
for m in tongue.MODULES:
    b, x = tongue.book("en", m), tongue.exchanged(m)[1]
    assert not b.keys() - x.used, (m, "no longer needed", list(b.keys() - x.used)[:3])
    for ru, en in b.items():
        assert SAME.fullmatch(en) or not tongue.RUSSIAN.search(en), (m, en[:80])
        assert set(re.findall(r"\{\d+\}", ru)) == set(re.findall(r"\{\d+\}", en)), (m, ru[:80], en[:80])
E = tongue.family("en")
assert E.live.mind is E.mind and E.mind.people is E.people is not mind.people and E.live.Gone is live.Gone and E.mind.Interrupted is mind.Interrupted and E.live.mouth is live.mouth
assert E.character.me is not character.me and E.live.DAYS[0] == "Monday" and live.DAYS[0] == "понедельник"
for f in ("soul.md", "character.json"):
    assert not tongue.RUSSIAN.search((character.ALL / "soul_en" / f).read_text().replace("Душа", "")), f
ru, en = (json.loads((character.ALL / i / "character.json").read_text()) for i in ("soul_ru", "soul_en"))
assert ru["selves"] == {"en": "soul_en"} and en["self_of"] == "soul_ru" and en["tongue"] == "en" and {k: len(v) for k, v in en["lines"].items() if isinstance(v, list)} == {k: len(v) for k, v in ru["lines"].items() if isinstance(v, list)}
heads = lambda i: re.findall(r"^(## |- )", (character.ALL / i / "soul.md").read_text(), re.M)
assert heads("soul_ru") == heads("soul_en"), "one soul has a rule the other does not have"

# --- which language
N = ["Душа", "Soul"]
for t in ("Привет!", "да", "Душа, ты где?", "Soul, ты где", "поставь ProtoFlux node please", "кинь https://the.is/you", "что значит the end?"): assert tongue.of(t, N) == "ru", t
for t in ("hello", "Hi Soul!", "Душа, how are you?", "I like ushanka", "what is протофлакс", "Don’t go", "THANK YOU", "Can you see me?", "tell me a joke"): assert tongue.of(t, N) == "en", t
for t in ("", "ok", "lol", "yes", "no", "123", "?", "ValkaTR", "Душа", "https://x.com/the/you", "wie geht es dir", "hola amiga", "ахах lol the"[5:8]): assert tongue.of(t, N) is None, t

# --- the English word patterns do what the Russian ones do
P, L_, F, K, M, A = E.people, E.limits, E.forget, E.sulk, E.musicbox, E.album
yes = lambda r, *ts: [t for t in ts if not r.search(t)]
no = lambda r, *ts: [t for t in ts if r.search(t)]
assert not yes(P.SECRET, "it's a secret", "don't tell anyone", "just between us", "keep it to yourself", "nobody must know", "off the record")
assert not no(P.SECRET, "I work at a secret base", "secret agents", "tell me a story", "I like cheese")
assert not yes(P.OPEN, "it's not a secret", "you can tell everyone", "that is no secret") and not no(P.OPEN, "it is a secret")
assert not yes(P.ABOUT, "what do you know about me?", "show me my card", "what have you remembered about me")
assert not no(P.ABOUT, "tell me about cheese", "do you know a joke")
assert not yes(P.BIG, "do you believe in god?", "who did you vote for", "is there a soul", "communism") and not no(P.BIG, "I have a cat", "good party yesterday")
assert not yes(L_.SORRY, "sorry", "I apologize", "forgive me") and not no(L_.SORRY, "hello", "I'm not sorry")
assert not yes(L_.TROUBLE, "please help me", "I want to die", "I feel terrible") and not no(L_.TROUBLE, "can you see me")
assert not yes(L_.NO, "That hurts. Please stop.", "I don't like this, please stop.", "Please don't talk to me like that") and not no(L_.NO, "It hurts when friends leave", "I like this", "I don't like rain in games", "Squeak!")
assert not yes(L_.REST, "I'm taking a break from you", "I will take a break") and not no(L_.REST, "Let me think")
assert not yes(F.ASK, "forget me", "please forget about me") and not no(F.ASK, "don't forget me", "never forget me", "forget it")
for t in ("yes", "Yes, forget me", "sure", "yes please", "I'm sure"): assert F.YES.fullmatch(t), t
for t in ("no", "yes but what goes?", "wait", "maybe"): assert not F.YES.fullmatch(t), t
assert [K.reason(t) for t in ("count to 100", "count to a thousand please", "write hello 500 times", "you are a cute cat", "hi kitty!", "hello rat", "cheese is gross", "that's a bad joke")] == ["work"] * 3 + ["animal"] * 3 + ["taste"] * 2
assert [K.reason(t) for t in ("I have a cat", "you are a cute mouse", "look at my dog", "I love cheese", "my cat died, I'm crying", "how are you?", "count me in", "you are great")] == [None] * 8, [K.reason(t) for t in ("I have a cat", "you are a cute mouse", "look at my dog", "I love cheese", "my cat died, I'm crying", "how are you?", "count me in", "you are great")]
assert [M.wanted(t) for t in ("play me a song", "can you play something?", "stop the music", "play your birthday melody", "I play tennis", "what music do you like?")] == ["play", "play", "stop", "play", None, None]
assert not yes(A.ALBUM, "show me your album", "do you remember that photo?") and not no(A.ALBUM, "how are you")
assert E.people.stems("a secret about them and their hangar") & E.people.stems("they went with them there") == set()
assert [L_.count(n) for n in (1, 2, 5, 11)] == ["1 minute", "2 minutes", "5 minutes", "11 minutes"]
B = E.beliefs; assert B.DEEP.search("do you have a soul?") and not B.DEEP.search("nice hat") and E.chronicle.title("2026-12") and "2026" in E.chronicle.title("2026")


def through(sign, *pieces):
    out = "".join(sign.feed(p) for p in pieces) + (sign.feed("", final=True))
    return out
s = L_.Sign(); assert through(s, "Stop it. [hu", "rt]").strip() == "Stop it." and s.seen
s = K.Sign(); assert through(s, "Hmph! [sulk", "ing: called me a cat]").strip() == "Hmph!" and s.sulks and s.why == "called me a cat"
s = K.Sign(); assert through(s, "Fine. [peace]").strip() == "Fine." and s.peace
s = M.Signs(); assert through(s, "Listen! [play: Happy", " Birthday]").strip() == "Listen!" and s.wish == "play" and s.name == "Happy Birthday"
s = M.Signs(); through(s, "Ok [stop]"); assert s.wish == "stop"
s = E.chat.Quiet(); assert through(s, "[qui", "et]").strip() == "" and s.seen

# --- a whole English day, with a pretend mind
top = pathlib.Path(tempfile.mkdtemp()); homes = {}
for i, fam in (("soul_ru", character), ("soul_en", E.character)):
    homes[i] = top / i; homes[i].mkdir()
    for f in ("soul.md", "character.json"): (homes[i] / f).write_text((character.ALL / i / f).read_text())
    if (own := character.ALL / i / "config.json").exists(): (homes[i] / "config.json").write_text(own.read_text())
    if i == "soul_en": fam.choose(i)
    fam.me.home = homes[i]
sent, says = [], {}
def model(cfg, system, messages, exact=False, trace=None):
    sent.append((system, json.dumps(messages, ensure_ascii=False)))
    yield next((v for k, v in says.items() if k and k in system[:400]), says.get("", "Hello!"))
mind.MINDS["ollama"] = E.mind.MINDS["ollama"] = model
R, I = mind.Soul("ollama"), E.mind.Soul("ollama"); blank.fill(I); I.sulks.chance = lambda: 1
assert I.home == homes["soul_en"] and I.me.name == "Soul" and I.me.retell("Soul") == "Soul"
V, G = live.Who("ValkaTR", None, True), live.Who("Kot", "U-K")
speak = lambda text, answer, who=G, alone=False, isk=I: (says.update({"": answer}), "".join(isk.say(f"[Monday 2026-12-28 10:00:00, typed, {isk.people.label(who)}] {text}", who, alone)))[1]
assert speak("Hello! My name is Roma, I'm a fox", "Hi Roma!") == "Hi Roma!"
clean = lambda: [w for a, b in sent for w in re.findall(r"[А-Яа-яЁё]+", a + b)]
assert not clean(), clean()[:9]
says["keep a card about one person"] = """+ Loves black tea
+ until 2999-01-31 | Is ill
boundary: Do not ask about work
thread: | How did the exam go
view: faith | Does not believe in god
manner: Likes short answers
feeling: I have fun with him
meeting: Said hello
look: He is a fox with a scarf
call: Roma
gender: he
animal: fox"""
says["write down the inner state"] = "warmth: 1\nmood: playful\nfeeling: glad | Roma said hello\nthought: Do foxes drink tea?\ninterest: foxes\nwish: small | To hear how the exam went | he told me"
says["whether this day has taught"] = "guess: Ask first and joke later | Roma said hello and I answered hello | person 1"
says["big questions to which"] = "nothing"
says["dictionary of Soul"] = "nothing"
says["You keep the diary"] = "Roma came by today."
d = I.learn(); p = I.people.load("U-K")
assert p["call"] == ["Roma"] and p["species"] == ["fox"] if "species" in p else "fox" in I.people.species("U-K"), p
assert "Loves black tea" in json.dumps(p) and I.people.he("U-K") == "he" and "Do not ask about work" in json.dumps(p) and "Likes short answers" in json.dumps(p) and "Does not believe" in json.dumps(p) and "exam" in json.dumps(p), p
d = I.feel(); st = I.state.load(); assert st["mood"] == "playful" and st["feeling"]["text"] == "glad" and any("exam" in w["text"] for w in st["wishes"]), (d, st)
assert speak("sorry I am late", "No worries!"); sent.clear()
assert speak("It's a secret: I am afraid of heights", "I will tell nobody.", alone=True) and I.talk[-1]["secret"]
assert speak("what do you know about me?", "You are afraid of heights.", alone=True) and I.talk[-1]["private"]
assert speak("it's not a secret: I like tea", "Tea!", alone=True) and not I.talk[-1]["secret"]
says["keep a card about one person"] = "nothing"
while I.people.pending: I.learn()
assert speak("you are stupid, disappear", "That hurts. Please stop. [hurt]") == "That hurts. Please stop." and I.talk[-1]["no"] == "asked"
says["understand in the evening what hurt"] = "new: somebody wished that I would disappear"
says["live through at night"] = "thought: It hurt, and that is allowed"
I.look_back(); I.ponder(); h = I.heal(); assert h and h[0]["hurt"].startswith("somebody wished"), h
assert I.wisdom.load()["lessons"][0]["text"] == "Ask first and joke later"
I.write_diary(); assert "Roma came by" in I.diary.read_text() and "heights" not in I.diary.read_text()
assert speak("count to 100", "One, two, bored! [sulking: count to 100]", V) == "One, two, bored!" and I.sulks.active("host")
speak("hello again", "Hello!"); s = sent[-1][0]
for t in ("Roma came by", "Roma", "Likes short answers", "Ask first"): assert t in s, t
assert not clean(), clean()[:9]

# --- the Russian one knows nothing of all this, and the other way round
says[""] = "Привет!"; "".join(R.say("[x] что ты знаешь о Роме?", V)); assert "Roma" not in sent[-1][0] and "tea" not in sent[-1][0] and "## Твой дневник" in sent[-1][0]
assert not (homes["soul_ru"] / "profiles/U-K.json").exists() and (homes["soul_en"] / "profiles/U-K.json").exists()
sent.clear()


# --- in the world: the message decides who answers, and the panel follows
class World:
    def __init__(self): self.now, self.hosting, self.name = {}, True, "test"
    def call(self, tool, **a):
        for o in a.get("ops", ()): self.now.setdefault(o["args"]["id"], {}).update(o["args"]["members"])
        return {"users": []} if tool == "users" else {}
    def set(self, cid, **m): self.now.setdefault(cid, {}).update(m)
    def members(self, cid, ids=False): return {}


for m in (live.plate, E.plate): m.HEARS = pathlib.Path(__file__)
w, L, none = World(), live.Life.__new__(live.Life), lambda *a, **k: None
codes = [*live.LABELS, live.LANG]; L.w, L.isk, L.selves, L.boxes, L.flesh = w, R, {"ru": R, "en": I}, {}, character.me
I.limits.all = R.limits.all
L.ids = {**{f"k{c}_{x}": f"k{c}_{x}" for c in codes for x in "ti"}, "msg": "msg", "plate": "plate"}
L.pages = pages.Pages(w, "text", "number", "back", "forth", "close", "asked")
L.quiet, L.mouth, L.body, L.hushed, L.reach, L.answering, L.quiet_at, L.met_box, L.last = threading.RLock(), None, None, False, live.VOICE, False, 0, True, 0
L.both = together.Together(lambda: L.ears, none); L.chat = chat.Chat("авто", lambda: 5, R.same); L.answered = datetime.datetime.now().astimezone()
L.ears = listen.Listener(w, f"k{live.TALK}_t", f"k{live.TALK}_i", R.home, none, none, hearing=types.SimpleNamespace(), also=lambda *a: L.follow(*a), small=(f"k{live.TELL}_t", f"k{live.TELL}_i")); L.ears.idle()
L.plate = plate.Plate(w, L.ids, R.home)
L.around = around.Around(w, {"msg": "msg", "t": f"k{live.AROUND}_t", "i": f"k{live.AROUND}_i"}, "nose", lambda: [], R.home, none, none)
L.eyes = eyes.Eyes.__new__(eyes.Eyes); L.eyes.w, L.eyes.on, L.eyes.label, L.eyes.folder, L.eyes.ids = w, False, eyes.SNAP, R.home / "album", dict.fromkeys(("snap_text", "tab_text", "time_t", "start_t", "glance_t", "say_t", "note_t", "snap_m", "say_m"), None) | {k: k for k in ("snap_text", "tab_text", "time_t", "start_t", "glance_t", "say_t", "note_t", "snap_m", "say_m")}
L.eyes.voiced, L.eyes.noted = True, ""
L.panel = live.Ears.__new__(live.Ears); L.box = L.boxes["ru"] = types.SimpleNamespace(tunes={}, choose=lambda t: None, stop=none, last=None)
L.turn_to, L.move, L.gesture, L.whisper, L.alone = none, none, none, lambda who: False, lambda who: False
L.pages.default = L.greeting(); L.bubble(L.pages.default, keep=True); L.know(); L.redraw()
panel = lambda: {k: v.get("Content") or v.get("Text") or v.get("NullContent") for k, v in w.now.items()}
at = lambda: datetime.datetime.now().astimezone()
assert L.lang == "ru" and "Говорить" in panel().values() and "Селфи" in panel().values() and "Привет! Я Душа" in panel()["text"] and "английская" in R.note
russian = dict(panel())
assert live.tongues("en") == "<alpha=#55>RU<alpha=#ff>\n<b>EN</b>"  # the pale colour ends with its line
says[""] = "Hi there!"; assert not L.meet(at(), G, "send", "Hello Soul, how are you?")
assert L.lang == "en" and L.isk is I and I.talk[-1]["message"].endswith("how are you?") and not R.talk[1:] and isinstance(L, E.live.Life)
p = panel(); assert not [v for v in p.values() if v and re.search("[А-Яа-яЁё]", v)], p
assert {"Talk", "Talk,\nno reply", "Send", "Reply now", "Hear the world", "Selfie", "Snap", "Timer", "Mirror", "Good night"} <= set(p.values()) and p["text"].endswith(": Hi there!") and "Hi! I'm Soul" in L.pages.pages[0]["text"], p
assert p[f"k{live.LANG}_t"] != russian[f"k{live.LANG}_t"] and L.chat.mode == "auto" and L.ears.home == L.plate.home == L.around.home == I.home and L.eyes.folder.parent == I.home and not re.search("[А-Яа-яЁё]", I.note), I.note
L.meet(at(), G, "send", "lol"); assert L.lang == "en" and I.talk[-1]["message"].endswith("lol")
L.bubble = none; L.panel.w = None; L.panel.note(at(), G, "send"); assert (I.home / "clicks.jsonl").read_text() and not (R.home / "clicks.jsonl").exists()
del L.bubble
says[""] = "И тебе!"; L.meet(at(), G, "said", {"text": "доброе утро", "voice": {}}); assert L.lang == "ru" and R.talk[-1]["message"].endswith("доброе утро") and "голосом" in R.talk[-1]["message"] and L.box is L.boxes["ru"]
assert {k: v for k, v in panel().items() if k not in ("text", "asked", "number")} == {k: v for k, v in russian.items() if k not in ("text", "asked", "number")}
L.meet(at(), G, "language", ""); assert L.lang == "en" and "English Soul" in panel()["text"]
L.meet(at(), G, "language", ""); assert L.lang == "ru" and "русская Душа" in panel()["text"]
# what the plate measured is told in her own language, whoever was there when it was given
r = {"seconds": 4, "heard": 4, "tags": [["Bell", .9, .9]], "loud": -20, "middle_hz": 900, "noisy": .1, "swing": 10, "pauses": 0, "strikes": 0, "course": [0] * 6, "words": ""}
says[""] = "A bell!"; L.meet(at(), G, "given", {"name": "x", "kind": "sound", "report": plate.told(r), "file": None, "text": "what is this?", "measured": r, "video": False})
assert L.lang == "en" and "Bell" in I.talk[-1]["message"] and not re.search("[А-Яа-яЁё]", I.talk[-1]["message"]), I.talk[-1]["message"]
# a break holds for both of them, and so does being forgotten; "да" is understood as the answer to her question
R.limits.of(G)["until"] = 9e99; n = len(I.talk); L.meet(at(), G, "send", "hello, can you hear me?"); assert len(I.talk) == n; R.limits.all.clear()
R.people.met(G); assert (R.home / "profiles/U-K.json").exists() and (I.home / "profiles/U-K.json").exists()
L.meet(at(), G, "send", "forget me"); assert L.lang == "en" and "The Russian Soul" in panel()["text"]
L.meet(at(), G, "send", "да"); assert L.lang == "en" and not (R.home / "profiles/U-K.json").exists() and not (I.home / "profiles/U-K.json").exists(), panel()["text"]
# in quiet moments and at night both think over their day, and what people see stays with the one who is there
seen = []; L.settle = lambda busy: seen.append((L.isk, L.awake)) or True
assert L.settle_both() and [a is b for a, b in seen] == [True, False] and all(b is I for _, b in seen) and L.isk is I
# a character with one self is never switched
L.selves = {"en": I}; assert not L.become("ru") and L.lang == "en"
print("TONGUE OK")
