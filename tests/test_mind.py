"""Checks both minds and switching. Claude is played by a local fake server, so nothing leaves the PC and nothing is billed."""
import standin
import http.server, json, os, pathlib, shutil, sys, tempfile, threading, time
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import character
import mind
got = {}
class H(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_POST(self):
        got.update(json.loads(self.rfile.read(int(self.headers["Content-Length"])))); got["path"] = self.path
        self.send_response(200); self.send_header("Content-Type", "text/event-stream"); self.end_headers()
        ev = [{"type": "message_start", "message": {"id": "m", "type": "message", "role": "assistant", "model": "fake", "content": [], "stop_reason": None, "stop_sequence": None, "usage": {"input_tokens": 1, "output_tokens": 1}}},
              {"type": "content_block_start", "index": 0, "content_block": {"type": "text", "text": ""}},
              {"type": "content_block_delta", "index": 0, "delta": {"type": "text_delta", "text": "Squeak from Claude."}},
              {"type": "content_block_stop", "index": 0},
              {"type": "message_delta", "delta": {"stop_reason": "end_turn", "stop_sequence": None}, "usage": {"output_tokens": 4}}, {"type": "message_stop"}]
        for e in ev: self.wfile.write(f"event: {e['type']}\ndata: {json.dumps(e)}\n\n".encode())
srv = http.server.HTTPServer(("127.0.0.1", 0), H); threading.Thread(target=srv.serve_forever, daemon=True).start()
os.environ.update(ANTHROPIC_BASE_URL=f"http://127.0.0.1:{srv.server_port}", ANTHROPIC_API_KEY="fake")
tmp = pathlib.Path(tempfile.mkdtemp())
for f in ("soul.md", "config.json"): shutil.copy(character.source(f), tmp)
i = mind.Soul("ollama", tmp)
def talk(t):
    t0 = time.time(); first = None; out = ""
    for p in i.say(t):
        if p and first is None: first = time.time() - t0
        out += p
    print(f"[{i.mind}] first word {first:.2f}s, all {time.time()-t0:.2f}s\n  > {t}\n  < {out.strip()}"); return out
talk("Привет! Кто ты, и настоящая ли ты мышь?")
talk("Мой любимый сыр гауда. У тебя есть душа?")
i.use("claude"); assert "Squeak" in talk("Снова привет")
assert len(got["messages"]) == 5 and "гауда" in json.dumps(got["messages"], ensure_ascii=False) and got["fallbacks"] == "default" and got["output_config"] == {"effort": "low"}
i.use("ollama"); said = talk("Какой сыр я люблю, помнишь?").lower(); assert "гауд" in said or "гуд" in said  # she remembers it, even if she misspells it
talk("Привет! Ты любишь дождь?")
print("diary:", i.write_diary()); assert i.diary.read_text().startswith("\n### 2")
j = mind.Soul("ollama", tmp); i = j; talk("Помнишь что-нибудь с прошлого раза?")
try: i.use("gpt"); raise SystemExit("bad mind accepted")
except ValueError: pass
shutil.rmtree(tmp); print("ALL OK")
