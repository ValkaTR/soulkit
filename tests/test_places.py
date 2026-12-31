"""Places she has been shown: what sounds like one, what is written down, where things are for somebody, secrets, and a size that was left over from being carried. No Resonite, no model."""
import standin
import json, math, pathlib, sys, tempfile, types
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import album, character, features, growth, live, papers, places, tongue, wakes

E = tongue.family("en").places
for t in ("ты сейчас у ёлки", "Ты у ёлки", "мы сейчас на мосту", "это место называется пляж", "запомни: тут стоит генератор", "я сейчас возле фонтана", "забудь это место", "ты стоишь в ангаре"): assert places.told(t), t
for t in ("ты у ёлки?", "как дела?", "где ёлка?", "я в порядке", "ты умница", "расскажи про ёлку", "мне нравится место"): assert not places.told(t), t
for t in ("you are by the tree now", "this place is called the beach", "we're near the fountain", "forget this place", "remember this place: the generator"): assert E.told(t), t
for t in ("how are you?", "are you by the tree?", "you are cute"): assert not E.told(t), t
for t in ("где генератор?", "далеко до ёлки?", "как пройти к фонтану?", "какие места ты знаешь?", "где мы?"): assert places.wanted(t), t
for t in ("А ты знаешь, где можно достать подобные инструкции или модули? Или кто может их создать?", "Знаешь, где можно достать инструкции или модули, которые бы научили тебя готовить?", "А ты можешь предположить, где можно было бы их достать?"): assert not places.wanted(t) and not places.seeks(t), t
assert places.wanted("где взять шапку и где ёлка?") and not E.wanted("where can I get the instructions?") and E.wanted("where did he get to?")
assert not places.wanted("привет") and E.wanted("where is the tree?") and not E.wanted("hello")

# directions, as in Resonite: x to the right of somebody who looks along z
v = lambda x, y, z: {"x": x, "y": y, "z": z}; turn = lambda a: {"x": 0, "y": math.sin(math.radians(a) / 2), "z": 0, "w": math.cos(math.radians(a) / 2)}
for a in (0, 45, 90, 179, -90): assert abs(places.yaw(turn(a)) - a) < 1e-6
o = v(0, 0, 0)
for to, want in ((v(0, 0, 9), "прямо впереди"), (v(9, 0, 0), "справа"), (v(-9, 0, 0), "слева"), (v(0, 0, -9), "прямо за спиной"), (v(-9, 0, -9), "сзади слева")): assert places.side(o, 0, to) == want
assert places.side(o, 90, v(9, 0, 0)) == "прямо впереди" and places.side(o, 90, v(0, 0, 9)) == "слева" and places.metres(2) == "совсем рядом" and places.metres(33) == "35 м" and places.metres(12.4) == "12 м"

home = pathlib.Path(tempfile.mkdtemp()); P = places.Places(home); K, M = ("U-Kot", "Kotofey"), ("U-Mila", "Mila")
def form(do="запомнить", place="нет", phrase="нет", who="ты", about="нет", large="нет"): return lambda s, t: f"Дело: {do}\nМесто: {place}\nФраза: {phrase}\nКто: {who}\nОписание: {about}\nБольшое: {large}"
def tell(text, me=o, them=v(1, 0, 0), who=K, world="Дом", secret=False, alone=False, **f): return P.request(form(**f), text, who, world, me, them, secret, alone)
assert "записала место «ёлка»" in tell("ты сейчас у ёлки, она горит огнями", place="ёлка", phrase="у ёлки", about="горит огнями") and P.file.stat().st_mode & 0o77 == 0
x = P.load()[0]; assert (x["x"], x["z"], x["phrase"], x["wide"], x["by"]["name"], x["world"]) == (0, 0, "у ёлки", False, "Kotofey", "Дом")
tell("я сейчас у фонтана", them=v(30, 0, 0), who=M, place="фонтан", phrase="у фонтана", who_="") if False else P.request(form(place="фонтан", phrase="у фонтана", who="я"), "я сейчас у фонтана", M, "Дом", o, v(30, 0, 0)); assert P.load()[1]["x"] == 30
tell("это ангар", me=v(0, 0, -50), place="ангар", phrase="в ангаре", large="да"); assert P.load()[2]["wide"]
# speech puts a question mark where none was meant: she asks back, and a yes means the words and the place of before
Q = places.Places(pathlib.Path(tempfile.mkdtemp())); asked = []
def reads(system, t): asked.append(t); return form(place="зеркало", phrase="у зеркала")(system, t) if "зеркала" in t else form(do="запомнить" if "запомни" in t.casefold() else "нет")(system, t)
say = lambda text, me=o, who=K, now=1000: Q.shown(reads, text, who, "Дом", me, me, now=now)
mirror = "Ты сейчас находишься у зеркала на Старом острове возле 2 палаток?"
assert "«зеркало»" in say(mirror) and not Q.load() and "записала" in say("Ты запомнил это место?", me=v(50, 0, 0), now=1050) and Q.load()[0]["place"] == "зеркало" and Q.load()[0]["x"] == 0
Q.save([]); say(mirror); assert "записала" in say("Да, запомни", now=1030); Q.save([]); say(mirror); assert "записала" in say("Запомни это место.", now=1030)
Q.save([]); say(mirror); assert say("да", who=M) == "" and not Q.load(); say(mirror); assert say("да", now=2000) == "" and not Q.load(); say(mirror); say("как дела?"); assert say("да") == "" and not Q.load()
assert "как назвать" in say("Запомни это место") and not Q.load() and say("ты сейчас на меня обиделась?") == "" and Q.doubt is None and "как назвать" in say("Ты запомнил это место?")
assert "записала" in say("Ты сейчас у зеркала.") and say(mirror) == say("Ты запомнил это место?") == "", "she is at that place and knows it: this is a question"
assert E.KEEP.search("did you remember this place?") and E.KEEP.search("remember this place") and E.YES.search("yes, please")
# what was not said, or is no place, is not written
assert tell("ты у меня умница", do="нет") == tell("ты у меня на пути", place="путь", phrase="у меня на пути") == "" and tell("ты сейчас у речки", place="водопад") == "" and tell("ты сейчас у речки", me=None, them=None, place="речка") == "" and len(P.load()) == 3

# where she is, and where things are for the one who asks
card = lambda t, me=o, them=None, look=None, world="Дом", **k: P.card(t, world, me, them, look, **k)
assert card("привет", v(1, 0, 1)) .startswith("Ты сейчас у ёлки (горит огнями).") and card("привет", v(9, 0, 9)) == "" and "в ангаре" in card("привет", v(0, 0, -60)) and card("привет", world="Другой") == ""
assert "перенесли" not in places.Places(home).card("привет", "Дом", o); assert "перенесли" in card("привет", v(29, 0, 0)) and "перенесли" not in card("привет", v(29, 0, 0))
c = card("где фонтан?", v(9, 0, 9), o, 0); assert "«фонтан»: 30 м, справа" in c and "ангар" not in c and "Ближе всего «ёлка»" in c, c
c = card("какие места ты знаешь?", v(9, 0, 9), o, 0); assert all(n in c for n in ("ёлка", "фонтан", "ангар")) and "50 м, прямо за спиной" in c and "собеседник сейчас там" in c
assert "не выдумывай, где оно" in card("где библиотека?") and "никто не показал" in card("какие места ты знаешь?", world="Другой") and "ёлка" in card("далеко огнями горящая?", v(9, 0, 9), v(9, 0, 9))

# «где мой друг?»: everybody else as the one who asks sees them; a name as speech writes it, whole and never by a part; the other part of a world
def soul(name, pos, part="", away=False, *names): return {"name": name, "names": {name, *names}, "pos": pos, "away": away, "part": lambda: part}
crowd = [soul("NotSoWiseCrow", v(30, 0, 1)), soul("demonlisa", v(0, -9, 20), "Garnet hub"), soul("Mila", None), soul("Pavlik", v(-9, 0, 0), away=True)]
seek = lambda t, look=0, eye=o, who=crowd: P.people(t, who, "Дом", eye, look)
c = seek("где Нот со вайз кроу?"); assert "NotSoWiseCrow: 30 м, справа, на востоке, у фонтана" in c and "demonlisa" not in c and "не связывай" not in c, c
c = seek("я потерял демонлису"); assert "demonlisa: в другой части мира, «Garnet hub»" in c and "20 м" not in c and "Pavlik" not in c, c
assert "demonlisa: 20 м, прямо впереди, на севере, ниже" in seek("где демонлиса?", who=[soul("demonlisa", v(0, -9, 20))])
c = seek("где демонлиса?", who=[{**soul("demonlisa", v(0, 4, 5)), "air": lambda: 4.4}]); assert "висит в воздухе, до земли 4 м" in c and "выше" in c, c
assert "висит в воздухе, до" not in seek("где демонлиса?", who=[{**soul("demonlisa", v(0, 0, 5)), "air": lambda: .3}])
import teleport
sky = lambda foot, *ground: lambda tool, **a: {"global": {"position": v(0, foot, 0)}} if tool == "get_slot_transform" else {"hits": [{"point": {"y": y}, "normal": {"y": n}, "path": p} for y, n, p in ground]}
one = {"rootSlot": {"$ref": "ID1"}, "headPosition": v(0, 6, 0)}
assert teleport.aloft(sky(5, (4.9, 1, "Root/User Kot/Tail"), (.5, 1, "Root/Floor"), (0, 1, "Root/Cellar")), one) == 4.5 and teleport.aloft(sky(5), one) == 0 and teleport.aloft(sky(0, (.01, .97, "Root/Floor")), one) == 0
c = seek("где мой друг?"); assert all(n in c for n in ("NotSoWiseCrow", "demonlisa", "Pavlik: 9 м, слева, на западе", "отошёл от шлема")) and "Mila" not in c and "не связывай" in c, c
assert all(n in seek("где Антон?") for n in ("demonlisa", "Pavlik", "не связывай")) and "впереди" not in seek("где мой друг?", None)
for t in ("где фонтан?", "где мы?", "какие места ты знаешь?", "привет", "найди мем про кота", "демонлиса хороший"): assert seek(t) == "", t
assert seek("где мой друг?", who=[]) == seek("где мой друг?", eye=None) == "" and "Спрашивают о другом" not in card("где мой друг?", folk=True)
c = E.Places(pathlib.Path(tempfile.mkdtemp())).people("I lost my friend, where is he?", crowd, "Home", o, 0); c += E.Places(pathlib.Path(tempfile.mkdtemp())).people("where is demonlisa?", crowd, "Home", o, 0); assert "30 m, to the right, to the east" in c and "Garnet hub" in c and "Do not change" in c and not tongue.RUSSIAN.search(c), c
# as a compass says it, in numbers, and where north is: Z grows to the north, X to the east
for to, want in ((v(0, 0, 9), "на севере"), (v(9, 0, 9), "на северо-востоке"), (v(9, 0, 0), "на востоке"), (v(0, 5, -9), "на юге"), (v(-9, 0, 0), "на западе"), (v(-9, 0, 9), "на северо-западе")): assert places.point(o, to) == want
assert places.xyz(v(0, 20, -.04)) == "X = 0; Y = 20; Z = 0" and places.xyz(v(-3.25, 1.26, 100)) == "X = -3.2; Y = 1.3; Z = 100"
c = seek("какие координаты у демонлисы?", who=[soul("demonlisa", v(0, 0, 20)), crowd[0]]); assert "20 м, прямо впереди, на севере, точно на X = 0; Y = 0; Z = 20" in c and "Crow" not in c and P.aimed == 20, c
assert "на севере" in seek("где демонлиса?", None, who=[soul("demonlisa", v(0, 0, 20))]) and "X =" not in seek("где демонлиса?") and seek("какие у меня координаты?") == seek("где север?") == "" and P.aimed == 0
c = card("где фонтан?", v(9, 0, 9), o, 0); assert "30 м, справа, на востоке" in c and P.aimed == 30 and "точно на X = 30; Y = 0; Z = 0" in card("координаты фонтана", o, o, 0)
P.aimed = 0; card("фонтан красивый", v(9, 0, 9), o, 0); assert P.aimed == 0, "only spoken of, not looked for"
b = places.bearings; c = b("какие у меня координаты?", v(1, 2, 3), v(4, 5, 6), 0); assert "собеседник сейчас на X = 4; Y = 5; Z = 6" in c and "ты сейчас на X = 1; Y = 2; Z = 3" in c and "север" not in c
c = b("где север?", o, o, 90); assert "север слева, восток прямо впереди, юг справа, запад прямо за спиной" in c and "X =" not in c, c
for t in ("привет", "где Мила?", "я живу на севере", "какие координаты у этого фото?", "координаты города Тарту", "сотри gps-координаты"): assert b(t, o, o, 0) == "", t
c = E.bearings("where is north, and what are my coordinates?", o, v(1, 0, 0), 180); assert "north is right behind" in c.replace("straight behind", "right behind") and "X = 1; Y = 0; Z = 0" in c and not tongue.RUSSIAN.search(c), c
import teleport
tree = {"root": ("Root", 1, None), "zone": ("WorldZone", 1, "root"), "a": ("Old Island", 1, "zone"), "b": ("<b>Garnet hub</b>", 0, "zone"), "u1": ("User", 1, "a"), "u2": ("User", 1, "b"), "u3": ("User", 1, "b"), "car": ("Car", 1, "a"), "u4": ("User", 1, "car")}
def slots(tool, id, depth): return {"name": tree[id][0], "active": bool(tree[id][1]), "parent": tree[id][2]}
assert teleport.apart(slots, "u1", "u2") == "Garnet hub" and teleport.apart(slots, "u2", "u1") == "Old Island" and teleport.apart(slots, "u2", "u3") == teleport.apart(slots, "u1", "u4") == ""

# his own phrases as he says them, the words of people as they were
keep = character.me; character.me = types.SimpleNamespace(gender=lambda t: t.replace('была', 'был')); c = places.Places(home); c.last = None; c = c.card('привет', 'Дом', v(29, 0, 0)); assert 'ты был не' in c; character.me = keep
# told again: the same spot stays, another one moves it
assert "уже знала" in tell("ты сейчас у ёлки, под ней подарки", me=v(2, 0, 0), place="ёлка", about="под ней подарки") and P.load()[0]["x"] == 0 and "подарки" in P.load()[0]["about"] and "огнями" in P.load()[0]["about"]
assert "переписала" in tell("ты сейчас у ёлки", me=v(80, 0, 0), place="ёлка") and next(x for x in P.load() if x["place"] == "ёлка")["was"][0]["x"] == 0 and len(P.load()) == 3
# a secret one: for that person alone; and who talks in private is not given away
tell("по секрету: ты сейчас у тайника", me=v(0, 0, 99), secret=True, place="тайник", phrase="у тайника")
assert "тайник" not in card("какие места ты знаешь?") and "тайник" not in card("какие места ты знаешь?", key="U-Mila", alone=True) and "тайник" not in card("какие места ты знаешь?", key="U-Kot") and "тайник" in card("какие места ты знаешь?", key="U-Kot", alone=True)
assert P.where(v(80, 0, 0), [], "Дом") == "у ёлки" and P.where(v(80, 0, 0), [v(81, 0, 0)], "Дом", o, o) == "" and P.where(v(80, 0, 0), [v(81, 0, 0)], "Дом", v(82, 0, 0), o) == "у ёлки" and P.where(v(0, 0, 99), [], "Дом") == ""
P.hide("фонтан", "Дом"); assert "фонтан" not in card("какие места ты знаешь?"); P.hide("фонтан", "Дом", False); assert "фонтан" in card("какие места ты знаешь?")
# another name for the world, forgetting a place, a person, a talk; a mistake by hand
P.renamed("Дом", "Наш дом"); assert len(P.known("Наш дом")) == 3; P.renamed("Наш дом", "Дом")
assert "стёрла место «ангар»" in tell("забудь место ангар", place="ангар") and "ангар" not in P.file.read_text() and "не знаешь" in tell("забудь место лес", me=v(500, 0, 0), place="лес")
P.unname("U-Kot"); assert "Kotofey" not in P.file.read_text() and "тайник" not in P.file.read_text() and "ёлка" in P.file.read_text()
P.undo(); assert P.load() == []; P.file.write_text("[{"); assert P.load() == [] and tell("ты у ёлки", place="ёлка") == "" and P.file.read_text() == "[{"

# in English without a Russian word
p2 = E.Places(pathlib.Path(tempfile.mkdtemp())); seen = []
a = "Do: remember\nPlace: Christmas tree\nPhrase: by the Christmas tree\nWho: you\nAbout: none\nLarge: no"
out = p2.request(lambda s, t: seen.append(s + t) or a, "you are by the Christmas tree now", K, "Home", o, v(1, 0, 0)); out += p2.card("where is the tree?", "Home", v(9, 0, 0), v(0, 0, -9), 0) + p2.card("what places do you know?", "Home", o, o, 0) + p2.card("which places do you know?", "X", o)
assert "9 m, straight ahead" in out and "by the Christmas tree" in out and not tongue.RUSSIAN.search(out + seen[0]), out
assert "places" in features.ALL and "places" in wakes.called("где ёлка?") and papers.head({"place": "ёлка", "phrase": "у ёлки", "about": "горит"}) == "ёлка: горит"
assert "Coffee, у ёлки" in album.about({"at": "x", "world": "Coffee", "spot": "у ёлки", "by": "K", "message": "", "in_frame": []})

# a size left over from somebody's hand is put right, one of his own is not
class W:
    size, parent, lost = .46305895, "Users", False
    def call(self, tool, **a):
        if tool == "get_slot_transform": return {"local": {"scale": v(self.size, self.size, self.size), "position": o}}
        if tool == "get_slot": return {"name": self.parent, "parent": "x", "components": []}
        self.size = a["ops"][0]["args"]["scale"]["x"]
w = W(); g = growth.Growth(w, {}, types.SimpleNamespace(id="B", user=True)); assert w.size == 1 and g.now == 100
w.size = .5; g = growth.Growth(w, {}, types.SimpleNamespace(id="B", user=True)); assert w.size == .5 and g.now == 50 and not g.mend()
w.size = .46305895; w.parent = "Holder"; assert not g.mend() and w.size < .47; w.parent = "Users"; assert g.mend() and w.size == .5
print("PLACES OK")
