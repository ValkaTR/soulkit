"""Checks her epic voice without a model: the signs never show, only the right words echo, and an echo rings on under the next sentence. The echo itself: test_voice.py."""
import standin
import types, itertools, pathlib, queue, sys, threading, time
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import epic, mouth, tongue


def through(E, *pieces):
    """(what people read, [(words, echo)]) of an answer that comes in these pieces."""
    s, parts, out, rest, said = E.Signs(), E.Parts(), "", "", []
    for p in [*map(s.feed, pieces), s.feed("", True)]:
        out += E.clean(p)
        ready, rest = mouth.sentences(rest + p)
        said += [x for r in ready for x in parts.of(r)]
    return out, said + [x for r in mouth.sentences(rest, final=True)[0] for x in parts.of(r)]



def joined(said):
    """How the words were cut into sentences does not matter here."""
    return [("".join(w.replace(" ", "") for w, _ in g), e) for e, g in itertools.groupby(said, lambda x: x[1]) for g in [list(g)]]


for text, read, said in (
        ("Привет! Как ты?", "Привет! Как ты?", [("Привет! Как ты?", False)]),
        ("[эпично] Узрите: сыр!", "Узрите: сыр!", [("Узрите: сыр!", True)]),
        ("Сейчас скажу. [эпично] Я маленькая мышка! И я велика. [обычно] Кхм, вот так.", "Сейчас скажу. Я маленькая мышка! И я велика. Кхм, вот так.",
         [("Сейчас скажу.", False), ("Я маленькая мышка!", True), ("И я велика.", True), ("Кхм, вот так.", False)]),
        ("Ладно. [Эпично: Я есмь сыр!] Доволен?", "Ладно. Я есмь сыр! Доволен?", [("Ладно.", False), ("Я есмь сыр!", True), ("Доволен?", False)]),
        ("[эпично]Раз два три четыре.[/эпично] Пять.", "Раз два три четыре. Пять.", [("Раз два три четыре.", True), ("Пять.", False)]),
        ("[эпично]\nРаз два три четыре.\n\nПять шесть семь.", "\nРаз два три четыре.\n\nПять шесть семь.", [("Раз два три четыре.", True), ("Пять шесть семь.", True)]),
        ("Скобки [вот такие] бывают [", "Скобки [вот такие] бывают [", [("Скобки [вот такие] бывают [", False)])):
    for cut in (1, 3, 7, 999):
        got = through(epic, *(text[i:i + cut] for i in range(0, len(text), cut)))
        assert got[0] == read and joined(got[1]) == joined(said), (cut, got)
s = epic.Signs(); assert s.feed("Да. [эпи") == "Да. "  # not even for a moment
E = tongue.family("en").epic
assert through(E, "Fine. [ep", "ic] Behold the cheese! [nor", "mal] Ahem.") == ("Fine. Behold the cheese! Ahem.", [("Fine.", False), ("Behold the cheese!", True), ("Ahem.", False)])

for t in ("Скажи что-нибудь эпично", "а можешь произнести это эпическим голосом?", "Эпичным голосом расскажи про сыр", "скажи «привет» с эхом", "ответь как в соборе", "поздоровайся эпично"): assert epic.wanted(t), t
for t in ("Это был эпичный фильм", "расскажи про сыр", "скажи это без эха", "хватит говорить эпично", "Не говори эпично"): assert not epic.wanted(t), t
for t in ("Say something epic", "tell us about cheese in an epic voice", "say it with reverb"): assert E.wanted(t), t
for t in ("that was an epic movie", "tell me about cheese", "say it without echo", "don't speak epic please"): assert not E.wanted(t), t
assert "[эпично]" in epic.note() and "[эпично]" in epic.ASKED and "[epic]" in E.note() and "[epic]" in E.ASKED


# --- in her mouth: the next sentence begins while the echo still rings, on another player, and a player gets a new clip only when it is silent
class World:
    def __init__(self): self.did = []
    def call(self, tool, **a):
        if tool == "call_method": self.did.append((time.time(), a["method"], a["target"]))
        return {"value": True}
    def set(self, clip, **k): self.did.append((time.time(), "set", clip.replace("clip", "player")))
def new(**known):
    m = mouth.Mouth.__new__(mouth.Mouth); m.words = {}; m.w = World(); m.ids = {f"{k}{i}": f"{k}{i}" for k in ("clip", "player") for i in range(mouth.PLAYERS)}; m.out = mouth.Players(m.w, m.ids)
    m.todo, m.ready, m.busy, m.turn, m.dead, m.closed, m.talk, m.hand, m.lock, m.rings, m.moves = queue.Queue(), queue.Queue(), 0, 0, False, False, 0, 0, threading.Lock(), {}, lambda *a: None
    m.p = types.SimpleNamespace(poll=lambda: None)
    m.recent, m.cuts = {}, {}
    m.known = {(k, e): (k, .1, 1.0 if e else 0) for k in "абвгдежз" for e in (True, False)}
    for f in (m.work, m.play): threading.Thread(target=f, daemon=True).start()
    return m
m = new()
for k in "абвгдеж": m.say(k, epic=True)
began = time.time(); m.finish(9); took = time.time() - began
plays = [(t, p) for t, what, p in m.w.did if what == "Play"]; assert len(plays) == 7 and plays[1][0] - plays[0][0] < .5 and took > 1, (plays, took)
for t, p in plays:  # nobody cuts an echo off
    assert not [x for x in m.w.did if x[2] == p and x[1] in ("set", "Stop") and t < x[0] < t + 1.1], (p, m.w.did)
m = new()
for k in "абвгдеж": m.say(k)
m.finish(9); plays = [t for t, what, _ in m.w.did if what == "Play"]; assert len(plays) == 7 and plays[-1] - plays[0] < 2.4  # without echo nothing waits
m = new(); m.say("а", epic=True); m.say("б"); time.sleep(.6); assert not m.busy; m.hush(); last = m.w.did[-1]; assert last[1:] == ("Stop", "player0") and not m.rings; began = time.time(); m.finish(5); assert time.time() - began < .2  # hushed: the echo too

# --- «Пауза»: in the middle of a clip, also for a ringing echo; it goes on where it was, and nothing is lost
def did(m): return [(what, p) for _, what, p in m.w.did if what in ("Play", "Pause", "Resume")]
m = new(); m.known = {("а", False): ("а", .6, 0), ("б", False): ("б", .1, 0)}; moved = []; m.moves = lambda on, *a: moved.append(on); assert m.pause() is None and not m.held
m.say("а"); m.say("б"); time.sleep(.25); began = time.time(); assert m.pause() is True; time.sleep(.9); assert did(m) == [("Play", "player0"), ("Pause", "player0")] and m.busy == 2 and moved[-1] is False
assert m.pause() is False; m.finish(5); at = {x: t for t, x, p in m.w.did if x in ("Resume",)}; plays = [t for t, x, _ in m.w.did if x == "Play"]
assert did(m) == [("Play", "player0"), ("Pause", "player0"), ("Resume", "player0"), ("Play", "player1")] and .3 < plays[1] - at["Resume"] < .75, m.w.did  # the rest of the clip is waited for
m = new(); m.say("а", epic=True); m.say("б"); m.known["б", False] = ("б", .8, 0); time.sleep(.45); m.pause(); time.sleep(.2); assert {("Pause", "player0"), ("Pause", "player1")} <= set(did(m)); left = m.rings[0]; m.pause(); time.sleep(.1); assert m.rings[0] > left + .15 and did(m).count(("Resume", "player0")) == 1; m.finish(5)
m = new(); m.known["а", False] = ("а", .5, 0); m.say("а"); m.say("б"); time.sleep(.2); m.pause(); time.sleep(.1); m.hush(); m.finish(3); assert not m.held and m.busy == 0 and ("Resume", "player0") not in did(m) and len([1 for x, _ in did(m) if x == "Play"]) == 1  # «Стоп» in a pause
m = new(); m.known["а", False] = ("а", .5, 0); m.say("а"); m.say("б"); time.sleep(.2); m.pause(); began = time.time(); m.finish(.3, patient=False); assert m.held and time.time() - began < 1  # who is leaving waits for no pause
import live, types
Z = live.Life.__new__(live.Life); Z.mouth, told = m, []; Z.put_away = lambda words="": None; Z.settle_both = lambda: None; Z.vanish = lambda: told.append("gone"); Z.tell = lambda t, **k: told.append(("held", m.held)); sleep = time.sleep; live.time = types.SimpleNamespace(**{**vars(time), "sleep": lambda s: None})
began = time.time(); Z.sleep(); live.time = time; assert told == [("held", 0), "gone"] and time.time() - began < 2, told  # «Спокойной ночи» while her voice is on «Пауза»
m = new(); m.known["а", False] = ("а", .5, 0); mouth.PAUSED = .3; m.say("а"); m.say("б"); time.sleep(.2); m.pause(); began = time.time(); m.finish(.1); assert .2 < time.time() - began < 1.5 and not m.busy and not m.held  # forgotten: she drops it
# said again: with the sound it had, a long sentence in the same two parts, and nothing is made anew (this fake has no voice program to ask)
m = new(); m.known = {}; m.recent = {("раз", True): ("раз", .1, 0), ("ля", False): ("ля", .1, 0), ("ля-ля", False): ("ля-ля", .1, 0)}; m.cuts = {("ля, ля-ля", False): ("ля", "ля-ля")}
m.say("раз", epic=True, again=True); m.say("ля, ля-ля", again=True); m.finish(5); assert not m.busy and len([1 for x, _ in did(m) if x == "Play"]) == 3, did(m)
where = {}; [mouth.Mouth.remember(where, i, i) for i in range(mouth.RECENT + 5)]; assert len(where) == mouth.RECENT and 4 not in where and 5 in where
print("EPIC OK")
