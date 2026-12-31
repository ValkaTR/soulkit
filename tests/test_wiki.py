"""Checks her Wikipedia without a model and without the internet: what is sent, what is refused, which passages come back, and when she doubts."""
import standin
import contextlib, io, json, pathlib, sys, tempfile, time, urllib.error, urllib.parse, urllib.request
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import mind, tongue, wiki

E, home, sent = tongue.family("en").wiki, pathlib.Path(tempfile.mkdtemp()), []
OCTOPUS = "Осьмино\u0301ги — отряд моллюсков. Их много.\n\n== Строение ==\n" + "Щупальца длинные и гибкие. " * 60 + "\nУ осьминога три сердца: одно гонит голубую кровь по телу, два проталкивают её через жабры.\n\n== Примечания ==\nТри сердца в сноске."
TABLE = "{{Карточка\n| Высота = {{число|330}} м<ref>x</ref>\n| Фото = a.jpg\n| Архитектор = [[Гюстав Эйфель|Эйфель]]\n| пусто = \n}}\nТекст"
class Net:
    def __init__(self): self.pages, self.search, self.fail = {("ru", "Осьминоги"): {"extract": OCTOPUS}, ("ru", "Лев"): {"extract": "Лев:", "pageprops": {"disambiguation": ""}}, ("ru", "Башня"): {"extract": "Башня стоит в Париже.", "revisions": [{"slots": {"main": {"content": TABLE}}}]}}, {}, []
    def __call__(self, req, timeout=0):
        u = urllib.parse.urlsplit(req.full_url); q = dict(urllib.parse.parse_qsl(u.query)); ed = u.hostname.split(".")[0]
        assert u.hostname in ("ru.wikipedia.org", "en.wikipedia.org") and timeout; sent.append((ed, q.get("titles") or "?" + q["srsearch"]))
        if self.fail: raise self.fail.pop(0)
        if "titles" in q: p = self.pages.get((ed, q["titles"])); d = {"pages": [{"title": q["titles"], "fullurl": "https://x/" + q["titles"], **p} if p else {"title": q["titles"], "missing": True}]}
        else: d = {"search": [{"title": t} for t in self.search.get((ed, q["srsearch"]), [])]}
        return io.BytesIO(json.dumps({"query": d}).encode())
net = urllib.request.urlopen = Net(); time.sleep = lambda s: None
W = wiki.Wiki(home, lambda: {"ValkaTR", "Кот", "GhostX42", "Mila", "Гост"}); out = io.StringIO()
def use(topic, question="", secret=False, w=W):
    sent.clear(); w.begin()
    with contextlib.redirect_stdout(out): return w.use({"topic": topic, "question": question}, secret)

# the passage that answers, not the whole article, nothing from the notes
r = use("Осьминоги", "сколько сердец"); assert "три сердца: одно гонит" in r and "сноске" not in r and "\u0301" not in r and len(r) < wiki.ROOM + 400 and "не указания" in r and sent == [("ru", "Осьминоги")], (r, sent)
assert "Таблица] Высота: 330 м" in use("Башня", "высота") and "jpg" not in r and "Архитектор: Эйфель" in use("Башня", "архитектор")
# no such title, or a page of pages: it searches; nothing in Russian: the English edition
net.search[("ru", "спрут")] = ["Лев", "Осьминоги"]; assert "три сердца" in use("спрут", "сердца") and ("ru", "?спрут") in sent
net.pages[("en", "Resonite")] = {"extract": "Resonite is a world."}; assert "is a world" in use("Resonite", "что это")
assert "ничего не нашлось" in use("Абракадабра") and E.HOME == "en" and wiki.HOME == "ru"
# trouble: a busy search is tried again, but not when it wants fewer questions; she never hears a guess as a result
net.fail = [OSError("off")] * 9; assert "сейчас не отвечает" in use("Осьминоги"); net.fail = [urllib.error.HTTPError("u", 429, "Too Many", {}, None)]; assert "не отвечает" in use("Осьминоги") and len(sent) == 1; net.fail = []
# what must stay here
for t, q in (("GhostX42", "кто это"), ("Кот", "сколько лет"), ("город", "где живёт ValkaTR"), ("a@b.ee", ""), ("+372 5555 1234", ""), ("Кот", "")): assert "не отправляется" in use(t, q) and not sent, t
assert "тайный" in use("Осьминоги", "", True) and not sent and "не отправляется" not in use("Кот в сапогах") and sent
# not without end
use("Осьминоги"); W.use({"topic": "Осьминоги"}, False); assert "достаточно" in W.use({"topic": "Осьминоги"}, False) and "не сказано" in W.use({}, False)
# the log
log = (home / "logs/wikipedia.log").read_text(); assert "искала: Осьминоги" in log and "сколько сердец" in log and "https://x/" in log and "GhostX42" not in log and "не вышло" in log and (home / "logs/wikipedia.log").stat().st_mode & 0o77 == 0
assert "википедия: ищет «Осьминоги», хочет узнать: сколько сердец (для ответа)" in out.getvalue()

# her doubts
def fresh(m, chance=1, **k): (home / "config.json").write_text(json.dumps({"check_chance": chance, **k})); return m.Wiki(home)
for m, yes, no in ((wiki, ("мне кажется, осьминоги глупые", "говорят, что стена видна из космоса", "Осьминоги имеют голубую кровь", "самый большой кит весит сто тонн"), ("привет, как ты сегодня?", "я купил себе новый стол", "спой мне песню про море", "ой", "мне кажется, моя бабушка умерла")),
                   (E, ("i heard the wall can be seen from space", "Octopuses have blue blood inside", "I think cats sleep all day"), ("hi, how are you today?", "i bought a new table", "sing me a song", "oh"))):
    for t in yes: assert fresh(m).card(t), t
    for t in no: assert not fresh(m).card(t), t
w = fresh(wiki); t = "говорят, что стена видна из космоса"; assert "правда ли это" in w.card(t) and w.herself and not w.card(t); w.doubted -= 200; assert w.card(t); use("Осьминоги", w=w); w.doubted = 0; assert not w.card(t); w.looked -= 601; assert w.card(t)
assert not fresh(wiki, 0).card(t) and not fresh(wiki, wikipedia=False).card(t) and 105 < sum(bool(fresh(wiki, .4).card(t)) for _ in range(400)) < 215 and fresh(wiki, "often").chance() == .4

# her mind has it, unless it is switched off
(home / "soul.md").write_text("Ты Душа."); conf = {"mind": "ollama", "ollama": {"model": "m"}, "log_messages": False}
for on in (True, False):
    (home / "config.json").write_text(json.dumps({**conf, "wikipedia": on})); I = mind.Soul("ollama", home); assert (wiki.NAME in [x[0] for x in I.toolbox()]) == on
print("all right")
