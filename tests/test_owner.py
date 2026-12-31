"""What a character knows of its host, who pays, and of the developer: owner.py. No Resonite, no model."""
import standin
import json, pathlib, sys, tempfile
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import live, mind, owner, tongue

theirs, his = owner.card("Mila"), owner.card(owner.DEVELOPER)
assert "владелец Mila" in theirs and "клиент разработчика" in theirs and "разработчик ValkaTR" in theirs and "не заглядывает" in theirs
assert "Он же твой хост" in his and "его клиенты" in his and "не заглядывает" not in his
for t in (theirs, his):
    assert "принадлежишь хосту" in t and "платит по счетам" in t and "полностью" in t and "«нет» у тебя остаются" in t and "Claude" not in t and len(t) < 1500, len(t)
assert "Claude" in owner.card("Mila", True)
en = tongue.family("en").owner.card("Mila"); assert "Mila" in en and "customer" in en and "complete control" in en and not tongue.RUSSIAN.search(en), en
h = pathlib.Path(tempfile.mkdtemp()); (h / "soul.md").write_text("Ты зверёк.\n"); (h / "config.json").write_text(json.dumps({"host_name": "Mila"}))
I = mind.Soul("ollama", h)
assert "владелец" in I.system() and I.people.host_name in I.system() and "Чья ты" not in I.system(playing=True), "not in a story"
assert "владелец: программа это проверила" in I.system("", live.Who("Mila", None, True)) and "говорит гость" in I.system("", live.Who("Kot", "U-Kot")) and "Сейчас с тобой говорит" not in I.system()
print("ok")
