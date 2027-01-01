"""A long talk with pictures must never be too much for her mind: the oldest exchanges are left out."""
import standin
import pathlib, shutil, sys, tempfile, types
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import character, mind

home = pathlib.Path(tempfile.mkdtemp())
for f in ("soul.md", "config.json"): shutil.copy(character.source(f), home)
REAL, seen = 2.2, []  # letters in a token, fewer than she believes at first
def fake(cfg, system, messages, exact=False, trace=None):
    letters, pictures = mind.size(cfg, system, messages)
    tokens = int(letters / REAL + 900 * pictures); seen.append((tokens, messages))
    if tokens > cfg["num_ctx"]:
        raise mind.MindError('Ollama: {"error":"{\\"error\\":{\\"code\\":400,\\"n_prompt_tokens\\":%d,\\"n_ctx\\":%d}}"}' % (tokens, cfg["num_ctx"]))
    trace["tokens_in"] = tokens
    yield "Вижу"
mind.MINDS["ollama"] = fake
H = types.SimpleNamespace(name="ValkaTR", uid=None, host=True)
i = mind.Soul("ollama", home); limit = i.cfg["ollama"]["num_ctx"]
for n in range(22):
    assert "".join(i.say(f"[x] {n} " + "слово " * 400, H, **({"picture": "QUJD"} if n % 3 == 0 else {}))) == "Вижу", n
    tokens, m = seen[-1]
    assert tokens <= limit and m[-1]["content"].startswith(f"[x] {n} ") and m[0]["role"] == "user", (n, tokens)
assert len(i.talk) == 22 and len(seen[-1][1]) < 40 and sum(t > limit for t, _ in seen) <= 3 and abs(i.per_token - REAL) < .1  # nothing is forgotten, only not before her eyes; and she learns to measure

# a short talk is left whole, and what is too long by itself is said honestly
m = [{"role": "user", "content": "а"}, {"role": "assistant", "content": "б"}, {"role": "user", "content": "в"}, {"role": "assistant", "content": ""}, {"role": "tool", "content": "г"}]
assert mind.shorter(m, 0, 2.5) == m and mind.shorter(m, 1, 2.5) == m[2:] == mind.shorter(m, 10 ** 6, 2.5)
try: "".join(i.say("[x] " + "слово " * 20000, H)); assert False
except mind.MindError as e: assert "n_prompt_tokens" in str(e)

# a note that is too long by itself loses its middle, and the answer always has its room
seen.clear(); text = "начало " + "слово " * 20000 + "конец"; assert "".join(i._ask("profile", "Запиши.", [{"role": "user", "content": text}])) == "Вижу"
last = seen[-1][1][-1]["content"]; assert seen[-1][0] <= limit and last.startswith("начало") and last.endswith("конец") and "[…]" in last
small = {"num_ctx": 8192, "spare": 700, "options": {"num_predict": 1200}}; assert mind.spare(small) == 1200 and mind.spare({"num_ctx": 32768}) == mind.THINKING

# an old Ollama that cuts the question in half teaches her nothing
def halved(cfg, system, messages, exact=False, trace=None): trace["tokens_in"] = cfg["num_ctx"] // 2 + 2; yield "Рад помочь"
mind.MINDS["ollama"], before = halved, i.per_token; "".join(i.say("[x] привет", H)); assert i.per_token == before
print("ROOM OK")
