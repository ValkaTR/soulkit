"""Checks without a model and without Resonite: what is remembered of her own eyes and ears, listening by herself to things and voices, giving way to whoever presses a button, and one remark about what she sees and hears."""
import standin
import json, pathlib, sys, tempfile, threading, time, types
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import around, character, live, mind, plate, curious

home = pathlib.Path(tempfile.mkdtemp())
# --- remembered
assert curious.load(home) == {"eyes": False, "ears": "off"}
curious.save(home, True, eyes=True); curious.save(home, True, ears="all"); assert curious.load(home) == {"eyes": True, "ears": "world"}  # voices only by hand
curious.save(home, False, eyes=False); assert curious.load(home) == {"eyes": False, "ears": "off"}  # a guest wants her not to look
d = json.loads((home / "curious.json").read_text()); assert d["eyes"] and d["ears"] == "all"; (home / "curious.json").write_text(json.dumps({**d, "off": time.time() - 7 * 3600})); assert curious.load(home)["eyes"]
for bad in ("", "[1]", '{"eyes": 1, "ears": 5, "off": "x"}'): (home / "curious.json").write_text(bad); assert curious.load(home) == {"eyes": False, "ears": "off"}
curious.save(home, True, eyes=True); assert curious.load(home)["eyes"]; (home / "curious.json").unlink()


class Fake:
    """The mod: a world that sounds, and people who talk."""
    def __init__(self): self.calls, self.levels, self.world, self.mic, self.things, self.quiet, self.focused = [], {}, False, None, 1, 9, True
    def call(self, tool, **a):
        self.calls.append((tool, a))
        if tool == "world_sound_start":
            if not self.focused: raise RuntimeError("This world is not focused")
            assert not self.world; self.world = True
        if tool == "world_sound_stop":
            assert self.world; self.world = False
            if "path" in a: pathlib.Path(a["path"]).write_bytes(b"w")
            return {"seconds": 2, "things": self.things, "peak": .2}
        if tool == "voice_levels": return {"levels": self.levels}
        if tool == "voice_start": assert self.mic is None; self.mic = a["user"]
        if tool == "voice_stop":
            assert self.mic; who, self.mic = self.mic, None; self.levels = {k: v for k, v in self.levels.items() if k != ("U-V" if who == "local" else who)}
            if "path" in a: pathlib.Path(a["path"]).write_text(who)
        if tool.startswith("voice_s"): return {"listening": True, "quietFor": self.quiet if tool == "voice_status" else 0, "peak": .3, "seconds": 2, "userId": self.mic}
        return {"drawn": a}


people = {"U-V": ("ValkaTR", True), "U-Kot": ("Kot", False)}
around.SECONDS = 1.5; busy, shown = [False], []
studied = []; plate.study = lambda wav, hear: (studied.append(pathlib.Path(wav)), ({}, "music", "похоже на музыку"))[1]
w = Fake(); O = curious.Overhear(w, "nose", lambda: ["root"], lambda wav: f"слова от «{pathlib.Path(wav).read_text()}»", lambda: people, lambda: busy[0], shown.append)
def listen(voices):
    assert O.go(voices) and not O.go(voices); O.thread.join(10); assert not O.on() and not w.world and w.mic is None; return O.take()
# things only: no voice is even looked at
w.levels = {"U-V": .5}; got = listen(False); assert got["report"] == "похоже на музыку" and got["said"] == [] and not any(t.startswith("voice") for t, _ in w.calls) and not shown and not studied[-1].exists() and O.take() is None
# with voices: whoever is loudest first, the host as "local", never somebody she does not serve
w.calls.clear(); w.levels = {"U-V": .2, "U-Kot": .5, "U-Other": .9}; got = listen(True); assert got["said"] == [("Kot", "слова от U-Kot"), ("ValkaTR", "слова от local")] and shown == [True, False] * 2
assert [a["user"] for t, a in w.calls if t == "voice_start"] == ["U-Kot", "local"]
# silence, and a world that is not in front
w.things = 0; n = len(studied); assert listen(False) and len(studied) == n; w.things = 1; w.focused = False; w.levels = {"U-Kot": .5}; got = listen(True); assert got["report"] == "" and len(got["said"]) == 1; w.focused = True
# somebody presses a button: both recorders are free at once, and nothing stays
around.SECONDS = 30; w.levels, w.quiet = {"U-Kot": .5}, 0; O.go(True); time.sleep(.6); assert w.mic and w.world; t = time.time(); O.stop(); assert time.time() - t < 1 and not w.mic and not w.world; O.thread.join(3); assert O.take() is None
O.go(False); time.sleep(.3); busy[0] = True; O.thread.join(3); assert not O.on() and not w.world and O.take() is None; busy[0] = False

# --- the button, and one remark about both
L = live.Life.__new__(live.Life); told, bubbles, asked = [], [], []
V, KOT = live.Who("ValkaTR", None, True), live.Who("Kot", "U-Kot")
lim = types.SimpleNamespace(left=lambda who: 0); L.isk = types.SimpleNamespace(home=home, mind="ollama", limits=lim, stories=types.SimpleNamespace(now=lambda: None), glance=lambda picture, company, heard=None: asked.append((picture, heard)) or "Под эту музыку снег кружится!")
L.isk.people = types.SimpleNamespace(key=lambda who: "host" if who.host else who.uid); import queue
L.w, L.flesh, L.selves, L.body, L.asleep, L.events, L.last = w, types.SimpleNamespace(home=home), {"ru": L.isk}, types.SimpleNamespace(user=False), False, queue.Queue(), 0
L.ids = {f"k{k}_{x}": f"{k}{x}" for k in (live.GAZE, live.HEARS) for x in "ti"}; L.ears = types.SimpleNamespace(closed=False, who=None, first=None); L.eyes = types.SimpleNamespace(ids={"cam": "cam"})
L.around = types.SimpleNamespace(at="nose", leave=list, hear=lambda wav: "привет", can=True, who=None, first=None)
L.busy, L.near, L.sociable, L.company, L.turn_to = lambda: busy[0], lambda: V, lambda: True, lambda who: "", lambda who: None
L.snap, L.tell, L.explain, L.setting = lambda *a: "picture", lambda t, **k: told.append(t), lambda t, *a: bubbles.append(t), lambda k, usual: usual
L.voices = lambda: people; L.absences = types.SimpleNamespace(host="U-V", state=lambda id: None)
L.open_senses(); assert not L.gazing and L.hearing == "off" and L.ears.first == L.hush == L.around.first
L.hear_switch(KOT); assert L.hearing == "off" and "только" in told.pop()
L.hear_switch(V); assert L.hearing == "world" and "не к людям" in bubbles[-1]; L.hear_switch(V); assert L.hearing == "all" and "кнопка красная" in bubbles[-1]; L.look_switch(V); assert L.gazing
M = live.Life.__new__(live.Life); M.__dict__.update({k: v for k, v in L.__dict__.items() if k not in ("gazing", "hearing", "spy", "glanced")}); M.open_senses(); assert M.gazing and M.hearing == "world" and not bubbles[3:]  # the next time
around.SECONDS, w.quiet, w.levels = 1, 9, {"U-Kot": .5}
L.peek(); assert not asked  # it is too early
L.glanced = 0; L.peek(); assert L.spy.on() and not asked and not told; L.spy.thread.join(5); L.peek()
assert asked == [("picture", {"report": "похоже на музыку", "said": [("Kot", "привет")], "at": asked[0][1]["at"]})] and told == ["Под эту музыку снег кружится!"]
L.glanced = 0; L.peek(); assert not L.spy.on()  # nobody has answered
L.remarked = 0; L.look_self(False); L.glanced = 0; L.peek(); L.spy.thread.join(5); L.peek(); assert asked[-1][0] is None and asked[-1][1]["report"]; L.remarked = 0; n = len(asked)  # ears alone
w.things, w.levels = 0, {}; L.glanced = 0; L.peek(); L.spy.thread.join(5); L.peek(); assert len(asked) == n  # silence, and no eyes: nothing to think about
gone = [("still", 5)]; L.absences = types.SimpleNamespace(host="U-V", state=lambda id: gone[0]); L.ears_rest(); assert L.hearing == "all"; gone[0] = ("asleep", 8); L.peek(); assert L.hearing == "world"  # the host has gone to sleep and forgot the voices
L.hear_switch(KOT); assert L.hearing == "off" and "не прислушиваюсь" in bubbles[-1] and curious.load(home) == {"eyes": False, "ears": "off"}
import rights
rights.put(home, "U-Kot", "Kot", {"senses"}, True)  # the host has allowed it
L.hear_switch(KOT); L.hear_switch(KOT); assert L.hearing == "all" and curious.load(home)["ears"] == "world"; L.hear_switch(live.Who("Mila", "U-Mila")); assert L.hearing == "off"  # and still anybody may switch it off
L.hear_switch(KOT); assert L.hearing == "world"; L.look_self(False); L.look_switch(KOT); assert L.gazing and curious.load(home)["eyes"]; rights.put(home, "U-Kot", "Kot", {"senses"}, False); L.hear_switch(KOT); assert L.hearing == "off"; told.clear(); L.hear_switch(KOT); assert L.hearing == "off" and "только" in told.pop()
L.body.user = True; L.hear_switch(V); assert L.hearing == "world"; L.hear_switch(V); assert L.hearing == "off"  # as a guest of others: never their voices

# --- what her mind reads
(home / "soul.md").write_text("Ты Душа."); (home / "config.json").write_text(json.dumps({"mind": "ollama", "host_name": "ValkaTR", "log_messages": True, "ollama": {"model": "m", "host": "http://localhost:9", "num_ctx": 32768}}))
seen, answers = [], ["Ух ты!", "Ля-ля!", "[молчу]"]
def model(cfg, system, messages, exact=False, trace=None): seen.append((cfg, messages[-1])); yield answers.pop(0)
mind.MINDS["ollama"] = model; I = mind.Soul("ollama", home); x = {"report": "похоже на музыку", "said": [("Kot", "пойдём в пещеру")], "at": 0}
assert I.glance("cGlj", "", x) == "Ух ты!" and seen[-1][1]["images"] == ["cGlj"] and all(s in seen[-1][1]["content"] for s in ("похоже на музыку", "Kot: «пойдём в пещеру»", "не тебе", "о них вместе")) and not seen[-1][0].get("tools")
assert I.glance(None, "", x) == "Ля-ля!" and "images" not in seen[-1][1] and "Вот что ты видишь" not in seen[-1][1]["content"]; assert I.glance("cGlj", "") == "" and "огляделась своими глазами" in seen[-1][1]["content"] and "уши" not in seen[-1][1]["content"]
assert [t["message"] for t in I.talk] == ["[Ты сама огляделась вокруг и прислушалась]", "[Ты сама прислушалась к миру]"] and not any("пещеру" in f.read_text() for f in home.rglob("*") if f.is_file())  # the words of others are kept nowhere
print("CURIOUS OK")
# --- all the time: words are kept for ten minutes, and her mind is asked only when somebody calls her
w = Fake(); said, told_, off, seen_ = {"U-Kot": "какая красивая ёлка", "local": "да"}, [], [False], []
A = curious.Always(w, lambda wav: said[pathlib.Path(wav).read_text()], lambda: people, lambda: off[0], lambda on: None, lambda words: "Душа" in words, lambda *a: told_.append(a), lambda *a: seen_.append(a))
def until(what, n=5):
    t = time.time()
    while not what() and time.time() - t < n: time.sleep(.02)
    assert what()
w.levels = {"U-Kot": .5, "U-Other": .9}; A.begin(); A.begin(); until(A.heard); assert [x[1:] for x in A.heard()] == [("Kot", "какая красивая ёлка")] and not told_ and seen_ == [("Kot", "какая красивая ёлка")]
until(lambda: all(not pathlib.Path(a["path"]).exists() for t, a in list(w.calls) if t == "voice_stop" and "path" in a))  # the sound is gone
assert A.fresh() == [("Kot", "какая красивая ёлка")] and A.fresh() == [] and A.heard()  # once for a remark, but still there for an answer
said["local"] = "Душа, который час?"; w.levels = {"U-V": .5}; until(lambda: told_); assert told_ == [("U-V", "ValkaTR", True, "Душа, который час?")] and len(A.heard()) == 1
# only her name: what the same person says next belongs to it; and if nothing comes, the call alone
told_.clear(); said["U-Kot"] = "Душа!"; w.levels = {"U-Kot": .5}; until(lambda: A.waits); assert not told_; said["local"] = "ну и ну"; w.levels = {"U-V": .5}; until(lambda: len(A.heard()) == 2)
said["U-Kot"] = "спой нам"; w.levels = {"U-Kot": .5}; until(lambda: told_); assert told_ == [("U-Kot", "Kot", False, "Душа! спой нам")] and not A.waits
told_.clear(); curious.BREATH, was = .3, curious.BREATH; said["U-Kot"] = "Душа"; w.levels = {"U-Kot": .5}; until(lambda: told_); assert told_ == [("U-Kot", "Kot", False, "Душа")]; curious.BREATH = was
# a button needs the microphone: free at once, and afterwards she goes on
w.quiet, w.levels = 0, {"U-Kot": .5}; until(lambda: w.mic); off[0] = True; t = time.time(); A.stop(); assert time.time() - t < 1 and not w.mic; time.sleep(.5); assert not w.mic; off[0], w.quiet = False, 9; until(lambda: w.mic or not w.levels)
# forgotten after ten minutes, and never more than fits
A.lines = [(time.time() - 601, "Kot", "старое"), (time.time(), "Kot", "новое")]; assert [x[2] for x in A.heard()] == ["новое"]; A.lines = [(time.time(), "Kot", "ы" * 1000)] * 20; assert len(A.heard()) == 6
A.end(); A.thread.join(3); assert not A.on() and not A.heard()
# the button: after «всё» comes «постоянно», red; she answers a call, and what she has heard goes into her answer
L.body.user = False; L.spy, L.hearing, L.remarked, L.mouth, L.interpreter, L.chat = None, "off", 0, None, types.SimpleNamespace(on=lambda: False), live.chat.Chat(); w.levels = {}; L.w = w; (home / "curious.json").unlink(missing_ok=True); L.open_senses(); painted = []; L.switched = lambda k, words, colour: painted.append((words, colour))
for _ in range(4): L.hear_switch(V)
assert L.hearing == "off" and painted[2] == ("Автослух\nпостоянно", live.listen.LISTENS) and not L.always.wanted and "по имени" in bubbles[-2] and curious.load(home)["ears"] == "off"
for _ in range(3): L.hear_switch(V)
assert L.always.wanted and curious.load(home)["ears"] == "world"; L.always.lines = [(time.time() - 120, "Kot", "пойдём к ёлке")]; assert "[2 мин назад] Kot: «пойдём к ёлке»" in L.overhears()
L.spoken_to("U-Kot", "Kot", False, "Душа, привет"); e = L.events.get(); assert e[1].name == "Kot" and not e[1].host and e[2] == "said" and e[3]["text"] == "Душа, привет" and not e[3]["quiet"]
# a remark of her own: not into the middle of a talk
L.absences = types.SimpleNamespace(host="U-V", state=lambda id: None); n = len(asked); L.gazing = False; w.things = 0; L.glanced = 0; L.always.last = time.time(); L.peek(); L.spy.thread.join(5); L.peek(); assert len(asked) == n; L.always.last = 0; L.peek(); assert len(asked) == n + 1 and asked[-1][1]["said"] == [("Kot", "пойдём к ёлке")]
L.absences = types.SimpleNamespace(host="U-V", state=lambda id: (live.afk.ASLEEP, 1)); L.ears_rest(); assert L.hearing == "world" and not L.always.wanted and not L.always.heard()  # the host sleeps
L.hear_switch(KOT); L.events = queue.Queue()
print("ALWAYS OK")

# --- what a remark is based on stands before it, and is not spoken
import gaze, pages
sent = []; P = pages.Pages(types.SimpleNamespace(call=lambda tool, **a: sent.append(a["ops"][0]["args"]["members"]["Content"])), *"tnbfc"); P.add("Снег кружится!", how=gaze.senses("picture", "похоже на музыку", []))
assert sent[-1].endswith(": (смотрю и слушаю мир) Снег кружится!"); P.add("Привет!"); assert sent[-1].endswith(": Привет!"); assert gaze.senses(None, None, None) == "мысли вслух" and gaze.senses(0, "", [1]) == "слушаю голоса" and P.pages[0]["text"] == "Снег кружится!"
print("BASIS OK")
