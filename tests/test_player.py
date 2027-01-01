"""Checks without Resonite the players that hang beside her: their picture, that no tone falls between two bars, that every wire ends somewhere, and when they come, stay and go. In both languages."""
import standin
import contextlib, io, math, pathlib, sys, tempfile, time, types, zlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import numpy as np
import live, player as P, showing, soundlab, synth, tongue

home = pathlib.Path(tempfile.mkdtemp())
E = tongue.family("en")

# the picture of the whole sound: a tone stands in its row, silence is dark, a click of one sample is seen
where = lambda f: P.PICTURE[1] - 1 - int(math.log(f / P.LOW) / math.log(P.HIGHEST / P.LOW) * P.PICTURE[1])
x = np.concatenate([synth.tone("sine", 440, 2), np.zeros(2 * P.RATE)]); x[3 * P.RATE] = .9
pic = P.drawn(x); assert pic.shape == (P.PICTURE[1] + P.SHAPE, P.PICTURE[0], 3) and pic.dtype == np.uint8
bright = pic[:P.PICTURE[1]].astype(int).sum(2); assert abs(bright[:, 200].argmax() - where(440)) <= 1 and bright[:, 200].max() > 400 and bright[where(5000), 600] < 80
assert pic[-P.SHAPE // 2, 768].tolist() == [90, 200, 250] and pic[-P.SHAPE + 4, 766:770].tolist() != pic[-P.SHAPE + 4, 600:604].tolist()
for odd in (np.zeros(0), np.zeros(1), np.ones(50) * .1, np.zeros(P.RATE)): assert P.drawn(odd).shape == pic.shape
P.png(pic, home / "p.png"); raw = (home / "p.png").read_bytes(); at = raw.index(b"IDAT"); n = int.from_bytes(raw[at - 4:at], "big")
assert raw[:8] == b"\x89PNG\r\n\x1a\n" and np.frombuffer(zlib.decompress(raw[at + 4:at + 4 + n]), np.uint8).reshape(pic.shape[0], -1)[:, 1:].tobytes() == pic.tobytes()

# what the bars show, worked out as Resonite does it: every tone is seen, and in its own place
L_ = P.lines(); assert len(L_) == P.BARS and all(max(k) < n // 2 for n, k, _ in L_)
t = np.arange(P.WINDOWS[0]) / P.RATE
for f in np.geomspace(60, 19500, 400):
    wave = np.sin(2 * math.pi * f * t); got = {n: abs(np.fft.fft(wave[-n:] * np.hamming(n))) / n for n in P.WINDOWS}
    bars = [1 + 20 * math.log10(max(got[n][k].max() if b is None else got[n][k[0]] * (1 - b) + got[n][k[1]] * b, 1e-9) / P.FULL) / P.LIVELY for n, k, b in L_]
    should = math.log(f / P.LOW) / math.log(P.HIGHEST / P.LOW) * P.BARS - .5
    assert max(bars) > .85 and abs(np.argmax(bars) - should) < 4, (f, max(bars), np.argmax(bars), should)

# the plan: nothing is named twice, and every reference leads somewhere
plan, wires = P.parts("Ля", 2.5, "u", "p", {k: k for k in P.ICONS}, "Soul Player", "made:x", [0, 0, 0], [0, 0, 0, 1], (1, 1, 1))
comps = {c["id"]: c for s in plan["slots"] for c in s["components"]}; names = [s["id"] for s in plan["slots"]] + [c["id"] for s in plan["slots"] for c in s["components"]]
assert len(names) == len(set(names)) and plan["slots"][0]["persistent"], [n for n in names if names.count(n) > 1]
def refs(v): return [v[1:]] if isinstance(v, str) and v.startswith("@") else [r for x in (v.values() if isinstance(v, dict) else v if isinstance(v, list) else ()) for r in refs(x)]
missing = {r for s in plan["slots"] for r in refs({"p": s.get("parent", ""), "c": s["components"]})} - set(names); assert not missing, missing
assert all(a in comps and b in comps for a, _, b, _ in wires) and all((P.SIGNS / f"{k}.png").exists() for k in P.ICONS)
assert [comps[k]["members"]["OnPress"] for k in ("play_a", "pause_a", "stop_a")] == ["Resume", "Pause", "Stop"] and len(names) < 2900, len(names)


comps_ = comps; plan, wires = P.parts("Всё вокруг", 0, "", "", {}, "Soul Analyser", "room", [0, 0, 0], [0, 0, 0, 1], (1, 1, 1), True)  # the analyser of the room: an ear in place of the player, nothing to press but ✕
comps = {c["id"]: c for s in plan["slots"] for c in s["components"]}; names = [s["id"] for s in plan["slots"]] + list(comps); assert len(names) == len(set(names))
missing = {r for s in plan["slots"] for r in refs({"p": s.get("parent", ""), "c": s["components"]})} - set(names); assert not missing, missing
assert all(a in comps and b in comps for a, _, b, _ in wires) and comps["player"]["type"] == "AudioListener" and not {"out", "clip", "play_b", "track"} & set(names) and "shut_b" in comps and sum(n.startswith("bar") and n.endswith("_i") for n in names) == P.ALL == len(P.lines(P.ALL)) and all(sum(1 + len(s["components"]) for s in x) < 2000 for x in P.pieces(plan["slots"]))
plan, wires = P.parts("Ля", 2.5, "u", "p", {k: k for k in P.ICONS}, "Soul Player", "made:x", [0, 0, 0], [0, 0, 0, 1], (1, 1, 1))
assert comps_["play_d"]["members"]["Value"] == "@sounds" and comps_["pause_d"]["members"]["Value"] == "@silent", "the button that has nothing to do is grey"
assert comps_["quick"]["members"] == {"Condition": "@held", "OnTrue": "@never", "OnFalse": "@fast"} and [comps_[k + "_d"]["members"]["Value"] for k in ("eye", "moving", "still")] == ["@sounds", "@free", "@held"] and "eye_c" not in comps, "a pause keeps the picture"

parts_ = P.pieces(plan["slots"]); assert len(parts_) > 1 and sum(parts_, []) == plan["slots"] and all(sum(1 + len(s["components"]) for s in x) < 2000 for x in parts_); there = set()
for x in parts_: there |= {s["id"] for s in x} | {c["id"] for s in x for c in s["components"]}; assert not {r for s in x for r in refs({"p": s.get("parent", ""), "c": s["components"]})} - there, "nothing refers to what comes later"


real_build = P.build  # below it is a stand-in


class World:
    """Players that can be built, carried, closed and asked for."""
    def __init__(self, there=()): self.n, self.slots, self.did, self.at, self.on, self.tied = 0, {s["id"]: s for s in there}, [], {}, set(), {}
    def call(self, tool, world=True, **a):
        self.did.append((tool, a))
        if tool == "ls": return {"children": list(self.slots.values())}
        if tool == "destroy": del self.slots[a["id"]]; return {}
        if tool == "get_slot":
            if a["id"] not in self.slots: raise live.Gone("No element")
            return self.slots[a["id"]]
        if tool == "get_component": return {"members": {"TargetUser": {"target": self.tied.get(a["id"])}}}
        if tool == "get_slot_transform":
            x, y, z = self.at.get(a["id"], (0, 0, 0)); return {"global": {"position": {"x": x, "y": y, "z": z}, "rotation": {"x": 0, "y": 0, "z": 0, "w": 1}, "scale": {"x": 1, "y": 1, "z": 1}}}
        if tool == "update_slot" and "position" in a: self.at[a["id"]] = tuple(a["position"][k] for k in "xyz")
        if tool == "import_file": assert pathlib.Path(a["path"]).exists(); return {"url": "local://x"}
        if tool == "reflect_get": return {"value": a["target"] in self.on if a["path"] == "IsPlaying" else True if a["path"] == "IsAssetAvailable" else {"$ref": "me"}}
        if tool == "call_method": (self.on.add if a["method"] == "Play" else self.on.discard)(a["target"])
        return {}


def until(what):
    end = time.time() + 5
    while not what() and time.time() < end: time.sleep(.01)
    assert what()


def hung(w, title, seconds, url, picture, icons, name, tag, at, turn, scale, room=False):
    w.n += 1; i = f"S{w.n}"; w.slots[i] = {"id": i, "name": name, "tag": tag}; w.at[i] = tuple(at)
    return {"top": i, "clip": "c" + i, "player": "p" + i}


real, P.build = P.build, hung
made = lambda n, **k: {"file": home / f"{n}.wav", "title": f"Ля {n}", "seconds": .1, **k}
for n in range(9): synth.save(synth.tone("sine", 440, .1), home / f"{n}.wav")
for S in (showing, E.showing):
    w = World(); shells = []; I = types.SimpleNamespace(home=home, mind="ollama", lab=types.SimpleNamespace(allowed=lambda e: e["pictures"] != ["secret.jpg"]), album=types.SimpleNamespace(entries=lambda: [], folder=home), talk=[], people=None)
    G = S.Gallery(w, ("side", True), lambda: I); before = G.build
    def shell(name, *a, **k): w.n += 1; i = f"S{w.n}"; w.slots[i] = {"id": i, "name": name}; shells.append(i); return {"top": i, "clip": "c" + i, "player": "p" + i}
    G.build = shell
    with contextlib.redirect_stdout(io.StringIO()) as out:
        G.sing(made(0, loop=True)); until(lambda: w.on); first = G.players[0]; assert w.slots[first["id"]]["tag"] == "made:0.wav" and any(t == "reflect_set" and a["path"] == "Loop" for t, a in w.did)
        until(lambda: G.sound is None); assert first["id"] in w.slots and not shells and G.players == [first], "the sound is over, and the player stays"
        assert G.playing() and G.ids() == [first["id"]]
        quiet, close = ("хватит", "убери плеер") if S is showing else ("stop", "remove the player")
        assert G.asked(quiet, None)[0] == "quiet"; G.hush(); assert not w.on and first["id"] in w.slots and G.asked(quiet, None) is None
        G.sing(made(0)); until(lambda: w.on); assert len(w.slots) == 1, "the same sound plays from the player it has"
        for n in (1, 2): G.sing(made(n)); until(lambda: len(w.slots) == n + 1 and w.on == {G.players[-1]["player"]})
        assert sorted(p["level"] for p in G.players) == [0, 1, 2] and len({w.at[p["id"]] for p in G.players}) == 3 and len({p["side"] for p in G.players}) == 1
        w.at[first["id"]] = (9, 1, 9); G.sing(made(3)); until(lambda: len(w.slots) == 4); assert first["id"] in w.slots, "what somebody has carried away stays there"
        second = G.players[1]["id"]; G.sing(made(4)); until(lambda: second not in w.slots and w.on); assert len(w.slots) == 4 and first["id"] in w.slots
        G.sing(made(5), brief=True); until(lambda: shells); until(lambda: shells[0] not in w.slots); assert len(w.slots) == 4, "a chirp leaves nothing behind"
        G.players[-1]["of"] = ["secret.jpg"]; gone = G.players[-1]["id"]; G.learn(); assert gone not in w.slots and len(w.slots) == 3
        assert "Ля" in G.note("x", types.SimpleNamespace(host=True, uid=None)) and G.asked(close, None)[:2] == ("away", ["players"])
        G.clear(); assert len(w.slots) == 3; G.players[-1]["made"] = False; G.clear(); assert len(w.slots) == 2, "what she has made herself stays while she sleeps, what others gave her does not"
        G.away(players=True); assert not w.slots and not G.players
        S.LINGER = .5; n = len(shells); loops = lambda: sum(a.get("path") == "Loop" for _, a in w.did); was = loops(); G.sing(made(5, loop=True), brief=True); until(lambda: G.players and w.on); p = G.players[0]; assert p["brief"] and len(shells) == n and loops() == was, "a whim has a real player, too"
        G.sing(made(6), brief=True); until(lambda: p["id"] not in w.slots and w.on and [p_["file"] for p_ in G.players] == ["6.wav"]); G.hush(); until(lambda: not w.slots), "it goes by itself"
        S.LINGER = 30; G.sing(made(7), brief=True); until(lambda: G.players and w.on); G.clear(); assert not w.slots, "nobody would take it away while she sleeps"
        P.build = lambda *a: 1 / 0; G.sing(made(6)); until(lambda: len(shells) == 2); until(lambda: not w.slots); P.build = hung  # then as before there were players
    assert "плеер не вышел" in out.getvalue() or "ZeroDivisionError" in out.getvalue()
    # the analyser of the room: asked for, it hangs there; asked for again, it comes back; it makes room for players, and they for it
    w = World(); G = S.Gallery(w, ("side", True), lambda: I); who = types.SimpleNamespace(host=True, uid=None)
    yes, no, close, all_ = (("Загрузи свой анализатор, пожалуйста.", "покажи анализатор", "анализатор покажи", "можешь включить анализатор?", "хочу осциллограф"), ("что такое анализатор спектра?", "анализатор сломался", "покажи кота"), "убери анализатор", "убери это") if S is showing else (
        ("Load your analyser, please.", "show me the analyzer", "can you open the oscilloscope?"), ("what is a spectrum analyser?", "show me the cat"), "close the analyser", "take it away")
    for t in yes: assert G.asked(t, who)[0] == "analyser", t
    for t in no: assert G.asked(t, who) is None, t
    with contextlib.redirect_stdout(io.StringIO()):
        G.watch(); until(lambda: G.meter); first = G.meter["id"]; assert w.slots[first]["tag"] == "room" and G.names()[3] == w.slots[first]["name"] and G.ids() == [] and G.note("x", who)
        G.sing(made(0)); until(lambda: G.players and w.on); assert {p["level"] for p in G.beside()} == {0, 1} and G.asked(close, who)[:2] == ("away", ["meter"])
        for n in (1, 2): G.sing(made(n)); until(lambda: w.on == {G.players[-1]["player"]} and G.players[-1]["file"] == f"{n}.wav")
        assert first in w.slots and len(G.players) == 2 and len(w.slots) == 3
        G.watch(); until(lambda: G.meter and G.meter["id"] != first); assert first not in w.slots and len(w.slots) == 3
        G.clear(); assert G.meter, "it stays while she sleeps, like her own sounds"; G.away(players=True); assert G.asked(all_, who)[1] == ["meter"]; G.away(meter=True); assert not w.slots and not G.meter
    left = lambda i, t: {"id": i, "name": G.names()[3], "tag": "room", "components": [{"id": t, "type": "DestroyOnUserLeave"}]}
    w = World([left("a", "t1"), left("b", "t2")]); w.tied = {"t1": {"$ref": "u"}}; G = S.Gallery(w, ("side", True), lambda: I); assert set(w.slots) == {"a", "b"} and G.meter["id"] == "a"
    # what she finds when she wakes: her own player goes on, one from somebody's inventory is left alone, the rest is cleared away
    _, sound, name, _ = G.names()
    of = lambda i, tag, *c: {"id": i, "name": name, "tag": tag, "components": [{"id": "p" + i, "type": "AudioClipPlayer"}, *c]}
    w = World([of("mine", "made:0.wav", {"id": "t1", "type": "DestroyOnUserLeave"}), of("kept", "made:1.wav", {"id": "t2", "type": "DestroyOnUserLeave"}), of("given", "a.ogg", {"id": "t3", "type": "DestroyOnUserLeave"}), {"id": "shell", "name": sound}, {"id": "cup", "name": "Cup"}])
    w.tied = {"t1": {"$ref": "u"}, "t3": {"$ref": "u"}}
    G = S.Gallery(w, ("side", True), lambda: I); assert set(w.slots) == {"mine", "kept", "cup"} and [p["id"] for p in G.players] == ["mine"]
    G.aside(); assert "mine" not in w.at

for t in ("дай позалипать на волны", "хочу поглазеть на столбики", "покажи волны на осциллографе"): assert soundlab.wanted(t), t
for t in ("покажи анализатор", "загрузи свой анализатор", "волнуюсь перед экзаменом", "покажи кота", "на море были волны"): assert not soundlab.wanted(t), t
assert not E.soundlab.wanted("show me the analyser") and E.soundlab.wanted("let me stare at the waves") and not E.soundlab.wanted("show me the cat")
for t in ("покажи как звучит ШИМ модуляция", "как звучит АМ?", "покажи мне, как звучит пила"): assert soundlab.wanted(t) and soundlab.heard(t), t
assert not soundlab.heard("нарисуй график, как звучит ШИМ") and not soundlab.heard("построй ШИМ") and E.soundlab.heard("show me how PWM modulation sounds") and not E.soundlab.heard("plot how PWM sounds")
# the modulations: the signal can be heard in them, and a slow one pushes nothing
strong = lambda x, f: abs(np.fft.rfft(x))[round(f * len(x) / P.RATE)] / len(x)
for kind in ("pwm", "am", "fm"):
    x = synth.modulated(kind, 2000, 100, 1); assert abs(x).max() < 1.5 and strong(x, 2000 + 100) > 20 * strong(x, 2050), kind
    x, told = soundlab.built({"parts": [{"kind": kind}], "loop": True}, None); assert abs(len(x) / P.RATE - soundlab.SLOW) < .01 and "несущая" in told, told
assert strong(synth.modulated("pwm", 8000, 440, 1), 440) > 50 * strong(synth.modulated("pwm", 8000, 440, 1), 600) and abs(synth.modulated("pwm", 200, .5, 2).mean()) < .002
try: soundlab.built({"parts": [{"kind": "pwm", "hz": 100, "rate": 300}]}, None); assert False
except soundlab.Wrong: pass

# the analyser and the players belong to the sounds: they are there also for whoever shows no pictures
for t in ("Достань анализатор.", "Ну, включи его, включи анализатор.", "Что да? Включай анализатор быстро!"): assert showing.WATCH.search(t), t
g = showing.Gallery; assert g.about_sound(None, ("analyser", [], "")) and g.about_sound(None, ("away", ["meter"], "")) and not g.about_sound(None, ("away", [], "")) and not g.about_sound(None, ("picture", [1], "")) and not g.about_sound(None, None)
print("PLAYER OK")


# the whole building, with a world that says yes to everything: once a part of the analyser was asked for in every player, and no player came at all
import collections


class Yes:
    gone = ()
    def call(self, tool, world=True, **a):
        if tool == "bulk_build": return {"ids": {k: k for s in a["spec"]["slots"] for k in (s["id"], *(c["id"] for c in s["components"]))}}
        if tool == "run_batch": return {"results": [{"ok": True, "success": True, "result": self.call(o["tool"], **o["args"])} for o in a["ops"]]}
        if tool == "destroy": self.gone = (*self.gone, a["id"])
        if tool == "import_file": return {"url": "local://x"}
        if tool == "reflect_get": return {"value": {"$ref": "x"}}
        return {"id": a.get("id"), "members": collections.defaultdict(lambda: {"id": "x"}), "components": [{"id": "x", "type": t} for t in ("FrooxEngine.FrooxEngine.ProtoFlux.CoreNodes.FieldDriveBase<float>.Proxy", "ProtoFluxNodeVisual")]}


for room in (False, True):
    w = Yes(); ids = real_build(w, "Ля", 2.5, "u", "p", {k: k for k in P.ICONS}, "Soul Player", "made:x", [0, 0, 0], [0, 0, 0, 1], (1, 1, 1), room)
    assert ids["top"] and not w.gone and ("pace_dots" in ids) == room
