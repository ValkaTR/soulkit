"""Several orders in one message: «Вот тебе задание: обнови свой движок, потом перезапусти компьютер. Когда вернёшься, телепортируйся сюда к зеркалу».

plan() cuts it into steps, each of which has to be an order that is known already. He reads them back, asks for one «да», and keeper.py does them one after the other. What is still to do stands in keeper.json, so neither a new engine nor a restart of the computer makes him forget it.
Only for a character who is a real user on a computer of his own. Both languages at once, as in orders.py."""
import re

import amounts, orders, teleport

CUT = re.compile(r"[.!?;:,\n]+|\b(?:а |и )?(?:потом|затем|после (?:этого|чего|перезагрузки|перезапуска|обновления)|как только \w+|когда (?:ты )?(?:верн[её]шься|закончишь|просн[её]шься|включишься|сделаешь|загрузишься|будешь готов\w?))\b"
                 r"|\b(?:and )?(?:then|after (?:that|this|you(?:'re| are| have)? (?:back|return\w*|done|finished)|the (?:reboot|restart|update))|(?:when|once) you(?:'re| are| have| come| get)? (?:back|return\w*|done|finished|wake up|awake))\b|\b(?:и|and)\b", re.I)
CHAT = re.compile(r"(?:\b(?:вот|тебе|теб[яе]|задани[еяй]|задача|план|список|дел|для|у|меня|есть|сделай|сначала|во-первых|первое|второе|третье|наконец|пожалуйста|плиз|хорошо|ладно|окей|ок|ну|эй|слушай|привет|всё|все|сразу|обратно|here'?s|here|is|a|an|the|your|task|job|plan|list|for|you|i|have|first|firstly|second|finally|please|ok|okay|hey|hi|listen|do|so|after|back)\b|[\W\d_])*", re.I)
COME = re.compile(r"^\W*(?:приходи|заходи|возвращайся|вернись|иди|come|return|go)\s+(?:обратно\s+|back\s+)?(?:ко мне|сюда|here|to me|over)\b", re.I)
HOME = re.compile(r"^\W*(?:иди|возвращайся|отправляйся|go|return)\s+(?:back\s+)?(?:домой|home)\W*$", re.I)
LONGEST = 600
SPAN = r"(?P<n>\d+)?\s*(?P<few>пар[уы]|несколько|a few|a couple of|a|an|one)?\s*(?P<unit>сек\w*|мин\w*|час\w*|sec\w*|min\w*|hours?)\b"
WAIT = re.compile(r"\b(?:по?стой|постоять|подожди|обожди|жди|по?будь|посиди|задержись|останься|оставайся|погуляй|повиси|wait|stay|stand|sit|hang (?:out|around)|remain)\b(?P<rest>.*)", re.I | re.S)
LATER = re.compile(r"\b(?:через|спустя|in|after|for)\s+" + SPAN, re.I)
SPANS = re.compile(SPAN, re.I)
BACK = re.compile(r"^\W*(?:вернись|верн[её]шься|вернуться|возвращайся|вертайся|(?:телепортируйся|телепорт|тп|прыгай|прыгни|иди|приходи|давай)\s+(?:обратно|назад|ко мне|сюда)|(?:come|go|return|teleport|jump|get)\s+(?:back|here|to me)|return)(?:\s+(?:обратно|назад|ко мне|к нам|сюда|на место|back|here|to me|to us|again|опять|снова))*\W*$", re.I)
USUAL, MOST = 10, 3600  # seconds he stays when nobody said how long; at most
LAST = "off", "poweroff", "engine off", "sleep"  # after these he cannot go on
WORDS = {"ru": {"engine": "перезапустить движок", "engine new": "обновить движок", "restart": "перезапустить Resonite", "update": "обновить Resonite", "both": "обновить Resonite и движок", "reboot": "перезагрузить компьютер", "off": "закрыть Resonite", "poweroff": "выключить компьютер", "engine off": "выключить движок", "sleep": "уснуть",
                "home": "вернуться домой", "call": "позвать: ", "wait": "подождать {} с", "stop": "телепортироваться, куда: ", "here": "телепортироваться к тебе", "to": "телепортироваться к тебе, место: ", "spawn": "на спавн"},
         "en": {"engine": "restart my engine", "engine new": "update my engine", "restart": "restart Resonite", "update": "update Resonite", "both": "update Resonite and my engine", "reboot": "reboot the computer", "off": "close Resonite", "poweroff": "shut down the computer", "engine off": "switch my engine off", "sleep": "fall asleep",
                "home": "go home", "call": "call: ", "wait": "wait {} s", "stop": "teleport, where to: ", "here": "teleport to you", "to": "teleport to you, the place: ", "spawn": "the spawn"}}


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
    if m := WAIT.match(text.strip()):
        return {"wait": seconds(m["rest"]) or USUAL}
    return None


def seconds(text):
    """«5 секунд», «пару минут», «минутку»: how long, or None."""
    if not (m := SPANS.search(amounts.digits(text))):
        return None
    n = int(m["n"]) if m["n"] else {"п": 2, "н": 5}.get((m["few"] or "")[:1].casefold(), 5 if re.search("few", m["few"] or "", re.I) else 2 if re.search("couple", m["few"] or "", re.I) else 1)
    if m["unit"].casefold().startswith(("секундочк", "секунду", "сек")) and not m["n"] and not m["few"]:
        n = 5  # «подожди секундочку» is no second
    return max(1, min(MOST, n * {"с": 1, "s": 1, "м": 60, "m": 60}.get(m["unit"][0].casefold(), 3600)))


def tour(text, names=()):
    """«Телепортируйся к ёлке, постой там 5 секунд, потом вернись обратно»: [{"go"}, {"wait"}, {"go"}], or None. It begins with a jump and has more than one step; what is neither a jump nor a wait is left to his mind.
    «Вернись» is to whoever has asked. Between two jumps he stays a little, even if nobody said so."""
    if not text or len(text) > LONGEST or teleport.NOT.search(text):
        return None
    steps, stems = [], [n.casefold()[:max(3, len(n) - 1)] for n in names if len(n) > 2]
    for piece in CUT.split(amounts.digits(text)):
        piece = " ".join(w for w in (piece or "").split() if not any(w.casefold().startswith(s) for s in stems))
        if steps and (m := LATER.search(piece)) or (m := LATER.search(piece)) and teleport.asked(piece[:m.start()]):  # «через 5 секунд вернись»
            if not steps:
                steps.append({"go": teleport.asked(piece[:m.start()])})
                piece = piece[m.start():]
                m = LATER.search(piece)
            steps.append({"wait": seconds(m[0])})
            piece = (piece[:m.start()] + " " + piece[m.end():]).strip()
        if steps and BACK.search(piece):
            steps.append({"go": teleport.HERE})
        elif steps and (m := WAIT.search(piece)):
            steps.append({"wait": seconds(m["rest"]) or USUAL})
        elif not CHAT.fullmatch(piece):
            goal = teleport.asked(piece)
            if goal is None and steps and (m := re.match(r"\W*(?:(?:потом|дальше|опять|снова)\s+)?((?:к|ко|на|в|to|at)\s+.+)", piece, re.I)):
                goal = teleport.asked("телепортируйся " + m[1])  # «к ёлке, потом к зеркалу»
            if goal is None and SPANS.fullmatch(piece.strip()) and steps:  # «постой там, секунд 5»
                steps.append({"wait": seconds(piece)})
            elif goal:  # everything else, before it or after, is talk
                steps.append({"go": goal})
    out = []
    for x in steps:
        if "wait" in x and out and "wait" in out[-1]:
            out[-1] = {"wait": x["wait"] if out[-1]["wait"] == USUAL else out[-1]["wait"]}
        else:
            out += ([{"wait": USUAL}] if "go" in x and out and "go" in out[-1] else []) + [x]
    return out if len(out) > 1 and "go" in out[0] and any("go" in x for x in out[1:]) else None


def returns(text, names=()):
    """«Вернись ко мне», and nothing else."""
    stems = [n.casefold()[:max(3, len(n) - 1)] for n in names if len(n) > 2]
    words = " ".join(w for w in str(text or "").split() if not any(w.casefold().startswith(s) for s in stems))
    return len(words) <= 60 and not words.rstrip().endswith("?") and bool(BACK.search(re.sub(r"\b(?:пожалуйста|плиз|давай|ну|please)\b[,\s]*", "", words, flags=re.I)))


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
    return "; ".join(f"{i}) {w['wait'].format(x['wait'])}" if "wait" in x else f"{i}) " + (w["call"] + x["call"]["who"]) if "call" in x else f"{i}) " + (w[x["do"]] if "do" in x else w["home"] if x["go"] == "home" else w["here"] if x["go"] == teleport.HERE else w["to" if any("do" in y for y in steps) else "stop"] + (w["spawn"] if x["go"] in teleport.begins() else f"«{x['go']}»")) for i, x in enumerate(steps, 1))
