"""Qwen4 and any other .gguf for a character: speaks to it as Ollama does, and has the model run by llama.cpp behind that.
Which files there are says models.files(): qwen4/model/ and minds/. One runs at a time; a question for another one changes them.

Why not in Ollama itself: llama.cpp can keep the experts of this model in the ordinary memory and only the busy ones on the graphics card (8-13 GB instead of 21), and can take the small repair (a LoRA) without which
Chinese and English words get into its Russian. The model is loaded with the first question and put away after half an hour without one, as in Ollama.
Runs as a service of the user: soulkit-qwen4. Which mind a character has: "own_mind" in config.json, see models.py"""
import http.client, http.server, json, os, pathlib, signal, subprocess, sys, threading, time

import models

HOME = pathlib.Path(os.environ.get("QWEN4_HOME", pathlib.Path(__file__).resolve().parent / "qwen4"))
PORT, BEHIND = int(os.environ.get("QWEN4_PORT", 11436)), int(os.environ.get("QWEN4_BEHIND", 11437))
NAME, VERSION = "qwen4", "llama.cpp"
CONTEXT, IDLE = 24576, 30 * 60
CACHE = os.environ.get("QWEN4_CACHE", "8192")  # megabytes of busy experts on the graphics card; "all": the whole model there
SPARE = os.environ.get("QWEN4_SPARE", "6000")  # megabytes of the graphics card that other models leave free, for her voice
LEVELS = {False: "none", None: "low", True: "low", "medium": "high"}


class Model:
    """The process of llama-server."""

    def __init__(self):
        self.lock, self.p, self.used, self.busy = threading.RLock(), None, 0, 0
        self.name = NAME  # which one runs

    def command(self, name=NAME):
        exe = sorted(HOME.glob("llama/llama-b*/llama-server"), key=lambda p: int("".join(filter(str.isdigit, p.parent.name)) or 0))[-1]
        f, libs = models.files().get(name), [exe.parent, *HOME.glob("llama/cudart*")]
        if not f:
            raise OSError(f"model '{name}' not found")
        if name == NAME:
            room = ["-c", str(CONTEXT), "-ngl", "99", *([] if CACHE == "all" else ["-cmoe", "--moe-cache-mib", CACHE])]
        else:  # llama.cpp finds out by itself how much of it goes on the graphics card
            room = ["-c", str(min(CONTEXT, models.able(f)[1] or CONTEXT)), "-fitt", SPARE]
        return [str(exe), "-m", str(f["model"]), *(["--mmproj", str(f["eyes"])] if f["eyes"] else []), *(["--lora", ",".join(map(str, f["over"]))] if f["over"] else []), "--host", "127.0.0.1", "--port", str(BEHIND),
                "-np", "1", "--jinja", *room], {**os.environ, "LD_LIBRARY_PATH": ":".join(map(str, libs))}

    def ready(self, name=NAME):
        """Loads it if need be. Raises OSError with the reason."""
        with self.lock:
            self.used = since = time.time()
            if self.p and self.p.poll() is None:
                if name == self.name:
                    return
                while self.busy > 1 and time.time() - since < 120:  # somebody is still listening to the other one
                    time.sleep(.2)
                self.away()
            self.name = name
            cmd, env = self.command(name)
            with open(HOME / "server.log", "w") as log:
                self.p = subprocess.Popen(cmd, env=env, stdin=subprocess.DEVNULL, stdout=log, stderr=log)
            print("загружаю модель", name, flush=True)
            for _ in range(340):
                if self.p.poll() is not None:
                    raise OSError("llama.cpp: " + " ".join((HOME / "server.log").read_text(errors="replace")[-400:].split()))
                try:
                    c = http.client.HTTPConnection("127.0.0.1", BEHIND, timeout=3)
                    c.request("GET", "/health")
                    if c.getresponse().status == 200:
                        self.used = time.time()
                        return print("модель загружена", flush=True)
                except OSError:
                    pass
                time.sleep(.5)
            self.away()
            raise OSError("llama.cpp: модель не загрузилась за три минуты")

    def away(self):
        with self.lock:
            if self.p and self.p.poll() is None:
                self.p.terminate()
                try:
                    self.p.wait(15)
                except subprocess.TimeoutExpired:
                    self.p.kill()
                print("модель выгружена", flush=True)
            self.p = None

    def watch(self):
        while True:
            time.sleep(30)
            if self.p and not self.busy and time.time() - self.used > IDLE:
                self.away()


def question(b):
    """A question for Ollama as llama-server wants it."""
    out, n, open_ = [], 0, []
    for m in b.get("messages") or ():
        c = m.get("content") or ""
        if m.get("images"):
            c = [{"type": "text", "text": c}, *({"type": "image_url", "image_url": {"url": "data:image/jpeg;base64," + x}} for x in m["images"])]
        if m["role"] == "tool":
            out.append({"role": "tool", "tool_call_id": open_.pop(0) if open_ else "call_0", "content": c})
        elif m.get("tool_calls"):
            calls, open_ = [], []
            for x in m["tool_calls"]:
                f, n = x.get("function") or {}, n + 1
                a = f.get("arguments")
                calls.append({"id": f"call_{n}", "type": "function", "function": {"name": f.get("name") or "", "arguments": a if isinstance(a, str) else json.dumps(a or {}, ensure_ascii=False)}})
                open_.append(f"call_{n}")
            out.append({"role": "assistant", "content": c, "tool_calls": calls, **({"reasoning_content": m["thinking"]} if m.get("thinking") else {})})
        else:
            out.append({"role": m["role"], "content": c})
    o, think = b.get("options") or {}, b.get("think")
    return {"messages": out, "stream": True, "stream_options": {"include_usage": True}, "reasoning_effort": LEVELS.get(think, think), "max_tokens": o.get("num_predict", 4000), "top_k": o.get("top_k", 20),
            **{k: o[k] for k in ("temperature", "top_p", "min_p", "seed", "stop") if k in o}, **({"tools": b["tools"]} if b.get("tools") else {})}


def answer(lines):
    """What llama-server streams, piece by piece as Ollama says it."""
    calls, end = {}, {"done": True, "done_reason": "stop", "message": {"role": "assistant", "content": ""}}
    for line in lines:
        if not line.startswith(b"data: ") or line.strip() == b"data: [DONE]":
            continue
        d = json.loads(line[6:])
        if e := d.get("error"):
            yield {"error": e.get("message") if isinstance(e, dict) else str(e)}
            return
        if u := d.get("usage"):
            end.update(prompt_eval_count=u.get("prompt_tokens"), eval_count=u.get("completion_tokens"))
        for ch in d.get("choices") or ():
            m = ch.get("delta") or {}
            for c in m.get("tool_calls") or ():
                x, f = calls.setdefault(c.get("index", 0), ["", ""]), c.get("function") or {}
                x[0] += f.get("name") or ""
                x[1] += f.get("arguments") or ""
            said = {k: v for k, v in (("content", m.get("content")), ("thinking", m.get("reasoning_content"))) if v}
            if said or m.get("tool_calls"):  # also while it writes a call: whoever listens can stop it then
                yield {"done": False, "message": {"role": "assistant", "content": "", **said}}
            if ch.get("finish_reason"):
                end["done_reason"] = "length" if ch["finish_reason"] == "length" else "stop"
    if calls:
        made = []
        for k in sorted(calls):
            try:
                given = json.loads(calls[k][1] or "{}")
            except ValueError:
                given = {}
            made.append({"function": {"name": calls[k][0], "arguments": given if isinstance(given, dict) else {}}})
        yield {"done": False, "message": {"role": "assistant", "content": "", "tool_calls": made}}
    yield end


model = Model()


class Door(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def give(self, d, status=200):
        body = json.dumps(d, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        up = model.p is not None and model.p.poll() is None
        about = [{"name": n + ":latest", "model": n + ":latest", "size": 0, "size_vram": 0} for n in models.files()]
        self.give({"/api/version": {"version": VERSION}, "/api/tags": {"models": about}, "/api/ps": {"models": [a for a in about if up and a["name"] == model.name + ":latest"]}}.get(self.path, {"error": "нет такого"}))

    def do_POST(self):
        b = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or b"{}")
        if self.path == "/api/show":
            f = models.files().get(str(b.get("model") or NAME).removesuffix(":latest"))
            if not f:
                return self.give({"error": f"model '{b.get('model')}' not found"}, 404)
            does, room, _ = models.able(f)
            return self.give({"capabilities": does, "model_info": {"llama.context_length": min(room or CONTEXT, CONTEXT)}})
        if b.get("keep_alive") == 0 and not b.get("messages"):
            if not b.get("model") or b["model"].removesuffix(":latest") == model.name:
                model.away()
            return self.give({"done": True})
        if self.path != "/api/chat":
            return self.give({"error": "нет такого"}, 404)
        model.busy += 1
        c = None
        try:
            model.ready(str(b.get("model") or NAME).removesuffix(":latest"))
            if not b.get("messages"):
                return self.give({"done": True, "message": {"role": "assistant", "content": ""}})
            c = http.client.HTTPConnection("127.0.0.1", BEHIND, timeout=600)
            c.request("POST", "/v1/chat/completions", json.dumps(question(b)).encode(), {"Content-Type": "application/json"})
            r = c.getresponse()
            if r.status != 200:
                why = r.read().decode(errors="replace")
                print("ошибка:", why[:300], flush=True)
                return self.give({"error": why[:800]}, 400)
            parts = answer(r)
            if b.get("stream", True):
                self.send_response(200)
                self.send_header("Content-Type", "application/x-ndjson")
                self.end_headers()
                for d in parts:
                    self.wfile.write(json.dumps(d, ensure_ascii=False).encode() + b"\n")
                    self.wfile.flush()
            else:
                whole = {"role": "assistant", "content": "", "thinking": ""}
                for d in parts:
                    for k in ("content", "thinking"):
                        whole[k] += d.get("message", {}).get(k) or ""
                    if t := d.get("message", {}).get("tool_calls"):
                        whole["tool_calls"] = t
                self.give({**d, "message": whole})
        except (BrokenPipeError, ConnectionResetError):
            pass  # stopped in the middle: closing the line below stops llama.cpp too
        except (OSError, StopIteration, IndexError) as e:
            print("ошибка:", e, flush=True)
            try:
                self.give({"error": str(e)}, 500)
            except OSError:
                pass
        finally:
            if c:
                c.close()
            model.busy, model.used = model.busy - 1, time.time()


def main():
    def stop(*_):
        model.away()
        os._exit(0)
    for s in (signal.SIGTERM, signal.SIGINT):
        signal.signal(s, stop)
    threading.Thread(target=model.watch, daemon=True).start()
    print(f"Qwen4 на 127.0.0.1:{PORT}", flush=True)
    http.server.ThreadingHTTPServer(("127.0.0.1", PORT), Door).serve_forever()


if __name__ == "__main__":
    main()
