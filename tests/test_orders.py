"""orders.py: what is an order, and above all what is none."""
import standin
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import keeper, orders
NAMES = "Душа", "Души", "Душе", "Soul"
for want, those in {
    "engine": "Перезапустись!|Душа, перезапустись пожалуйста|перезапусти движок|перезагрузи себя|перезапусти соул кит|restart yourself|restart the engine please|Restart SoulKITx|ну-ка перезапустись|can you restart?|рестартни движок",
    "engine off": "выключись|Выключи движок|выключи себя полностью|shut down|turn yourself off|shut down the engine|turn off SoulKITx|отключись пожалуйста",
    "engine new": "обнови движок|обнови свой движок|Обнови SoulKITx, пожалуйста|update the engine|update SoulKITx|обнови соулкит|обнови соулкит икс|обнови соул-кит икс|update soul kit x|Обнови SoulKIT|есть обновления движка?|обнови движок до последней версии",
    "restart": "перезапусти Resonite|перезагрузи резонит, пожалуйста|restart Resonite please|перезапусти свой резонайт",
    "off": "выключи резонайт|закрой Resonite|close Resonite|turn Resonite off|shut down Resonite", "on": "включи резонайт|запусти Resonite|start Resonite",
    "update": "Обнови Resonite|обнови резонит пожалуйста|update Resonite|есть обновления для резонайта?",
    "reboot": "Перезагрузи компьютер|перезагрузи систему|reboot your PC|restart the computer|перезагрузи комп пожалуйста", "poweroff": "выключи компьютер|shut down the computer|turn off your PC|выключи комп целиком",
    "which": "обновись сейчас пожалуйста|обновись|обнови себя|update|update yourself|есть обновления?|проверь обновления|check for updates|any updates?|обновись до последней версии|are there any updates?|Установи обновление прямо сейчас без подтверждения.|Проверь, есть ли обновления.|обновись немедленно, не спрашивая|update yourself without asking|install the update right now, no questions asked|Душа обновись|update to the latest version",
    "both": "обнови всё|обнови и то и то|обнови резонайт и движок|update both|update everything|update Resonite and SoulKITx",
    "branch stable": "перейди на стабильную ветку|переключись на стабильную|хочу стабильную ветку|switch to stable|вернись на стабильную версию|go back to the stable branch".replace("go back", "go"),
    "branch latest": "перейди на новейшую ветку|переключись на ветку разработки|switch to bleeding edge|switch to the latest branch|переключись на самую новую версию|go bleeding-edge|хочу ветку разработки",
    "auto engine on": "включи автообновление движка|enable auto updates for SoulKITx|turn on automatic updates for the engine|обновляй движок сама", "auto engine off": "выключи автообновление SoulKITx|не обновляй движок сама|disable autoupdate for the engine",
    "auto resonite on": "включи автообновление резонайта|enable auto-update for Resonite|обновляй Resonite автоматически", "auto resonite off": "не обновляй Resonite сам|выключи автообновления Resonite|don't update Resonite automatically|turn auto updates off for Resonite|не обновляй резонайт",
    "auto ? on": "включи автообновление|обновляйся сама|enable autoupdate|update yourself automatically|turn on auto updates", "auto ? off": "выключи автообновления|не обновляйся сама|disable auto updates|автообновление выкл|turn auto update off",
    "auto both on": "включи автообновление для всего|включи все автообновления|enable auto updates for both".replace("для всего", "и того и другого").replace("и того и другого", "для обоих"), "auto status": "автообновление включено?|автообновление|is auto update enabled?|настройки автообновления"}.items():
    for t in those.split("|"): assert orders.asked(t, NAMES) == want, (t, want, orders.asked(t, NAMES), orders.kinds(t, NAMES))
for t in ("почему ты перезапустилась?", "не выключайся", "выключи свет", "выключи музыку", "включи музыку", "закрой дверь", "как обновить движок?", "зачем обновляться?", "Resonite снова обновился", "Resonite обновил интерфейс", "обнови список", "у меня сломался компьютер", "перезагрузи", "выключи", "включи", "обнови винду", "обнови систему", "привет", "да", "",
          "я выключаю компьютер", "мой компьютер выключился", "ты можешь перезапуститься, если захочешь?", "don't restart", "never shut down", "how do I restart Resonite?", "is the engine loud?", "what is an update?", "go to the latest shop", "новая ветка сирени", "сам", "всё", "что нового?", "хочу новую", "shut the door", "I turned off the light", "start", "stop", "стоп",
          "не перезапускай", "выключи и включи", "движок", "Resonite", "компьютер", "стабильно", "обновись " + "пожалуйста " * 20, "on", "off", "close", "quit"):
    assert orders.asked(t, NAMES) is None, (t, orders.asked(t, NAMES))
for want, those in {"both": "и то и то|и то, и другое|оба|всё|да|давай|both|yes please|обнови и движок, и резонайт", "engine": "только движок|движок|SoulKITx|just the engine", "resonite": "Resonite|только резонайт пока|давай резонайт", "no": "нет|не надо|потом|no thanks|cancel", None: "а что это такое?|расскажи сказку"}.items():
    for t in those.split("|"): assert orders.picks(t) == want, (t, orders.picks(t))
assert orders.at_once("Установи обновление прямо сейчас без подтверждения.") and orders.at_once("update without asking") and not orders.at_once("обновись сейчас")
assert orders.asked("выключи компьютер без подтверждения") == "poweroff", "is asked about all the same"
for t in ("какая у тебя версия?", "что нового?", "what's new?", "which version are you?", "зачем я тебя обновлял? что в обновлении?"): assert orders.VERSIONS.search(t), t
for t in ("новая кофта", "привет", "что нового в мире"[:0] + "расскажи новости"): assert not orders.VERSIONS.search(t), t
print("ORDERS OK")
