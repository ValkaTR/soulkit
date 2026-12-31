"""Checks without a model that radio locators are worked out right, and that her thoughts end when her time is over."""
import standin
import contextlib, http.server, io, json, pathlib, sys, tempfile, threading, time
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import live, locator as L, mind, tongue
E = tongue.family("en").locator

for t, want in {"S58LKO28JK": (["KO28JK"], "58"), "принял 599KO29JK!": (["KO29JK"], "599"), "я в KO29JK, а он в JO62QM": (["KO29JK", "JO62QM"], None), "мой локатор ko29jk": (["KO29JK"], None),
                "мой локатор КО29JK": (["KO29JK"], None), "квадрат KO29": (["KO29"], None), "KO29JK12": (["KO29JK"], None)}.items():
    assert L.find(t) == (want[0], want[1]), (t, L.find(t))
for t in ("привет", "ko29jk", "KO29", "ES1XYZ", "номер А123ВС", "U-AB12CD34EF", "KO29ZZ", "XKO29JKX", "", None):
    assert L.find(t)[0] == [], (t, L.find(t))
a, b = L.middle("KO29JK"); assert abs(a - 59.4375) < .001 and abs(b - 24.7917) < .001
a, b = L.middle("GG87JC"); assert abs(a + 22.8958) < .001 and abs(b + 43.2083) < .001  # south and west
assert L.middle("KO29") == (59.5, 25.0)
assert "Эстония" in L.place("KO29JK") and "Tallinn" in L.place("KO29JK") and "Эстония" in L.place("KO28JK") and "ни одного города" in L.place("HI50AA") and "Бразилия" in L.place("GG87JC") and "южной" in L.place("GG87JC")
assert "111 км" in L.between("KO28JK", "KO29JK") and L.between("KO28JK", "KO29JK").endswith("север") and L.between("KO29JK", "KO28JK").endswith("юг") and not L.between("KO29JK", "KO29JK")
assert L.between("KO29JK", "JO62QM").endswith("юго-запад")

h = L.Heard(); n = h.note("kot", "что значит S58LKO28JK?", 1000)
assert "сила сигнала 8 из 9" in n and "KO28JK: Эстония" in n
assert not h.note("kot", "спасибо!", 1010) and "KO28JK" in h.note("kot", "а в какой это стране?", 1020) and not h.note("anna", "а в какой это стране?", 1020)
n = h.note("kot", "ой, на самом деле KO29JK", 1030); assert "Tallinn" in n and "От KO28JK до KO29JK" in n and "Рапорт" not in n
assert not h.note("kot", "а где это?", 1030 + L.KEEP + 1)
assert "сила сигнала 9 из 9" in h.note("kot", "рапорт 59, KO29JK", 9000)
en = E.Heard().note("kot", "S58LKO28JK, how far is JO62QM?"); assert not tongue.RUSSIAN.search(en) and "Estonia" in en and "Germany" in en, en

# --- her time to think: a pretended Ollama that never stops thinking
asked, calls = [], []
class Ollama(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        if self.path == "/api/show":
            return self.send_error(404)
        asked.append(body)
        self.send_response(200); self.end_headers()
        def send(**m): self.wfile.write(json.dumps(m).encode() + b"\n"); self.wfile.flush()
        try:
            if not body["think"]:
                send(message={"content": "Думала, но не разобралась."}, done=True, done_reason="stop"); return
            if calls:
                send(message={"tool_calls": [calls.pop()]}, done=True, done_reason="stop"); return
            for _ in range(400):
                send(message={"thinking": "может, Перу? "}); time.sleep(.01)
            send(message={}, done=True, done_reason=how)
        except OSError:
            pass
server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Ollama); threading.Thread(target=server.serve_forever, daemon=True).start()
home = pathlib.Path(tempfile.mkdtemp()); (home / "soul.md").write_text("Ты Душа.")
def say(minutes):
    asked.clear()
    (home / "config.json").write_text(json.dumps({"mind": "ollama", "log_messages": True, "ollama": {"model": "m", "host": f"http://127.0.0.1:{server.server_port}", "num_ctx": 24576, "think_minutes": minutes}}))
    I, start = mind.Soul("ollama", home), time.time()
    with contextlib.redirect_stdout(io.StringIO()):
        said = "".join(I.say("[вс, Kot] где это?", live.Who("Kot", "U-Kot"))).strip()
    return said, time.time() - start, [json.loads(x) for f in sorted((home / "logs").glob("*.jsonl")) for x in f.read_text().splitlines() if '"said"' in x][-1]
how = "stop"
said, took, line = say(.01)
assert said == "Думала, но не разобралась." and took < 3 and line["out_of_time"] and len(asked) == 2, (said, took, line)
last = asked[1]["messages"][-1]["content"]; assert "где это?" in last and "время на раздумья вышло" in last and "Перу" in last and "Не угадывай" in last and "tools" not in asked[1]
calls[:] = [{"function": {"name": "calculate", "arguments": {"expression": "1/0"}}}]
said, took, line = say(.01); assert line["sums"] == ["1/0 → Ошибка: division by zero"] and line["out_of_time"] and said == "Думала, но не разобралась.", line
said, took, line = say(0); assert took > 3.5 and "out_of_time" not in line and "вышло" not in asked[1]["messages"][-1]["content"]  # no limit
how = "length"
said, took, line = say(5); assert "out_of_time" not in line and line["asked_again"] and "вышло" in asked[1]["messages"][-1]["content"]  # not late, but cut off in circles
said_, talk = mind.told([{"role": "user", "content": "а"}], ""), None; assert "оборвались" not in said_[0]["content"]
print("ok")
