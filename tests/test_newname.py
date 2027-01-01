"""Checks a new name: in which words it is heard, its forms, that only the host can give it and is asked first, and that both selves wear it while the files stay as they were. No model needed."""
import standin
import json, pathlib, shutil, tempfile, types
import sys; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import character, live, mind, names, people, tongue

W = names.wanted
for text, want in (("У тебя теперь новое имя: Облачко!", "Облачко"), ("у тебя новое имя облачко", "Облачко"), ("Твоё новое имя «Лунный Свет»", "Лунный Свет"), ("Отныне твоё имя — Гайка.", "Гайка"), ("теперь тебя зовут Тучка, привыкай", "Тучка"), ("Тебя теперь зовут Соня", "Соня"),
                   ("переименую тебя в Тучку", "Тучка"), ("смени имя на Уголёк", "Уголёк"), ("you have a new name now: Cloudy!", "Cloudy"), ("Your name is now Cloudy Sky.", "Cloudy Sky"), ("from now on you are called Rusty", "Rusty"), ("I'm renaming you to Pip", "Pip"), ("верни себе старое имя", ""), ("take your old name back", ""),
                   ("тебя теперь зовут Облачко?", None), ("твоё новое имя пока не придумано", None), ("у тебя теперь новое имя", None), ("как тебя зовут", None), ("меня теперь зовут Облачко", None), ("не переименую тебя в Тучку", None), ("если бы твоё новое имя Облачко", None), ("your new name is not good", None),
                   ("я купил новое имя для сайта", None), ("твоё новое имя «<b>X</b>»", None), ("don't change your name to Bob", None), ("у моего кота новое имя: Барсик", None), ("твоё новое имя «{host}»", None)):
    assert W(text) == want, (text, W(text))
for name, he, want in (("Шорох", 1, "Шорох Шороха Шороху Шороха Шорохом"), ("Уголёк", 1, "Уголёк Уголька Угольку Уголька Угольком"), ("Мышка", 0, "Мышка Мышки Мышке Мышку Мышкой"), ("Маша", 0, "Маша Маши Маше Машу Машей"), ("Соня", 0, "Соня Сони Соне Соню Соней"), ("Юлия", 0, "Юлия Юлии Юлии Юлию Юлией"),
                       ("Тень", 0, "Тень Тени Тени Тень Тенью"), ("Андрей", 1, "Андрей Андрея Андрею Андрея Андреем"), ("Облачко", 0, "Облачко Облачка Облачку Облачко Облачком"), ("Солнышко", 1, "Солнышко Солнышка Солнышку Солнышко Солнышком"), ("Коко", 0, " ".join(["Коко"] * 5)), ("Rusty", 1, " ".join(["Rusty"] * 5)), ("Элис", 0, " ".join(["Элис"] * 5))):
    assert " ".join(names.cases(name, he)) == want, (name, names.cases(name, he))
assert [names.latin(n) for n in ("Облачко", "Лунный Свет", "Cloudy", "Щётка")] == ["Oblachko", "Lunnyy Svet", "Cloudy", "Shchyotka"]
T = names.typed; assert T("Облачко", 0)["latin"] == "Oblachko" and T("облачко Cloudy", 0)["latin"] == "Cloudy" and T("Лев, Льва, Льву, Льва, Львом", 1)["cases"][2] == "Льву" and T("Cloudy Sky", 0)["name"] == "Cloudy Sky" and T("<b>", 0) is None and T("", 0) is None

# two selves of one character
real, tmp = character.ALL, pathlib.Path(tempfile.mkdtemp()); character.ALL = tmp
def fresh(id, soul, **d):
    (tmp / id).mkdir(); (tmp / id / "soul.md").write_text(soul); (tmp / id / "character.json").write_text(json.dumps({"looks": "L", "manner": "M", "gender": "она", "full_name": "PipkaAI", "latin": "Pipka", **d}, ensure_ascii=False))
fresh("pip_ru", "# Пипка\n\nТы Пипка (полное имя PipkaAI). Зовут тебя так потому, что ты пищишь. У Пипки есть пипка на носу.\n", name="Пипка", cases=["Пипка", "Пипки", "Пипке", "Пипку", "Пипкой"], kinds=["зверёк"] * 5, selves={"en": "pip_en"}, lines={"greeting": "Привет! Я Пипка.", "boops": ["Ой, Пипку бупнули!"]})
fresh("pip_en", "# Pipka\n\nYou are Pipka.\n", name="Pipka", cases="Pipka", kinds="a critter", self_of="pip_ru", tongue="en", also=["Пипка"], lines={"greeting": "Hi! I'm Pipka."})
files = {f: f.read_text() for f in tmp.rglob("*.*")}
E = tongue.family("en"); E.character.ALL = tmp; me, en = character.choose("pip_ru"), E.character.choose("pip_en"); assert me.soul() == files[tmp / "pip_ru/soul.md"] and me.name == "Пипка" and not me.swap
host, guest, console_ = live.Who("ValkaTR", "U-H", True), live.Who("Kot", "U-Kot"), live.Who("консоль", people.CONSOLE)
I, J = mind.Soul("ollama", tmp / "pip_ru"), E.mind.Soul("ollama", tmp / "pip_en"); N = I.naming
said = "У тебя теперь новое имя: Облачко!"
assert N.hears(guest, said)[0] == "stranger" and not N.waits(guest) and N.hears(guest, "да") is None
how, words = N.hears(host, said); assert how == "ask" and "Пипка" in words and "Облачка, Облачку" in words and "«да»" in words and N.waits(host)
assert N.hears(host, "нет") == ("kept", "Хорошо, остаюсь Пипкой.") and N.hears(host, "да") is None  # only right after the question
N.hears(host, said); assert N.hears(host, "а какая сегодня погода?") is None and N.hears(host, "да") is None
N.hears(host, said); N.asked = {k: (t - 400, n) for k, (t, n) in N.asked.items()}; assert N.hears(host, "да") is None
assert N.hears(host, "Тебя теперь зовут Пипка")[0] == "kept"
I.stories.inside = lambda *a: True; assert N.hears(host, said) is None; I.stories.inside = lambda *a: False
w = J.naming.hears(host, "Your new name is Cloudy!"); assert w[0] == "ask" and "Cloudy" in w[1] and "sure" in w[1] and J.naming.hears(host, "yes, I'm sure")[0] == "done"

# the whole way, through the program
L = live.Life.__new__(live.Life); L.flesh, L.selves, L.isk, L.eyes, L.ids, told, seen = me, {"ru": I, "en": J}, I, types.SimpleNamespace(ids={"brand_t": "B"}), {"tag_text": "T"}, [], {}
L.minds = lambda: [I, J]; L.know = lambda: None; L.tell = lambda t, **k: told.append(t); L.w = types.SimpleNamespace(set=lambda id, **k: seen.update({id: k}))
assert L.christen(console_, said) and L.christen(console_, "Да!") and told[-1] == "Готово, теперь я Облачко!" and seen == {"T": {"Text": live.outfit.coloured("OblachkoAI")}, "B": {"Text": "OBLACHKO"}} and not L.christen(console_, "да")
assert (me.name, me.cases[4], me.latin, me.tag, me.stem) == ("Облачко", "Облачком", "Oblachko", "OblachkoAI", "Pipka") and (en.name, en.latin, en.tag) == ("Oblachko", "Oblachko", "OblachkoAI")
soul = me.soul(); assert soul.startswith("# Облачко\n\nТы Облачко (полное имя OblachkoAI). У Облачка есть пипка на носу.") and "Раньше тебя звали Пипка:" in soul and "потому" not in soul and "You are Oblachko." in en.soul() and "called Pipka:" in en.soul()
assert me.line("greeting", "") == "Привет! Я Облачко." and me.line("boops", []) == ["Ой, Облачко бупнули!"] and en.line("greeting", "") == "Hi! I'm Oblachko." and "Пипка" in me.get("also") and "Облачко" in en.get("also")
assert "Облачко" in I.talk[-1]["answer"] and "Oblachko" in J.talk[-1]["answer"] and {"облачком", "пипка"} <= {*character.called()} and "дневник Облачка" in me.retell("дневник Души")
for text in ("Облачко, привет", "Облачку привет", "Пипка, ты тут?"): assert live.chat.Chat.called(text, me), text
assert all(f.read_text() == t for f, t in files.items()) and character.Character("pip_ru").name == "Облачко"  # the files as they were; after the next start, too
assert "Облачко" in I.system() and not L.christen(console_, "как дела?")

# from one new name to another, and back to the first
assert L.christen(console_, names.typed("Лев, Льва, Льву, Льва, Львом", False)) and L.christen(console_, "да") and me.cases[4] == "Львом" and "Облачко" in me.soul() and me.renamed["was"] == ["Пипка", "Pipka", "Облачко", "Oblachko"]
assert L.christen(host, "верни себе старое имя") and "Пипка" in told[-1] and L.christen(host, "да") and me.name == "Пипка" and me.tag == "PipkaAI" and "потому, что ты пищишь" in me.soul() and "Раньше тебя звали Облачко, Лев:" in me.soul() and en.name == "Pipka"

# placeholders instead of names, and one who is called otherwise in English: back means Amber, not Yantar
fresh("k_ru", "# {name}\n\nТы {name} (по-английски {other_name}). Пипка твоя сестра.\n", name="Янтарь", latin="Yantar", full_name="", cases=["Янтарь", "Янтаря", "Янтарю", "Янтаря", "Янтарём"], kinds=["мышь"] * 5, selves={"en": "k_en"}, gender="он")
fresh("k_en", "You are {name} (in Russian {other_name}, {latin}).", name="Amber", latin="Yantar", full_name="", cases="Amber", kinds="a mouse", self_of="k_ru", tongue="en", gender="he")
k, f = character.Character("k_ru"), E.character.Character("k_en"); assert k.soul() == "# Янтарь\n\nТы Янтарь (по-английски Amber). Пипка твоя сестра.\n" and f.soul() == "You are Amber (in Russian Янтарь, Yantar)."
k.rename(names.new("Гранит", True)); f.__init__(f.id); assert "Ты Гранит (по-английски Granit)" in k.soul() and "You are Granit (in Russian Гранит, Granit)." in f.soul() and "called Amber:" in f.soul() and "звали Янтарь:" in k.soul()
k.rename(k.first_name()); f.__init__(f.id); assert (k.name, f.name, f.cases[0]) == ("Янтарь", "Amber", "Amber") and f.soul().startswith("You are Amber (in Russian Янтарь, Yantar).") and "Granit" in f.get("also")

# the console: /имя
H = live.House.__new__(live.House) if hasattr(live, "House") else None
if H:
    given = []; H.selves, H.life, H.give = {"ru": I}, L, given.append
    H.typed("/имя"); H.typed("/имя 1"); assert not given; H.typed("/имя Гайка"); given.pop()[3](); assert "Гайка" in told[-1] and I.naming.waits(console_); H.typed("/name back"); given.pop()[3](); assert "и так зовут" in told[-1]
character.ALL = E.character.ALL = real; character.choose(); shutil.rmtree(tmp)
print("NEWNAME OK")
