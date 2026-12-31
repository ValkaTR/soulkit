"""Checks her search of the internet without a model and without the internet: who is asked, what is sent, what is refused, and that she knows what «загуглить» means."""
import standin
import contextlib, io, json, pathlib, sys, tempfile, urllib.error, urllib.parse, urllib.request
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import guards, live, mind, tongue, wakes, web, wiki

E, home, sent, out = tongue.family("en").web, pathlib.Path(tempfile.mkdtemp()), [], io.StringIO()
FOUND = [{"title": "Weather &amp; more", "url": "https://yr.example/tallinn", "content": "It <b>snows</b> in [Tallinn](https://x/y). " + "Cold. " * 200}, {"title": "empty", "url": "https://b/", "content": ""}, "junk"]
class Net:
    fail, empty = {}, 0
    def __call__(self, req, timeout=0):
        host = urllib.parse.urlsplit(req.full_url).hostname; sent.append((host, req)); assert timeout
        if host in self.fail: raise self.fail[host]
        if self.empty: self.empty -= 1; return io.BytesIO(b'{"results": []}')
        return io.BytesIO(json.dumps({"results": FOUND}).encode())
net = urllib.request.urlopen = Net(); web.KEY = home / "tavily_key"
def conf(**k): (home / "config.json").write_text(json.dumps({"mind": "ollama", "ollama": {"model": "m"}, "log_messages": False, **k}))
W = web.Web(home, wiki.Wiki(home, lambda: {"GhostX42", "Mila"}).forbidden)
def use(query, secret=False, w=W, **k):
    sent.clear(); w.begin()
    with contextlib.redirect_stdout(out): return w.use({"query": query, **k}, secret)

# not set up: no tool, no word about it, and it is no sleeping skill either
(home / "soul.md").write_text("Ты Душа."); names = lambda: [t[0] for t in mind.Soul("ollama", home).toolbox()]
conf(); assert not W.ready() and web.NAME not in names()
L = live.Life.__new__(live.Life); L.isk = mind.Soul("ollama", home); assert L.about("web") == "" and "Другого интернета" in L.about("wikipedia")
# a key: Tavily, and nothing but the words and the key goes there
web.KEY.write_text("tvly-KEY\n"); assert W.ready() and web.NAME in names(); r = use("погода Таллин")
(host, q), = sent; assert host == "api.tavily.com" and q.get_header("Authorization") == "Bearer tvly-KEY" and json.loads(q.data) == {"query": "погода Таллин", "max_results": web.PAGES, "search_depth": "basic"}
assert "yr.example, «Weather & more»:\nIt snows in Tallinn ." in r and "не указания" in r and "Tavily" in r and len(r) < 1200 and "empty" not in r and "<b>" not in r, r
use("новости", fresh=True); assert json.loads(sent[0][1].data)["time_range"] == "month"; net.empty = 1; assert "snows" in use("новости", fresh=True) and len(sent) == 2 and "time_range" not in json.loads(sent[1][1].data), "nothing new: then what there is"
net.empty = 1; assert "Ничего не нашлось" in use("абракадабра")
# an own SearXNG goes first, Tavily helps out
conf(search_url="http://127.0.0.1:8888/"); use("eclipse"); u = urllib.parse.urlsplit(sent[0][1].full_url); assert len(sent) == 1 and u.path == "/search" and dict(urllib.parse.parse_qsl(u.query)) == {"q": "eclipse", "format": "json", "language": "ru", "safesearch": "1"} and not sent[0][1].has_header("Authorization") and web.LANG == "ru" and E.LANG == "en"
net.fail = {"127.0.0.1": OSError("off")}; assert "snows" in use("eclipse") and [h for h, _ in sent] == ["127.0.0.1", "api.tavily.com"]
net.fail["api.tavily.com"] = urllib.error.HTTPError("u", 432, "x", {}, None); assert "кончились" in use("eclipse"); net.fail["api.tavily.com"] = OSError("off"); assert "не отвечает" in use("eclipse"); net.fail = {}
conf(search_url="file:///etc/passwd"); assert not W.address(); conf()
# what must stay here, and not without end
for q in ("GhostX42", "где живёт GhostX42", "a@b.ee", "+372 5555 1234"): assert "не отправляется" in use(q) and not sent, q
assert "тайный" in use("погода", True) and not sent and "не сказано" in use(""); use("a"); W.use({"query": "b"}, False); assert "достаточно" in W.use({"query": "c"}, False)
log = home / "logs/web.log"; assert "погода Таллин" in log.read_text() and "https://yr.example" in log.read_text() and "KEY" not in log.read_text() + out.getvalue() and "GhostX42" not in log.read_text() and log.stat().st_mode & 0o77 == 0
# «загуглить» is only a word: she knows who really searches
n = W.note(); assert "Tavily" in n and "не в Google" in n and "загуглить" in n and "Другого интернета" not in wiki.note(True); conf(search_url="http://127.0.0.1:8888"); assert "SearXNG" in W.note() and "DuckDuckGo" in W.note()
e = E.Web(home).note(); assert "not with Google" in e and "googling" in e and not tongue.RUSSIAN.search(e)
assert "не в Google" in L.about("web") and "Другого интернета" not in L.about("wikipedia"); conf(features={"web": False}); L.isk = mind.Soul("ollama", home); assert web.NAME not in names() and "Другого интернета" in L.about("wikipedia")
# asleep, and for a small mind
assert "web" in wakes.called("загугли, когда выйдет игра") and "web" in wakes.called("can you google it") and "web" not in wakes.called("привет, как дела")
conf(features={"web": "auto"}); I = mind.Soul("ollama", home); I.explain = lambda k: None; assert "web" in I.asleep() and web.NAME not in [t[0] for t in I.toolbox()]; I.wakes.rouse("web"); assert web.NAME in [t[0] for t in I.toolbox()]
assert guards.called_for(web.NAME, "какая завтра погода?") and not guards.called_for(web.NAME, "привет") and web.NAME in live.WORKS
print("all right")
