"""Checks what lets her live for months: talk survives a crash, the diary is written in quiet moments and at night, and the caretaker wakes her again. No model needed."""
import standin
import datetime, json, pathlib, shutil, sys, tempfile, threading, time, types
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import caretaker, character, live, mind, people

home = pathlib.Path(tempfile.mkdtemp())
for f in ("soul.md", "config.json"): shutil.copy(character.source(f), home)
kot, mila, down, sent = live.Who("Kot", "U-Kot"), live.Who("Mila", "U-Mila"), [False], []
def ollama(cfg, system, messages, exact=False, trace=None):
    if down[0]: raise mind.MindError("Ollama не отвечает")
    sent.append((system, messages[-1]["content"]))
    yield f"Запись {len(sent)}." if "дневник" in system[:40] else "ничего" if "Ты Душа" not in system[:60] and "transcript" in messages[-1]["content"] else "Ответ."
mind.MINDS["ollama"] = ollama
new = lambda: mind.Soul("ollama", home); say = lambda I, who, t, **k: "".join(I.say(f"[x, текстом, гость \"{who.name}\"] {t}", who, **k))
diary = lambda: (home / "diary.md").read_text() if (home / "diary.md").exists() else ""

# a power cut: the next one of her remembers the talk, and what was private stays private
I = new(); say(I, kot, "делаю маяк"); say(I, mila, "по секрету: боюсь высоты"); assert (home / "talk.jsonl").stat().st_mode & 0o77 == 0
I = new(); assert [t["who"].name for t in I.talk] == ["Kot", "Mila"] and I.talk[1]["private"] and not I.talk[0]["private"]
seen = lambda who: " ".join(m["content"] for m in I.messages(who)); assert "высоты" in seen(mila) and "высоты" not in seen(kot) and "маяк" in seen(kot)
say(I, mila, "и темноты"); assert I.talk[-1]["secret"]  # the secret goes on

# notes in between: the conversation goes on, nothing is written twice, and secrets go to the secret diary only
sent.clear(); assert I.write_diary(last=False) and len(I.talk) == 3 and diary().count("###") == 1
open_, = [m for s, m in sent if "тайный дневник" not in s]; assert "маяк" in open_ and "высоты" not in open_ and "темноты" not in open_
assert len(I.people.confided(mila)) == 1 and I.write_diary(last=False) is None and diary().count("###") == 1
I = new(); assert not I.unwritten() and I.write_diary(last=False) is None  # also after another crash

# it was a secret after all: the entry is taken back, the rest of it is told anew
I.write_diary(); assert I.talk == [] and not (home / "talk.jsonl").exists()
I.diary.write_text("\n### старое\nСтарая запись.\n"); say(I, mila, "купила кота"); say(I, kot, "маяк горит"); say(I, kot, "нашёл клад"); I.write_diary(last=False)
say(I, kot, "это секрет"); assert diary() == "\n### старое\nСтарая запись.\n"
sent.clear(); I.write_diary(last=False); assert [("кота" in m, "горит" in m, "клад" in m) for s, m in sent if "тайный дневник" not in s] == [(True, True, False)]
I.forget(); assert diary() == "\n### старое\nСтарая запись.\n" and I.talk == [] and "клад" not in str(I.people.confided(kot))

# a long day fits, and an error or a word from somebody loses nothing
for n in range(45): say(I, kot, f"новость {n}.")
sent.clear(); I.write_diary(last=False, but=3); told = [m for _, m in sent]; assert len(told) == 3 and all(f"новость {n}." in "".join(told) for n in range(42)) and len(I.unwritten()) == 3
down[0] = True
try: I.write_diary(); assert False
except mind.MindError: assert len(I.unwritten()) == 3
down[0] = False
try: I.write_diary(busy=lambda: True); assert False
except mind.Interrupted: assert len(I.unwritten()) == 3
n = diary().count("###"); sent.clear(); assert I.look_back() is not None and len(sent) >= 3  # she looks back on the whole day
I.write_diary(); assert I.talk == [] and diary().count("###") == n + 1

# when she writes and when she sleeps
L = live.Life.__new__(live.Life); L.isk, L.later, L.mouth, L.eyes, shown = I, 0, None, None, []
L.bubble, L.pages, L.start_voice = lambda t, **k: shown.append(t), types.SimpleNamespace(clear=lambda: shown.append("clear")), lambda: shown.append("voice?")
conf = lambda **k: (home / "config.json").write_text(json.dumps({**json.loads((home / "config.json").read_text()), **k}))
free, now = lambda: False, datetime.datetime.now(); ago = lambda **k: now - datetime.timedelta(**k)
say(I, kot, "раз"); L.last = time.time(); L.jot(free); assert I.unwritten()
L.last -= 21 * 60; L.jot(free); assert not I.unwritten() and I.talk
say(I, kot, "два"); down[0] = True; L.jot(free); assert I.unwritten() and L.later > time.time(); down[0] = False; L.jot(free); assert I.unwritten(); L.later = 0; L.jot(free); assert not I.unwritten()
conf(sleep_at=f"{ago(minutes=5):%H:%M}"); L.last, L.rested = time.time() - 3600, ago(hours=9); assert L.bedtime()
L.last = time.time(); assert not L.bedtime(); L.last -= 3600; L.rested = ago(minutes=1); assert not L.bedtime()  # somebody is here; she has slept already
L.rested = ago(hours=9)
for bad in ("", None, "25:00", "x"): conf(sleep_at=bad); assert not L.bedtime(), bad
conf(sleep_at=f"{now + datetime.timedelta(minutes=5):%H:%M}"); assert not L.bedtime(); L.rested = ago(days=2); assert L.bedtime()
say(I, kot, "три"); L.night(lambda: True); assert I.talk and L.rested < ago(days=1)  # woken: she sleeps later
down[0] = True; L.night(free); assert I.unwritten() and L.later > time.time() and not L.bedtime(); down[0], L.later = False, 0
L.night(free); assert I.talk == [] and L.rested >= now and not L.bedtime() and shown[-2:] == ["clear", "voice?"]

# the caretaker: a made-up live.py ends each time as the plan says
root = pathlib.Path(tempfile.mkdtemp()); (root / "config.json").write_text('{"caretaker": true}')
(root / "live.py").write_text("import pathlib, sys, os, signal, time\np = pathlib.Path(__file__).with_name('plan'); a, *b = p.read_text().split() or ['0']; p.write_text(' '.join(b))\n"
                              "if a == 'kill': os.kill(os.getpid(), 9)\nif a == 'stay':\n  signal.signal(15, lambda *_: sys.exit(0)); p.with_name('up').touch(); time.sleep(30)\nsys.exit(int(a))\n")
caretaker.HERE, caretaker.PAUSES, caretaker.say, words = root, (.01,), lambda *a: words.append(" ".join(map(str, a))), []
def care(plan):
    (root / "plan").write_text(plan); c = caretaker.Caretaker([]); wait = c.end.wait; c.end.wait = lambda s: wait(min(s, .02)); return c
left = lambda: (root / "plan").read_text().split()
assert care("3 4 kill 0 0").run() == 0 and left() == ["0"]  # gone, broken, killed: she wakes; good night: she does not
assert care("1 0").run() == 1 and left() == ["0"]  # cannot start: a person has to look
c = care("4 0"); assert c.run() == 0 and left() == [] and c.options == ["--console"] and any("в консоли" in x for x in words)  # and then only in the terminal: into the world she goes when somebody presses F3
for off in ("{}", '{"caretaker": false}', "{"):  # switched off: when Resonite goes, she goes
    (root / "config.json").write_text(off); assert care("3 0").run() == 3 and left() == ["0"]
c = care("stay 0"); t = threading.Thread(target=c.run); t.start()
while not (root / "up").exists(): time.sleep(.02)
c.stop(15, None); t.join(5); assert not t.is_alive() and left() == ["0"]  # a plain kill reaches her, and she is not woken again
for d in (home, root): shutil.rmtree(d)
# a small graphics card: the voice comes first where both do not fit, and a squeezed mind comes back whole where there is room
import io
class Card:
    def __init__(self, free, vram): self.free, self.vram, self.did = free, vram, []
    def open(self, r, timeout=0):
        url = r if isinstance(r, str) else r.full_url
        if url.endswith("/api/generate"): self.did.append("unload"); self.free += self.vram; self.vram = None
        m = {"name": "k:latest", "size": 5000 << 20}
        return io.BytesIO(json.dumps({"models": [m] if url.endswith("tags") else [{**m, "size_vram": self.vram << 20}] if self.vram else []}).encode())
def small(free, vram, **cfg):
    g = Card(free, vram); X = live.Life.__new__(live.Life); X.isk = types.SimpleNamespace(cfg={"voice": True, "voice_first": True, "voice_needs_mb": 2900, "ollama": {"host": "", "model": "k"}, **cfg}); X.room = lambda: g.free
    keep, live.urllib.request.urlopen, live.urllib.request.Request, live.time = (live.urllib.request.urlopen, live.urllib.request.Request, live.time), g.open, lambda url, *a: types.SimpleNamespace(full_url=url), types.SimpleNamespace(sleep=lambda s: None)
    try: return X.cramped(), g.did
    finally: live.urllib.request.urlopen, live.urllib.request.Request, live.time = keep
assert small(1700, 5000) == (True, ["unload"]) and small(3000, 5000) == (False, []) and small(8000, None) == (False, []) and small(7000, None) == (True, [])
assert small(5000, 3500) == (False, ["unload"]) and small(3000, 4000) == (True, ["unload"]) and small(1700, 5000, voice_first=False) == (False, [])
print("LONG LIFE OK")
