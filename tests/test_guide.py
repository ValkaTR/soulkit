"""guide.py: she explains SoulKITx from its real papers, in both languages, only while the talk is about it. Without GitHub and without a model."""
import standin
import pathlib, subprocess, sys, tempfile, types
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import guide, live, mind, renew as R, tongue
T = pathlib.Path(tempfile.mkdtemp()); (T / "docs").mkdir(); (T / "own_account").mkdir(); E = tongue.family("en").guide
(T / "README.ru.md").write_text("[HUMAN_TEXT] somebody@example.org [/HUMAN_TEXT]\n\n# SoulKITx\n\nПрограмма.\n\n## Установка\n\nВ Linux одна команда:\n\n```\n# это не заголовок\n./setup.sh\n```\n\n### Обновление\n\nСкажи «обнови движок», см. [SETUP.md](SETUP.md).\n\n## Длинное про лампы\n\n" + "Лампа горит ярко.\n" * 900)
(T / "README.md").write_text("# SoulKITx\n\n## Setting it up\n\nRun ./setup.sh, see [the site](https://example.org/x).\n"); (T / "SETUP.md").write_text("# Setting it up\n\n## 5. Resonite\n\nLaunch options for Steam: -LoadAssembly\n"); (T / "docs/manual.md").write_text("# The manual\n\n## Reminders\n\nThey ring.\n")
R.HERE = E.renew.HERE = T
r = guide.look("установка Linux setup install"); assert r.startswith("## Установка") and "./setup.sh" in r and "# это не заголовок" in r and "буква в букву" in r and "example.org" not in r and "Обновление" in r, r
assert "-LoadAssembly" in guide.look("параметры запуска Steam launch options") and "ring" in guide.look("напоминания reminders") and "SETUP.md](" not in guide.look("обновление")
r = guide.look("лампы"); assert len(r) < guide.LETTERS + 700 and "есть ещё" in r and len(guide.look("лампы", small=True)) < guide.SMALL + 700
assert "такого нет" in guide.look("квантовая хромодинамика") and "Установка" in guide.look("квантовая хромодинамика") and guide.look("").startswith("Ошибка")
r = E.look("install setup"); assert r.startswith("## Setting it up") and "the site (https://example.org/x)" in r and "letter by letter" in r and not tongue.RUSSIAN.search(r), r
# where there are no papers they come from the published history
hub = T / "hub"; hub.mkdir(); g = lambda *a: subprocess.run(["git", "-C", str(hub), "-c", "user.name=t", "-c", "user.email=t@t", *a], check=True, capture_output=True); g("init", "-q", "-b", "main"); (hub / "docs").mkdir(); (hub / "docs/manual.md").write_text("# M\n\n## Setup from the hub\n\nyes\n"); g("add", "-A"); g("commit", "-qm", "x")
R.HERE, R.URL, R.CACHE = T / "own_account", str(hub), T / "cache/engine.git"; assert "Setup from the hub" in guide.look("setup hub"); R.URL, R.CACHE = str(T / "no"), T / "none/engine.git"; assert "GitHub не отвечает" in guide.look("setup")
# only when somebody asks, and then until the installation is done
for t in ("как мне установить такого же ИИ?", "что ты умеешь?", "где скачать SoulKITx?", "хочу себе такого же друга", "how do I install you?", "what can you do?", "can I have one like you?"): assert guide.called(t), t
for t in ("привет", "Шорох, как дела?", "поставь чайник", "включи музыку", "how are you?"): assert not guide.called(t), t
for t in ("how do I install you?", "what can you do?"): assert E.called(t), t
k = guide.Talk(); assert not k.on("a", "привет", 0) and k.on("a", "как установить SoulKITx?", 0) and k.on("a", "готово", 600) and not k.on("b", "готово", 700) and k.on("a", "ошибка", 600 + guide.STAYS - 1) and not k.on("a", "готово", 9000)
home = pathlib.Path(tempfile.mkdtemp()); I = mind.Soul("ollama", home); names = lambda: [t[0] for t in I.toolbox()]; assert guide.NAME not in names(); I.guiding = True; assert guide.NAME in names() and mind.TOOLS[guide.NAME] == "manual" and guide.NAME in live.WORKS
R.HERE = T; I.asking = (types.SimpleNamespace(name="x", uid=None, host=False), True, False); assert "./setup.sh" in I.use_tool(guide.NAME, {"question": "установка"})
print("GUIDE OK")
