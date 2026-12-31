"""Checks the rows that the program makes for her: exactly so many letters, and in her answer untouched. No model and no Resonite needed."""
import standin
import json, pathlib, sys, tempfile
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import guards, live, mind, rows, tongue

made = lambda **g: rows.make(g)[1]
assert made(what="repeat", text="А", count=100) == "А" * 100 and made(what="repeat", text="мяу", count=3) == "мяу мяу мяу" and made(what="repeat", text="а", count=3, capitals=True, between="-") == "А-А-А"
for what, among in (("random_vowels", rows.VOWELS), ("random_consonants", rows.CONSONANTS), ("random_letters", rows.VOWELS + rows.CONSONANTS), ("random_digits", rows.DIGITS)):
    r = made(what=what, count=300); assert len(r) == 300 and set(r) <= set(among) and len(set(r)) > 5 and r != made(what=what, count=300), what
r = made(what="random_syllables", count=100, capitals=True); assert len(r) == 200 and r.isupper() and all(a.lower() in rows.CONSONANTS and b.lower() in rows.VOWELS for a, b in zip(r[::2], r[1::2]))
for bad in ({}, {"what": "random_vowels"}, {"what": "random_vowels", "count": 0}, {"what": "random_vowels", "count": 301}, {"what": "random_vowels", "count": "100"}, {"what": "random_vowels", "count": True}, {"what": "repeat", "count": 5}, {"what": "repeat", "text": "x" * 31, "count": 5}, {"what": "poem", "count": 5}, {"what": None, "count": 5}):
    told, row = rows.make(bad); assert told.startswith("Ошибка") and not row, bad

home = pathlib.Path(tempfile.mkdtemp()); (home / "soul.md").write_text("Ты Душа."); (home / "config.json").write_text(json.dumps({"mind": "ollama", "host_name": "ValkaTR", "ollama": {"model": "m", "host": "http://localhost:9", "num_ctx": 1}}))
plan, seen = [], []
def model(cfg, system, messages, exact=False, trace=None):
    seen.append((cfg, messages)); step = plan.pop(0) if plan else "ничего"
    if isinstance(step, str): yield step; return
    trace["calls"], trace["back"] = step, lambda results: [{"role": "assistant", "content": ""}, *({"role": "tool", "content": r} for r in results)]
    yield ""
mind.MINDS["ollama"] = model; I = mind.Soul("ollama", home); KOT = live.Who("Kot", "U-Kot")
say = lambda text, *steps: (plan.__setitem__(slice(None), steps), seen.clear(), "".join(I.say(f"[среда 2026-12-30 23:00:00, голосом, друг \"Kot\"] {text}", KOT)))[-1]
out = say("скажи сто букв А", [("row", {"what": "repeat", "text": "А", "count": 100})], "Уф, охрипла!"); assert out.split() == ["А" * 100, "Уф,", "охрипла!"] and any(t[0] == "row" for t in seen[0][0]["tools"]), out
assert "А" * 20 not in str(seen[1][1][-1]) and "ровно 100" in str(seen[1][1][-1]) and I.talk[-1]["answer"].startswith("А" * 100 + "\n")  # she is told, and need not copy it
out = say("а теперь гласные", "Держи!", [("row", {"what": "random_vowels", "count": 100})], "Вот."); assert "Держи!" in out  # she only spoke: nothing is put in
out = say("и слоги, и цифры", [("row", {"what": "random_syllables", "count": 9}), ("row", {"what": "random_digits", "count": 7})], "Вот."); a = out.split(); assert [len(x) for x in a] == [18, 7, 4] and a[1].isdigit(), out
out = say("миллион букв", [("row", {"what": "random_letters", "count": 10 ** 6})], "Столько не могу."); assert out.strip() == "Столько не могу." and I.row == ""
assert guards.called_for("row", "скажи 100 букв А") and guards.called_for("row", "повтори мяу 20 раз") and not guards.called_for("row", "привет, как дела?")

fake = "аеуио" * 15
for row, said, left in (("А" * 100, "А-А-А-А-А-А Уф!", "Уф!"), ("А" * 100, "А" * 90 + "\nУф!", "Уф!"), ("мяу мяу мяу", "мяу мяу мяу мяу. Пик!", "Пик!"), ("мяу мяу", "Мяу! Вот.", "Мяу! Вот."), ("А" * 9, "А теперь ты!", "А теперь ты!"), ("А" * 100, "А" * 90, ""),
                        ("уаэо", "Вот!", "Вот!"), ("", "мяу мяу мяу мяу", "мяу мяу мяу мяу"), ("уаэо", f"Держи:\n{fake}\nХвост устал!", "Держи:\nХвост устал!"), ("уаэо", "Вот: а е у и о а е у. Уф, я и ты!", "Вот: Уф, я и ты!"), ("уаэо", f"Вот! {fake}", "Вот! "), ("мяу мяу", "Я и мяу, и хвост.", "Я и мяу, и хвост.")):
    for step in (1, 4, 999):
        c = rows.Copied(row); got = "".join(c.feed(said[i:i + step]) for i in range(0, len(said), step)) + c.feed("", final=True); assert got == left, (row[:9], said[:20], step, got)
out = say("сто раз А", [("row", {"what": "repeat", "text": "А", "count": 100})], "А " * 80 + "Уф!"); assert out.split() == ["А" * 100, "Уф!"], out
E = tongue.family("en")  # her English self has her own letters
r = E.rows.make({"what": "random_vowels", "count": 200})[1]; assert len(r) == 200 and set(r) <= set("aeiouy") and not tongue.RUSSIAN.search(str(E.rows.tool()) + str(E.rows.make({"what": "random_digits", "count": 3})))
assert E.guards.called_for("row", "say 100 letters A") and not E.guards.called_for("row", "hello there")
print("ALL OK")
