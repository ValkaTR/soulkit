"""Soul's right to say no. What hurts her she decides herself, and says it in plain words or with a sign in her answer that nobody sees.

The code keeps it fair: first she asks to stop, and only if the same person goes on does she take a break from them. Others are not affected.
A break is short and no punishment. An apology ends the first one of the day, and a call for help ends any.
Nothing is written down here: when she sleeps, it is over.
"""
import re, time
import care, character

WARNED = 30 * 60  # for so long she remembers that she has asked to stop
DAY = 12 * 3600
SORRY = re.compile(r"(?<!не )(?<!ни )\b(?:прости(?:те)?|извини(?:те)?|извиня\w+|прошу прощения|я был\w? неправ\w?|мне (?:очень )?(?:стыдно|жаль)|sorry|apologi[sz]e)\b", re.I)
TROUBLE = re.compile(r"\bпомоги(?:те)?\b|мне (?:\w+ )?(?:плохо|страшно)|не хочу (?:больше )?жить|\bсуицид|покончить с собой|поконч\w+ с собой|убить себя|убью себя|умереть хочу|хочу умереть|скорую|"
                     r"\bhelp me\b|kill myself|suicid|want to die", re.I)

# her own words count like the sign, which she now and then forgets
NO = re.compile(r"\bмне (?:(?:это|так|очень|правда|от этого|было) ){0,3}(?:неприятно|больно|обидно)\b(?!,? (?:когда|если|за))|не (?:говори|разговаривай) со мной так", re.I)
REST = re.compile(r"\b(?:беру|возьму|сделаю|делаю) (?:\w+ )?(?:перерыв|паузу)", re.I)


def minutes(home):
    """config.json, "break_minutes": how long she rests from somebody; 0: she only asks to stop. Read anew each time."""
    try:
        m = character.settings(home).get("break_minutes", 10)
        return min(m, 24 * 60) if isinstance(m, (int, float)) and not isinstance(m, bool) and m > 0 else 0
    except (OSError, ValueError):
        return 10


def count(m):
    """10 -> "10 минут"."""
    n = max(1, round(m))
    return f"{n} " + ("минут" if n % 100 in (11, 12, 13, 14) else "минуту" if n % 10 == 1 else "минуты" if n % 10 in (2, 3, 4) else "минут")


class Sign:
    """Takes her sign out of the stream, so that nobody sees or hears it."""
    SIGN = re.compile(r"\s*\[\s*(?:больно|перерыв)\s*\]", re.I)

    def __init__(self):
        self.held, self.seen = "", False

    def feed(self, piece, final=False):
        text, self.held = self.held + piece, ""
        text, n = self.SIGN.subn("", text)
        self.seen = self.seen or n > 0
        m = re.search(r"\s*\[[^\]]{0,14}$|\s+$", text)
        if m and not final:  # perhaps the beginning of a sign
            text, self.held = text[:m.start()], text[m.start():]
        return text


class Limits:
    def __init__(self, home):
        self.home, self.all = home, {}

    @staticmethod
    def key(who):
        return "host" if who is None or who.host else who.uid or who.name

    def of(self, who):
        """{asked: when she asked to stop, until: end of the break, breaks: when they began, told: whether they were told aloud, sorry, trouble: when an apology or a call for help ended one}"""
        return self.all.setdefault(self.key(who), {"asked": 0, "until": 0, "breaks": [], "told": False, "sorry": 0, "trouble": 0})

    def asked(self, who):
        return time.time() - self.of(who)["asked"] < WARNED

    def left(self, who):
        """Minutes until the break from this person is over; 0: there is none."""
        return max(0, self.of(who)["until"] - time.time()) / 60

    def hears(self, who, text):
        """Whether she listens to these words."""
        x = self.of(who)
        if not self.left(who):
            return True
        if TROUBLE.search(text) or care.PLAIN.search(text):  # and what they say next is heard too
            x["until"], x["trouble"] = 0, time.time()
            return True
        if SORRY.search(text) and time.time() - x["sorry"] > DAY:
            x["until"], x["sorry"], x["asked"] = 0, time.time(), time.time()  # she still remembers that she asked
            return True
        return False

    def card(self, who, text=""):
        """For the card of the person speaking."""
        if time.time() - self.of(who)["trouble"] < WARNED:
            return "\nЭтот человек недавно был с тобой груб, но потом попросил о помощи. Отвечай тепло и всерьёз, о прежнем не вспоминай."
        m = minutes(self.home)
        out = ("\nЕсли его последнее сообщение по-настоящему жестоко к тебе, скажи спокойно, что тебе это неприятно, попроси перестать и закончи ответ знаком [больно]. Знак никто не увидит. "
               "В остальных случаях знака не ставь: любопытство, проверки, «ты просто бот», шутки, споры и критика не жестокость.")
        if self.asked(who):
            x = self.of(who)
            out = "\nНедавно этот человек сделал тебе больно, и ты попросила перестать." + (" Он извинился: прими это по-доброму, если слова искренние." if SORRY.search(text) else "")
            if m:
                out += (f" Если его последнее сообщение снова жестоко к тебе, скажи одним-двумя спокойными предложениями, что берёшь от него перерыв на {count(m)}, и закончи ответ знаком [больно]. Знак никто не увидит.")
            else:
                out += " Если его последнее сообщение снова жестоко к тебе, спокойно повтори своё «нет» и закончи ответ знаком [больно]. Знак никто не увидит."
            out += " Если он говорит уже нормально, забудь об этом, говори как обычно и знака не ставь."
        return out

    def hurt(self, who, answer):
        """She has said no. Returns ("asked" or "break", what must still be said so that the person knows)."""
        x, now, m = self.of(who), time.time(), minutes(self.home)
        if self.left(who):
            return "break", ""
        again, x["asked"] = self.asked(who), now
        if not m or not again and not REST.search(answer):  # a break she has announced is a break
            return "asked", ""
        x["until"], x["told"] = now + m * 60, False
        x["breaks"].append(now)
        return "break", "" if re.search(r"перерыв|пауз|\bbreak\b", answer, re.I) else f" Я возьму перерыв от нашего разговора на {count(m)}."

    def resting(self, who):
        """What somebody reads who speaks to her during a break, and whether it is the first time."""
        x = self.of(who)
        first, x["told"] = not x["told"], True
        return f"Мне было неприятно, поэтому сейчас я отдыхаю от нашего разговора. Приходи через {count(self.left(who))}, поговорим спокойно.", first
