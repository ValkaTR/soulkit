"""The status of a character, the same five as in Resonite: sociable, online, away, busy, invisible. The host switches it by voice, in writing, in Contacts, or in the console: «стань невидимым», «поставь статус Занят», "be sociable", `/статус в сети`.

sociable     it talks by itself now and then, takes walks, thinks of making friends. So it was before there were statuses, and so it begins
online       it speaks when it is spoken to. What was promised still comes: reminders, messages for people, warnings
away         the same, and Resonite shows «Away». While it sleeps it is shown as away anyway
busy         friends who write in Contacts hear once that the answer comes later, and it does; no visits
invisible    in Contacts it is not there for anybody but the host: no answers, no friend requests, no visits. What friends write meanwhile waits

A character with an account of its own shows it in Resonite too (Keeper.shine). With the account of the host only its manner changes: that status belongs to the host.
asked() is strict, like orders.py: every word has to belong to the order. Both languages are here."""
import json, os, pathlib, re

import character

FILE, COMMAND = "presence.json", ("/статус", "/status")
SOCIABLE, ONLINE, AWAY, BUSY, INVISIBLE = MODES = "sociable", "online", "away", "busy", "invisible"
USUAL, LONGEST = SOCIABLE, 90
WORDS = {SOCIABLE: r"(?:по)?общительн\w*|болтлив\w*|разговорчив\w*|социальн\w*|компанейск\w*|sociable|social|talkative|chatty", ONLINE: r"онлайн\w*|всети|online", AWAY: r"отош[её]л|отошла|афк|нетнаместе|away|afk", BUSY: r"занят\w*|небеспокоить|busy|donotdisturb|dnd",
         INVISIBLE: r"невидим\w*|инкогнито|incognito|invisible|stealth"}
VERB = r"постав(?:ь|ить)|установи(?:ть)?|включи(?:ть|сь)?|смени(?:ть)?|поменяй|измени|переключи(?:ть|сь|ться)?|перейди|перейти|переходи|переключайся|становись|ставь|стань|стать|будь|побудь|сделай(?:ся)?|set|switch|change|go|be|become|turnon|put|make|enable|activate"
LEAVE = r"выключи(?:ть)?|отключи(?:ть)?|выйди|перестань|хватит|убери|небудь|disable|turnoff|stop|leave|exit|deactivate"
NOUN = r"статус\w*|режим\w*|состояние|status|mode|presence"
FILLER = r"а|также|тоже|ещё|еще|also|на|в|во|из|быть|прятаться|to|into|the|a|your|yourself|свой|себе|себя|пожалуйста|плиз|please|и|снова|опять|again|теперь|now|сейчас|пока|побольше|более|more|being|можешь|могла|мог|бы|can|could|you|ты|resonite|резонит\w*"
TOGETHER = [(re.compile(a, re.I), b) for a, b in ((r"\bв сети\b", "всети"), (r"\bнет на месте\b", "нетнаместе"), (r"\bне беспокоить\b", "небеспокоить"), (r"\bdo not disturb\b|\bdon'?t disturb\b", "donotdisturb"), (r"\bturn on\b", "turnon"), (r"\bturn off\b", "turnoff"), (r"\bне будь\b", "небудь"))]
SAYS = {
    "ru": {SOCIABLE: "Статус «Общительный»: теперь иногда заговариваю и без вопроса.", ONLINE: "Статус «В сети»: молчу, пока со мной не заговорят.", AWAY: "Статус «Отошёл»: молчу, пока со мной не заговорят.",
           BUSY: "Статус «Занят»: первым разговор не начинаю, друзьям в Контактах отвечу позже, в гости не хожу.", INVISIBLE: "Статус «Невидимый»: для друзей в Контактах меня нет. Не отвечаю, заявок в друзья не принимаю, в гости не хожу. Только твои сообщения читаю.",
           "shared": " В самом Resonite статус не меняю: этот аккаунт твой.", "busy": "Сейчас у меня стоит статус «Занят». Прочту и отвечу позже!"},
    "en": {SOCIABLE: "Status \"Sociable\": now and then I start talking by myself.", ONLINE: "Status \"Online\": I keep silent until somebody talks to me.", AWAY: "Status \"Away\": I keep silent until somebody talks to me.",
           BUSY: "Status \"Busy\": I start no talks, answer friends in Contacts later and visit nobody.", INVISIBLE: "Status \"Invisible\": in Contacts I am not there for friends. No answers, no friend requests, no visits. I only read what you write.",
           "shared": " The status in Resonite itself stays as it is: that account is yours.", "busy": "I am set to \"Busy\" just now. I will read this and answer later!"}}
CARDS = {
    "ru": {SOCIABLE: "«Общительный». Настроение поболтать: поддерживай разговор, интересуйся людьми, можешь сама предложить тему.", ONLINE: "«В сети». Ты спокойна и немногословна: отвечай на то, о чём говорят, а новых тем сама не заводи.",
           AWAY: "«Отошёл». Ты спокойна и немногословна: отвечай коротко, новых тем не заводи.", BUSY: "«Занят». Отвечай приветливо, но коротко, новых тем не заводи. Друзьям в Контактах ты ответишь, когда статус сменят.",
           INVISIBLE: "«Невидимый»: тебя попросили побыть незаметной. Отвечай тихо и коротко, новых тем не заводи. Друзьям в Контактах ты сейчас не отвечаешь.", "": "Твой статус сейчас: {} Меняет его только хост, словами «стань невидимым» или «поставь статус В сети», и делает это программа. Просит кто-то другой, скажи об этом.\n"},
    "en": {SOCIABLE: "\"Sociable\". You feel like chatting: keep the talk going, be curious about people, and bring up a topic yourself if you like.", ONLINE: "\"Online\". You are calm and of few words: answer what is said, and start no new topics.",
           AWAY: "\"Away\". You are calm and of few words: answer briefly, and start no new topics.", BUSY: "\"Busy\". Answer kindly but briefly, and start no new topics. Friends in Contacts get their answer when the status changes.",
           INVISIBLE: "\"Invisible\": you were asked to stay unnoticed. Answer quietly and briefly, and start no new topics. You do not answer friends in Contacts just now.", "": "Your status now: {} Only the host changes it, with words like \"go invisible\" or \"set your status to online\", and the program does it. If somebody else asks for it, tell them so.\n"}}
NAMES = {SOCIABLE: "общительный", ONLINE: "в сети", AWAY: "отошёл", BUSY: "занят", INVISIBLE: "невидимый"}


def kind(word):
    return next((m for m in MODES if re.fullmatch(WORDS[m], word)), None)


def words(text, names=()):
    for a, b in TOGETHER:
        text = a.sub(b, text)
    stems = [n.casefold()[:max(3, len(n) - 1)] for n in names if len(n) > 2]
    return [w for w in re.findall(r"[\w'-]+", text) if not any(w.startswith(s) for s in stems)]


def asked(text, names=()):
    """Which status these words order, or None. «Перестань быть невидимым» is the usual one."""
    text = re.sub(r"<[^>]*>", "", str(text or "")).casefold().strip()
    if not text or len(text) > LONGEST or text.endswith("?") and not re.search(r"\b(?:мо(?:жешь|г|гла)|can|could)\b", text):
        return None
    those = words(text, names)
    modes = {m for w in those if (m := kind(w))}
    rest = [w for w in those if not kind(w)]
    if len(modes) != 1 or not all(re.fullmatch(f"{VERB}|{LEAVE}|{NOUN}|{FILLER}", w) for w in rest):
        return None
    mode, noun = modes.pop(), any(re.fullmatch(NOUN, w) for w in rest)
    if any(re.fullmatch(LEAVE, w) for w in rest):
        return {ONLINE: None, SOCIABLE: ONLINE}.get(mode, USUAL)
    if mode == AWAY and not noun and "away" in those:  # «go away» means something else
        return None
    return mode if noun or any(re.fullmatch(VERB, w) for w in rest) else None


def typed(text):
    """What stands behind /статус: a mode, or None."""
    those = words(str(text or "").casefold())
    return kind("".join(those)) or next((m for w in those if (m := kind(w))), None)


def mode(home):
    try:
        m = json.loads((pathlib.Path(home) / FILE).read_text())["mode"]
        return m if m in MODES else USUAL
    except (OSError, ValueError, KeyError, TypeError):
        return USUAL


def choose(home, m):
    file = pathlib.Path(home) / FILE
    tmp = file.with_suffix(".tmp")
    tmp.write_text(json.dumps({"mode": m}))
    os.replace(tmp, file)


def shown(home, asleep):
    """What Resonite shows."""
    m = mode(home)
    return AWAY if asleep and m != INVISIBLE else m


def says(m, lang, shared=False):
    out = SAYS[lang][m] + (SAYS[lang]["shared"] if shared else "")
    if lang == "ru" and not character.me.he:
        for a, b in (("«Общительный»", "«Общительная»"), ("«Отошёл»", "«Отошла»"), ("«Занят»", "«Занята»"), ("«Невидимый»", "«Невидимая»"), ("первым разговор", "первой разговор")):
            out = out.replace(a, b)
    return out


def card(home, lang):
    out = CARDS[lang][""].format(CARDS[lang][mode(home)])
    return character.me.gender(out) if lang == "ru" else out


def listed(home):
    now = mode(home)
    return "\n".join(f"  {'●' if m == now else ' '} {NAMES[m]:<13} {says(m, 'ru').partition(': ')[2]}" for m in MODES) + "\nСменить: /статус невидимый"
