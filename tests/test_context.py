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
assert "твой хост" in show("--from", "host", "привет").rsplit("ПОСЛЕДНЕЕ СООБЩЕНИЕ")[1] and "Такого знакомого нет" in show("--from", "Kot", fine=False)
en = show(lang="en_US.UTF-8"); assert "WHO I AM" in en and "THE LAST MESSAGE" in en and "] hello" in en and "ИТОГО" not in en
cloud = show("--mind", "claude"); assert "ум claude" in cloud and "ИТОГО" in cloud  # put together, and nobody paid for it
assert marks() == before and not any(p.name.startswith("context-") for p in (T / "tmp").iterdir()), "left something behind"
assert os.access(ROOT / "show_context.sh", os.X_OK)
shutil.rmtree(T); print("ok")
