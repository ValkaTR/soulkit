"""Checks the pauses in her voice, with made-up sound. Needs numpy; no model."""
import standin
import pathlib, sys
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "voice"))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import mouth, pauses

R = 24000
tone = lambda s: (.5 * np.sin(np.arange(int(s * R)) * .1)).astype("float32")
hush = lambda s: (np.random.default_rng(1).normal(0, .0005, int(s * R))).astype("float32")
sec = lambda w: len(w) / R
near = lambda a, b: abs(a - b) < .03

w = pauses.even(np.concatenate([hush(.8), tone(1), hush(.3), tone(1), hush(.6)]), R)
assert near(sec(w), 2.3 + pauses.BEFORE + pauses.AFTER) and w.dtype == np.float32  # a short pause inside stays
w = pauses.even(np.concatenate([tone(1), hush(1.2), tone(1), hush(1.2), tone(1)]), R)
assert near(sec(w), 3 + 2 * pauses.INSIDE) and near((np.abs(w) > .01).mean() * sec(w), 3 * (np.abs(tone(1)) > .01).mean())  # no sound is lost
quiet = np.concatenate([hush(.3), tone(.3) * .05, tone(1), hush(.3)]); assert near(sec(pauses.even(quiet, R)), 1.3 + pauses.BEFORE + pauses.AFTER)  # a soft beginning stays
for w in (hush(0), hush(.05), np.zeros(R, "float32")): assert len(pauses.even(w, R)) == len(w)

# a long sentence is cut only when it would leave a gap, at a natural pause, and no word is lost
LONG = "Мне кажется, лучшая для мышей система та, где ни одна большая нога не затыкает норку, а сыр делится по-честному."
a, b = mouth.split(LONG, 1.4); assert a.endswith("система та,") and f"{a} {b}" == LONG
assert mouth.split(LONG, 9) == (LONG, "") and mouth.split("Мне сейчас тепло от этих слов.", 0) == ("Мне сейчас тепло от этих слов.", "")
plain = "Очень длинное предложение без единой запятой которое всё тянется и тянется до самого конца этой строки."; assert mouth.split(plain, 0) == (plain, "")

# the echo of her epic voice: it rings on after the last word and dies away, no louder than her voice may be, and her words stay as they were
import cathedral
dry = tone(1) * .4; w = cathedral.echo(dry, R)
loud = lambda x: float(np.sqrt((x ** 2).mean()))
assert 1.5 < sec(w) < 6 and w.dtype == np.float32 and np.abs(w).max() <= .95 and abs(w[-1]) < .001 and (w == cathedral.echo(dry, R)).all()
tail = w[len(dry):]; assert loud(tail[:R // 2]) > 2 * loud(tail[R:R + R // 2]) > 0 and .8 < loud(w[:R]) / loud(dry) < 1.6 and np.corrcoef(w[:R], dry)[0, 1] > .7
assert (cathedral.echo(np.zeros(R, "float32"), R) == 0).all() and np.abs(cathedral.echo(np.ones(R, "float32"), R)).max() <= .951
print("VOICE OK")

# the voice program breaks, or hangs: she loses a sentence, not her voice. A made-up program plays it
import os, tempfile, time, types
home = pathlib.Path(tempfile.mkdtemp()); (home / "voice/.venv/bin").mkdir(parents=True); os.symlink(sys.executable, home / "voice/.venv/bin/python")
(home / "voice/server.py").write_text("""import json, sys, time
print(json.dumps({"ready": True}), flush=True)
for l in sys.stdin:
    q = json.loads(l)
    if "бум" in q["text"]: sys.exit(1)
    if "виси" in q["text"]: time.sleep(60)
    open(q["out"], "w").write("x"); print(json.dumps({"out": q["out"], "seconds": .05}), flush=True)
""")
class World:
    def __init__(self): self.said, self.bad, self.runs = [], False, set()  # runs: players that were started and not stopped
    def call(self, tool, **a):
        if tool == "import_file":
            if self.bad: raise RuntimeError("the world is busy")
            return {"url": a["path"]}
        if tool == "call_method" and a["method"] == "Play": self.said.append(1); self.runs.add(a["target"][-1])
        if tool == "call_method" and a["method"] == "Stop": self.runs.discard(a["target"][-1])
        return {"value": True}
    def set(self, clip, **k): assert clip[-1] not in self.runs, "a player that was not stopped starts by itself with a longer clip"; self.set_ = getattr(self, "set_", 0) + 1
mouth.HERE, mouth.PAUSES, w, room = home, (.3, .3), World(), [True]
ask = mouth.Mouth.ask; mouth.Mouth.ask = lambda self, limit=120: ask(self, 5 if limit == 300 else 1)
m = mouth.Mouth(w, {f"{k}{n}": f"{k}{n}" for k in ("clip", "player") for n in range(mouth.PLAYERS)}, who=types.SimpleNamespace(home=home, voice_text="x", voice=""), room=lambda: room[0])
def until(f, limit=8):
    end = time.time() + limit
    while not f():
        assert time.time() < end, (m.busy, m.dead, m.hand); time.sleep(.02)
def speaks():
    n = len(w.said); m.say("привет"); until(lambda: len(w.said) == n + 1 and m.busy == 0)
speaks()
for _ in range(9): m.say("привет")  # each player gets its next clip only after it was stopped
until(lambda: m.busy == 0); assert len(w.said) == 10 and w.set_ == 10
for bad in ("бум", "виси"):
    for t in (bad, "и ещё", "и ещё"): m.say(t)
    until(lambda: m.dead); until(lambda: m.busy == 0); m.say("в тишину"); assert m.busy == 0  # meanwhile she answers in text
    until(lambda: not m.dead); speaks()
m.p.kill(); until(lambda: m.dead); until(lambda: not m.dead); speaks()  # it broke while nobody spoke
w.bad = True; m.say("раз"); until(lambda: m.busy == 0); w.bad = False; assert not m.dead; speaks()  # only the world stumbled
m.dir.cleanup(); speaks()  # the system tidied /tmp
room[0] = False; m.p.kill(); until(lambda: m.dead); time.sleep(1); assert m.dead; room[0] = True; until(lambda: not m.dead); speaks()  # no room on the card for a while
m.close(); assert m.p.poll() is not None
print("VOICE COMES BACK OK")
