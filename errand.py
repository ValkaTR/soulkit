"""Several orders in one message: «Вот тебе задание: обнови свой движок, потом перезапусти компьютер. Когда вернёшься, телепортируйся сюда к зеркалу».

plan() cuts it into steps, each of which has to be an order that is known already. He reads them back, asks for one «да», and keeper.py does them one after the other. What is still to do stands in keeper.json, so neither a new engine nor a restart of the computer makes him forget it.
Only for a character who is a real user on a computer of his own. Both languages at once, as in orders.py."""
import re

import orders, teleport

CUT = re.compile(r"[.!?;:,\n]+|\b(?:а |и )?(?:потом|затем|после (?:этого|чего|перезагрузки|перезапуска|обновления)|как только \w+|когда (?:ты )?(?:верн[её]шься|закончишь|просн[её]шься|включишься|сделаешь|загрузишься|будешь готов\w?))\b"
                 r"|\b(?:and )?(?:then|after (?:that|this|you(?:'re| are| have)? (?:back|return\w*|done|finished)|the (?:reboot|restart|update))|(?:when|once) you(?:'re| are| have| come| get)? (?:back|return\w*|done|finished|wake up|awake))\b|\b(?:и|and)\b", re.I)
CHAT = re.compile(r"(?:\b(?:вот|тебе|теб[яе]|задани[еяй]|задача|план|список|дел|для|у|меня|есть|сделай|сначала|во-первых|первое|второе|третье|наконец|пожалуйста|плиз|хорошо|ладно|окей|ок|ну|эй|слушай|привет|всё|все|сразу|обратно|here'?s|here|is|a|an|the|your|task|job|plan|list|for|you|i|have|first|firstly|second|finally|please|ok|okay|hey|hi|listen|do|so|after|back)\b|[\W\d_])*", re.I)
COME = re.compile(r"^\W*(?:приходи|заходи|возвращайся|вернись|иди|come|return|go)\s+(?:обратно\s+|back\s+)?(?:ко мне|сюда|here|to me|over)\b", re.I)
HOME = re.compile(r"^\W*(?:иди|возвращайся|отправляйся|go|return)\s+(?:back\s+)?(?:домой|home)\W*$", re.I)
LONGEST = 600
LAST = "off", "poweroff", "engine off", "sleep"  # after these he cannot go on
WORDS = {"ru": {"engine": "перезапустить движок", "engine new": "обновить движок", "restart": "перезапустить Resonite", "update": "обновить Resonite", "both": "обновить Resonite и движок", "reboot": "перезагрузить компьютер", "off": "закрыть Resonite", "poweroff": "выключить компьютер", "engine off": "выключить движок", "sleep": "уснуть",
                "home": "вернуться домой", "call": "позвать: ", "here": "телепортироваться к тебе", "to": "телепортироваться к тебе, место: ", "spawn": "на спавн"},
         "en": {"engine": "restart my engine", "engine new": "update my engine", "restart": "restart Resonite", "update": "update Resonite", "both": "update Resonite and my engine", "reboot": "reboot the computer", "off": "close Resonite", "poweroff": "shut down the computer", "engine off": "switch my engine off", "sleep": "fall asleep",
                "home": "go home", "call": "call: ", "here": "teleport to you", "to": "teleport to you, the place: ", "spawn": "the spawn"}}


def step(text, names=()):
    """One piece as {"do": an order} or {"go": a place, teleport.HERE, or "home"}; None: it is something else."""
    if HOME.search(text):
        return {"go": "home"}
    if COME.search(text):
        rest = re.sub(r"^\W*(?:ко мне|сюда|here|to me|over)\W*", "", text[re.search(COME.pattern.rsplit(r"\s+(?:обратно", 1)[0], text, re.I).end():].strip(), flags=re.I)
        return {"go": (teleport.asked("телепортируйся " + rest) if rest.strip() else None) or teleport.HERE}
    near = re.sub(r"\b(?:сюда|(?:over )?here|ко мне|to me)\b,?\s+(?=(?:к|ко|на|в|под|за|to|at|by|near|next|into|onto|on|in|under)\b)", "", text, flags=re.I)  # «сюда к зеркалу»: the mirror, where I am
    if (goal := teleport.asked(near)) is not None:
        return {"go": goal or teleport.HERE}
    what = orders.asked(text, names)
    if what in ("which", "sleep", "engine off", "engine new", "engine", "restart", "off", "update", "reboot", "poweroff", "both"):
        return {"do": "both" if what == "which" else what}
    return None


def plan(text, names=()):
    """(the steps, what was not understood), or None: this is no list of orders."""
    if not text or len(text) > LONGEST:
        return None
    steps, odd, stems = [], [], [n.casefold()[:max(3, len(n) - 1)] for n in names if len(n) > 2]
    for piece in CUT.split(text):
        piece = (piece or "").strip()
        words = " ".join(w for w in piece.split() if not any(w.casefold().startswith(s) for s in stems))
        if CHAT.fullmatch(words):
            continue
        if x := step(piece, names) or step(words, names):
            steps.append(x)
        else:
            odd.append(piece)
    if len(steps) < 2 or not any("do" in x for x in steps):
        return None
    for i, x in enumerate(steps[:-1]):
        if x.get("do") in LAST:  # nobody would be there to do the rest
            return steps[:i + 1], [*odd, *("…" for _ in steps[i + 1:i + 2])]
    return steps, odd


def told(steps, lang):
    """The steps in words, numbered."""
    w = WORDS[lang]
    return "; ".join(f"{i}) " + (w["call"] + x["call"]["who"]) if "call" in x else f"{i}) " + (w[x["do"]] if "do" in x else w["home"] if x["go"] == "home" else w["here"] if x["go"] == teleport.HERE else w["to"] + (w["spawn"] if x["go"] in teleport.begins() else f"«{x['go']}»")) for i, x in enumerate(steps, 1))
