"""Checks without a model and without Resonite what a picture tells about itself: artist and title from the file name, the notes in the file, who is told where a photo was taken, wiping, and the lines under a picture. In both languages. Needs exiftool, bwrap and Pillow of voice/.venv for the pictures."""
import standin
import json, pathlib, shutil, subprocess, sys, tempfile, time
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import facts, finder, live, origin, tongue

finder.KEY = pathlib.Path("/nonexistent")  # nothing here goes out to the internet

E = tongue.family("en")
R = origin.read

# --- file names
o = R("1587612032.shikaro_2020shikrefsfw.png"); assert (o["site"], o["artist"], o["title"], o["date"]) == ("FurAffinity", "shikaro", "2020shikrefsfw", 1587612032)
o = R("1485271075.-hornbuckle-_mouse.png"); assert o["artist"] == "-hornbuckle-" and o["title"] == "mouse"
o = R("dek_by_akineza-d5gnqqf.png"); assert (o["site"], o["artist"], o["title"]) == ("DeviantArt", "akineza", "dek") and o["link"].endswith(str(int("5gnqqf", 36)))
o = R("1986570_FireEagle2015_comm0001.jpg"); assert (o["site"], o["artist"], o["title"]) == ("Inkbunny", "FireEagle2015", "comm0001")
o = R("1300000000.biskysquirrel_wing_it_icon_by_britishviper.png"); assert o["artist"] == "britishviper" and o["poster"] == "biskysquirrel"
assert not any(map(R, ("Photo", "IMG_20130506_121530.jpg", "VRChat_2024-01-02_03-04-05.678_3840x2160.png", "", "кот.png", "0000000001.a_b.png")))

# --- the words that bring the tool out
for m, yes, no in ((facts, ("кто нарисовал это?", "покажи exif", "где это снято?", "сотри gps", "какой размер файла?"), ("привет", "как дела?", "смотри, какой кот")),
                   (E.facts, ("who drew this?", "show me the exif", "where was this taken?", "please wipe the location", "what is the file size?"), ("hello", "how are you?", "look at this cat"))):
    assert all(map(m.wanted, yes)) and not any(map(m.wanted, no)), m.__name__

# --- the notes in a file
if not facts.ready():
    sys.exit("exiftool or bwrap is missing")
box = pathlib.Path(tempfile.mkdtemp())
subprocess.run([str(pathlib.Path(__file__).resolve().parents[1] / "voice/.venv/bin/python"), "-c", "import sys\nfrom PIL import Image\ni = Image.effect_noise((64, 48), 90).convert('RGB')\nfor e in ('jpg', 'png', 'webp', 'gif'): i.save(sys.argv[1] + '/a.' + e)", str(box)], check=True)
pixels = lambda f: subprocess.run(["ffmpeg", "-v", "error", "-noautorotate", "-i", str(f), "-f", "md5", "-"], capture_output=True, text=True, check=True).stdout
def noted(name, *notes):
    f = pathlib.Path(tempfile.mkdtemp()) / name; shutil.copy(box / f"a{f.suffix}", f)
    r = facts.exiftool(f.parent, "-overwrite_original", *notes, f.name); assert not r.returncode, r.stderr
    return f
PLACE = ("-GPSLatitude=59.4", "-GPSLatitudeRef=N", "-GPSLongitude=24.7", "-GPSLongitudeRef=E")
CAMERA = ("-Make=Canon", "-Model=Canon EOS 5D", "-DateTimeOriginal=2013:05:06 12:15:30", "-ExposureTime=0.004", "-FNumber=2.8", "-ISO=100", "-FocalLength=50", "-Artist=Secret Person", "-Orientation#=6")
f = noted("photo.jpg", *PLACE, *CAMERA); k = facts.study(f)
assert k["kind"] == "JPEG" and k["size"] == [64, 48] and k["bytes"] == f.stat().st_size and k["camera"] == "Canon EOS 5D" and k["taken"] == "2013-05-06 12:15" and k["how"] == "1/250 s, f/2.8, ISO 100, 50 mm" and k["place"] == [59.4, 24.7] and k["names"] is True
assert "Secret" not in json.dumps(k)
south = facts.study(noted("s.jpg", "-GPSLatitude=33.9", "-GPSLatitudeRef=S", "-GPSLongitude=151.2", "-GPSLongitudeRef=W")); assert south["place"] == [-33.9, -151.2]
for ending in ("jpg", "png", "webp"):
    f = noted("p." + ending, *PLACE, *CAMERA, "-XMP:Creator=Secret Person"); was = pixels(f); assert facts.study(f)["place"] and facts.study(f)["names"]
    assert facts.wipe(f) and set(facts.study(f)) == {"bytes", "kind", "size"} and pixels(f) == was and b"Secret" not in f.read_bytes() and f.stat().st_mode & 0o77 == 0, ending
    if ending == "jpg": assert facts.exiftool(f.parent, "-n", "-s3", "-Orientation", f.name).stdout.strip() == "6"  # it does not fall on its side
(box / "bad.png").write_bytes(b"not a picture"); assert facts.study(box / "bad.png")["bytes"] == 13 and not facts.wipe(box / "bad.png") and (box / "bad.png").read_bytes() == b"not a picture"

# --- who is told what
class Book:
    def __init__(self, folder, *entries): self.folder, self.all = folder, [{**e, "n": n} for n, e in enumerate(entries, 1)]
    def entries(self): return self.all
KOT, LIS, HOST = live.Who("Kot", "U-Kot"), live.Who("Lis", "U-Lis"), live.Who("ValkaTR", None, True)
def book(**more):
    folder = pathlib.Path(tempfile.mkdtemp()); (folder / "originals").mkdir()
    shutil.copy(noted("photo.jpg", *PLACE, *CAMERA), folder / "originals/1.jpg"); shutil.copy(box / "a.jpg", folder / "1.jpg"); shutil.copy(box / "a.jpg", folder / "2.jpg")
    return Book(folder, {"file": "1.jpg", "by": "Kot", "id": "U-Kot", "key": "U-Kot", "given": "photo", "name": "photo.jpg", "title": "Сад", "view": "сад", "message": "", "secret": False, **more},
                {"file": "2.jpg", "by": "Lis", "id": "U-Lis", "key": "U-Lis", "given": "1587612032.shikaro_2020shikrefsfw", "title": "Мышь", "view": "мышь", "message": "", "secret": False})
for m, ask, plain_ask in ((facts, "где это снято?", "расскажи о файле"), (E.facts, "where was this taken?", "tell me about the file")):
    hung = []; show = lambda e, under: hung.append((e["n"], under)); b = book()
    use = lambda do, who, words, picture="№1", alone=False, b=b: m.use(b, {"do": do, "picture": picture}, who, who.uid or "host", alone, words, show)
    assert "59.4" in use("tell", KOT, ask) and "59.4" not in use("tell", KOT, plain_ask)  # only for the asking
    for other in (LIS, HOST): assert "59.4" not in use("tell", other, ask) and "Canon" in use("tell", other, ask)
    assert not any("Secret" in use("tell", w, ask) for w in (KOT, LIS, HOST)) and not any("59.4" in str(h) for h in hung)
    use("show", LIS, ask); assert hung[-1][0] == 1 and hung[-1][1][0] == "photo.jpg" and "64×48" in hung[-1][1][1] and "Canon" in str(hung[-1]) and "59.4" not in str(hung[-1])
    use("show", KOT, ask); assert "GPS: 59.4, 24.7" in hung[-1][1]
    assert "shikaro" in use("tell", KOT, ask, "shikaro") and "shikaro" in use("tell", KOT, ask, "№2") and "shikaro" in use("tell", KOT, ask, "")
    hung.clear(); use("wipe", LIS, "x"); assert facts.study(b.folder / "originals/1.jpg")["place"] and not hung  # not theirs
    use("wipe", KOT, "x"); assert hung and facts.study(b.folder / "originals/1.jpg")["place"]; m.new_message(b); use("wipe", KOT, "x"); assert "place" not in facts.study(b.folder / "originals/1.jpg") and hung and "59.4" not in use("tell", KOT, ask)
    s = book(secret=True); hung.clear(); assert "Canon" not in use("show", LIS, ask, b=s) and "Canon" not in use("show", KOT, ask, b=s) and "Canon" in use("show", KOT, ask, alone=True, b=s) and all(n != 1 for n, _ in hung)  # a secret is only between the two, and never on the wall
    if m is not facts: assert not tongue.RUSSIAN.search(m.told({"name": "photo.jpg"}, k) + str(m.lines(b.all[1], {"bytes": 2e6, "size": [1, 2], "kind": "PNG"}, True)) + str(m.tool()))

# --- a screenshot of VRChat: the world is for everybody, the names only for the one who brought it, and never for her mind
vr = noted("VRChat_2024-01-02_03-04-05.678_3840x2160.png", "-XMP:CreatorTool=VRChat", "-XMP:Author=Secret Person")
vrcx = noted("b.png", "-PNG:Description=" + json.dumps({"application": "VRCX", "author": {"id": "usr_secret", "displayName": "Secret Person"}, "world": {"name": "Black Cat", "id": "wrld_1"}, "players": [{"id": "usr_x", "displayName": "Secret Friend"}]}))
k = facts.study(vrcx); assert k["world"] == "Black Cat" and k["names"] and "ecret" not in json.dumps(k) and facts.study(vr)["names"] and facts.study(vr)["camera"] == "VRChat"
assert facts.hidden(vrcx) == ["Имя в файле: Secret Person", "ID: usr_secret", "ID: wrld_1", "Кто был рядом: Secret Friend"] and facts.hidden(vr) == ["Имя в файле: Secret Person"] and facts.hidden(box / "a.png") == []
for m in (facts, E.facts):
    for e, f in (({"name": "x.png"}, k), ({"name": "x.png"}, facts.study(vr)), ({"name": "VRChat_2024-01-02_03-04-05.678_3840x2160.png"}, {})): assert "VRChat" in m.told(e, f) and "Resonite" in m.told(e, f)
    assert "Resonite" not in m.told({"name": "photo.jpg"}, {"camera": "Canon"})
for bad in ("{", "[]", '{"world": 3, "players": 5}', '{"world": {"name": null}, "players": [1, {"displayName": 2}]}'): f = noted("c.png", "-PNG:Description=" + bad); facts.study(f), facts.hidden(f)
for m, ask, other_ask in ((facts, "покажи скрытые данные", "в каком это мире?"), (E.facts, "show the hidden data", "what world is this?")):
    b = book(); shutil.copy(vrcx, b.folder / "originals/1.jpg"); hung = []; assert m.wanted(ask) and m.wanted(other_ask)
    use = lambda who, words, do="show": m.use(b, {"do": do, "picture": "№1"}, who, who.uid or "host", False, words, lambda e, under: hung.append(str(under)))
    for who, words in ((LIS, ask), (HOST, ask), (KOT, other_ask)): assert "Black Cat" in use(who, words) and "ecret" not in hung[-1] and "Black Cat" in hung[-1]
    for do in ("show", "tell"): assert "ecret" not in use(KOT, ask, do) and "Secret Person" in hung[-1] and "Secret Friend" in hung[-1]
    m.new_message(b); use(KOT, "wipe it", "wipe"); assert facts.hidden(b.folder / "originals/1.jpg") == []

# --- the town, from the list on this PC, and only for the one who may know the place
import geo
for p, town, city, cc in (((59.437, 24.754), "Tallinn", None, "EE"), ((59.51, 24.84), "Viimsi", "Tallinn", "EE"), ((55.754, 37.62), "Moscow", None, "RU"), ((55.89, 37.43), "Khimki", "Moscow", "RU"), ((-33.857, 151.215), "Sydney", None, "AU"), ((-16.8, -179.97), "Savusavu", None, "FJ")):
    t = geo.nearest(*p); assert (t["town"], t.get("city"), t["country"]) == (town, city, cc), t
assert geo.nearest(59.377, 28.19)["border"] and not geo.nearest(59.437, 24.754)["border"]  # Narva, Tallinn
assert geo.nearest(0, -140) is None is geo.nearest(90, 0) and facts.whereabouts([0, -140]) == "" and abs(geo.apart(59.437, 24.754, 56.95, 24.1) - 279) < 3
assert facts.whereabouts([59.4, 24.7]) == "Tallinn (5 км), Эстония" and E.facts.whereabouts([59.51, 24.84]) == "Viimsi, 9 km from Tallinn, Estonia"
for m, ask in ((facts, "в каком городе это снято?"), (E.facts, "which country was this taken in?")):
    b = book(); hung = []; assert m.wanted(ask); use = lambda who, do="show": m.use(b, {"do": do, "picture": "№1"}, who, who.uid or "host", False, ask, lambda e, under: hung.append(str(under)))
    assert "Tallinn" in use(KOT) and "Tallinn" in hung[-1] and all("Tallinn" not in use(w) and "Tallinn" not in hung[-1] for w in (LIS, HOST))

# --- what she is told when it is put on the plate
for m, must, cam in ((facts, "обязательно скажи", "решаешь ты сама"), (E.facts, "be sure to say", "up to you")):
    say = lambda f: m.on_plate({"name": "photo.jpg"}, f)
    assert must in say({"place": True}) and must in say({"names": True}) and must not in say({"camera": "Panasonic", "device": True}) and cam in say({"camera": "Panasonic", "device": True}) and cam not in say({"camera": "Photoshop"}) and m.on_plate({}, {}) == ""
    assert m.owed({"place": True}, "x") and m.owed({"names": True}, "") and not m.owed({"camera": "Canon"}, "x") and not m.owed({}, "x")
assert not facts.owed({"place": True}, "В файле спрятано место, могу стереть.") and not E.facts.owed({"place": True}, "There is a hidden place in it, I can wipe it.") and not tongue.RUSSIAN.search(E.facts.owed({"place": True, "names": True}, "x"))
assert facts.study(noted("q.jpg", "-Make=Panasonic", "-Model=DMC-G80"))["camera"] == "Panasonic DMC-G80" and "device" not in facts.study(vr) and "device" not in facts.study(noted("q.jpg", "-Software=GIMP"))

assert facts.kept({"name": "a.jpg"}, {"camera": "Canon", "device": True}) == {"camera": "Canon"} and facts.kept({"name": "a.jpg"}, {"camera": "GIMP"}) == {}  # what she likes is for her to find out

# --- which picture is meant: when something is wiped, never a wrong one
P = [{"n": 1, "file": "1", "title": "Кот", "by": "ValkaTR", "name": "1587612032.shikaro_cat.jpg", "view": "Кот под зонтом"}, {"n": 2, "file": "2", "title": "Сад", "by": "Kot", "name": "IMG_0042.jpg", "view": "Сад у дома"}, {"n": 3, "file": "3", "title": "Бар", "by": "Kot", "name": "VRChat_x.png", "view": "Бар, люди у дома"}]
n = lambda which, sure=True, last=None, own=P[1:]: (lambda e: e[0]["n"] if len(e) == 1 else -len(e))(facts.choose(which, P, own, {"k": (last, 3)}, "k", sure))
assert n("фото сада Кота") == n("№2") == n("2") == n("сад") == n("Kot, №2") == n("IMG_0042.jpg") == n("", last="2") == n("это фото", last="2") == n("моё фото", own=P[1:2]) == 2 and n("картинка с баром") == 3
assert n("") == n("крокодил") == n("№9") == 0 and n("дом") == n("дом", False) == -2 and n("", False) == 3 and n("shikaro", False) == n("shikaro") == 1
fresh = [*P, {**P[1], "n": 4, "file": "4", "at": time.strftime("%Y-%m-%d %H:%M")}]; assert facts.choose("", fresh, fresh[1:], {"k": ("2", 3)}, "k", True)[0]["n"] == 4 and facts.choose("", fresh, fresh[1:], {"k": ("2", 4)}, "k", True)[0]["n"] == 2  # just brought
b = book(); out = facts.use(b, {"do": "wipe", "picture": "крокодил"}, KOT, KOT.uid, False, "x", None); assert "№1 «Сад»" in out and "№2 «Мышь»" in out and facts.study(b.folder / "originals/1.jpg")["place"]

# --- the person's own words decide, even if her mind keeps silent about having chosen
T = [{"n": 1, "file": "1", "title": "Ёлка на площади", "by": "Kot", "name": "IMG_4.jpg", "view": "Большая ёлка с огнями"}, {"n": 2, "file": "2", "title": "Ёлка дома", "by": "Kot", "name": "IMG_5.jpg", "view": "Маленькая ёлка у окна"}, {"n": 3, "file": "3", "title": "Сад", "by": "Kot", "name": "a.jpg", "view": "Сад у дома"}]
for m, two, one, none in ((facts, "как лучше снять то фото с ёлкой?", "сотри место из фото ёлки на площади", ("да, её", "где это снято?", "как мне снять лучше?", "кто нарисовал эту картинку?")),
                          (E.facts, "how can I take that photo with the tree better?", "wipe the location from the photo of the tree on the square", ("yes, that one", "where was this taken?", "any tips?", "who drew this picture?"))):
    P2 = T if m is facts else [{**T[0], "title": "Tree on the square", "view": "A big tree with lights"}, {**T[1], "title": "Tree at home", "view": "A small tree by a window"}, {**T[2], "title": "Garden", "view": "A garden by a house"}]
    w = lambda t: sorted(e["n"] for e in m.named(t, P2, P2, True)); assert w(two) == [1, 2] and w(one) == [1] and not any(map(w, none)), [w(t) for t in (two, one, *none)]

# --- an older picture is shown, for she may have remembered a wrong one, and nothing is wiped before the person has seen it
for m, done, ask_it in ((facts, "Готово, №1", "Спроси"), (E.facts, "Done, №1", "Ask only one thing")):
    b, hung = book(), []; b.all.append({**b.all[0], "n": 3, "file": "3.jpg", "title": "Сад зимой"}); shutil.copy(b.folder / "1.jpg", b.folder / "3.jpg"); there = lambda: "place" in facts.study(b.folder / "originals/1.jpg")
    use = lambda do, words, picture="", who=KOT, alone=False: m.use(b, {"do": do, "picture": picture}, who, who.uid, alone, words, lambda e, under: hung.append(e["n"]))
    out = use("tell", "a", "саду"); assert sorted(hung) == [1, 3] and "№1" in out and "№3" in out and "Canon" not in out; hung.clear()  # two that fit: both hang, and she does not pick one by herself
    use("tell", "a", "№1"); assert not hung; m.new_message(b)
    out = use("wipe", "b", "№1"); assert ask_it in out and hung == [1] and there(); out = use("wipe", "b", "№1"); assert ask_it in out and there()  # not even if her mind insists
    m.new_message(b); hung.clear()
    assert done in use("wipe", "yes", "№1") and not there() and hung == [1]
    hung.clear(); m.new_message(b); use("tell", "c", "№2"); assert hung == [2]; m.new_message(b); use("tell", "d", "№2"); assert hung == [2]  # once is enough while it is spoken of
    m.new_message(b); use("tell", "e №3", "№3"); assert hung == [2]  # the person has said the number
    s = book(secret=True); b = s; hung.clear(); out = use("tell", "a", "№1", alone=True); assert not hung and "Canon" in out and ("повесить её нельзя" in out or "may not be hung" in out)
b = book()
assert "Готово, №1" in facts.use(b, {"do": "wipe", "picture": "№1"}, KOT, KOT.uid, False, "сотри с №1", None)

# --- pictures from before this: what is known is written down once, and the rest is left as it was
import album
A = album.Album(pathlib.Path(tempfile.mkdtemp())); (A.folder / "originals").mkdir(); shutil.copy(vrcx, A.folder / "originals/c.png")
OLD = [{"file": "a.jpg", "given": "VRChat_2026-12-26_22-04-52.105_3840x2160", "title": "Крыша"}, {"file": "b.jpg", "given": "Photo"}, {"file": "c.jpg", "given": "Photo", "id": None}, {"file": "d.jpg", "message": "VRChat"}]
(A.folder / "album.jsonl").write_text("".join(json.dumps(e, ensure_ascii=False) + "\n" for e in OLD))
assert facts.catch_up(A) == 2 and facts.catch_up(A) == 0; new = [{k: v for k, v in e.items() if k != "n"} for e in A.entries()]
assert new == [{**OLD[0], "taken": {"app": "VRChat", "taken": "2026-12-26 22:04"}}, OLD[1], {**OLD[2], "taken": {"app": "VRChat", "world": "Black Cat"}}, OLD[3]]

# --- the program looks by itself before she answers: a mind may answer without looking
for m, t in ((facts, dict(tree="Ёлка на площади", home="Ёлка дома", garden="Сад", two="как лучше снять то фото с ёлкой?", one="ту, что дома", next="а сад?", story="я сегодня долго гулял по нашему саду", wipe="сотри место из фото ёлки на площади", no="нет, не её", yes="да, её", talk="привет, как дела?", teach="научи меня фотографировать")),
             (E.facts, dict(tree="Tree on the square", home="Tree at home", garden="Garden", two="how can I take that photo with the tree better?", one="the one at home", next="and the garden?", story="today I took a long walk in our garden", wipe="wipe the location from the photo of the tree on the square", no="no, not that one", yes="yes, that one", talk="hello, how are you?", teach="teach me photography"))):
    b, hung = book(), []; e = b.all[0]; b.all[:] = [{**e, "n": n, "file": f"{n}.jpg", "title": t[k], "view": ""} for n, k in enumerate(("tree", "home", "garden"), 1)]
    for n in (2, 3): shutil.copy(b.folder / "1.jpg", b.folder / f"{n}.jpg"); shutil.copy(b.folder / "originals/1.jpg", b.folder / f"originals/{n}.jpg")
    def says(k): hung.clear(); return m.beforehand(b, t[k], KOT, "U-Kot", False, lambda e, under: hung.append(e["n"]), False)
    left = lambda: ["place" in facts.study(b.folder / f"originals/{n}.jpg") for n in (1, 2, 3)]
    assert not says("talk") and not says("teach") and not hung
    assert says("two") and sorted(hung) == [1, 2]; assert "№2" in says("one") and hung == [2]; assert "№3" in says("next") and hung == [3]; assert not says("story") and not hung
    assert says("wipe") and hung == [1] and all(left()); assert not says("no") and all(left()); assert not says("yes") and all(left())  # a "yes" to something else wipes nothing
    b.spoken_of.clear(); assert says("wipe") and all(left()); assert says("yes") and left() == [False, True, True] and hung == [1]

# --- the list of what is not to be shown
facts.BARRED = E.facts.BARRED = box / "blocked_artists.txt"; b = book(); hung = []; art = b.all[1]; assert not facts.barred(art)
for line, out in (("Shikaro  # asked on 2026-12-28", True), ("# shikaro", False), ("1587612032.shikaro_2020shikrefsfw.png", False), ("1587612032.shikaro_2020shikrefsfw", True), ("shik", False), ("\n", False)):
    facts.BARRED.write_text(line + "\n"); assert facts.barred(art) == out, line
facts.BARRED.write_text("1587612032.shikaro_2020shikrefsfw\n"); assert facts.barred({"name": "1587612032.shikaro_2020shikrefsfw.png"}); hung.clear()
out = E.facts.use(b, {"do": "show", "picture": "shikaro"}, KOT, KOT.uid, False, "show it", lambda *a: hung.append(a)); assert "asked not to" in out and "shikaro" in out and not hung  # she may talk about it

# --- who drew it, asked of FuzzySearch
def hit(artist, distance=0, site="FurAffinity", rating="general", at="2020-04-23T04:20:00Z", n=7): return {"site_id_str": str(n), "artists": [artist], "distance": distance, "site": site, "rating": rating, "posted_at": at}
C = finder.choose
assert C([]) == C([hit("a", 8)]) == C([hit("", 0)]) == C([None, {"distance": "x"}]) == {}
o = C([hit("friend", at="2021-01-01T00:00:00Z"), hit("painter"), hit("far", 5)]); assert C([hit("owner", site="Twitter"), hit("painter", 3)])["others"] and (o["artist"], o["others"], o["sure"], o["adult"]) == ("painter", ["friend"], True, False) and o["link"] == "https://www.furaffinity.net/view/7/"
o = C([hit("poster"), hit("Painter", 1, "e621", at="2022-01-01T00:00:00Z")]); assert o["artist"] == "Painter" and o["link"] == "https://e621.net/posts/7"  # e621 names the artist, not the poster
o = C([hit("first"), hit("Kiva~", at="2022-01-01T00:00:00Z"), hit("_kiva_", site="Weasyl", at="2023-01-01T00:00:00Z")]); assert o["artist"] == "Kiva~" and o["others"] == ["first"] and not o["named"]  # who has it on two sites
o = C([{**hit("x", site="e621"), "artists": ["conditional_dnp", "mouse_(artist)"]}]); assert o["artist"] == "mouse" and o["named"] and "others" not in o
assert not C([hit("a", 5)])["sure"] and C([hit("a", rating="adult")])["adult"] and not C([hit("a"), hit("a", site="Twitter", rating="adult")])["adult"] and "others" not in C([hit("a"), hit("A", 1)])
for m, who_drew, plain_ask in ((facts, "кто это нарисовал?", "расскажи о файле"), (E.facts, "who drew this?", "tell me about the file")):
    m.BARRED = box / "blocked_artists.txt"; m.BARRED.write_text(""); sent, hung, found = [], [], []; answer = [[hit("painter", rating="adult"), hit("friend", at="2021-01-01T00:00:00Z")]]
    m.finder.ready = lambda: True; m.finder.find = lambda f: sent.append(f) or (None if answer[0] is None else finder.choose(answer[0]))
    b = book(); art = b.all[1]; art.update(given="mouse", name="mouse.png"); b.change = lambda c: found.append(c)
    use = lambda words, picture, do="tell", alone=False: m.use(b, {"do": do, "picture": picture}, KOT, KOT.uid, alone, words, lambda *a: hung.append(a))
    use(plain_ask, "№2"); assert not sent  # only for the asking
    use(who_drew, "№1"); assert not sent  # a photo from a camera
    art["secret"] = True; art["key"] = KOT.uid; use(who_drew, "№2", alone=True); assert not sent; art["secret"] = False
    answer.append(answer.pop(0)); answer.insert(0, None); out = use(who_drew, "№2"); assert len(sent) == 1 and "FuzzySearch" in out and "found" not in art; answer.pop(0)  # it does not answer: asked again next time
    hung.clear(); out = use(who_drew, "№2", "show"); assert len(sent) == 2 and "painter" in out and "friend" in out and not hung and found == [{"2.jpg": {"found": art["found"]}}]  # for adults: told, not hung
    use(who_drew, "№2"); assert len(sent) == 2  # once is enough
    art["found"]["adult"] = False; use(who_drew, "№2", "show"); assert "painter" in str(hung[-1]) and "furaffinity.net/view/7" in str(hung[-1])
    m.BARRED.write_text("painter\n"); assert m.barred(art)
    shot = {"file": str(b.folder / "2.jpg"), "given": "mouse", "name": "mouse.png", "facts": {}}; sent.clear()
    assert not m.drawn_by(b, shot, KOT, KOT.uid, plain_ask, False) and not sent
    assert "painter" not in m.drawn_by(b, shot, KOT, KOT.uid, who_drew, True) and not sent
    assert "painter" in m.drawn_by(b, shot, KOT, KOT.uid, who_drew, False) and len(sent) == 1 and shot["found"]["artist"] == "painter"
    assert not m.drawn_by(b, {**shot, "name": "1587612032.shikaro_2020shikrefsfw.png"}, KOT, KOT.uid, who_drew, False) and len(sent) == 1
print("ALL OK")
