"""show_context.sh: all that the mind reads, put together by the real code, without asking a mind and without a trace in the memory."""
import standin
import hashlib, json, os, pathlib, shutil, subprocess, sys, tempfile
ROOT = pathlib.Path(__file__).resolve().parents[1]
T = pathlib.Path(tempfile.mkdtemp()); home = T / "characters/soul_ru"; shutil.copytree(ROOT / "tests/characters", T / "characters")
(T / "tmp").mkdir()
(home / "diary.md").write_text("# Дневник\n\nСегодня нашла синюю пуговицу.\n")
(home / "talk.jsonl").write_text(json.dumps({"who": {"name": "Mila", "uid": "U-Mila", "host": False}, "key": "U-Mila", "message": "[пт, Mila] про жёлудь", "answer": "Жёлудь мой!", "at": "2026-01-02 10:00", "private": False, "secret": False}, ensure_ascii=False) + "\n")
(home / "profiles").mkdir(exist_ok=True); (home / "profiles/U-Mila.json").write_text(json.dumps({"callsign": "", "gender": "", "first_seen": "2026-01-01 10:00", "last_seen": "2026-01-01 10:00", "timezone": "", "days": 1, "messages": 3, "limits": [], "threads": [], "beliefs": [], "style": [], "feelings": [], "meetings": [], "species": [], "name": "Mila", "other_names": [], "call": ["Мила"], "facts": [{"text": "любит дождевых червей", "since": "2026-01-01"}]}, ensure_ascii=False))
marks = lambda: {str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted((T / "characters").rglob("*")) if p.is_file()}
before = marks()
def show(*args, lang="ru_RU.UTF-8", fine=True):
    r = subprocess.run([sys.executable, "-B", ROOT / "context.py", "--who", "soul_ru", *args], capture_output=True, text=True, timeout=50,
                       env={**{k: v for k, v in os.environ.items() if not k.startswith("LC_")}, "LANG": lang, "SOULKIT_CHARACTERS": str(T / "characters"), "TMPDIR": str(T / "tmp")})
    assert (r.returncode == 0) == fine, r.stderr[-2000:]
    return r.stdout if fine else r.stderr

got = show(); parts = [got.index(x) for x in ("КТО Я И ЧТО ПОМНЮ", "синюю пуговицу", "ИНСТРУМЕНТЫ:", "РАЗГОВОР ДО ЭТОГО: 0", "ПОСЛЕДНЕЕ СООБЩЕНИЕ", "из консоли, имя неизвестно] привет", "ИТОГО", "токенов")]
assert parts == sorted(parts) and "Жёлудь" not in got and "дождевых червей" not in got and "● " in got, got[-1500:]
raw = json.loads(show("--raw", "как", "дела")); assert raw["messages"][0]["role"] == "system" and raw["messages"][-1]["content"].endswith("] как дела") and raw["model"]
assert raw["messages"][0]["content"].strip()[:300] in got  # the same question, as the mind gets it
now = show("--now", "--from", "мила"); assert "Жёлудь мой!" in now, now[-900:]; assert "дождевых червей" in now, "no facts"; assert "гость \"Mila\"" in now, now[-900:]
assert "твой хост" in show("--from", "host").rsplit("ПОСЛЕДНЕЕ СООБЩЕНИЕ")[1] and "Такого знакомого нет" in show("--from", "Kot", fine=False)
en = show(lang="en_US.UTF-8"); assert "WHO I AM" in en and "THE LAST MESSAGE" in en and "] hello" in en and "ИТОГО" not in en
cloud = show("--mind", "claude"); assert "ум claude" in cloud and "ИТОГО" in cloud  # put together, and nobody paid for it
# with words it really thinks: a mind is played here, on a door of its own
import http.server, threading
asked, turns = [], [[{"message": {"thinking": "Надо "}}, {"message": {"thinking": "посчитать."}}, {"message": {"tool_calls": [{"function": {"name": "calculate", "arguments": {"expression": "17*23"}}}]}}, {"message": {}, "done": True}],
                    [{"message": {"content": "Это "}}, {"message": {"content": "391."}}, {"message": {}, "done": True}]]
class Door(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def send(self, text): self.send_response(200); self.end_headers(); self.wfile.write(text.encode())
    def do_GET(self): self.send('{"models": [], "version": "1"}')
    def do_POST(self):
        b = json.loads(self.rfile.read(int(self.headers["Content-Length"]))); asked.append((self.path, b))
        if self.path == "/api/chat": self.send("\n".join(json.dumps(x) for x in (turns[sum(p == "/api/chat" for p, _ in asked) - 1])) + "\n")
        else: self.send('{"capabilities": ["thinking", "tools", "completion"]}')
door = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Door); threading.Thread(target=door.serve_forever, daemon=True).start()
own = home / "config.json"; was = own.read_text() if own.exists() else None
own.write_text(json.dumps({**json.loads(was or "{}"), "ollama": {**json.loads(was or "{}").get("ollama", {}), "host": f"http://127.0.0.1:{door.server_port}", "model": "toy"}}))
for by in ((), ("--from", "host")):
    asked.clear(); got = show(*by, "сколько", "будет", "17*23?"); order = [got.index(x) for x in ("] сколько будет 17*23?", "#" * 100, "Надо посчитать.", "БЕРЁТ ИНСТРУМЕНТ: calculate", "expression: 17*23", "ИНСТРУМЕНТ ОТВЕТИЛ: calculate", "17*23 → 391", "СЛОВА", "КАК ЕГО СЛЫШИТ", "обращений к уму: 2")]
    assert order == sorted(order) and got.count("Это 391.") == 2, got[-1500:]
    assert asked[-1] == ("/api/generate", {"model": "toy", "keep_alive": 0}), asked[-1]  # it was not in the memory before, and is not now
n = len(asked); assert "####" not in show("--no-answer", "привет") and not any(p == "/api/chat" for p, _ in asked[n:])
door.shutdown(); door.server_close(); assert "Ум не ответил" in show("привет", fine=False)
own.write_text(was) if was is not None else own.unlink()
assert marks() == before and not any(p.name.startswith("context-") for p in (T / "tmp").iterdir()), "left something behind"
assert os.access(ROOT / "show_context.sh", os.X_OK)
shutil.rmtree(T); print("ok")
