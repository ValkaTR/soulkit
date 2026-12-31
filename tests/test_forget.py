"""Checks «забудь меня» on invented people: she asks first, everything of that person goes, and nothing of the others. No model needed."""
import standin
import json, pathlib, shutil, sys, tempfile, types
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import character
import forget, live, mind, pages, recordings

for t in ("забудь меня", "Душа, забудь меня, пожалуйста!", "Forget me", "забудь обо мне"): assert forget.ASK.search(t), t
for t in ("не забудь меня", "никогда не забудь меня", "don't forget me", "забудь это", "ты меня забудешь?"): assert not forget.ASK.search(t), t
for t in ("да", "Да!", "да, забудь меня", "yes"): assert forget.YES.fullmatch(t), t
for t in ("да ладно", "да нет", "дай подумать", "нет", "да, а что удалится?"): assert not forget.YES.fullmatch(t), t

home = pathlib.Path(tempfile.mkdtemp())
for f in ("soul.md", "config.json"): shutil.copy(character.source(f), home)
(home / "config.json").write_text(json.dumps({**json.loads((home / "config.json").read_text()), "log_messages": True, "log_secrets": True, "host_name": "ValkaTR", "host_id": "U-ValkaTR"}))
I = mind.Soul("ollama", home); clock = [1e6]; forget.time = types.SimpleNamespace(time=lambda: clock[0])
kot, mila, valka, ghost = live.Who("Kotofey", "U-Kot"), live.Who("Mila", "U-Mila"), live.Who("ValkaTR", "U-V", True), live.Who("unknown")
lines = lambda *d: "".join(json.dumps(x, ensure_ascii=False) + "\n" for x in d)

for w in (kot, mila, valka): I.people.met(w)
d = I.people.load("U-Kot"); d["call"] = ["Степан"]; I.people.save("U-Kot", d); I.people.confide("U-Kot", "тайна")
(home / "album").mkdir()
pic = lambda f, w, **k: {"file": f, "at": "x", "by": w.name, "id": w.uid, "key": I.people.key(w), "message": "m", "secret": False, "in_frame": [], **k}
(home / "album/album.jsonl").write_text(lines(pic("1.jpg", mila, alike={"file": "2.jpg", "how": "x"}), pic("2.jpg", kot), pic("3.jpg", kot, secret=True), pic("4.jpg", valka)))
for n in "1234": (home / f"album/{n}.jpg").write_text("x")
(home / "logs").mkdir(); log = home / "logs/2026-12-26.jsonl"
KEEP = [{"kind": "heard", "id": "U-Mila", "text": "[x, гость \"Mila\"] привет"}, {"kind": "said", "text": "Привет, Мила"}, {"kind": "profile", "text": "+ Любит чай"},
        {"kind": "heard", "id": None, "text": "[x, ValkaTR, твой хост] как там Kotofey?"}, {"kind": "said", "text": "Kotofey хорошо"}, {"kind": "state", "of": ["host"], "text": "a"}]
GO = [{"kind": "heard", "id": "U-Kot", "text": "[x, гость] я Степан"}, {"kind": "said", "text": "Ок"}, {"kind": "profile", "text": "звать: Степан"}, {"kind": "learned", "who": "Kotofey", "new": []}]
late = [{"kind": "album", "file": "3.jpg"}, {"kind": "profile", "text": "Степана зовут"}, {"kind": "diary", "of": ["U-Kot", "host"], "text": "x"}]
log.write_text(lines(*GO, *KEEP, *late) + "не json\n")
(home / "clicks.jsonl").write_text(lines({"id": "U-Kot", "host": False}, {"id": "U-Mila", "host": False}, {"id": None, "host": True}))
I.wisdom.save({"lessons": [{"text": "Урок", "from": "x", "by": [{"key": "U-Kot", "name": "Kotofey"}, {"key": "U-Mila", "name": "Mila"}], "with": "U-Kot", "thanked": False, "since": "2999-01-01", "confirmed": [], "doubt": "", "was": []}], "past": []})
I.beliefs.save([{"q": "Душа?", "view": "Да", "sure": 1, "last": "", "moved": [{"at": "x", "thought": "мысль", "key": "U-Kot", "name": "Kotofey"}], "was": []}])
I.diary.write_text("\n### 2026-12-26 14:00\nСтепан пришёл.\n\n### 2026-12-26 15:00\nМила пришла.\n")
turn = lambda w, p=False: {"who": w, "key": I.people.key(w), "message": "m", "answer": "a", "secret": p, "private": p}
I.talk = [turn(kot), turn(mila), turn(kot, True)]
for w in (kot, mila): I.people.heard(w, "m", "a"); I.people.before[I.people.key(w)] = {"facts": []}
sound = home / "x.wav"; sound.write_bytes(b"RIFF"); K = recordings.Recordings(home); mine, hers = (K.add(sound, w.name, w.uid, w.host, {"text": "привет"}) for w in (kot, mila))
files = lambda: sorted(p.name for p in (home / "album").glob("*.jpg"))
F = I.farewell; before = {p: p.read_bytes() for p in home.rglob("*") if p.is_file()}

# she asks first; another person's yes, a late yes or another answer changes nothing
assert F.hears(kot, "привет") is None and F.hears(kot, "да") is None and F.hears(ghost, "забудь меня")[0] == "stranger"
assert F.hears(kot, "забудь меня")[0] == "ask" and F.hears(mila, "да") is None and F.hears(kot, "нет")[0] == "kept" and F.hears(kot, "да") is None
F.hears(kot, "забудь меня"); clock[0] += 301; assert F.hears(kot, "да") is None
F.hears(kot, "забудь меня"); assert F.hears(kot, "да ладно") is None and F.hears(kot, "да") is None
assert "4 " not in F.hears(kot, "забудь меня")[1] and "1 твоих снимков" in F.hears(valka, "забудь меня")[1]; F.hears(valka, "нет")
assert {p: p.read_bytes() for p in home.rglob("*") if p.is_file()} == before

# through the world, also during a break
I.limits.of(kot)["until"] = 9e99; L = live.Life.__new__(live.Life); L.isk, said = I, []
L.pages, L.tell = types.SimpleNamespace(clear=lambda: said.append("cleared")), lambda t, **k: said.append(t)
extra = home / "album/9.jpg"; extra.write_text("x")
(home / "album/originals").mkdir()
for n in ("2.png", "3.webp", "9.png", "1.png", "4.gif"): (home / "album/originals" / n).write_text("x")
assert not L.farewell(mila, "привет") and L.farewell(kot, {"text": "забудь меня", "file": str(extra)}) and not extra.exists()
assert L.farewell(kot, "да") and said[-2] == "cleared" and "Готово" in said[-1], said

assert not (home / "profiles/U-Kot.json").exists() and (home / "profiles/U-Mila.json").exists() and (home / "profiles/U-ValkaTR.json").exists()
assert sorted(p.name for p in (home / "album/originals").iterdir()) == ["1.png", "4.gif"]
assert files() == ["1.jpg", "4.jpg"] and [e["file"] for e in I.album.entries()] == ["1.jpg", "4.jpg"] and "alike" not in I.album.entries()[0]
assert log.read_text() == lines(*KEEP) + "не json\n", log.read_text()
assert not (K.folder / mine).exists() and (K.folder / hers).exists() and [json.loads(l)["id"] for l in K.index.read_text().splitlines()] == ["U-Mila"]
assert [json.loads(l)["id"] for l in (home / "clicks.jsonl").read_text().splitlines()] == ["U-Mila", None]
x = I.wisdom.load()["lessons"][0]; assert [b["key"] for b in x["by"]] == ["U-Mila"] and x["with"] == "" and x["text"] == "Урок"
m = I.beliefs.load()[0]["moved"][0]; assert m == {"at": "x", "thought": "мысль", "key": "", "name": ""}
assert [t["key"] for t in I.talk] == ["U-Mila"] and list(I.people.pending) == [("U-Mila", False)] and list(I.people.before) == ["U-Mila"]
assert "Степан" in I.diary.read_text() and json.loads((home / "forgotten.jsonl").read_text())["diary"] == ["2026-12-26 14:00"]
rest = "".join(p.read_text(errors="replace") for p in home.rglob("*") if p.is_file() and p != I.diary and p != log)
assert "Степан" not in rest and "Kotofey" not in rest and "U-Kot" not in rest
assert I.limits.left(kot)  # being forgotten is no way out of a break
I.people.met(kot); assert I.people.load("U-Kot")["messages"] == 1  # they may meet anew

# what cannot be done is said, not hidden
(home / "wisdom.json").write_text("{oops"); F.hears(mila, "forget me"); assert F.hears(mila, "yes")[0] == "failed" and (home / "wisdom.json").read_text() == "{oops"
# new log lines say whose they are
mind.MINDS["ollama"] = lambda *a: iter(["Привет!"]); list(I.say("[x, гость] привет", kot))
new = [json.loads(l) for f in (home / "logs").glob("*.jsonl") for l in f.read_text().splitlines() if l.startswith("{")]
assert any(l["kind"] == "said" and l.get("of") == ["U-Kot"] for l in new)
shutil.rmtree(home); print("FORGET OK")
