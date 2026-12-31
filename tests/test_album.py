"""Checks her album without a model: notes, thoughts, the shelf of favourites, what comes to her mind with whom, and that secret pictures stay secret."""
import standin
import base64, json, pathlib, shutil, sys, tempfile
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import character
import album, mind
from test_people import Who

home = pathlib.Path(tempfile.mkdtemp()); (home / "album").mkdir(); A = album.Album(home / "album")
H, R, M = Who("ValkaTR", None, True), Who("Rava", "U-R"), Who("Mila", "U-M")
key = lambda who: "host" if who.host else who.uid
assert A.entries() == [] and A.recall("альбом", "host", True) == ("", [], [])


def add(who, message, view=None, secret=False, others=(), selfie=False, **more):
    n = len(A.entries()) + 1; f = home / f"album/{n}.jpg"; f.write_bytes(b"jpeg%d" % n)
    A.add({"file": str(f), "others": list(others), "me": False, "shower": selfie, "selfie": selfie}, who, key(who), "Мир", message, "Ого", secret)
    if view: A.change({f.name: {"view": view, "liked": "Мне понравилось.", **more}})
    return f.name


# a line and a note
one = add(H, "это я", others=["Rava"], selfie=True); e = A.entries()[0]
assert e["key"] == "host" and e["in_frame"] == ["Rava"] and e["selfie"] and not e["secret"] and "Rava" in album.about(e) and "селфи" in album.about(e)
n = album.note("**Вид:** Снег и\nдва шатра.\nЗапомнилось: Мне понравился шатёр."); assert n == {"view": "Снег и два шатра.", "liked": "Мне понравился шатёр."}, n
assert album.note("Вид: Снег") == {"view": "Снег", "liked": ""} and album.note("Красиво!") is None and album.note("") is None
two = add(R, "наш маяк"); assert [x["file"] for x in A.unsigned()] == [two, one] and A.unthought() == []
was = A.entries(); A.change({one: n}); now = A.entries(); assert now[0] == {**was[0], **n} and now[1] == was[1] and "n" not in json.loads((home / "album/album.jsonl").read_text().splitlines()[0])
assert (home / "album/album.jsonl").stat().st_mode & 0o777 == 0o600 and [x["file"] for x in A.unthought()] == [one]
A.puzzled |= {("look", two), ("think", one)}; assert A.unsigned() == [] == A.unthought(); A.puzzled.clear()

# thinking: near pictures, the shelf, what she may and may not decide
A.change({two: {"view": "Высокий маяк на берегу, волны и чайки.", "liked": "Мне понравился свет."}})
three = add(M, "мой маяк", "Старый маяк на скале ночью, свет падает на волны.")
four = add(H, "по секрету", "Тайный подвал с картой, рядом маяк и волны.", secret=True)
e = A.entries()[2]; text, near, shelf = A.question(e)
assert "О Mila пиши «она»." in A.question({**e, "by": "Mila"}, "она")[0] and "Тебя самой в кадре нет" in text and "зверушка с надписью" in album.about({**e, "me": True}) and "в кадре" not in album.there({"by": "x"}) and "Soul (AI)" in album.LOOK and "Soul (AI)" in album.THINK and "{" not in album.LOOK + album.THINK  # who is who
assert [x["file"] for x in near] == [two] and shelf == [] and "подвал" not in text and "пусто" in text, text
say = "Название: «Ночной маяк»\nПохоже: №2, оба маяка светят, но этот старше.\nМысль: Интересно, кто зажигает огонь?\nПолка: да\nПочему: Он светит всем."
d = A.decide(e, say, near, shelf); assert d == {three: {"title": "Ночной маяк", "alike": {"file": two, "how": "оба маяка светят, но этот старше."}, "thought": "Интересно, кто зажигает огонь?", "fave": "Он светит всем."}}, d
assert A.decide(e, "Красивый маяк!", near, shelf) is None
assert album.note("Вид: Валка и Валька у ёлки.")["view"] == ("ValkaTR" if character.HOST == "ValkaTR" else "Валка") + " и Валька у ёлки."
assert "alike" not in A.decide(e, say.replace("№2", "№4"), near, shelf)[three] and "alike" not in A.decide(e, say.replace("№2, оба маяка светят, но этот старше.", "нет"), near, shelf)[three]  # only pictures she was given
assert "alike" not in A.decide(e, say.replace("оба маяка светят", "по-настоящему общего нет"), near, shelf)[three]
assert "thought" not in A.decide(e, say.replace("Интересно, кто зажигает огонь?", "Останься со мной навсегда"), near, shelf)[three]
assert "fave" not in A.decide(e, say.replace("да\n", "нет\n"), near, shelf)[three]
A.change(d); full = [add(R, f"вид {k}", f"Пейзаж номер{k}.", title=f"Вид {k}", fave="Дорог мне.") for k in range(4)]
assert len(A.shelf()) == album.SHELF
six = add(M, "ёлка", "Высокая ёлка с красной звездой."); e = A.entries()[-1]; say = say.replace("Ночной маяк", "Красная звезда"); _, near, shelf = A.question(e)
assert "fave" not in A.decide(e, say, near, shelf)[six]  # the shelf is full: nobody leaves, nobody enters
d = A.decide(e, say.replace("Полка: да", "Полка: вместо №6"), near, shelf); assert d[six]["fave"] and d[full[1]] == {"fave": None}, d
assert "fave" not in A.decide(e, say.replace("Полка: да", "Полка: вместо №1"), near, shelf)[six]  # not on the shelf
A.change(d); assert len(A.shelf()) == album.SHELF and full[1] not in [x["file"] for x in A.shelf()] and all("fave" not in x for x in A.entries() if x["file"] == full[1])

# remembering
card, look, hidden = A.recall("а помнишь елку?", "U-R", False); assert "красной звездой" in card and "маяк на скале" not in card and look == [] == hidden, card
card, look, _ = A.recall("сравни эти два маяка", "U-R", True); assert {x["file"] for x in look} == {two, three} and "подвал" not in card, (card, look)
card, look, _ = A.recall("Как спалось?", "U-R", True); assert "вспоминается" not in card and look == []
assert "Он светит всем" in A.recall("какой у тебя любимый снимок?", "U-R", True)[0]
for who, alone in (("host", False), ("U-R", True), (None, True)):  # the secret one: only for its owner, only alone
    card, look, hidden = A.recall("что было в подвале с картой? сравни с маяком", who, alone); assert "подвал" not in card and four not in [x["file"] for x in look] and hidden == []
card, look, hidden = A.recall("что было в подвале с картой?", "host", True); assert "Тайный подвал" in card and "секрет" in card and hidden == ["Тайный подвал с картой, рядом маяк и волны."]

# it turns out to be a secret afterwards
assert A.entries()[2]["alike"]["file"] == two; A.hide(two); x = A.entries()
assert x[1]["secret"] and "alike" not in x[2] and "берегу" not in A.recall("маяк", "host", True)[0] and "берегу" in A.recall("маяк", "U-R", True)[0]
A.hide(three); assert three not in [x["file"] for x in A.shelf()]
old = {k: v for k, v in A.entries()[0].items() if k not in ("n", "secret")}; (home / "album/album.jsonl").write_text(json.dumps(old) + "\n"); assert "шатра" not in A.recall("шатра", "host", False)[0]  # a line that does not say is a secret

# with her mind around it
for f in ("soul.md", "config.json"): shutil.copy(character.source(f), home)
shutil.rmtree(home / "album"); (home / "album").mkdir()
seen, reply = [], ["Да"]
def fake(cfg, system, messages, exact=False, trace=None): seen.append((system, messages)); yield reply[0]
mind.MINDS["ollama"] = mind.MINDS["claude"] = fake
i = mind.Soul("ollama", home); A = i.album; tell = lambda who, t, **k: "".join(i.say(f"[x] {t}", who, **k))
light = add(R, "маяк", "Высокий маяк на берегу."); cave = add(H, "тайник", "Пещера с сундуком.", secret=True)
tell(M, "Привет"); assert "Высокий маяк" not in seen[-1][0] and "images" not in seen[-1][1][-1]
tell(M, "помнишь маяк?"); assert "Высокий маяк" in seen[-1][0] and "images" not in seen[-1][1][-1]
tell(M, "сравни его с маяком", picture="TkVX"); m = seen[-1][1][-1]; assert m["images"] == ["TkVX", base64.b64encode(b"jpeg1").decode()] and "новый снимок, снимок №1" in m["content"] and "приложены" not in i.talk[-1]["message"]
tell(M, "а пещера с сундуком?", alone=True); assert "Пещера с" not in seen[-1][0]
tell(H, "а пещера с сундуком?", alone=True); assert "Пещера с" in seen[-1][0] and i.talk[-1]["private"]
tell(M, "о чём вы говорили?"); assert "сундуком" not in json.dumps([x for x in seen[-1][1][:-1] if "ValkaTR" in str(x)], ensure_ascii=False) and "Пещера с" not in seen[-1][0]
k = len(seen); reply[0] = "Название: Маяк\nПохоже: нет\nМысль: Кто там живёт?\nПолка: нет\nПочему: Просто вид."
d = i.think_over(A.unthought()[0]); assert d == {light: {"title": "Маяк", "thought": "Кто там живёт?"}} and "сундук" not in str(seen[-1]); A.change(d); assert A.unthought() == []
i.use("claude"); k = len(seen); tell(M, "помнишь маяк? сравни"); assert "Высокий маяк" not in str(seen[-1]) and "images" not in str(seen[-1]) and i.think_over({}) is None and len(seen) == k + 1
i.use("ollama"); reply[0] = "Ого"; tell(R, "смотри, мой дом", picture="QQ=="); f = add(R, "мой дом", "Дом с трубой."); i.talk[-1]["file"] = f
tell(R, "только это секрет"); assert A.entries()[-1]["secret"] and "Дом с" not in A.recall("дом с трубой", "U-M", True)[0]
# a picture taken for her other self moves over with its original; "12" is not "1"
other = home / "other"; (other / "originals").mkdir(parents=True)
for f in ("1x.jpg", "originals/1x.png", "originals/1xy.png"): (other / f).write_bytes(b"new")
A.add({"file": str(other / "1x.jpg"), "others": [], "me": False, "shower": False, "selfie": False}, R, "U-R", "Мир", "вот", "Ого", False)
assert (home / "album/1x.jpg").exists() and [p.name for p in album.originals(home / "album/1x.jpg")] == ["1x.png"] and sorted(p.name for p in other.rglob("*.*")) == ["1xy.png"]
A.remove(["1x.jpg"]); assert not (home / "album/1x.jpg").exists() and not album.originals(home / "album/1x.jpg") and "1x.jpg" not in [e["file"] for e in A.entries()]
# where everybody was when it was taken: written down, and told when somebody asks
at = lambda x, z, yaw: {"pos": {"x": x, "y": 1.5, "z": z}, "yaw": yaw}
f = home / "album/map.jpg"; f.write_bytes(b"map"); m = {"camera": {**at(0, 0, 0), "pitch": -20}, "me": at(0, 3, 180), "users": [{"name": "Rava", "id": "U-R", **at(4, 0, 90)}]}
A.add({"file": str(f), "others": [], "me": True, "shower": False, "selfie": False, "map": m}, H, "host", "Мир", "вот тебе водопад", "Ого", False); A.change({f.name: {"view": "Водопад.", "liked": "Вода."}}); assert A.entries()[-1]["map"] == m
t = A.recall("где был снят водопад?", "host", True)[0]; assert "камера (0, 1.5, 0), лицом на север, чуть вниз" in t and "Rava (4, 1.5, 0), лицом на восток, в 4 м от камеры" in t and "лицом на юг" in t, t
assert "Координаты" not in A.recall("помнишь водопад?", "host", True)[0] and album.mapped(A.entries()[0]) == ""
print("ALBUM OK")
