"""Checks how reactions of the host are found in the logs: what counts, what each means, and whose talks stay out."""
import standin
import datetime, json, pathlib, sys, tempfile
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import reactions as R

V = lambda words, answer="Вот он, красивый.", asked="покажи анализатор": R.verdict(asked, answer, words)
for w in ("Нет, включи анализатор.", "Не, нет, просто возьми", "ты не поняла, я о другом", "я же просил анализатор", "не играет. сейчас починим", "No, the other one", "that's not what I meant", "You misunderstood me"): assert V(w) == "corrected", w
for w in ("Что? Я не понимаю, что происходит.", "what do you mean?", "А?"): assert V(w) == "puzzled", w
for w in ("умничка", "Он офигенный, ты просто посмотри на это.", "Да-да, именно так.", "haha, I love it", "спасибо тебе", "<3"): assert V(w) == "praised", w
for w in ("не знаю. мы ещё не придумали", "Ага, да.", "а сколько времени?", "конечно", "мне не нравится", "Я неплохо, а ты?", "", "now show me a song"): assert V(w) == "went on", w
assert V("Нет, не видел. А ты кто?", "Ты видел мой ключ?") == "went on" and V("покажи анализатор!") == "asked again" and V("да", asked="да") == "went on"

home = pathlib.Path(tempfile.mkdtemp()); (home / "logs").mkdir(); start = datetime.datetime(2026, 12, 31, 12, tzinfo=datetime.timezone.utc); log, clicks = [], []
when = lambda s: (start + datetime.timedelta(seconds=s)).isoformat(timespec="milliseconds")
def heard(s, text, id="U-Host", **more): log.append({"time": when(s), "kind": "heard", "text": f"[четверг 2026-12-31 12:00:00, текстом, X] {text}", "id": id, **more})
def said(s, text="Хорошо.", of=("host",), **more): log.append({"time": when(s), "kind": "said", "text": text, "of": list(of), "error": None, **more})
def click(s, action, host=True): clicks.append({"time": when(s), "id": "U-Host" if host else "U-Kot", "host": host, "action": action})
def found():
    (home / "logs/2026-12-31.jsonl").write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in log) + '{"time": "2026-12-3'); (home / "clicks.jsonl").write_text("".join(json.dumps(x) + "\n" for x in clicks))
    got = [(d["asked"], d["reaction"]) for d in R.pairs(home)]; log.clear(); clicks.clear(); return got

click(0, "send"); heard(0, "раз"); said(5); heard(20, "нет, два"); said(25); heard(40, "умница"); said(45); assert found() == [("раз", "corrected"), ("нет, два", "praised"), ("умница", "silent")]
click(0, "send"); heard(0, "раз"); said(5); heard(5000, "нет"); said(5005); assert found()[0] == ("раз", "silent")
click(0, "send"); heard(0, "раз"); said(5); click(8, "stop"); heard(20, "и ещё"); said(25); click(30, "repeat"); heard(40, "(молча показывает тебе картинку)"); said(45); assert found() == [("раз", "stopped"), ("и ещё", "repeated"), ("", "silent")]
click(0, "send"); click(7, "stop", host=False); heard(0, "раз"); said(5); heard(20, "и ещё"); assert found() == [("раз", "went on")]  # a guest has pressed it
click(0, "send"); heard(0, "раз"); said(5); assert found() == [("раз", "silent")] and R.pairs(home, start.timestamp() + 60) == []  # it may still come
# others, secrets and broken answers stay out
click(0, "send"); heard(0, "кот", id="U-Kot"); said(5, of=["kot"]); heard(20, "раз"); said(25); heard(30, "привет", id="U-Kot"); said(35, of=["kot"]); assert found() == []
click(0, "send"); heard(0, "тайна", secret=True); said(5, secret=True); heard(20, "раз"); said(25); heard(30, "тайна", secret=True); assert found() == []
click(0, "send"); heard(0, "раз"); said(5, of=["host", "kot"]); heard(20, "два"); said(25, error="interrupted"); heard(40, "три\n[четверг 2026-12-31 12:00:01, голосом, Kot] и я"); said(45); heard(60, "да"); assert found() == []
assert R.pairs(pathlib.Path(tempfile.mkdtemp())) == []

some = [{"time": when(0), "asked": "раз", "answer": "Два.", "words": "нет, три", "after": 9, "reaction": "corrected"}, {"time": when(9), "asked": "x", "answer": "y", "words": "", "after": None, "reaction": "silent"}]
for R.ENGLISH in (True, False): text = R.show(some); assert "нет, три" in text and "100 %" in text and ("corrected" in text) == R.ENGLISH
assert R.show(some[1:]) and "нет, три" not in R.show(some, "praised")
print("ok: reactions")
