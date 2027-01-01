"""things.py: what goes into her inventory, what comes out again and for whom, without Resonite."""
import standin
import os
import json, pathlib, re, sys, tempfile, types
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import live, mind, plate, things, tongue

for t in ("сохрани это в инвентарь", "сохрани это себе", "достань лампу", "что у тебя в инвентаре?", "выброси лампу", "save this please", "take out the lamp", "what's in your inventory?", "load the lamp"): assert things.called(t), t
for t in ("привет", "как дела?", "расскажи о себе", "hello there", "what is a mouse?"): assert not things.called(t), t
E = tongue.family("en").things; assert E.called("save this please") and not tongue.RUSSIAN.search(E.note() + json.dumps(E.tool(), ensure_ascii=False))

home, users = pathlib.Path(tempfile.mkdtemp()), [{"id": "U-H", "isLocal": True, "rootSlot": {"$ref": "R"}, "headPosition": {"x": 0, "y": 1.6, "z": 0}}]
class World:
    def __init__(self): self.done, self.parts, self.size, self.fail = [], [], 1000, None
    def call(self, tool, **a):
        self.done.append((tool, a))
        if self.fail == tool: pathlib.Path(a["path"]).write_bytes(b"half"); raise RuntimeError("no")
        if tool == "find_components": return {"matches": self.parts}
        if tool == "get_slot_transform": return {"global": {"position": {"x": 1, "y": 1, "z": 1}, "rotation": {"x": 0, "y": 0, "z": 0, "w": 1}, "scale": {"x": 2, "y": 2, "z": 2}}}
        if tool == "export_package": pathlib.Path(a["path"]).write_bytes(b"x" * self.size); return {}
        if tool == "import_package": assert pathlib.Path(a["path"]).exists(); return {"root": {"$ref": "NEW"}}
        if tool == "stat":
            if self.gone: raise RuntimeError("stat: No element with RefID NEW in world")
            return {"path": self.at}
        return {}
    gone, at = False, "Root/Лампа"
    def members(self, i): return {"CanExport": {"value": self.may}}
w, on = World(), {"id": "ID1", "name": "Лампа", "what": None, "file": None}
P = types.SimpleNamespace(there=lambda: on, table=None)
T = things.Things(w, home, lambda: P, lambda who: {"x": 0, "y": 1.2, "z": .8} if who.name != "Console" else None)
H, K = live.Who("Host", "U-H", True), live.Who("Kot", "U-K")
def use(do, name="", who=H, secret=False, alone=False): return T.use({"do": do, "name": name}, who, who.uid, secret, alone)
files = lambda: sorted(f.name for f in (home / "myobjectbank").glob("*.resonitepackage")) if (home / "myobjectbank").exists() else []

assert "пусто" in use("list") and "пусто" in use("load", "лампа") and not files()
assert use("save").startswith("Готово: «Лампа»") and len(files()) == 1 and (home / "myobjectbank" / files()[0]).stat().st_mode & 0o77 == 0 and (home / "myobjectbank/things.json").stat().st_mode & 0o77 == 0
assert use("load", "лампу").startswith("Готово: «Лампа»"); (tool, a) = w.done[-1]; assert tool == "update_slot" and a["id"] == "NEW" and a["scale"]["x"] == 2 and a["position"]["z"] == .8 and len(files()) == 1, "as big as it was, in front of whoever asks, and still kept"
assert "«Лампа 2»" in use("save") and "«синий чайник»" in use("save", "синий чайник", K) and use("load", "чайник").startswith("Готово") and "спроси, которую" in use("load", "ламп") and use("load", "Лампа").startswith("Готово") and "Есть:" in use("load", "самолёт")
assert "от Kot" in use("list") and "нет в мире" in use("load", "чайник", live.Who("Console", None))
# a copy goes back out of the world: the last one, or the one that is named, for whoever asked for it and for the host
was = T.out; T.out = []; assert "такой сейчас нет" in use("away"); T.out = was; use("load", "чайник", K); n = len(T.out); assert "такой сейчас нет" in use("away", "самолёт")
assert use("away", "Лампа", K).startswith("Ошибка") and use("away", "чайник", K).startswith("Готово") and w.done[-1] == ("destroy", {"id": "NEW"}) and len(T.out) == n - 1 and len(files()) == 3
w.at = "Root/User Kot (ID1)/Hand/Holder/Лампа"; assert "отпустить" in use("away") and w.done[-1][0] == "stat"; w.at = "Root/Лампа"
w.gone = True; assert "уже нет" in use("away") and len(T.out) == n - 2; w.gone = False; assert use("away").startswith("Готово: копии «Лампа»") and len(T.out) == n - 3
for t in ("что у тебя в хранилище?", "закинь в банк предметов", "положи в сундук", "what is in your storage?"): assert things.called(t), t
assert things.SAVES.search("убери это в хранилище") and not things.SAVES.search("убери её обратно") and things.called("убери это в хранилище")
for t in ("убери её обратно", "put it away"): assert things.called(t), t
# a picture on the turntable is made small there: its own size is kept
P.table = types.SimpleNamespace(on={"id": "ID1", "was": {"global": {"scale": {"x": 9, "y": 9, "z": 9}, "rotation": {"x": 0, "y": 0, "z": 0, "w": 1}}}}); use("save", "картина"); assert T.load()[-1]["scale"]["x"] == 9; P.table = None
# not hers to keep
n = files(); w.parts = [{"id": "L", "type": "License", "slotId": "ID1"}]; w.may = False; assert "не разрешил" in use("save") and files() == n; w.may = True; assert use("save", "можно").startswith("Готово"); n = files()
w.parts = [{"id": "A", "type": "SimpleAvatarProtection", "slotId": "ID1"}]; assert "аватар" in use("save") and files() == n; w.parts = []
w.size, things.HEAVY = 3000, 2000; assert "тяжёлая" in use("save") and files() == n; w.size, things.HEAVY = 1000, 10**8
w.fail = "export_package"; assert "не получилось" in use("save") and files() == n, "no half a thing stays"; w.fail = None
things.MOST, m = len(T.load()), things.MOST; assert "полон" in use("save") and files() == n; things.MOST = m
on, was = None, on; assert "ничего нет" in use("save"); on = was
# a secret stays between the two
assert use("save", "подарок", K, secret=True).startswith("Готово"); assert "подарок" not in use("list") and "такой вещи" in use("load", "подарок") and "подарок" not in use("list", who=K) and "подарок" in use("list", who=K, alone=True)
# throwing away, and «Забудь меня»
assert "только тот, кто" in use("delete", "Лампа", K) and "спроси, которую" in use("delete", "ламп") and use("delete", "Лампа 2").endswith("больше нет.") and use("delete", "синий чайник", K).startswith("Готово")
T.forget("U-K", "U-K"); left = T.load(); assert {x["by"]["key"] for x in left} == {"U-H"} and len(files()) == len(left)
assert (home / "myobjectbank/.gitignore").read_text() == "*\n"; os.rename(home / "myobjectbank", home / "things"); assert "инвентаре:" in use("list") and not (home / "things").exists(); (home / "myobjectbank" / left[0]["file"]).unlink(); assert "пропал" in use("load", left[0]["name"])
class Shut(Exception): closed = True
def shut(*a, **k): raise Shut
w.call, call = shut, w.call
try: use("save"); assert False
except Shut: w.call = call

# the plate gives the id of any thing, and her mind has the tool only when it is spoken of
assert plate.Plate.find.__doc__.count("id") >= 2
(home / "soul.md").write_text("Ты Душа."); (home / "config.json").write_text(json.dumps({"mind": "ollama", "ollama": {"model": "m"}, "log_messages": False}))
I = mind.Soul("ollama", home); names = lambda: [t[0] for t in I.toolbox()]; assert things.NAME not in names(); I.things = T; assert things.NAME not in names(); I.keeping = True; assert things.NAME in names()
I.asking = H, False, False; assert "В инвентаре" in I.use_tool(things.NAME, {"do": "list"}) and things.NAME in live.WORKS
# where it is put: before the eyes of whoever asks
L = live.Life.__new__(live.Life); L.w = types.SimpleNamespace(call=lambda t, **a: {"users": users}); L.looks = lambda u: (u["headPosition"], 90) if u else (None, None)
at = L.before_eyes(H); assert abs(at["x"] - things.REACH) < 1e-6 and abs(at["z"]) < 1e-6 and at["y"] < 1.6 and L.before_eyes(K) is None
print("all right")
