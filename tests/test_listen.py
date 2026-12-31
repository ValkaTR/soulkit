"""Checks the button «Говорить» without Resonite and without the speech model: only the one who pressed is heard, and nothing is recorded by accident."""
import standin
import json, pathlib, sys, tempfile, time, types, wave
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import character, listen, live

home = pathlib.Path(tempfile.mkdtemp()); (home / "config.json").write_text('{"keep_recordings": true}')
listen.PAUSE, listen.TWICE, listen.TAP, listen.QUIET, listen.START = .4, .15, .25, 1.0, 1.6
KOT, MILA, VALKA = live.Who("Kot", "U-Kot"), live.Who("Mila", "U-Mila"), live.Who("ValkaTR", "U-V", True)


class World:
    """One microphone. talks: for how many seconds somebody speaks."""
    def __init__(self): self.calls, self.on, self.uid, self.talks, self.end, self.mode, self.label = [], 0, "U-Kot", .3, None, "Normal", []
    def status(self):
        t = time.time() - self.on
        return {"listening": self.end is None and t < 60, "userId": self.uid, "voiceMode": self.mode, "seconds": t, "left": 60 - t, "level": .5 * (t < self.talks), "peak": .5 * bool(self.talks),
                "quietFor": max(0, t - self.talks), "lostSamples": 0, "ended": self.end}
    def call(self, tool, world=True, **a):
        if tool == "run_batch": self.label.append(a["ops"][0]["args"]["members"]["Content"]); return
        self.calls.append((tool, a))
        if tool == "voice_start": self.on = time.time()
        if tool == "voice_stop":
            self.end = self.end or "stopped"
            if "path" in a:
                with wave.open(a["path"], "wb") as f: f.setnchannels(1); f.setsampwidth(2); f.setframerate(48000); f.writeframes(b"\1\0" * 4800)
        return self.status()


def new(**k):
    global w, L, heard, said, text
    w, heard, said, text = World(), [], [], {"text": "привет,  Душа", "speech": 1.0, "seconds": 2.0}
    for a, b in k.items(): setattr(w, a, b)
    L = listen.Listener(w, "t", "i", home, lambda *a: heard.append(a), said.append, types.SimpleNamespace(hear=lambda wav: text, ready=lambda: None, close=lambda: None))


def wait(limit=4):
    end = time.time() + limit
    while L.who and time.time() < end: time.sleep(.01)
    time.sleep(.05)  # the words are passed on just after that


tools = lambda: [c for c, _ in w.calls if c != "voice_status"]
kept = lambda: len(list((home / "recordings").glob("*.flac")) + list((home / "recordings").glob("*.wav"))) if (home / "recordings").exists() else 0

# she stops by herself after silence, and the words arrive with the one who said them
new(); L.wake(lambda: True); assert w.label == ["Говорить"] and L.press(KOT); wait()
assert [(a.uid, b) for a, b, _ in heard] == [("U-Kot", "привет, Душа")] and heard[0][2]["recording"] and kept() == 1 and tools() == ["voice_start", "voice_stop"] and w.calls[0][1]["user"] == "U-Kot"
assert "Kot" in w.label[1] and "Осталось 60 с" in w.label[1] and w.label[-2:] == ["Разбираю слова...", "Говорить"]
assert not L.press(KOT); time.sleep(.5); assert L.press(KOT); wait()  # a late «Готово» starts nothing
seen = []; new(); L.also = lambda c, left: seen.append((c, left)); L.press(KOT); wait(); assert seen[0] == (listen.LISTENS, 60) and [c for c, _ in seen][-2:] == [listen.THINKS, listen.IDLE]  # others can follow the button

# the same person ends it; a double press and other people do not
new(talks=9); t = time.time(); L.press(KOT); assert not L.press(KOT) and not L.press(MILA); time.sleep(.3); L.press(MILA); assert not L.done; L.press(KOT); wait(); assert len(heard) == 1 and time.time() - t < 1

# the host is the local user; nobody else's voice is taken
new(uid="U-V"); L.press(VALKA); wait(); assert w.calls[0][1]["user"] == "local" and heard
n = kept(); new(uid="U-Mila"); L.press(KOT); wait(); assert not heard and w.calls[-1] == ("voice_stop", {"discard": True}) and kept() == n and said

# silence, a muted microphone, no words, somebody who left, a failure
t = time.time(); new(talks=0); L.press(KOT); wait(); assert not heard and "Проверь" in said[0] and kept() == n and L.missed == listen.SILENT and 1.5 < time.time() - t < 2.5  # more time for the first word
new(talks=0, mode="Mute"); L.press(KOT); wait(); assert "выключен микрофон" in said[0] and L.missed == listen.MUTED and "Включи микрофон, Kot" in w.label[0]
new(); text["text"] = " "; L.press(KOT); wait(); assert not heard and "не разобрала" in said[0] and L.missed == listen.UNCLEAR; time.sleep(.5); text["text"] = "да"; L.press(KOT); wait(); assert heard and L.missed is None
for said_, want in (("Расскажи шутку про патогенов.", "Расскажи шутку про протогенов."), ("Патоген пришёл", "Протоген пришёл"), ("мой протаген", "мой протоген"), ("a joke about pathogens", "a joke about protogens"), ("патогены и вирусы", "патогены и вирусы"), ("патогенный", "патогенный"), ("привет", "привет")): assert listen.meant(said_) == want, said_
# only touched: pressed again before a second is over. Nothing is said, kept or sent; a microphone that brings nothing is still told of
was, listen.TAP = listen.TAP, 5; n = kept(); new(talks=9); L.press(KOT); time.sleep(.25); L.press(KOT); wait(); assert not heard and not said and kept() == n and L.missed is None and w.label[-1] == "Говорить"
new(talks=0, mode="Mute"); L.press(KOT); wait(); assert "выключен микрофон" in said[0]; listen.TAP = was
n = kept(); new(end="user left"); L.press(KOT); wait(); assert not heard and not said and kept() == n
new(); L.hearing.hear = lambda wav: 1 / 0; L.press(KOT); wait(); assert not heard and "Попробуй ещё раз" in said[0] and kept() == n + 1 and "ZeroDivisionError" in (home / "recordings/recordings.jsonl").read_text().splitlines()[-1]
(home / "config.json").write_text('{"keep_recordings": false}'); new(); L.press(KOT); wait(); assert heard[0][2]["recording"] is None and kept() == n + 1

# good night in the middle: thrown away. No room or no program: a grey button that does nothing
new(talks=9); L.press(KOT); time.sleep(.2); L.close(); wait(); assert not heard and w.calls[-1] == ("voice_stop", {"discard": True}) and not L.press(KOT)
new(); L.wake(lambda: False); assert w.label == ["Говорить: сейчас не слышу"] and not L.press(KOT) and not w.calls

# «Говорить без ответа»: the button that was pressed is red, the other one stays, and afterwards both are as before
class Two(World):
    """Two buttons: what each of them shows, and everything they ever showed."""
    def __init__(self): super().__init__(); self.look, self.past = {}, []
    def call(self, tool, world=True, **a):
        if tool != "run_batch": return super().call(tool, world, **a)
        for o in a["ops"]:
            m = o["args"]["members"]; v = m.get("Content") or "%02x%02x%02x" % tuple(round(m["Tint"]["baseColor"][c] * 255) for c in "rgb")
            self.look[o["args"]["id"]] = v; self.past.append((o["args"]["id"], v))
def two(**k):
    global w
    new(); w = Two(); [setattr(w, a, b) for a, b in k.items()]; L.w, L.small = w, ("st", "si"); L.wake(lambda: True); w.past.clear()
free = {"t": "Говорить", "i": listen.IDLE, "st": "Говорить\nбез ответа", "si": listen.SMALL}
two(); assert w.look == free; seen = []; L.also = lambda c, left: seen.append(c); L.press(KOT, True); wait()
assert heard and w.look == free and not [v for i, v in w.past if i in "ti"] and [v for i, v in w.past if i == "si"] == [listen.LISTENS] * (len([v for i, v in w.past if i == "si"]) - 2) + [listen.THINKS, listen.SMALL], w.past
assert "Kot" in w.past[0][1] and "Готово" in w.past[0][1] and "60" in w.past[0][1] and seen[0] == listen.LISTENS and seen[-1] == listen.IDLE
two(); L.press(KOT); wait(); assert w.look == free and not [v for i, v in w.past if i in ("st", "si")]  # and the other way round
two(talks=9); L.press(KOT, True); time.sleep(.3); L.again(); assert w.look["i"] == listen.IDLE and w.look["si"] == listen.LISTENS; L.press(KOT); wait(); assert len(heard) == 1 and w.look == free  # the big one ends it too
L.deaf(); assert w.look["i"] == w.look["si"] == listen.DEAF; L.idle(); assert w.look == free

# the program behind it breaks once: it is started again
H = listen.Hearing(home); fake = home / "fake.py"
fake.write_text("import sys,json,os\nprint(json.dumps({'ready':1}),flush=True)\nfor l in sys.stdin:\n  if not os.path.exists(%r): open(%r,'w'); sys.exit(1)\n  print(json.dumps({'text':'да'}),flush=True)" % ((str(home / "once"),) * 2))
real = listen.subprocess.Popen; listen.subprocess.Popen = lambda a, **k: real([sys.executable, str(fake)], **k)
assert H.hear("x.wav") == {"text": "да"}
# another model while she is awake: the program begins again, with the folder that is chosen
was = H.p; listen.models.ears = lambda name: (home / name if name else None, 0); (home / "config.json").write_text(json.dumps({**character.settings(home), "hearing_model": "turbo"})); args = []; listen.subprocess.Popen = lambda a, **k: args.append(a) or real([sys.executable, str(fake)], **k)
H.anew(lambda: True); assert was.poll() is not None and H.p is not was and args[0][-1] == home / "turbo" and H.hear("x.wav") == {"text": "да"}
try: H.anew(lambda: False); raise SystemError
except RuntimeError: assert H.p.poll() is not None
assert H.hear("x.wav") == {"text": "да"}; H.close()  # and by itself when it is needed
print("LISTEN OK")
