"""Checks how she remembers what people look like: what is kept without asking, what is not, who is told what. No model needed."""
import standin
import json, math, pathlib, shutil, sys, tempfile
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import character
import album, eyes, looks, mind, people


class Who:
    def __init__(self, name, uid=None, host=False):
        self.name, self.uid, self.host = name, uid, host


# plain words
for t in ("да", "Да!", "ну да, конечно", "можно", "Давай, запоминай", "да, запомни меня", "я не против", "ок)", "ага. а ты любишь драконов?", "да конечно можно", "нет проблем"):
    assert looks.YES.search(t) and not looks.LATER.search(t), t
for t in ("можешь рассказать анекдот?", "давай поиграем", "хорошо выглядит ёлка", "да нет", "да?", "не знаю", "а зачем?", "можно посмотреть альбом?", "нет", "данные", "да не надо"):
    assert not looks.YES.search(t), t
for t in ("нет", "ой, не надо", "да нет", "лучше не стоит", "Нет, спасибо"):
    assert looks.NO.search(t), t
assert not looks.NO.search("не знаю") and looks.LATER.search("давай потом") and looks.LATER.search("не сейчас")
for t in ("забудь, как я выгляжу", "Душа, удали мой облик", "не запоминай мою внешность", "можешь забыть, как я выгляжу"):
    assert looks.FORGET.search(t), t
for t in ("не забудь, как я выгляжу", "ты забыла, как я выгляжу?", "ты не помнишь, как я выгляжу?", "забудь про ёлку"):
    assert not looks.FORGET.search(t), t
assert looks.REMEMBER.search("запомни, как я выгляжу") and looks.REMEMBER.search("не забудь, как я выгляжу") and not looks.REMEMBER.search("ты помнишь, как я выгляжу?")

# left and right, near and far
v = lambda x, y, z: {"x": x, "y": y, "z": z}
turned = lambda deg: {"x": 0, "y": math.sin(math.radians(deg / 2)), "z": 0, "w": math.cos(math.radians(deg / 2))}
assert eyes.across(v(1, 0, 3), v(0, 0, 0), turned(0))[0] > 0 > eyes.across(v(-1, 0, 3), v(0, 0, 0), turned(0))[0] and eyes.across(v(0, 0, -1), v(0, 0, 0), turned(0)) is None
assert eyes.across(v(3, 0, -1), v(0, 0, 0), turned(90))[0] > 0  # looking along x, the right hand is at -z

home = pathlib.Path(tempfile.mkdtemp()); (home / "album").mkdir()
for f in ("soul.md", "config.json"): shutil.copy(character.source(f), home)
seen, reply = [], ["Привет"]
def fake(cfg, system, messages, exact=False, trace=None): seen.append((system, messages)); yield reply[0]
mind.MINDS["ollama"] = mind.MINDS["claude"] = fake
looks.random.random = lambda: 0
i = mind.Soul("ollama", home); L = i.looks
H, R, M = Who("ValkaTR", None, True), Who("Rava", "U-R"), Who("Mila", "U-M")
person = lambda w: {"name": w.name, "id": w.uid or "U-V", "host": w.host}
def shot(name, *who, alone=None):
    (home / "album" / name).write_bytes(b"jpeg")
    return {"file": str(home / "album" / name), "people": [person(w) for w in who], "alone": len(who) == 1 if alone is None else alone, "others": [], "me": False, "shower": False, "selfie": False}
def say(who, text, answer="Привет", s=None):
    reply[0] = answer
    "".join(i.say(f"[x] {text}", who, **({"picture": "QUJD", "shot": s} if s else {})))
    return seen[-1][0].partition("## Кто как выглядит")[2]
KEEP = "Разрешения не спрашивай"
for w in (H, R, M): assert say(w, "привет") == ""

# nobody in the picture: nothing. Themselves, alone: kept at once, and she says so the first time only
assert KEEP not in (c := say(R, "смотри", s=shot("tree.jpg"))) and "Не спрашивай" in c and "ok" not in L.of("U-R")
assert KEEP in say(R, "это я", "Красиво!", shot("r1.jpg", R)) and L.of("U-R")["ok"] is True and L.waiting(home / "album") == ("U-R", "r1.jpg")
assert KEEP not in say(R, "и ещё я", s=shot("r1.jpg", R)) and "разрешение" not in say(R, "да, конечно")

# a quiet moment
n = len(seen); reply[0] = "Облик: новый\nПриметы: Зелёный дракон с золотыми рогами и круглыми очками.\nСпросить: Это очки или визор?"
name, look = i.remember_look(); assert name == "Rava" and look["seen"] == 1 and seen[-1][1][0]["images"] and len(seen) == n + 1 and i.remember_look() is None
c = say(R, "как дела?"); assert "Зелёный дракон" in c and "очки или визор" in c
assert "очки или визор" not in say(R, "ну и?")  # once
i.people.pending.clear(); i.people.heard(R, "это визор", "Ух ты"); i.people.learn(lambda s, t: "вид: Это визор, а не очки."); assert L.of("U-R")["known"][0]["said"] == ["Это визор, а не очки"]
i.people.heard(M, "я кошка", "Ух ты"); i.people.learn(lambda s, t: "вид: Она кошка"); assert L.of("U-M")["told"] == ["Она кошка"] and L.line("U-M") == "" and "«Она кошка»" in L.question("U-M")  # she has no picture of her yet

# who is who in a group; a suggestion instead of a question; the absent only as "похоже"
c = say(M, "мы вместе", s=shot("both.jpg", M, R)); assert "слева направо: Mila, твой собеседник; Rava (по твоей памяти: Зелёный дракон" in c and KEEP not in c and "где он один" in c and "Знакомые" not in c
assert "где он один" not in say(M, "и ещё", s=shot("both.jpg", M, R))
c = say(M, "плакат", s=shot("tree.jpg")); assert "- Rava: Зелёный дракон" in c and "похоже на" in c
assert "визор" in say(M, "а как выглядит рава? то есть Rava") and "дракон" not in say(M, "какая погода?")
e = {"at": "x", "world": "Мир", "by": "Mila", "message": "мы", "in_frame": [], "people": [person(M), {"name": "Soul (AI)", "id": "me", "host": False}, person(R)]}
assert "слева направо: Mila; ты сама; Rava (по твоей памяти: Зелёный дракон" in album.about(e, "она", i.look_of)

# the same look again, and another one
say(R, "опять я", s=shot("r2.jpg", R)); reply[0] = "Облик: 1\nПриметы: Зелёный дракон в шляпе.\nСпросить: Новая шляпа?"; _, look = i.remember_look()
assert look["seen"] == 2 and look["said"] and "шляпе" in look["text"] and len(L.of("U-R")["known"]) == 1
for k in range(5):
    say(R, "я", s=shot(f"n{k}.jpg", R)); reply[0] = f"Облик: новый\nПриметы: Робот {k}.\nСпросить: нет"; i.remember_look()
assert len(L.of("U-R")["known"]) == looks.MOST

# shown by another: it waits until they show themselves
c = say(R, "это Мила", "Ух ты", shot("m.jpg", M)); assert KEEP not in c and L.of("U-M")["photo"] == "m.jpg" and L.waiting(home / "album") is None and "ok" not in L.of("U-M")
assert KEEP in say(M, "вот и я", s=shot("m1.jpg", M)) and L.pending(L.of("U-M")) == ["m.jpg", "m1.jpg"] and L.waiting(home / "album") == ("U-M", "m.jpg")
# a no holds until they say otherwise
assert "стёрто" in say(M, "не запоминай, как я выгляжу") and L.of("U-M")["ok"] is False and L.pending(L.of("U-M")) == []
assert KEEP not in say(M, "я", s=shot("m2.jpg", M)) and "photo" not in L.of("U-M") and "где он один" not in say(M, "мы", s=shot("both.jpg", M, R))
assert "разрешение" in say(M, "ладно, запомни, как я выгляжу") and "попроси прислать" in seen[-1][0]
# the words say who it is: also afterwards, and also on a ready picture; and that it is somebody else
given = lambda n: {**shot(n), "given": "x", "alone": False}
say(M, "гляди", s=given("g.jpg")); assert L.pending(L.of("U-M")) == []; say(M, "хееей, это же я"); assert L.pending(L.of("U-M")) == ["g.jpg"]
say(M, "нет, это не я"); assert L.pending(L.of("U-M")) == []
say(M, "я", s=shot("m3.jpg", M)); assert L.pending(L.of("U-M")) == ["m3.jpg"]; say(M, "ой, это не я, это мой брат"); assert L.pending(L.of("U-M")) == []
say(M, "гляди", s=given("g2.jpg")); [say(M, "ага") for _ in range(4)]; say(M, "это я"); assert L.pending(L.of("U-M")) == []  # too late: she cannot know what is meant

# secrets: nothing kept; and a picture that becomes one takes its look along
assert KEEP not in say(H, "по секрету, это я", s=shot("s.jpg", H)) and "photo" not in L.of("host")
say(H, "это не секрет"); assert KEEP in say(H, "вот я", s=shot("h.jpg", H)); reply[0] = "Облик: новый\nПриметы: Рыжий лис.\nСпросить: нет"; i.remember_look()
assert L.line("host") == "Рыжий лис."; L.hide("h.jpg"); assert L.line("host") == ""

# taken back
c = say(R, "забудь, как я выгляжу"); assert "стёрто" in c and L.of("U-R") == {"known": [], "ok": False} and L.everyone() == []

# what somebody said they are counts more than what a picture seems to show, and needs no permission: they said it openly
d = i.people.load("U-R"); d["species"] = ["дегу", "сергал"]; i.people.save("U-R", d); assert "Rava: по виду дегу / сергал, с его слов" in say(M, "а Rava какой?") and "дегу" not in say(M, "привет")
assert i.look_of({"id": "U-R", "host": False, "name": "Rava"}) == " (по виду дегу / сергал, с его слов)" and "дегу / сергал. Верь этому" in L.question("U-R") and "Вид" not in L.question("U-M")

# never to the cloud
L.change("U-M", known=[{"text": "Белая кошка", "said": [], "photo": "x", "since": "x", "last": "x", "seen": 1}]); assert "кошка" in say(M, "привет"); i.use("claude"); assert say(M, "привет") == "" and i.remember_look() is None
print("LOOKS OK")
