"""A sword in the paw: «возьми меч», «банкай», «на плечо», see gear.py. No Resonite, no model."""
import standin
import json, pathlib, sys, tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import gear, live, steps

gear.ALIGN = 0
SWORD = {"name": "меч", "name_en": "sword", "title": "Клык", "words": r"меч\w*|клинок|sword", "file": "sword.resonitepackage", "post": True,
         "forms": [{"name": "Шикай", "words": "шикай|shikai"}, {"name": "Банкай", "name_en": "Bankai", "words": "бан ?кай|bankai"}]}
N = "Душа", "Души", "Soul"
a = lambda t: (r := gear.asked(t, N, [SWORD])) and (r[0], *(r[1:] if r[0] == gear.POSE else r[2:]))
for t in ("возьми меч", "Возьми меч в лапу!", "Душа, достань свой меч", "достань меч, пожалуйста", "обнажи клинок", "take your sword", "draw the sword!", "возьми меч в руки", "Так, возьми меч.", "Ну давай, возьми меч ещё раз", "так, а теперь возьми, пожалуйста, свой меч", "Окей, Душа, можешь взять меч?", "Хорошо. Возьми свой меч и встань рядом", "Okay, now take your sword please"): assert a(t) == ("take",), (t, a(t))
for t in ("убери меч", "спрячь меч обратно", "Убери меч в ножны.", "put your sword away", "put away the sword", "меч в ножны", "Так, убери меч.", "Ладно, убери уже свой меч", "ну всё, убери меч"): assert a(t) == ("away",), (t, a(t))
for t in ("Банкай!", "бан-кай", "покажи банкай", "сделай банкай", "bankai", "Душа, банкай!", "Так, банкай!", "давай банкай", "а теперь банкай"): assert a(t) == ("form", 1), (t, a(t))
assert a("шикай") == ("form", 0) and a("смени форму") == ("swap",) and a("смени форму меча") == ("swap",)
for t in ("на плечо", "меч на плечо", "положи меч на плечо", "sword on your shoulder"): assert a(t) == ("pose", "shoulder"), (t, a(t))
for t in ("в стойку", "встань в боевую стойку", "к бою!", "on guard"): assert a(t) == ("pose", "guard"), (t, a(t))
for t in ("запомни, как держишь меч", "запомни хват", "запомни как ты держишь меч", "remember how you hold the sword", "remember this grip"): assert a(t) == ("grip",), (t, a(t))
for t in ("не бери меч", "какой у тебя меч?", "что такое банкай?", "убери пьедестал", "возьми конфету", "меч красивый", "покажи, как ты держишь меч", "что будет, если взять меч?", "вчера я взял меч", "так, а какой у тебя меч?", "я купил меч", "don't take the sword", "положи руку на плечо Миле", "", "помаши лапкой"): assert a(t) is None, (t, a(t))
assert gear.asked("возьми меч", N, []) is None

class World:
    name, lost, old, host, me = "Дом", None, False, "U-HOST", None
    seen, myself = live.World.seen, live.World.myself  # as in the program: there "isLocal" is the host
    def __init__(self): self.did, self.i, self.equips, self.lies, self.seat, self.dead = [], 0, True, {"LAMP": "Lamp - Assets"}, "ME", False
    def call(self, tool, **k):
        self.did.append((tool, k))
        if self.old and tool in ("user_hold", "tool_press"): raise RuntimeError(f"Unknown tool '{tool}'")
        if tool == "tool_press" and not self.dead: self.i = 1 - self.i
        if tool == "get_slot": return {"parent": {"SWORD": self.seat, "HAND": "KOT"}.get(k["id"])}
        if tool == "get_component": return {"members": {"PROXY": {"Node": {"target": {"$ref": "DRIVE"}}, "Drive": {"target": {"$ref": "INDEX"}}}, "DRIVE": {"Value": {"target": {"$ref": "NODE"}}}, "S1": {"Node": {"target": {"$ref": "OTHER"}}}, "S2": {"Node": {"target": {"$ref": "NODE"}}}}[k["id"]]}
        if tool == "update_component" and k["id"] == "S2": self.i = k["members"]["Value"]
        if tool == "reflect_get" and k["path"] == "ActiveIndex": return {"value": {"$ref": "INDEX"}}
        if tool == "find_components" and "<int>" in k["typePattern"]: return {"matches": [{"id": "PROXY"}] if "Proxy" in k["typePattern"] else [{"id": "S1"}, {"id": "S2"}]}
        if tool == "import_package": self.lies["PARTS"] = "Sword - Assets"
        if tool == "destroy": self.lies.pop(k["id"], None)
        if tool == "ls": return {"children": [{"id": "A", "name": "Assets"}] if k["id"] == "Root" else [{"id": i, "name": n} for i, n in self.lies.items()]}
        if tool == "find_components" and k.get("rootId") == "HOST": return {"matches": [{"id": "HOST-L"}, {"id": "HOST-R"}]}  # the paws of the host are nobody's to fill
        kind = k.get("typePattern")
        return {"users": self.seen({"users": [{"id": "U-HOST", "isLocal": False, "rootSlot": {"$ref": "HOST"}}, {"id": "U-ME", "isLocal": True, "rootSlot": {"$ref": "ME"}}]}), "find_slots": {"matches": [{"id": "OLD" + k.get("rootId", ""), "tag": gear.TAG}, {"id": "X", "tag": "y"}]},
                "find_components": {"matches": [{"id": "HL"}, {"id": "HR"}] if kind == "^InteractionHandler$" else [{"id": "SW"}] if kind == "^BooleanSwitcher$" else [{"id": "TOOL"}]},
                "reflect_get": {"value": self.i if k.get("target") == "SW" else "Left" if k.get("target") == "HL" else "Right"}, "import_package": {"root": {"$ref": "SWORD"}},
                "get_slot_transform": {"global": {"position": dict(x=0, y=0, z=0)}, "local": {"position": dict(x=1, y=2, z=3), "rotation": dict(x=0, y=0, z=0, w=1), "scale": dict(x=1, y=1, z=1), "more": 1}},
                "call_method": {"returned": self.equips}}.get(tool, {})
    def of(self, *names): return [k for t, k in self.did if t in names]

home = pathlib.Path(tempfile.mkdtemp())
w, said = World(), []
g = gear.Gear(w, home, said.append); g.clear(); g.post(True); assert not w.did and g.card("ru", "возьми меч") == "" and gear.load(home) == []  # who has nothing notices nothing
(home / "gear").mkdir(); gear.keep(home, [SWORD]); assert (home / "gear/.gitignore").read_text() == "*\n"
g.clear(); assert [k["id"] for k in w.of("destroy")] == ["OLDME", "OLDA"]
do = lambda t, lang="ru", host=True: (said.clear(), w.did.clear(), g.do(gear.asked(t, N, g.all()), lang, host))[0] or list(said)
assert g.card("ru", "как дела?") == "" and "лапах пусто" in g.card("ru", "а оружие у тебя есть?") and "Put away" in g.card("en", "where is your sword?")
assert do("убери меч") == ["Сейчас у меня в лапе ничего нет."] and do("в стойку") == ["Сейчас у меня в лапе ничего нет."]
assert do("возьми меч") == ["Достаю меч."]; e = w.of("call_method")[0]; assert e["target"] == "HR" and e["method"] == "Equip" and e["args"] == [{"$ref": "TOOL"}, True] and w.of("user_hold")[0]["side"] == "right"
c = g.card("ru", "как дела?"); assert "В правой лапе" in c and "меч «Клык», Шикай" in c, c
assert g.free("right") == "left" and g.free("left") == "left" and do("возьми меч") == ["Меч уже у меня в лапе."] and not w.of("import_package")
assert do("банкай") == ["Банкай!"] and w.of("tool_press") == [{"side": "right", "button": "secondary"}] and "Банкай" in g.card("ru") and do("банкай") == ["Это уже Банкай."] and do("смени форму") == ["Шикай!"] and w.i == 0
assert do("на плечо") == ["На плечо."] and g.held()["pose"] == "shoulder"
assert "только хост" in do("запомни хват", host=False)[0] and "grip" not in g.all()[0]
assert do("запомни, как держишь меч") == ["Запоминаю: меч держу вот так."] and g.all()[0]["grip"]["right"] == {"position": dict(x=1, y=2, z=3), "rotation": dict(x=0, y=0, z=0, w=1), "scale": dict(x=1, y=1, z=1)}
g.post(False); assert g.held(), "the host has given it, so the end of the watch leaves it"
assert do("убери меч", "en") == ["Putting my sword away."] and not g.held() and [k["id"] for k in w.of("destroy")] == ["SWORD", "PARTS"] and w.lies == {"LAMP": "Lamp - Assets"} and w.of("user_hold") == [{"side": "right", "stop": True}] and g.free("right") == "right"
assert do("bankai!", "en") == ["Bankai!"] and g.held()["pose"] == "guard" and any(k.get("position") == dict(x=1, y=2, z=3) for k in w.of("update_slot")), "as the host has laid it"
w.name = "Кафе"; assert g.held() is None and not g.away(); w.name = "Дом"; g.away()
# on the watch, the left-handed, and when it does not work
g.post(True); assert g.held()["guard"]; g.post(False); assert not g.held()
steps.turn(home, "left"); assert do("возьми меч") and w.of("call_method")[0]["target"] == "HL" and "левой" in g.card("ru"); g.away()
w.equips = False; assert do("возьми меч") == ["Достаю меч.", "Не получается, меч не даётся в лапу."] and not g.held() and w.of("destroy") and w.of("user_hold")[-1].get("stop")
w.equips, w.i = True, 0
# nobody takes it by mistake; and whoever has it all the same loses it with the next order
assert do("возьми меч") and {"BlockRemoteEquip": True} in [k["members"] for k in w.of("update_component")] and {"Enabled": False} in [k["members"] for k in w.of("update_component")]
w.seat = "HAND"; assert do("на плечо") == ["Сейчас у меня в лапе ничего нет."] and "SWORD" in [k["id"] for k in w.of("destroy")] and not g.held()
w.seat = "ME"; assert do("возьми меч") == ["Достаю меч."]
# its own button does nothing: then the number behind it
w.dead = True; gear.Gear.becomes.__defaults__ = (.05,); assert do("банкай") == ["Банкай!"] and w.i == 1 and do("шикай") == ["Шикай!"] and w.i == 0; w.dead = False; g.away()
w.old = True; assert do("возьми меч") == ["Достаю меч."] and g.held() and "Обнови меня" in do("на плечо")[0] and do("банкай") == ["Банкай!"] and w.i == 1
(home / "gear/gear.json").write_text("[{"); assert gear.load(home) == []

print("снаряжение: всё хорошо")
