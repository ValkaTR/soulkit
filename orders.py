"""«Перезапустись», «обнови движок», «выключи компьютер», «перейди на новейшую ветку», «включи автообновление»: the buttons on the board of metrics.py, in words. Typed, spoken, in the console, or in the Contacts tab of Resonite.

asked() is strict: every word of the message has to belong to the order. So «почему ты перезапустилась?», «не выключайся» and «выключи свет» are none, and nothing is ever done because of a word that was only mentioned.
What cannot be undone at once needs a «да» first: see Life.wants() in live.py and Chat.obey() in contact.py.
Both languages at once, for they are mixed here; what she answers stands in live.py and contact.py."""
import re

# what each kind of word is. The first that fits counts
KINDS = {k: re.compile(x) for k, x in {
    "imperfect": r"обновляй(?:ся|те|тесь)?",  # «обновляйся сама»: from now on
    "update": r"обнови(?:сь|ть|ться|те|тесь)?|апдейт(?:ни|нись|нуться|нуть)|update|upgrade",
    "restart": r"(?:перезапусти|перезагрузи)(?:ть|те)?|рестарт(?:ни|уй|ани|ануть|нуть)|ребутни",
    "restart yourself": r"(?:перезапусти|перезагрузи)(?:сь|ться|тесь)|рестарт(?:ни|уй|ани)сь|ребутнись|рестарт|restart|reboot|relaunch",
    "off": r"(?:выключи|отключи|закрой|вырубай|выруби|заверши|убери)(?:ть|те)?|закрыть|выкл|off|turnoff|close|quit|disable|deactivate",
    "off yourself": r"(?:выключи|отключи|выруби)(?:сь|ться|тесь)|вырубайся|shutdown",
    "on": r"(?:включи|запусти|активируй)(?:ть|те)?|вкл|on|turnon|enable|activate|start|launch",
    "is on": r"включен[аоы]?|выключен[аоы]?|enabled|disabled|статус|status|настройк[аи]|settings?",
    "auto": r"авто|автообновлени\w*|автоапдейт\w*|автоматическ\w+|autoupdat\w*|automatic(?:ally)?|auto",
    "alone": r"сам[аои]?|autoself",
    "engine": r"движ(?:ок|ка|ку|ком)|soulkit[sx]?|соу?л-?ки[тд]\w?|софт|engine",
    "resonite": r"рез[оа]н[аиеэ]й?т\w{0,2}|resonite",
    "computer": r"компьютер\w?|комп[а]?|пк|тачку|машину|систем[уа]|pc|computer|machine|system",
    "self": r"себя|yourself",
    "all": r"вс[её]|оба|обоих|обе|both|all|everything",
    "stable": r"стабильн\w+|стейбл|stable",
    "latest": r"новейш\w+|нестабильн\w+|разработ\w+|последн\w+|свеж\w+|нов(?:ую|ой|ая)|самую|самой|bleedingedge|latest|newest|dev|development|unstable|nightly",
    "branch": r"ветк\w+|ветвь|канал\w?|branch|channel",
    "news": r"обновлени\w+|апдейт\w{0,2}|верси[юияей]\w?|updates|versions?|release",
    "go": r"перейди|переключи(?:сь)?|вернись|смени|останься|оставайся|switch|go|change|move|stay|return",
    "not": r"не|никогда|don'?t|dont|not|never|stop|перестань|хватит",
    "filler": r"пожалуйста|плиз|пж|ка|ну|давай(?:те)?|можешь|можете|можно|ты|теперь|сейчас|прямо|скорее|быстро|быстренько|эй|слушай|окей|ок|а|и|тогда|сво[йюеё]\w?|тво[йюеё]\w?|мой|моего|мо[её]|весь|целиком|полностью|на|до|к|для|в|у|тебя|меня|с|ещё|еще|раз|заново|проверь|посмотри|поставь|установи|скачай|есть|там|хочу|нужно|надо|хорошо|будь|добра|ли|какие|какое|нибудь|просто|немедленно|срочно|поскорее|сразу|мгновенно|новое|новые|"
              r"please|pls|now|just|hey|ok|okay|can|could|would|will|you|your|the|my|a|an|to|for|of|and|check|if|there|is|are|any|install|get|download|do|it|let'?s|want|i|need|again|right|quickly|whole|of|in|completely|immediately|asap|atonce|straight|away"}.items()}
AT_ONCE = re.compile(r"\bбез (?:всяких |лишних |моего |моей )?(?:подтвержден\w+|вопрос\w+|спрос\w*|разговор\w*)|\bне (?:спрашивая?|переспрашивая?|спрашивай|переспрашивай)\b|\bwithout (?:any )?(?:asking|confirmation|confirming|questions)\b|\b(?:don'?t ask|no questions(?: asked)?|no confirmation)\b", re.I)  # «обновись без подтверждения»: only updates listen to it
TOGETHER = [(AT_ONCE, "сразу")] + [(re.compile(a), b) for a, b in ((r"\bshut (?:yourself )?down\b", "shutdown"), (r"\b(?:turn|power|switch) (yourself |)off\b", r"\1 turnoff"), (r"\b(?:turn|power|switch) on\b", "turnon"), (r"\bturn\b(.{0,30})\boff\b", r"turnoff \1"), (r"\bturn\b(.{0,30})\bon\b", r"turnon \1"), (r"\bshut\b(.{0,30})\bdown\b", r"turnoff \1"),
                                              (r"\bbleeding[- ]edge\b", "bleedingedge"), (r"\bauto[- ]?updat(?:es?|ing)\b", "autoupdate"), (r"\b(?:all )?by (?:your|it)self\b|\bon your own\b", "autoself"), (r"\bавто[- ]обновлени", "автообновлени"), (r"\bсоу?л[- ]?кит(?:[- ]?(?:икс\w?|x|х)\b)?", "соулкит"), (r"\bsoul[- ]?kit(?:[- ]?x)?\b", "soulkit"),
                                              (r"\b(?:и )?то,? и (?:то|другое)\b", "оба"))]
LONGEST = 120  # letters
POLITE = r"(?:пожалуйста|плиз|ну|давай|а|теперь|сейчас|уже|всё|все|тогда|пора|можешь|ты|и|спокойной ночи|доброй ночи|сладких снов|please|now|ok|okay|you can|can|could|you|time to|it's|its|and|good night|sweet dreams|so|then)"
SLEEP = re.compile(rf"(?:{POLITE} )*(?:усни|уснуть|засни|засыпай|заснуть|спи|поспи|спать|(?:иди|ложись|отправляйся|марш) (?:уже )?(?:спать|поспать|баиньки|в кроватку)|(?:go to|fall) (?:sleep|bed)|(?:go )?(?:get|take) (?:some|a) (?:sleep|nap)|fall asleep|go to sleep|sleep)(?: {POLITE})*")
NO = re.compile(r"^\W*(?:нет|не\b|no\b|nope|отмена|отбой|потом|позже|cancel|later|stop|стоп|never)", re.I)
YES = re.compile(r"^\W*(?:да|ага|угу|точно|давай|конечно|yes|yeah|yep|sure|ok|okay|do it|go ahead)\b", re.I)
VERSIONS = re.compile(r"\bверси[яюиейо]|обновлени|обновил|что (?:у тебя |в тебе )?нового\b|soulkit|соулкит|движ(?:ок|ка)\b|\bversion|\bupdate|what'?s new|\bengine\b", re.I)  # talk about it, for the note


def kinds(text, names=()):
    """The set of kinds of the words in it, or None if one of them does not belong to an order."""
    text = re.sub(r"<[^>]*>", "", str(text or "")).casefold().strip()
    if not text or len(text) > LONGEST:
        return None
    first = re.match(r"([\w-]+)\s*,\s*(?=\S)", text)
    if first and not any(k.fullmatch(first[1]) for k in KINDS.values()):  # «Душа, обновись»
        text = text[first.end():]
    for a, b in TOGETHER:
        text = a.sub(b, text)
    stems = [n.casefold()[:max(3, len(n) - 1)] for n in names if len(n) > 2]
    out = set()
    for w in re.findall(r"[\w'-]+", text.replace("ё", "е") if "ё" in text else text):
        w = w.strip("-'")
        kind = next((k for k, x in KINDS.items() if x.fullmatch(w)), None) if w else "filler"
        kind = kind or next((k for part in [w.split("-")] if len(part) == 2 and part[1] == "ка" for k, x in KINDS.items() if x.fullmatch(part[0])), None)
        if not kind and any(w.startswith(s) for s in stems):
            kind = "filler"
        if not kind:
            return None
        out.add(kind)
    return out - {"filler"}


def sleeps(text, names=()):
    """«Усни», «Душа, иди спать»: nothing else may be in the message. «Спокойной ночи» alone is only a kind word, for people say it to each other as well."""
    text = re.sub(r"<[^>]*>", "", str(text or "")).casefold().strip()
    stems = [n.casefold()[:max(3, len(n) - 1)] for n in names if len(n) > 2]
    words = [w for w in re.findall(r"[\w'-]+", text) if not any(w.startswith(s) for s in stems)]
    return len(text) <= LONGEST and not text.endswith("?") and bool(SLEEP.fullmatch(" ".join(words)))


def asked(text, names=()):
    """What this message orders, or None:
      sleep                                       good night: she writes her diary and sleeps
      engine | engine new | engine off            her own program, SoulKITx: anew, updated, ended
      restart | off | on | update                 Resonite
      reboot | poweroff                           the computer
      which | both                                an update, without saying of what; of everything
      branch stable | branch latest               which versions of SoulKITx she takes
      auto WHAT on | auto WHAT off | auto status  updates without being asked; WHAT: engine, resonite, both, or ? if it was not said"""
    if sleeps(text, names):
        return "sleep"
    k = kinds(text, names)
    if not k:
        return None
    what = "both" if "all" in k or {"engine", "resonite"} <= k else "engine" if "engine" in k else "resonite" if "resonite" in k else None
    verbs = {v.split()[0] for v in k & {"imperfect", "update", "restart", "restart yourself", "off", "off yourself", "on"}}
    if "auto" in k or "imperfect" in k and k & {"alone", "not"} or "not" in k and "update" in k and what:
        if "computer" in k or k & {"stable", "latest", "branch", "go"} or "restart" in verbs:
            return None
        if "is on" in k or not verbs:
            return "auto status" if "not" not in k else None
        if {"on", "off"} <= verbs or "not" in k and verbs & {"on", "off"}:
            return None
        return f"auto {what or '?'} {'off' if 'off' in verbs or 'not' in k else 'on'}"
    if k & {"not", "is on"}:
        return None
    if k & {"branch", "go"} and k & {"stable", "latest"} or k == {"stable", "news"}:
        return f"branch {'stable' if 'stable' in k else 'latest'}" if not ({"stable", "latest"} <= k or verbs or what == "resonite" or "computer" in k) else None
    if k & {"stable", "branch", "go"} or len(verbs) > 1:
        return None
    if verbs & {"update", "imperfect"} or not verbs and "news" in k and not k - {"news", "latest", "resonite", "engine", "all"}:
        return None if "computer" in k else {"engine": "engine new", "resonite": "update", "both": "both"}.get(what, "which")
    if k & {"news", "latest", "all"} or what == "both" or what and "computer" in k:
        return None
    itself = "self" in k or bool(k & {"restart yourself", "off yourself"})
    for verb, (engine, resonite, computer) in {"restart": ("engine", "restart", "reboot"), "off": ("engine off", "off", "poweroff"), "on": (None, "on", None)}.items():
        if verb in verbs:
            return computer if "computer" in k else resonite if what == "resonite" else engine if what or itself else None
    return None


FRIENDS = re.compile(r"\bзаявк\w*|\bавтопри[её]м\w*|\bзапрос\w* (?:в друзья|дружб\w+)|\bfriend requests?\b", re.I)
TAKES = re.compile(r"\bпринима\w+|\bодобря\w+|\bвключ\w+|\bвыключ\w+|\bотключ\w+|автопри[её]м|\baccept\w*|\bapprov\w+|\benable|\bdisable|\bturn (?:on|off)|\bauto", re.I)
TAKE = re.compile(r"\bприми(?:те)?\b|\baccept (?:the|this|that|all|my|his|her|their)\b", re.I)
NOT = re.compile(r"\bне\b|\bхватит|\bперестань|\bпрекрати|\bвыключ|\bотключ|\bdon'?t|\bnot\b|\bnever\b|\bникогда\b|\bstop\b|\bdisable|\bturn off|\bno longer", re.I)


def friends(text):
    """Friend requests in the Contacts tab: "friends on" (accept them by yourself), "friends off", "friends take" (those that wait now), "friends status", or None."""
    text = str(text or "")
    if len(text) > LONGEST or not FRIENDS.search(text) or not (TAKES.search(text) or TAKE.search(text)):
        return None
    if text.rstrip(" )").endswith("?"):
        return "friends status"
    return "friends take" if TAKE.search(text) and not NOT.search(text) else "friends off" if NOT.search(text) else "friends on"


def at_once(text):
    """Whether he has said yes already: «без подтверждения», "without asking"."""
    return bool(AT_ONCE.search(str(text or "")))


def picks(text):
    """The answer to «и то и то, или что-то одно?»: "both", "engine", "resonite", "no", or None if it is about something else."""
    text = str(text or "").casefold()
    if len(text) > LONGEST:
        return None
    for a, b in TOGETHER:
        text = a.sub(b, text)
    if NO.search(text):
        return "no"
    e, r = (any(KINDS[k].fullmatch(w) for w in re.findall(r"[\w-]+", text)) for k in ("engine", "resonite"))
    if e != r:
        return "engine" if e else "resonite"
    return "both" if e or YES.search(text) or any(KINDS["all"].fullmatch(w) for w in re.findall(r"\w+", text)) else None
