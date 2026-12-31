"""qwen4.py: the translator between a character and llama-server. The model itself is played."""
import standin
import http.server, json, pathlib, sys, tempfile, threading, urllib.request
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import character, mind, qwen4

q = qwen4.question({"think": False, "options": {"temperature": .5, "num_predict": 9}, "tools": [1], "messages": [{"role": "system", "content": "S"}, {"role": "user", "content": "что тут", "images": ["QUJD"]},
    {"role": "assistant", "content": "", "thinking": "хм", "tool_calls": [{"function": {"name": "a", "arguments": {"x": 1}}}, {"function": {"name": "b", "arguments": {}}}]}, {"role": "tool", "tool_name": "a", "content": "1"}, {"role": "tool", "tool_name": "b", "content": "2"}]})
m = q["messages"]; assert q["reasoning_effort"] == "none" and q["max_tokens"] == 9 and q["top_k"] == 20 and m[1]["content"][1]["image_url"]["url"].endswith("QUJD")
assert [c["id"] for c in m[2]["tool_calls"]] == [m[3]["tool_call_id"], m[4]["tool_call_id"]] and json.loads(m[2]["tool_calls"][0]["function"]["arguments"]) == {"x": 1} and m[2]["reasoning_content"] == "хм"
assert qwen4.question({"think": "low"})["reasoning_effort"] == "low" and qwen4.question({"think": "medium"})["reasoning_effort"] == "high" and qwen4.question({})["reasoning_effort"] == "low"

line = lambda **d: b"data: " + json.dumps(d).encode() + b"\n"
part = lambda **d: line(choices=[{"delta": d}])
said = [part(reasoning_content="ду"), part(content="При"), part(content="вет"), line(choices=[{"delta": {}, "finish_reason": "stop"}]), line(choices=[], usage={"prompt_tokens": 7, "completion_tokens": 3}), b"data: [DONE]\n"]
out = list(qwen4.answer(said)); assert "".join(d["message"].get("content", "") for d in out) == "Привет" and out[-1]["prompt_eval_count"] == 7 and out[-1]["done"] and out[0]["message"]["thinking"] == "ду"
call = [part(tool_calls=[{"index": 0, "function": {"name": "calculate", "arguments": ""}}]), part(tool_calls=[{"index": 0, "function": {"arguments": '{"expression": '}}]), part(tool_calls=[{"index": 0, "function": {"arguments": '"2+2"}'}}])]
assert list(qwen4.answer(call))[-2]["message"]["tool_calls"] == [{"function": {"name": "calculate", "arguments": {"expression": "2+2"}}}]
assert list(qwen4.answer([line(error={"message": "ой"})])) == [{"error": "ой"}]

import models
tmp = pathlib.Path(tempfile.mkdtemp()); (tmp / "model").mkdir(); models.QWEN4 = tmp; models.known.clear()
import struct
def gguf(file, **notes):  # the head of such a file, as models.header() reads it
    t = lambda s: struct.pack("<Q", len(s.encode())) + s.encode()
    file.write_bytes(b"GGUF" + struct.pack("<IQQ", 3, 0, len(notes) + 1) + t("a.list") + struct.pack("<IIQ", 9, 8, 2) + t("x") + t("yy") + b"".join(t(k.replace("__", ".")) + (struct.pack("<I", 8) + t(v) if isinstance(v, str) else struct.pack("<II", 4, v)) for k, v in notes.items()))
gguf(tmp / "model/Qwen4-1.gguf", general__architecture="q", q__context_length=9999, tokenizer__chat_template="tools think"); (tmp / "model/mmproj-F16.gguf").touch()

# the whole way: her own program, the translator, a played llama-server
class Llama(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_POST(self):
        b = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        if "много" in str(b["messages"][-1]["content"]):
            self.send_response(400); self.end_headers(); return self.wfile.write(b'{"error":{"message":"too long","n_prompt_tokens":99999}}')
        self.send_response(200); self.end_headers(); self.wfile.writelines(said)
serve = lambda kind: (s := http.server.ThreadingHTTPServer(("127.0.0.1", 0), kind), threading.Thread(target=s.serve_forever, daemon=True).start())[0].server_port
qwen4.BEHIND = serve(Llama); qwen4.model.ready = lambda name: None; host = f"http://127.0.0.1:{serve(qwen4.Door)}"
cfg = {"host": host, "model": "qwen4", "num_ctx": 1000, "think": "low"}; trace = {}
assert "".join(mind.ask_ollama(cfg, "S", [{"role": "user", "content": "эй"}], trace=trace)) == "Привет" and trace["tokens_in"] == 7 and trace["thinking"] == "ду"
try: list(mind.ask_ollama(cfg, "S", [{"role": "user", "content": "много"}])); raise SystemExit("no error")
except mind.MindError as e: assert mind.TOO_LONG.search(str(e))[1] == "99999", e  # so she can leave out the oldest exchanges
assert "vision" in json.load(urllib.request.urlopen(urllib.request.Request(host + "/api/show", b"{}")))["capabilities"]

home = pathlib.Path(tempfile.mkdtemp()); usual = character.settings(home)["ollama"]["model"]
(home / "config.json").write_text('{"own_mind": "qwen4"}'); c = character.settings(home)["ollama"]; assert c["model"] == "qwen4" and c["think"] and c["num_ctx"] == qwen4.CONTEXT and usual != "qwen4"
# the script that downloads it: puts everything where this program looks, and names a checksum for each file
import re, subprocess
get = pathlib.Path(__file__).resolve().parents[1] / "tools/get_qwen4.sh"; text = get.read_text(); assert not subprocess.run(["bash", "-n", get]).returncode and get.stat().st_mode & 0o111
b = re.search(r"^b=(b\d+)$", text, re.M)[1]; there = [f"llama/{x.replace('$b', b)}" for x in ("llama-$b", "cudart-llama-$b")]
assert all(pathlib.PurePath(t).match(p) for t, p in zip(there, ("llama/llama-b*", "llama/cudart*"))) and len(re.findall(r"\b[0-9a-f]{64}:\d+", text)) == 8
box = pathlib.Path(tempfile.mkdtemp()); (box / "model").mkdir(); was, models.QWEN4 = models.QWEN4, box
for n in re.findall(r'"\$to/model/([^"]+)"', text): (box / "model" / n).touch()
f = models.files()["qwen4"]; assert "00001-of-00002" in f["model"].name and f["eyes"].name == "mmproj-F16.gguf" and [x.name for x in f["over"]] == ["ru-fix.gguf"]; models.QWEN4 = was
print("QWEN4 OK")
