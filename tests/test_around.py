"""Checks «Послушать мир» without Resonite and without the tagger: one recording at a time, what is left out, that her ears always close, and how it reaches her mind."""
import standin
import datetime, json, pathlib, sys, tempfile, time
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import around, live, mind, plate

plate.HEARS = pathlib.Path(__file__)  # as if the model for sounds were there
around.PAUSE, around.TWICE, around.TAP = .3, .1, 1
home = pathlib.Path(tempfile.mkdtemp()); (home / "config.json").write_text('{"keep_recordings": true}')
KOT, MILA = live.Who("Kot", "U-Kot"), live.Who("Mila", "U-Mila")
R = {"seconds": 15, "heard": 15, "loud": -45, "swing": 5, "pauses": 0, "middle_hz": 900, "noisy": .5, "strikes": 0, "course": [-45] * 6, "tags": [["Wind", .7, .8]]}
plate.study = lambda file, hear: (seen.append(pathlib.Path(file).read_bytes()), (R, "sound", plate.report(R)))[1]


class World:
    def __init__(self, lasts=.4, old=False, focused=True, seconds=15): self.calls, self.look, self.field, self.lasts, self.old, self.focused, self.seconds, self.began = [], [], "привет", lasts, old, focused, seconds, 0
    def members(self, i): return {"Content": {"value": self.field}}
    def set(self, i, Content): assert i == "m"; self.field = Content
    def call(self, tool, **a):
        if tool == "run_batch": self.look.append(tuple(o["args"]["members"].get("Content") or o["args"]["members"]["Tint"] for o in a["ops"])); return {}
        if self.old: raise live.Gone("Unknown tool")
        self.calls.append((tool, a))
        if tool == "world_sound_start":
            if not self.focused: raise live.Gone("This world is not focused")
            self.began = time.time()
        if tool == "world_sound_status": left = self.lasts - (time.time() - self.began); return {"listening": left > 0, "left": max(0, left)}
        if tool == "world_sound_stop":
            if "path" in a: pathlib.Path(a["path"]).write_bytes(b"RIFF")
            return {"seconds": self.seconds, "things": 2, "peak": .1}
        return {}


def new(**k):
    global w, A, given, said, seen
    w, given, said, seen = World(**k), [], [], []
    A = around.Around(w, {"msg": "m", "t": "t", "i": "i"}, "nose", lambda: ["her", "camera"], home, lambda *a: given.append(a), said.append)
def wait():
    end = time.time() + 5
    while A.who and time.time() < end: time.sleep(.01)
    time.sleep(.05)
names = lambda: [c[0].split("_")[-1] for c in w.calls if not c[0].endswith("status")]

# one press: a limited recording at her nose, without herself; the words on the panel go along; the button is never red
new(); assert not [c for c in names()] and w.look[-1][0] == around.LISTEN
assert A.press(KOT, "привет") and not A.press(MILA); wait()
assert names() == ["start", "stop"] and w.calls[1][1] == {"slot": "nose", "exclude": ["her", "camera"], "maxSeconds": around.SECONDS} and w.field is None and seen == [b"RIFF"]
who, got = given[0]; assert not given[1:] and who is KOT and got["text"] == "привет" and got["around"] and "Wind" in got["report"] and got["kind"] == "sound" and not said
kept = [json.loads(l) for l in (home / "sounds/sounds.jsonl").open()]; assert kept[0]["file"] == got["file"] and kept[0]["id"] == "U-Kot" and kept[0]["around"] and (home / "sounds" / got["file"]).exists()
assert "ещё" in w.look[1][0] and [l[0] for l in w.look[-2:]] == [around.THINKS, around.LISTEN] and not any(l[1] == plate.tint(plate.listen.LISTENS) for l in w.look)
assert not A.press(KOT)  # it rests

# a second press ends it sooner
new(lasts=30); A.press(KOT); time.sleep(.25); A.press(KOT); wait(); assert names() == ["start", "stop"] and given

# while she works out what it was, «Стоп» held for three seconds forgets it: no answer, nothing kept, the words are back
quick = plate.study; plate.study = lambda *a: (time.sleep(.4), quick(*a))[1]
L = live.Life.__new__(live.Life); L.quiet, L.answering, L.ears, L.mouth, L.aloud = live.threading.RLock(), False, None, None, False
new(lasts=.1); L.around = A; n = len((home / "sounds/sounds.jsonl").read_text()); A.press(KOT, "привет"); assert L.records() == {live.AROUND} and not L.taken_up() and not A.drop()
time.sleep(.55); assert A.thinks and L.taken_up() and L.records() is None and not A.press(KOT); assert L.halt(KOT) and not L.taken_up() and not L.halt(KOT)
wait(); assert not given and not said and w.field == "привет" and len((home / "sounds/sounds.jsonl").read_text()) == n and not A.thinks
time.sleep(.3); A.press(KOT); wait(); assert given; plate.study = quick  # the next time counts again

# whatever goes wrong: her ears close, the words stay, and nothing reaches her
# only touched: nothing happened, and the words are back in their field
new(lasts=30, seconds=.7); A.press(KOT, "привет"); time.sleep(.25); A.press(KOT); wait(); assert not given and not said and w.field == "привет" and w.look[-1][0] == around.LISTEN and names()[-1] == "stop"
new(seconds=0); A.press(KOT, "привет"); wait(); assert not given and "не получилось" in said[0] and w.field == "привет" and names()[-1] == "stop"
new(focused=False); A.press(KOT, "привет"); wait(); assert not given and "смотрит в другой" in said[0] and w.field == "привет" and w.look[-1][0] == around.LISTEN
new(old=True); assert not A.can and w.look[-1][0] == around.CANNOT and not A.press(KOT) and "перезапуск" in said[0]
new(lasts=30); A.press(KOT); time.sleep(.15); A.close(); wait(); assert w.calls[-1] == ("world_sound_stop", {"world": None, "discard": True}) and not given and not seen
(home / "config.json").write_text('{"keep_recordings": false}'); n = len(list((home / "sounds").iterdir())); new(); A.press(KOT); wait(); assert given[0][1]["file"] is None and len(list((home / "sounds").iterdir())) == n

# her mind: a guess, about the world and not a gift, and she knows that no people are in it
L = live.Life.__new__(live.Life); out = []
class Isk:
    def log(self, *a, **k): out.append((a, k))
    class people: key = staticmethod(lambda who: "U-Kot")
L.isk = Isk(); L.answer = lambda *a, **k: out.append((a, k)) or ("", False)
now = datetime.datetime.now().astimezone()
L.given(now, KOT, {**got, "text": ""}); (_, log), (a, k) = out; assert log["around"] and "мир" in a[2] and "Wind" in a[2] and "запись" not in a[2] and "нет людей" in k["aside"] and k["shown"] == "(звуки мира)"
out.clear(); L.given(now, KOT, {"name": "Х", "kind": "sound", "report": "r", "text": "что это?"}); assert "даёт тебе послушать запись «Х»" in out[1][0][2] and out[1][0][2].endswith("что это?") and "мир вокруг" not in out[1][1]["aside"] and "шуткой" in out[1][1]["aside"]
print("ok")
