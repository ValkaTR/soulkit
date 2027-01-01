"""Checks the plate without Resonite and without the tagger: what counts as lying on it, what the report says, that a sound reaches her as a guess, and a picture as a picture."""
import standin
import datetime, json, pathlib, sys, tempfile, threading, time, types
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import album, live, mind, musicbox, plate, recordings

home = pathlib.Path(tempfile.mkdtemp()); (home / "config.json").write_text('{"keep_recordings": true}')
KOT = live.Who("Kot", "U-Kot")
BASE = {"seconds": 62.2, "heard": 62.2, "loud": -18, "swing": 33, "pauses": .1, "middle_hz": 900, "noisy": .01, "strikes": 5.75, "course": [-30, -28, -16, -16, -28, -30], "tags": [["Glockenspiel", .5, .6], ["Music", .35, .44], ["Inside, small room", .9, .9], ["Cat", .01, .02]]}

# the report
r = plate.report(BASE); assert "похоже на: Glockenspiel" in r and "может быть ещё: Music" in r and "Inside" not in r and "Cat" not in r and "1:02" in r and "громче всего в середине" in r and "с ясным тоном" in r
assert "неясно" in plate.report({**BASE, "tags": [["Printer", .1, .25]]}) and "непонятно" in plate.report({**BASE, "tags": [["Printer", .01, .02]]})
assert plate.report({"seconds": 3, "heard": 3, "silent": True}) == "длина 3 с; там тишина" and "первые 3:00" in plate.report({**BASE, "seconds": 273, "heard": 180})
assert [plate.kind({"tags": t}) for t in ([["Speech", .6, .8]], [["Speech", .5, .5], ["Music", .7, .8]], [["Rain", .8, .9]], [])] == ["speech", "music", "sound", "sound"] and plate.kind({}) == "sound"
assert plate.clean('<color=red>Дождь] "x"</color>.ogg') == "Дождь x"


class World:
    """things: [(path, distance, {type of component: its slot, or None for the thing itself})]"""
    moves, taken, hidden = (), 99, ()
    def __init__(self, *things): self.moves = []; self.things, self.texts, self.field, self.look, self.url = [(f"ID{i}", *t) for i, t in enumerate(things)], [], None, {}, "local://x/abc.mp3"
    def set(self, i, Content): assert i == "m"; self.field = Content
    def members(self, i): return {"Content": {"value": self.field}} if i == "m" else {"URL": {"value": {"$type": "Uri", "$string": self.url}}} if "Video" in i else {"Size": {"value": {"x": 1, "y": 1.2, "z": 0}}}
    def call(self, tool, **a):
        if tool == "get_slot_transform": return {"local": {"position": {"x": 1, "y": 2, "z": 3}, "rotation": {"x": 0, "y": 0, "z": 0, "w": 1}, "scale": {"x": 1, "y": 1, "z": 1}}, "global": {"position": {"x": 0, "y": next((d for i, p, d, _ in self.things if i == a["id"]), 0), "z": 0}, "scale": {"x": 1, "y": 1, "z": 1}}}
        if tool == "update_slot" and "position" in a: return self.moves.append(a)
        if tool == "update_slot": return self.look.update(active=a["active"])
        if tool == "run_batch":
            for o in a["ops"]:
                self.look.setdefault(o["args"]["id"], {}).update(o["args"].get("members") or {"active": o["args"]["active"]})
                if o["args"]["id"] == "t": self.texts.append(o["args"]["members"]["Content"])
            return {}
        if tool == "get_slot":
            if a["id"] in ("root", "hand"): return {"name": a["id"], "parent": None}
            if not (me := next((t for t in self.things if t[0] == a["id"]), None)): return {"name": "Soul Spirit", "parent": "root"}
            up = next((i for i, p, *_ in self.things if p == me[1].rpartition("/")[0]), "root")
            return {"id": me[0], "name": me[1].split("/")[-1], "parent": "hand" if len(self.moves) >= self.taken else up, "active": me[0] not in self.hidden, "components": [{"type": t} for t, s in me[3].items() if s is None]}
        if tool == "find_slots": return {"matches": [{"id": i, "name": p.split("/")[-1], "path": p, "distance": d, "active": True} for i, p, d, _ in self.things if d <= a["radius"]]}
        if tool == "find_components": return {"count": 1, "components": [{"id": f"{i}-{t}", "type": t, "slotId": s or i} for i, p, d, c in self.things if a.get("rootId") in (i, None) for t, s in c.items() if plate.re.search(a["typePattern"], t)]}
        if tool == "export_asset": pathlib.Path(a["path"]).write_bytes(b"sound"); return {"url": self.url if "Video" in a["id"] else "local://x/abc.ogg"}


plate.HEARS = pathlib.Path(__file__)  # as if the model for sounds were there
SOUND = {"Grabbable": None, "StaticAudioClip": "child"}
PICTURE = {"Grabbable": None, "StaticTexture2D": None, "TextureExportable": None, "BoxCollider": None}
def new(*things, hear=lambda wav: "", result=BASE, out=True, sees=True):
    global P, given, said, w
    w, given, said = World(*things), [], []
    P = plate.Plate(w, {"plate": "p", "root": "r", "msg": "m"}, home, hear, lambda: sees)
    def run(cmd, **k):
        if "flatten.py" in cmd[1] and result: pathlib.Path(cmd[3]).write_bytes(b"jpeg")
        return types.SimpleNamespace(returncode=result is None, stdout="noise\n" + json.dumps(result), stderr="bad file")
    plate.subprocess = types.SimpleNamespace(run=run)
    if out: P.switch()
def press(text=""):
    """A message, as from_plate() in live.py brings it: what she got goes into given, why she could not into said."""
    if lies := P.there(): got = P.take(KOT, text, lies); (said if isinstance(got, str) else given).append(got if isinstance(got, str) else (KOT, got))
    return bool(lies)


# what lies there: a thing in the world, wherever it is filed; not the ground, not what is worn or held, not her own parts
for path in ("Root/Дождь.ogg", "Root/Users/Дождь.ogg"):
    new(("Root/World", 0, {"StaticAudioClip": "x"}), ("Root/User Kot (ID1)/Hand/Чужое", .1, SOUND), ("Root/Soul Spirit/Voice", .1, SOUND), (path, .2, SOUND), (path + "/Part", .1, SOUND)); assert P.find()[:3] == ("Дождь", "sound", "ID3-StaticAudioClip"), path
new(("Root/Кубик", .1, {"Grabbable": None}), ("Root/Песня", .3, SOUND)); assert P.find()[0] == "Песня"
assert press() and not given[1:] and given[0][1]["name"] == "Песня" and given[0][1]["kind"] == "music" and not said and given[0][1]["text"] == ""
assert P.there()["before"] == {"report": given[0][1]["report"]} and P.once_more(P.there()["before"]) == given[0][1]["report"]  # now she knows it
new(); assert not press() and not given and not said
new(("Root/Кубик", .1, {"Grabbable": None})); press(); assert "ни звука, ни картинки" in said[0] and not given
new(("Root/Х", .1, SOUND), result=None); press(); assert "Попробуй другой" in said[0] and not given and P.there()["before"]["why"] == said[0]

# a launcher whose own middle is beside the plate: the whole of it counts, not the rocket hidden inside with its noise, nor the small parts one can grab too
ROCKET = ("Root/space/Launcher", .8, {"Grabbable": None}), ("Root/space/Launcher/Rocket", .1, {}), ("Root/space/Launcher/Rocket/fly.wav", .1, SOUND), ("Root/space/Launcher/Grip", .2, {}), ("Root/space/Launcher/LogiX", .2, {}), ("Root/space/Launcher/LogiX/Input", .1, {"Grabbable": None})
new(*ROCKET); w.hidden = ("ID1",); assert P.find() == ("Launcher", None, None, "ID0"), P.find()
new(*ROCKET[:3]); w.hidden = ("ID1",); assert P.find() is None, "nothing of it that can be seen is here"
new(*ROCKET, ("Root/Кубик", .3, {"Grabbable": None})); w.hidden = ("ID1",); assert P.find()[0] == "Кубик", "what lies here with its middle goes first"

# hidden until somebody wants it; the empty field says that one can ask about it
new(("Root/Х", .1, SOUND), out=False); assert not press("вопрос") and not given and not said
assert P.switch() and w.look["active"] and w.look["m"]["NullContent"] == plate.HINT_PLATE and not P.switch() and not w.look["active"] and w.look["m"]["NullContent"] == plate.HINT

# what she takes wobbles, and stands as before afterwards; whoever picks it up keeps it; what she does not take stays still
plate.WOBBLE = .2; START = {"position": {"x": 1, "y": 2, "z": 3}, "rotation": {"x": 0, "y": 0, "z": 0, "w": 1}}
new(("Root/Х", .1, SOUND)); press(); time.sleep(.3); assert len(w.moves) > 3 and {m["id"] for m in w.moves} == {"ID0"} and {k: w.moves[-1][k] for k in START} == START
assert max(m["position"]["y"] for m in w.moves) <= 2 + plate.HOP and len({m["rotation"]["y"] > 0 for m in w.moves}) == 2 and all(abs(sum(v * v for v in m["rotation"].values()) - 1) < 1e-9 for m in w.moves)
new(("Root/Х", .1, SOUND)); w.taken = 2; press(); time.sleep(.3); assert len(w.moves) == 2 and given
for thing in ([], [("Root/Кубик", .1, {"Grabbable": None})]): new(*thing); press(); time.sleep(.05); assert not w.moves

# a picture: marked as one, or the only one a thing has; a sound comes first, and a toy with many skins is neither
new(("Root/Кот.PNG", .1, PICTURE)); assert P.find()[:3] == ("Кот", "picture", "ID0-StaticTexture2D")
press("кто это?"); g = given[0][1]; assert g["kind"] == "picture" and g["given"] == "Кот" and g["text"] == "кто это?"
f = pathlib.Path(g["file"]); assert f.parent == home / "album" and f.read_bytes() == b"jpeg" and f.stat().st_mode & 0o77 == 0
o, = album.originals(f); assert P.there()["before"] == {"picture": str(f)} and P.once_more({"picture": str(f)})[1] == "anBlZw==" and o.read_bytes() == b"sound" and o.name == f.stem + ".ogg" and o.parent == home / "album/originals" and (o.stat().st_mode | o.parent.stat().st_mode) & 0o77 == 0  # untouched, whatever it is
album.discard(f); assert not f.exists() and not o.exists() and P.there()["before"] is None and "Ошибка" in P.once_more({"picture": str(f)})  # forgotten: it is new again
real = plate.shutil.copyfileobj; plate.shutil.copyfileobj = lambda a, b: (_ for _ in ()).throw(OSError("disk full"))
new(("Root/Кот.PNG", .1, PICTURE)); press(); f2 = pathlib.Path(given[0][1]["file"]); assert f2.exists() and not album.originals(f2) and not said; f2.unlink(); plate.shutil.copyfileobj = real  # no room: she sees it all the same
new(("Root/Х", .1, {**PICTURE, "StaticAudioClip": "c"})); assert P.find()[1] == "sound"
new(("Root/1587612032.shikaro_cat", .1, PICTURE)); press(); art = given[0][1]; assert art["name"] and "facts" in art and "shikaro" in json.dumps(art); album.discard(pathlib.Path(art["file"]))
# the sign in front of the plate tells what the file tells, but never the place or a name, and is empty when the picture is gone, for a sound, and for a secret
SIGN = {"sign": "sg", "sign_t": "st", "sign_t_s_rt": "rt", **{f"link{i}{x}": f"l{i}{x}" for i in range(plate.LINKS) for x in ("", "_t", "_h")}}
study = plate.facts.study; plate.facts.study = lambda f: {"kind": "JPEG", "size": [40, 30], "bytes": 5, "camera": "Fox <b>1", "device": True, "taken": "2023-04-14 00:13", "how": "f/1.8", "place": [59.4, 24.7], "names": True}
new(("Root/Кот.jpg", .1, PICTURE)); P.ids |= SIGN; press(); s = w.look["st"]["Content"]; assert w.look["sg"]["active"] and all(x in s for x in ("40×30", "2023-04-14 00:13", "Fox b1", "f/1.8")) and "59" not in s and "24.7" not in s, s
P.sign(); assert not w.look["sg"]["active"] and not w.look["st"]["Content"]; press(); assert w.look["sg"]["active"]; P.switch(); assert not w.look["sg"]["active"]; album.discard(pathlib.Path(given[0][1]["file"])); album.discard(pathlib.Path(given[1][1]["file"]))
new(("Root/Кот.jpg", .1, PICTURE)); P.ids |= SIGN; P.shows = lambda who, text: "секрет" not in text; press("это секрет"); assert given and "sg" not in w.look; album.discard(pathlib.Path(given[0][1]["file"]))
new(("Root/Кот.jpg", .1, PICTURE)); P.ids |= SIGN; T = P.table = types.SimpleNamespace(on={"id": "ID0"}, lock=threading.RLock()); look = P.look; P.look = lambda *a: (look(*a), setattr(T, "on", None))[0]; press(); assert given and "sg" not in w.look; album.discard(pathlib.Path(given[0][1]["file"]))  # taken away while she looked
# where it comes from can be pressed: the picture above, whoever posted it below; nothing when the name tells nothing
assert not w.look.get("l0", {}).get("active"); new(("Root/dek_by_akineza-d5gnqqf.png", .1, PICTURE)); P.ids |= SIGN; P.full_name = lambda *a: "dek_by_akineza-d5gnqqf.png"; press(); assert w.look["l1"]["active"] and w.look["l0"]["active"] and w.look["l1_h"]["URL"] == "https://www.deviantart.com/deviation/330312471" and w.look["l0_h"]["URL"] == "https://www.deviantart.com/akineza"
assert w.look["l1_t"]["Content"] == "<u>deviantart.com/deviation/330312471</u>" and "Сайт: DeviantArt" in w.look["st"]["Content"] and "https" not in w.look["st"]["Content"] and w.look["rt"]["AnchorMin"]["y"] > .3; P.sign(); assert not w.look["l0"]["active"] and not w.look["l1"]["active"]; album.discard(pathlib.Path(given[0][1]["file"]))
L = plate.facts.links; assert L({"name": "1587612032.shikaro_cat.png"}) == ["https://www.furaffinity.net/user/shikaro"] and L({"name": "x.png"}) == [] and L({"name": "x.png", "found": {"site": "e621", "artist": "a", "link": "https://e621.net/posts/5"}}) == ["https://e621.net/posts/5"] and L({"name": "x.png", "found": {"link": "javascript:alert(1)"}}) == []
plate.facts.study = study
assert plate.Plate.has([{"id": k, "type": "StaticTexture2D", "slotId": "s"} for k in "ab"]) is None and plate.Plate.has([{"id": "a", "type": "StaticTexture2D", "slotId": "s"}]) == ("picture", "a")
new(("Root/Большая", .8, PICTURE)); assert P.find()[:3] == ("Большая", "picture", "ID0-StaticTexture2D")  # 1.2 m high, it stands on the plate
new(("Root/Большая", 1.2, PICTURE)); assert P.find() is None; new(("Root/User Kot (ID1)/Х", .8, PICTURE)); assert P.find() is None
new(("Root/Х", .1, PICTURE), sees=False); press("а?"); assert "глаз" in said[0] and not given
new(("Root/Х", .1, PICTURE), result=None); press("а?"); assert "не смогла разглядеть" in said[0] and not given and not list((home / "album").glob("*.jpg"))

# an mp3 comes in a media player, with pictures of its own for the buttons; a video too; a stream has no file
MEDIA = {"Grabbable": None, "VideoTextureProvider": "child", "StaticTexture2D": "icon", "VideoPlayerInterface": None}
new(("Root/Sonne.mp3", .1, MEDIA)); assert P.find()[:3] == ("Sonne", "player", "ID0-VideoTextureProvider"); press("ну как?"); g2 = given[0][1]
assert g2["kind"] == "music" and g2["text"] == "ну как?" and "видео" not in g2["report"] and g2["file"].endswith(".mp3"); (home / "sounds" / g2["file"]).unlink()
new(("Root/Кино.mp4", .8, MEDIA)); w.url = "resdb:///abc.mp4"; press(); assert "это видео" in given[0][1]["report"] and given[0][1]["name"] == "Кино"; (home / "sounds" / given[0][1]["file"]).unlink()
new(("Root/Клип", .1, MEDIA)); w.url = "https://youtu.be/x"; press("а?"); assert "из интернета" in said[0] and not given
plate.HEAVY = 2; new(("Root/Долгое", .1, MEDIA)); press(); assert given[0][1]["file"] is None; plate.HEAVY = 10 ** 6

# speech goes through her hearing; without it there is still a report
talk = {**BASE, "tags": [["Speech", .7, .8]]}
new(("Root/Х", .1, SOUND), result=talk, hear=lambda wav: " привет  «Душа» "); press(); assert "говорят: «привет Душа»" in given[0][1]["report"]
new(("Root/Х", .1, SOUND), result=talk, hear=lambda wav: 1 / 0); press(); assert "говорят" not in given[0][1]["report"] and given

# kept privately, and forgotten with the person
store = recordings.Recordings(home, "sounds"); files = list(store.folder.glob("*.ogg")); total = len(files); assert total >= 3 and files[0].read_bytes() == b"sound" and files[0].stat().st_mode & 0o77 == 0 and store.index.stat().st_mode & 0o77 == 0
store.forget("U-Mila"); assert len(list(store.folder.glob("*.ogg"))) == total; store.forget("U-Kot"); assert not list(store.folder.glob("*.ogg"))
(home / "config.json").write_text('{"keep_recordings": false}'); new(("Root/Х", .1, SOUND)); press(); assert given[0][1]["file"] is None and not list(store.folder.glob("*.ogg"))
P.close(); assert not P.there()

# to her mind it comes as a guess, only for this answer, and it does not start her music box
(home / "soul.md").write_text("душа"); I = mind.Soul("ollama", home); asked, shown = [], []
def model(cfg, system, messages, exact=False, trace=None): asked.append((system, messages[-1]["content"])); yield "Похоже на колокольчики."
mind.MINDS["ollama"] = model; L = live.Life.__new__(live.Life); L.isk = I; no = lambda *a, **k: None
L.turn_to = L.move = L.gesture = no; L.bubble = lambda t, **k: shown.append(k.get("asked")); L.whisper = L.alone = lambda who: False; L.lying = None; L.mouth, L.hushed, L.quiet = None, False, threading.RLock()
played = []; L.pages, L.box, L.music = types.SimpleNamespace(more=no, about=no, newest={}), types.SimpleNamespace(choose=lambda t: "birthday", tunes={"birthday": {"name": "x"}}, stop=lambda: played.append("stop")), played.append
now = datetime.datetime.now(); L.given(now, KOT, {"name": "Песня", "kind": "music", "report": "похоже на: Glockenspiel", "file": None}); L.answer(now, KOT, "красиво?")
assert musicbox.wanted("(даёт тебе послушать запись «Песня».") and not played  # these words alone would have
assert "Glockenspiel" in asked[0][1] and "Догадку называй догадкой" in asked[0][0] and "Догадку называй догадкой" not in asked[1][0] and shown[0] == "Kot: (звук) «Песня»" and shown[-1] == "Kot: красиво?"
L.given(now, KOT, {"name": "Песня", "kind": "music", "report": "похоже на: Glockenspiel", "file": None, "text": "Сыграй, на что это похоже?"})
assert asked[-1][1].endswith("Glockenspiel) Сыграй, на что это похоже?") and "Прежде всего ответь" in asked[-1][0] and "Прежде всего ответь" not in asked[0][0] and shown[-1] == "Kot: (звук) «Песня» Сыграй, на что это похоже?" and not played

# a picture goes the way of a photo, and nobody claims to know who is in it
shot = {**g, "text": "кто это?"}; f.write_bytes(b"jpeg")
L.box = types.SimpleNamespace(choose=lambda t: None, tunes={}, stop=no); L.w = types.SimpleNamespace(name="Local"); L.show(now, KOT, shot)
assert "название" not in asked[-1][1] and "называется «Кот»" in asked[-1][0] and "готовая картинка, а не снимок" in asked[-1][0] and "перед камерой нет" not in asked[-1][0] and shown[-1] == "Kot: (картинка) кто это?"
e = I.album.entries()[-1]; assert e["given"] == "Кот" and e["people"] == [] and e["message"] == "кто это?"; a = album.about(e); assert "готовая картинка" in a and "держит камеру" not in a and "в кадре" not in a

# --- with every message she looks at the plate: the picture lay there, and somebody pressed the plain «Отправить»
import contextlib, io, base64, queue
I = mind.Soul("ollama", pathlib.Path(tempfile.mkdtemp())) if (home / "config.json").write_text('{"keep_recordings": true}') is None else mind.Soul("ollama", home); home = I.home
MILA = live.Who("Mila", "U-Mila"); MEAN = live.Who("console", live.people.CONSOLE)
asked.clear(); shown.clear(); replies = []
def model(cfg, system, messages, exact=False, trace=None):
    asked.append(types.SimpleNamespace(system=system, last=messages[-1]["content"], images=messages[-1].get("images", []), tools=[t[0] for t in cfg.get("tools", ())])); yield replies.pop(0) if replies else "Вижу!"
mind.MINDS["ollama"] = model
def world(*things, **k):
    global L
    new(*things, **k); L = live.Life.__new__(live.Life); L.isk = I; L.plate, L.w, L.selves = P, types.SimpleNamespace(name="Local"), {"ru": I}; L.lang, L.answering, L.events, L.ears = "ru", False, queue.Queue(), None
    L.turn_to = L.move = L.gesture = L.chat_look = no; L.bubble = lambda t, **k: shown.append((t, k.get("asked"))); L.tell = lambda t, **k: shown.append((t, None)); L.whisper = L.alone = lambda who: False; L.mouth, L.hushed, L.quiet = None, False, threading.RLock()
    L.pages, L.box, L.music = types.SimpleNamespace(more=no, about=no, newest={}), types.SimpleNamespace(choose=lambda t: None, tunes={}, stop=no), no
    L.here, L.chat, L.answered, L.offset = {"U-Mila": "Mila"}, live.chat.Chat("выкл", lambda: 5, I.same), now.astimezone(), lambda who: 120; I.talk.clear(); asked.clear(); shown.clear(); I.album.puzzled.clear()
def send(text, who=KOT, action="send"):
    o = io.StringIO()
    with contextlib.redirect_stdout(o): L.meet(datetime.datetime.now().astimezone(), who, action, text)
    assert not L.answering and L.lying is None, (L.answering, L.lying); return asked[-1] if asked else None
CAT = ("Root/Кот.png", .1, PICTURE)

for words in ("Привет! Как дела?", "что думаешь?", "смотри, это я нарисовал", "как тебе эта картинка?", "ну как тебе?"):  # the words need not name it
    world(CAT); q = send(words); assert len(asked) == 1 and q.images == [base64.b64encode(b"jpeg").decode()] and q.last.endswith(words) and "называется «Кот»" in q.system and "совсем о другом, ответь сначала на них" in q.system, words
    assert I.album.entries()[-1]["message"] == words and any(a == f"Kot: {words}" for _, a in shown) and w.moves
# once: with the next message she is only told that it still lies there, and may take it again; no second page in the album
n = len(I.album.entries()); q = send("а какие у него ушки?"); assert not q.images and "по-прежнему лежит картинка «Кот»" in q.system and plate.NAME in q.tools and len(I.album.entries()) == n and I.dish[1]()[1] == base64.b64encode(b"jpeg").decode()
q = send("", action="send"); assert q.images and len(I.album.entries()) == n + 1  # an empty message: look at this
P.switch(); q = send("а теперь?"); assert "пьедестале лежит" not in q.system and plate.NAME not in q.tools and I.dish is None
world(); send(""); assert not asked and "тишину" in shown[-1][0]; q = send("привет"); assert "пьедестале" not in q.system.partition("новая вещь")[2] and not q.images
# spoken words, and the console
world(CAT); q = send({"text": "нравится?", "voice": {"speech": 1}}, action="said"); assert q.images and "голосом" in q.last and I.talk[-1]["aloud"]
world(CAT); q = send("нравится?", MEAN); assert q.images
# only read, not answered: it waits for the next message, or for «Ответь сейчас»
world(CAT); send("это мой рисунок", action="add"); assert not asked and P.there()["before"] is None; q = send("", action="reply"); assert q.images
# plainly about something else: that is done as always, and she knows that something lies there. The word «пьедестал» counts more
for words in ("сыграй какую-нибудь мелодию", "покажи снимок из альбома"):
    world(CAT); q = send(words); assert not q.images and "лежит новая вещь: картинка «Кот»" in q.system and "посмотри на пьедестал" in q.system and plate.NAME not in q.tools, words; assert send("посмотри на тарелку").images
world(CAT); L.reminder = lambda who, text: "НАПОМНЮ\n"; assert L.elsewhere(KOT, "напомни мне через час про чай") and not L.elsewhere(KOT, "что тебе напоминает эта картинка?"); q = send("напомни мне через час про чай"); assert "НАПОМНЮ" in q.system and not q.images
I.stories.inside, real = lambda key, text: True, I.stories.inside; world(CAT); q = send("бью гоблина мечом"); assert not q.images and "новая вещь" in q.system; assert send("глянь на пьедестал").images; q = send("бью ещё раз"); assert "по-прежнему лежит" not in q.system; I.stories.inside = real
world(("Root/Песня.ogg", .1, SOUND)); q = send("хочу дать тебе послушать песню"); assert "Уши уловили" in q.last  # «послушать» is a wish for music, unless a sound lies there
q = send("а кто там поёт?"); assert plate.NAME in q.tools and "уже слушала" in q.system and "Glockenspiel" in I.dish[1]()
# what somebody else has put there comes with their message, or when the words are about it
T = types.SimpleNamespace(on={"id": "ID0", "by": "Kot"}, lock=threading.RLock(), give_back=no, close=no)
world(CAT); P.table = T; L.here = {"U-Kot": "Kot", "U-Mila": "Mila"}; q = send("привет", MILA); assert not q.images and "новая вещь" in q.system; q = send("что это за картинка?", MILA); assert q.images
world(CAT); P.table = T; L.here = {"U-Kot": "Kot"}; assert send("привет").images; world(CAT); P.table = types.SimpleNamespace(**{**vars(T), "on": {"id": "ID0", "by": "Кто-то"}}); assert send("привет").images  # a name nobody here has: rather once too often
# in a «Беседа» talk among themselves does not make her butt in
world(CAT); L.chat.mode = "вкл"; q = send("пойдём гулять"); assert not q or not q.images; assert send("глянь, что на картинке").images; world(CAT); L.chat.mode = "вкл"; assert send(f"{live.character.me.name}, привет").images
# shown as a secret: others learn nothing of it, and it is not looked at again for them
world(CAT); send("по секрету: это мой подарок"); assert I.talk[-1]["secret"]; q = send("что на пьедестале?", MILA); assert not q.images and "говорили по секрету" in q.system and "Кот»" not in q.system.partition("говорили по секрету")[0][-200:] and plate.NAME not in q.tools and "подарок" not in q.system
# neither picture nor sound, or it fails: the message is answered all the same, and she says why; tried again only when the words are about it
world(("Root/Кубик", .1, {"Grabbable": None})); q = send("что это?"); assert "лежит вещь «Кубик»" in q.system and "ни звука, ни картинки" in q.system and q.last.endswith("что это?"); send(""); assert "ни звука" in shown[-1][0]
world(CAT, result=None); q = send("нравится?"); assert "не смогла разглядеть" in q.system and not q.images; tries = []; take = P.take; P.take = lambda *a: (tries.append(1), take(*a))[1]; send("ясно"); assert not tries; send("глянь ещё раз на картинку"); assert tries
world(CAT); P.find = lambda: 1 / 0; assert send("привет").last.endswith("привет") and not shown[-1][0].startswith("Ой")
# «Стоп» while she is still looking: nothing is kept, and the next message brings it again; so it does when her thoughts failed
world(CAT); n, take = len(I.album.entries()), P.take; P.take = lambda *a: (take(*a), L.halt(KOT))[0]; send("смотри"); assert not asked and shown[-1][0] == "Молчу." and len(I.album.entries()) == n; P.take = take; assert send("смотри").images
def broken(*a, **k): raise mind.MindError("нет"); yield
world(CAT); mind.MINDS["ollama"] = broken; send("смотри"); mind.MINDS["ollama"] = model; assert send("смотри").images
# a break, and "forget me": no picture
world(CAT); I.limits.of(KOT)["until"] = 9e99; send(""); send("смотри"); assert not asked and P.there()["before"] is None; I.limits.all.clear()
print("PLATE OK")
