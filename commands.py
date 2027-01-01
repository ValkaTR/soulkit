"""Every command of the console works everywhere, and this is the one list of them:

    in the console         /усни
    in the chat            /усни, typed on the panel by the host
    aloud                  «команда усни», «слэш метрики», "command sleep"
    F4                     «Команды»: Enter, the rest of the line if it needs one, Enter

live.House.typed() does them all, wherever they come from. In the world only the host has commands, and what switches something off asks «точно?» first, for an ear may be wrong. Both languages are here.
A new command needs a line here: tests/test_commands.py looks for it."""
import re

import amounts, avatar, catchwords, character, console, dials, font, grim, herald, hologram, metrics, models, names, presence, service, settings, smiley, steps, translator

TAKES, NEVER, REAL = "takes", "never", "real"


class Command:
    def __init__(self, names, hint, more="", spoken="", sure=False, real=False):
        """names: the first one is shown; more: what may stand behind it; spoken: a pattern of how else it is said; sure: in the world it waits for a «да»; real: for a character with a body of its own."""
        self.names, self.hint, self.more, self.spoken, self.sure, self.real = names, hint, more, spoken, sure, real


ALL = (
    Command(("/команды", "/commands", "/help", "/помощь"), "этот список"),
    Command(dials.SWITCH, "числа и режимы: список, или сменить одно", "болтовня 15"),
    Command(presence.COMMAND, "насколько общительна", "не беспокоить"),
    Command(settings.PAW, "какой лапой машет", "левая, правая или обе"),
    Command(settings.SKILL, "что умеет", "дневник выкл", r"навыки?"),
    Command(models.SWITCH, "ум, глаза, голос и слух", "ум 2"),
    Command(tuple(character.TURNS), "он или она"),
    Command(names.SWITCH, "новое имя, переспросит", "Облачко"),
    Command(catchwords.SWITCH, "коронные словечки", "+ Сыр мне в уши!  когда удивлена"),
    Command(smiley.SWITCH, "любимые смайлы", "+ :D  смешно"),
    Command(herald.SWITCH, "как рассказывает об обновлении", "проба роли"),
    Command(font.SWITCH, "буквы на табло", "2 60"),
    Command(hologram.SWITCH, "графики: голограммы или белая бумага", "вкл", r"голограмм\w*"),
    Command(translator.COMMAND, "переводить гостям", "русский эстонский"),
    Command(steps.COMMAND, "кто с кем стоит"),
    Command(console.ENEMY, "враг для игры", "гоблин 2"),
    Command(metrics.SWITCH, "как чувствует себя компьютер"),
    Command(grim.SWITCH, "мрачные истории в этом мире: разрешить или запретить", spoken=r"дарк|мрак|мрачные истории"),
    Command(console.STOP, "прервать ответ"),
    Command(console.SLEEP, "спокойной ночи: сначала дневник, потом сон"),
    Command(service.END, "выключить совсем; разбудить: ./start.sh", spoken=r"шат ?даун|шот ?даун|выключение", sure=True),
    Command(service.SWITCH, "жить в фоне, без окна", "журнал", sure=True),
    Command(avatar.SWITCH, "свой Resonite на этом компьютере", "вкл, выкл, заново, обнови или респавн", sure=True, real=True),
    Command(avatar.AGAIN, "перезагрузить весь компьютер", "да", r"ребут", sure=True, real=True),
    Command(avatar.AUTOSTART, "просыпаться вместе с компьютером", "вкл", real=True),
)
SAYS = {"ru": {"sure": "Точно выполнить «{}»? Скажи «да».", "shown": "Ответ на табло.", "which": "Такой команды не знаю: «{}». Весь список: /команды", "host": "Команды слушаю только от {host}."},
        "en": {"sure": "Really do \"{}\"? Say \"yes\".", "shown": "The answer is on my board.", "which": "I do not know this command: \"{}\". All of them: /commands", "host": "I take commands from {host} only."}}
LEAD = re.compile(r"(?i)(?:(?:выполни|введи|запусти|run|do|the|please)\s+)*(?:команд[ауы]|слеш|слэш|command|slash)\s*[:,\-–—]?\s+(?=\S)")


def find(name):
    """The command of this name, with or without its slash."""
    n = name.casefold().lstrip("/").replace("ё", "е").strip(" .,!?")
    return next((c for c in ALL if any(n == x[1:].replace("ё", "е") for x in c.names) or c.spoken and re.fullmatch(c.spoken, n)), None) if n else None


def asked(text, names=()):
    """(the command, the line as it is typed in the console) or (None, what was meant), or None: no command. Aloud it needs the word «команда», in writing a slash."""
    t = dials.bare(text, names)
    if t.startswith("/"):
        name, _, rest = t.partition(" ")
        c = find(name)
        return (c, f"{name.rstrip('.,!?')} {rest}".strip()) if c else (None, name[:40]) if re.fullmatch(r"/[a-zа-яё]{2,}", name, re.I) else None
    if not (m := LEAD.match(t)):
        return None
    words = t[m.end():].strip().rstrip(".!?").strip()
    for n in (2, 1):  # «мрачные истории» are two words
        said = words.split()
        if len(said) >= n and (c := find(" ".join(said[:n]))):
            own = "/" + said[0].casefold().strip(".,!?:")
            rest = " ".join(said[n:])
            if c.names is not catchwords.SWITCH and c.names is not smiley.SWITCH:
                rest = amounts.digits(rest)
            return c, f"{own if n == 1 and own in c.names else c.names[0]} {rest}".strip()
    return (None, words[:40]) if re.match(r"(?i)\s*(?:выполни|введи|слеш|слэш|slash|run)", t) else None  # «команда молодости нашей» is no command


def waits(c, line):
    """Whether it asks first. What only tells something does not."""
    rest = line.partition(" ")[2].strip().casefold()
    return bool(c and c.sure) and not (c.names is service.SWITCH and rest in ("", "журнал", "log") or c.names is avatar.SWITCH and rest in ("", "вкл", "on", "респавн", "respawn"))


def listed(real=True):
    return "\n".join(f"{c.names[0]}{' ' + c.more if c.more else ''}: {c.hint}" for c in ALL if real or not c.real)


def words(lines):
    """What a command has printed, without the word in front that the console sorts by."""
    return "\n".join(re.sub(r"^[а-яёa-z ]{2,14}:\s*", "", x) for x in lines).strip()
