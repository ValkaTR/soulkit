"""The compass she gives away: who gets one and when, what stands on it, and that one nobody takes goes. No Resonite, no model."""
import standin
import json, pathlib, sys, types
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import character, compass, live, places, tongue

E = tongue.family("en")
for t in ("дай компас", "Можно мне компас?", "у тебя есть компас?", "компас пожалуйста", "я потерял компас"): assert compass.asked(t), t
for t in ("компас сломался", "мне не нужен компас", "дай сыр", "где север?"): assert not compass.asked(t), t
for t in ("give me a compass", "can I have the compass?", "I lost my compass"): assert E.compass.asked(t), t
assert not E.compass.asked("I don't need a compass") and not E.compass.asked("a compass is round") and E.compass.SIDES == ("N", "E", "S", "W") and not tongue.RUSSIAN.search(E.compass.GIVEN + E.compass.HAS + E.compass.FAILED)

# what is built: every part has a place to hang, every reference is there, the letters stand on their sides
plan, looks = compass.spec({"x": 0, "y": 1, "z": 0}, compass.turn(-50, 30), E.compass.SIDES)
slots = plan["slots"]; ids = [s["id"] for s in slots] + [c["id"] for s in slots for c in s["components"]]; assert len(ids) == len(set(ids))
refs = [m[1:] for s in slots for c in s["components"] for m in c["members"].values() if isinstance(m, str) and m.startswith("@")] + [s["parent"][1:] for s in slots if s["parent"] != "Root"]
assert set(refs) <= set(ids) and set(looks) | set(looks.values()) <= set(ids) and len(looks) == sum(c["type"] == "MeshRenderer" for s in slots for c in s["components"])
side = {s["name"]: (round(s["position"]["x"], 3), round(s["position"]["z"], 3)) for s in slots if s["name"].startswith("Side")}
assert side == {"Side N": (0, .038), "Side E": (.038, 0), "Side S": (0, -.038), "Side W": (-.038, 0)}, side
q = compass.turn(-50, 30); assert abs(sum(x * x for x in q.values()) - 1) < 1e-9 and abs(places.yaw(compass.turn(0, 137)) - 137) < 1e-6

class World:
    """Builds in numbers."""
    lost, bad = False, None
    def __init__(self): self.did, self.n, self.at = [], 0, {}
    def call(self, tool, **a):
        self.did.append((tool, a))
        if tool == "bulk_build":
            self.n += 1; self.at[f"compass{self.n}"] = ("Root", a["spec"]["slots"][0]["position"])
            return {"ids": {i: f"{i}{self.n}" for i in ids}, "memberErrors": self.bad}
        if tool == "get_slot": return {"parent": self.at[a["id"]][0], "name": "Root"} if a["id"] in self.at else {"name": a["id"], "components": []}
        if tool == "get_slot_transform": return {"global": {"position": self.at[a["id"]][1]}}
        return {}
compass.fluxkit = types.SimpleNamespace(drive=lambda w, node, target, field: w.did.append(("drive", (node, target, field))))
w = World(); C = compass.Compass(w); C.watch = lambda *a: None; eye = {"x": 0, "y": 1.7, "z": 0}
assert C.due("a") and C.give("a", eye, 90, now=100) and not C.due("a") and C.due("b") and ("drive", ("drive1", "card1", "Rotation")) in w.did
at = w.at["compass1"][1]; assert abs(at["x"] - compass.AHEAD) < 1e-9 and abs(at["z"]) < 1e-9 and at["y"] < 1.7, "in front of whoever looks along x"
assert not C.give("a", eye, 90, now=120) and w.n == 1, "one a minute"
assert C.give("a", eye, 0, now=200) and ("destroy", {"id": "compass1", "undoable": False}) in w.did, "the one nobody took goes when there is a new one"
w.at["compass2"] = ("Hand", w.at["compass2"][1]); w.did.clear(); get = w.call; w.call = lambda tool, **a: {"name": "Holder", "parent": "x"} if a.get("id") == "Hand" else get(tool, **a)
assert C.give("a", eye, 0, now=300) and not any(t == "destroy" for t, _ in w.did), "one in a hand is theirs"
w.bad = ["x"]
try: C.give("b", eye, 0, now=300); raise SystemExit("must fail")
except ValueError: assert w.did[-1][0] == "destroy" and C.due("b"), "a broken one is not left behind"

# when she gives one: on request, or once for the way to something far off
def gift(text, far=0, on=True, fails=False):
    def give(key, eye, look, sides):
        if fails: raise RuntimeError("no")
        given.append((key, look, sides)); return True
    given = []; me = types.SimpleNamespace(compass=types.SimpleNamespace(give=give, due=lambda key: key == "new"), setting=lambda n, usual: on, looks=lambda u: (eye, 45))
    return live.Life.gift(me, who, text, eye, {}, far), given
who = "new"; assert gift("где Мила?", 40) == (character.me.gender(compass.GIVEN), [("new", 45, compass.SIDES)]) and gift("где Мила?", 5) == gift("дай компас", on=False) == ("", [])
who = "old"; assert gift("где Мила?", 40) == ("", []) and gift("дай компас")[1] and gift("дай компас", fails=True)[0] == character.me.gender(compass.FAILED)
print("ok")
