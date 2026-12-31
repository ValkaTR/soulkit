"""Checks without a model and without Resonite what she shows in the world: the right thing for the words, never a secret, and that it goes away again. In both languages."""
import standin
import json, pathlib, shutil, struct, sys, tempfile, time
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import character, live, mind, showing, tongue

E = tongue.family("en")
H, KOT, LIS = live.Who("ValkaTR", None, True), live.Who("Kot", "U-Kot"), live.Who("Lis", "U-Lis")
JPEG = b"\xff\xd8\xff\xe0\x00\x04ab\xff\xc0\x00\x11\x08" + struct.pack(">HH", 768, 1024) + b"\x03" + b"\0" * 9 + b"\xff\xd9"


class World:
    """Slots that can be built, closed and asked for."""
    def __init__(self): self.n, self.slots, self.did, self.fail, self.ready = 0, {}, [], False, True
    def call(self, tool, world=True, **a):
        if self.fail: raise live.Gone("gone")
        self.did.append((tool, a))
        if tool == "ls": return {"children": [{"id": i, "name": s["name"]} for i, s in self.slots.items()]}
        if tool == "bulk_build":
            self.n += 1; top = a["spec"]["slots"][0]; self.slots[f"S{self.n}"] = {**top, "spec": a["spec"]["slots"]}
            return {"ids": {**{c["id"]: f"{c['id']}{self.n}" for s in a["spec"]["slots"] for c in s["components"]}, **{s["id"]: f"{s['id']}{self.n}" for s in a["spec"]["slots"]}, "top": f"S{self.n}"}}
        if tool == "destroy": del self.slots[a["id"]]; return {}
        if tool == "get_slot":
            if a["id"] not in self.slots: raise live.Gone("No element")
            return {}
        if tool == "get_slot_transform": return {"global": {"position": {"x": 0, "y": 0, "z": 0}, "rotation": {"x": 0, "y": 0, "z": 0, "w": 1}, "scale": {"x": 1, "y": 1, "z": 1}}}
        if tool == "import_file": assert pathlib.Path(a["path"]).exists(); return {"url": "local://" + pathlib.Path(a["path"]).name}
        if tool == "reflect_get": return {"value": self.ready}
        return {}
    def seen(self): return [next(c["members"]["Text"] for x in s["spec"] for c in x["components"] if c["id"] == "label_t") for s in self.slots.values()]


def until(what, limit=4):
    end = time.time() + limit
    while not what() and time.time() < end: time.sleep(.02)
    assert what()


def home_of(lang, m):
    home = pathlib.Path(tempfile.mkdtemp())
    for f in ("soul.md", "config.json"): shutil.copy(character.source(f) if lang == "ru" else character.ALL / "soul_en" / f, home)
    i = m.Soul("ollama", home); (home / "sounds").mkdir()
    return i


def picture(i, name, title, message, view, secret=False, who=KOT, **more):
    (i.home / "album").mkdir(exist_ok=True); (i.home / "album" / name).write_bytes(JPEG)
    i.album.add({"file": name, "others": [], "me": False, "shower": False, "selfie": False}, who, "host" if who.host else who.uid, "Мир", message, "Ой", secret)
    i.album.change({name: {"view": view, "liked": "Да", "title": title, **more}})


def sound(i, file, name, kind="music", who=KOT, **more):
    (i.home / "sounds" / file).write_bytes(b"x")
    with (i.home / "sounds/sounds.jsonl").open("a") as f:
        f.write(json.dumps({"time": "2026-12-27T10:00:00", "file": file, "who": who.name, "id": who.uid, "host": who.host, "name": name, "kind": kind, "report": "длина 3 с", "measured": {"seconds": .3}, **more}, ensure_ascii=False) + "\n")


# the header of a JPEG
f = pathlib.Path(tempfile.mkdtemp()) / "a.jpg"; f.write_bytes(JPEG); assert showing.measure(f) == (1024, 768)
# people see the original if there is one, and her own copy if it cannot be opened
to, real = f.parent / "full.jpg", showing.subprocess.run; assert showing.Gallery.full(f, to) == f
(f.parent / "originals").mkdir(); (f.parent / "originals/a.png").write_bytes(b"big"); ran = []
showing.subprocess.run = lambda cmd, **k: (ran.append(cmd), to.write_bytes(JPEG))
assert showing.Gallery.full(f, to) == to and ran[0][2:] == [str(f.parent / "originals/a.png"), str(to), "full"]
showing.subprocess.run = lambda cmd, **k: 1 / 0 if not cmd else (_ for _ in ()).throw(showing.subprocess.CalledProcessError(1, cmd)); assert showing.Gallery.full(f, to) == f
showing.subprocess.run = real; shutil.rmtree(f.parent / "originals")
f.write_bytes(b"\x89PNG")
try: showing.measure(f); raise SystemExit("a PNG is no JPEG")
except ValueError: pass

# what is a request, and what is not
for S, yes, no in ((showing, ("покажи снимок с котом", "Душа, можешь показать нам фото ёлки?", "покажи альбом", "ту картинку с флагом покажи", "повесь любимую картинку"), ("я показал тебе картинку", "можно показать тебе фото?", "хочу показать тебе рисунок", "как тебе снимок?", "покажи язык", "сними меня")),
                   (E.showing, ("show us the picture with the cat", "can you show me a photo of the tree?", "show me your album", "hang up your favourite picture"), ("can I show you a picture?", "I will show you a photo", "how do you like this picture?", "the show was nice"))):
    for t in yes: assert S.SHOW.search(t), t
    for t in no: assert not S.SHOW.search(t), t

# her signs, however the stream cuts them
for S, pieces, out in ((showing, ("Вот! [пока", "зать: №5]", " И [включить: 2]", "[убрать]"), "Вот!  И "), (E.showing, ("Here! [sh", "ow: №5]", " And [turn on: 2]", "[take down]"), "Here!  And ")):
    s = S.Signs(); assert "".join([*(s.feed(p) for p in pieces), s.feed("", True)]) == out and s.wishes == [("picture", "№5"), ("sound", "2"), ("away", "")], s.wishes
s = showing.Signs(); assert s.feed("Скобки [вот такие] есть") + s.feed("", True) == "Скобки [вот такие] есть" and not s.wishes

for lang, m, S, T in (
    ("ru", mind, showing, dict(cat="Мышка с котом", catm="ты на коте", catv="На жёлтом фоне мышка и кот.", tree="Ёлка в снегу", treem="наша ёлка", fount="Фонтан ночью", fountm="наш фонтан", ship="Корабль", shipm="по секрету: мой корабль", drag="Дракон", song="Песня_моря", talk="речь", rec="запись",
        ask_cat="покажи снимок с котом", ask_tree="покажи фото ёлки", ask_fount="покажи нам фонтан на фото", ask_ship="покажи снимок корабля", ask_drag="покажи снимок дракона", ask_no="покажи снимок крокодила", album="покажи альбом", fave="покажи любимую картинку", more="а покажи ещё", away="убери их", play="включи Песню моря", play_talk="включи запись речь", stop="хватит", camera="включи камеру", tune="сыграй мелодию", secret="секрет", song_name="Песня моря")),
    ("en", E.mind, E.showing, dict(cat="Mouse with a cat", catm="you on the cat", catv="On a yellow wall a mouse and a cat.", tree="Tree in the snow", treem="our tree", fount="Fountain at night", fountm="our fountain", ship="Ship", shipm="it's a secret: my ship", drag="Dragon", song="Song_of_the_sea", talk="speech", rec="rec",
        ask_cat="show us the picture with the cat", ask_tree="can you show me a photo of the tree?", ask_fount="show us the fountain on a photo", ask_ship="show me the picture of the ship", ask_drag="show me the picture of the dragon", ask_no="show me the picture of the crocodile", album="show me your album", fave="show me your favourite picture", more="show me another", away="take them down", play="play the sea song", play_talk="play the recording speech", stop="stop", camera="turn on the camera", tune="play a melody", secret="secret", song_name="Song of the sea"))):
    i, w = home_of(lang, m), World(); w.slots["old"] = {"name": f"{S.character.me.latin} Picture"}; w.slots["cup"] = {"name": "Cup"}
    G = S.Gallery(w, ("side", True), lambda: i); assert list(w.slots) == ["cup"]; del w.slots["cup"]  # only her own leftovers go
    picture(i, "1.jpg", T["cat"], T["catm"], T["catv"], fave="Да"); picture(i, "2.jpg", T["tree"], T["treem"], "Снег."); picture(i, "3.jpg", T["fount"], T["fountm"], "Лёд."); picture(i, "4.jpg", T["ship"], T["shipm"], "Море.", True); picture(i, "5.jpg", T["drag"], "x", "Огонь.", private=True)
    ask = lambda t, who=KOT, alone=False, tune=False: G.asked(t, who, alone, tune)
    files = lambda r: [e["file"] for e in r[1]]
    for t, want in (("ask_cat", ["1.jpg"]), ("ask_tree", ["2.jpg"]), ("ask_fount", ["3.jpg"]), ("fave", ["1.jpg"]), ("album", ["3.jpg", "2.jpg", "1.jpg"])):
        r = ask(T[t]); assert r[0] == "picture" and files(r) == want, (t, r)
    # a secret, or what touched one, is not shown to anybody. Only its owner is told why, and only alone
    for t in ("ask_ship", "ask_drag", "ask_no"):
        for who, alone in ((LIS, False), (LIS, True), (KOT, False)):
            r = ask(T[t], who, alone); assert r[0] == "nothing" and not r[1] and T["secret"] not in r[2] and T["ship"] not in r[2], (t, r)
    assert T["secret"] in ask(T["ask_ship"], KOT, True)[2] and T["secret"] not in ask(T["ask_no"], KOT, True)[2]
    assert G.meant([("picture", "№4"), ("picture", "№5"), ("picture", "№2"), ("picture", "№99"), ("picture", T["cat"])], KOT) [0] == [e for n in (1, 0) for e in [G.pictures()[n]]]
    # in the world: at most three, one of each, and gone when closed
    G.show(ask(T["album"])[1]); until(lambda: len(w.slots) == 3)
    size = next(c["members"]["Size"] for x in w.slots["S1"]["spec"] for c in x["components"] if c["id"] == "quad"); assert abs(size["x"] - .6) < 1e-6 and abs(size["y"] - .45) < 1e-6
    assert all(s["persistent"] is False for s in w.slots.values()) and len({tuple(s["position"].values()) for s in w.slots.values()}) == 3 and set(w.seen()) == {T["cat"], T["tree"], T["fount"]} and T["cat"] in G.note("", KOT)
    G.show(ask(T["ask_cat"])[1]); until(lambda: G.pieces[-1]["title"] == T["cat"] and len(w.slots) == 3 and "S4" in w.slots)
    del w.slots[G.pieces[0]["id"]]; closed = G.pieces[0]["file"]; r = ask(T["more"]); assert len(G.pieces) == 2 and files(r) == [closed]  # somebody closed one
    # it turns out to be a secret: it comes down
    i.talk = [{"who": KOT, "key": "U-Kot", "message": "[x] a", "answer": "b", "file": "1.jpg", "secret": False, "private": True}]; G.learn(); assert T["cat"] not in w.seen() and "1.jpg" not in [e["file"] for e in G.pictures()]
    i.talk[0]["private"] = False; G.learn(); assert "1.jpg" in [e["file"] for e in G.pictures()]  # and after all not
    assert ask(T["away"])[0] == "away"; G.away(); assert not w.slots and ask(T["away"]) is None and ask(T["more"]) is None
    # sounds: unmarked ones and secrets are silent, a voice is only for the one who gave it
    sound(i, "a.ogg", T["song"]); assert ask(T["play"]) is None
    i.talk = [{"who": KOT, "key": "U-Kot", "message": f"[x] (give {T['song']} (a)) wow", "answer": "b", "sound": "a.ogg", "secret": False, "private": False}, {"who": KOT, "key": "U-Kot", "message": "[y] from the harbour", "answer": "b", "secret": False, "private": False}]
    G.learn(); e = G.sounds().entries()[0]; assert e["message"] == "wow" and e["after"] == "from the harbour" and e["secret"] is False and e["title"] == T["song_name"], e
    r = ask(T["play"], LIS); assert r[0] == "sound" and files(r) == ["a.ogg"] and ask(T["camera"]) is None and ask(T["tune"], tune=True) is None and "harbour" in G.note(T["play"], LIS)
    sound(i, "b.ogg", T["talk"], "speech", secret=False); assert files(ask(T["play_talk"], KOT)) == ["b.ogg"] and "b.ogg" not in [e["file"] for e in G.sounds().open(LIS)] and T["talk"] not in G.note(T["play"], LIS)
    i.talk[0]["private"] = True; G.learn(); e = G.sounds().entries()[0]; assert e["secret"] and not e["message"] and not e["after"] and "a.ogg" not in [e["file"] for e in G.sounds().open(KOT)]
    i.talk[0]["private"] = False; G.learn()
    with (i.home / "sounds/sounds.jsonl").open("a") as f: f.write("broken\n")
    G.sounds().note({"a.ogg": {"after": "z"}}); assert (i.home / "sounds/sounds.jsonl").read_text().endswith("broken\n"); (i.home / "sounds/sounds.jsonl").write_text((i.home / "sounds/sounds.jsonl").read_text().replace("broken\n", ""))
    # one at a time, only after she has spoken, and the shell goes when it is over
    G.after = lambda: time.sleep(.15); w.did.clear(); G.play(G.sounds().open(KOT)[0]); assert not w.slots; until(lambda: w.slots and G.ids()); assert "♪ " + T["song_name"] in w.seen() and G.ids()
    until(lambda: any(a.get("method") == "Play" for _, a in w.did)); assert ask(T["stop"])[0] == "quiet"; G.hush(); assert not w.slots and not G.ids()
    G.play(G.sounds().open(KOT)[0]); until(lambda: w.slots); until(lambda: not w.slots); assert G.sound is None
    G.play(G.sounds().open(KOT)[0]); G.hush(); time.sleep(.3); assert not w.slots  # stopped before it began
    # another mind in the cloud learns nothing of the album
    i.mind = "claude"; assert T["cat"] not in ask(T["ask_cat"])[2] and G.note(T["play"], KOT) == ""; i.mind = "ollama"
    w.fail = True; G.show(G.pictures()); G.play(G.sounds().open(KOT)[0]); G.clear(); time.sleep(.3); assert not G.pieces and not G.sound  # she survives a world that is gone
    assert S.fit({"ru": "покажи фото лис", "en": "show me the fox"}[lang], G.pictures()) == [] and S.fit({"ru": "а кот где?", "en": "and the cat?"}[lang], G.pictures())[0]["file"] == "1.jpg"
print("SHOWING OK")

# in her life: the words, the answer, and then the thing itself
# a given picture is found by its artist, carries its facts, and stays away once that artist has asked for it
import facts; facts.BARRED = pathlib.Path(tempfile.mkdtemp()) / "blocked_artists.txt"
i, w = home_of("ru", mind), World(); G = showing.Gallery(w, ("side", True), lambda: i)
picture(i, "1.jpg", "Мышь", "вот", "Мышь."); i.album.change({"1.jpg": {"given": "1587612032.shikaro_cat", "name": "1587612032.shikaro_cat.png", "taken": {"world": "Black Cat"}}})
for t in ("покажи картинку от shikaro", "покажи снимок из Black Cat"): r = G.asked(t, KOT, False, False); assert r[0] == "picture" and len(r[1]) == 1, (t, r)
G.show(r[1]); until(lambda: len(w.slots) == 1); text = next(c["members"]["Text"] for x in w.slots["S1"]["spec"] for c in x["components"] if c["id"] == "under_t"); assert "1587612032.shikaro_cat.png" in text and "2020-04-23" in text and "Black Cat" not in text
facts.BARRED.write_text("shikaro\n"); assert not G.pictures() and G.asked("покажи картинку от shikaro", KOT, False, False)[0] == "nothing"; facts.BARRED.unlink(); G.clear()
i, w = home_of("ru", mind), World(); picture(i, "1.jpg", "Мышка с котом", "ты на коте", "Кот."); picture(i, "2.jpg", "Ёлка", "ёлка", "Снег.")
answer, seen = "", []
def fake(cfg, system, messages, exact=False, trace=None): seen.append(system); yield answer
mind.MINDS["ollama"] = fake
class Box:
    tunes, did = {}, []
    def choose(self, t): return None
    def named(self, t): return False
    def stop(self): self.did.append("stop")
L = live.Life.__new__(live.Life); no = lambda *a, **k: None
L.isk, L.w, L.box, L.mouth, L.hushed = i, w, Box(), None, False
L.gallery = showing.Gallery(w, ("side", True), lambda: L.isk)
L.pages = type("P", (), {"more": no, "about": no, "newest": {}})(); L.bubble = L.turn_to = L.move = L.gesture = L.listens = no; L.alone = L.whisper = lambda who: True
L.round = lambda who: {who.name: (who, ("", ""))}; L.quiet = __import__("threading").RLock()
def say(text, reply):
    global answer
    answer = reply; seen.clear(); return L.answer(__import__("datetime").datetime.now(), KOT, text)
assert say("покажи снимок с котом", "Вот он!")[0] == "Вот он!" and "Мышка с котом" in seen[0]; until(lambda: w.seen() == ["Мышка с котом"])
assert say("красиво! а что ещё есть?", "Ещё есть ёлка. [показать: №2]")[0] == "Ещё есть ёлка." and "висят" in seen[0]; until(lambda: sorted(w.seen()) == ["Ёлка", "Мышка с котом"])
say("хорошо", "Уберу. [убрать]"); assert not w.slots
say("покажи снимок крокодила", "Такого нет."); time.sleep(.1); assert not w.slots and "не нашлось" in seen[0]
L.hushed = True; say("покажи снимок с котом", "Вот."); time.sleep(.1); assert not w.slots; L.hushed = False  # somebody came near and she fell silent
assert "показать: №" in showing.note(True, True) and not showing.note(None, None)
print("SHOWING IN HER LIFE OK")
