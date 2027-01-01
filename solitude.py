"""The last person has left, and only characters are in the world. They would answer each other for ever and fill their days with what they have chewed over already. So they chat a little, say good night and doze: eyes closed, no talk, no thoughts to each other, nothing new in any memory. Only the program looks now and then whether somebody has come, and then they are awake at once.

What characters say to each other is never learned from either, also with people around: see "kin" in mind.py. They remember that somebody asked them to argue, and every word a person threw in; the argument itself is forgotten with the night. What a mind could not think of by itself comes from people.
Somebody may be peeping without being seen. They know that, and it makes no difference: alone they behave as they do in company.
Whoever looks at another world, has taken the headset off or sleeps in it does not count as here; whoever only sits still at the screen and watches does. "features": {"doze": false} keeps them awake. Both languages are here."""
import random

import afk

AWAY = afk.ELSEWHERE, afk.ASLEEP, afk.OFF
LOOK, BANTER, DOZE = 3, 15, 150  # seconds: between two looks; alone until they chat about it; until they doze
LINES, CHATS = 4, 60             # of that little chat; of a hundred times they have one
PEEP = 20 * 60, 90 * 60          # once in each solitude, somewhere between these seconds, one of them shows that it is no fool
SAYS = {"ru": {"topic": "Люди только что ушли, и остались одни искины. Перекинься с ним парой слов об этом вечере перед сном", "text": "(Люди ушли, вы остались одни.)",
               "night": ("Ну что, спим?", "Всем спать. Кто последний, тот сторожит сыр.", "Отбой до первых людей!"), "peep": ("Я всё слышу... :3", "Один глаз у меня всегда начеку. >.>", "Если кто подглядывает: привет. ~(##3>"), "wake": ("Я не сплю! Я медленно моргаю.", "А? Что? Я на посту! =o.o=", "О, люди! =^.^=")},
        "en": {"topic": "The people have just left, and only AIs are here. Exchange a few words about this evening before you sleep", "text": "(The people have left, you are alone.)",
               "night": ("Well, shall we sleep?", "Everybody to bed. The last one guards the cheese.", "Lights out until the first people come!"), "peep": ("I can hear everything... :3", "I always keep one eye open. >.>", "If anybody is peeping: hello. ~(##3>"), "wake": ("I was not asleep! I was blinking slowly.", "Huh? What? I am on duty! =o.o=", "Oh, people! =^.^=")}}


def here(users, kin, state):
    """Whether a person is there. users: people of the world, without this character itself; kin: the ids of other characters; state(user): see afk.Watch.state()."""
    return any(u.get("id") not in kin and (state(u) or ("",))[0] not in AWAY for u in users)


class Solitude:
    """look() tells what has just begun: "left", "doze", "peep", "wake", or None."""

    def __init__(self, rng=random):
        self.rng, self.since, self.dozes, self.told, self.met = rng, None, False, set(), False
        self.peeps = 0

    def look(self, people, now):
        if people:
            self.since, self.met, self.told = None, True, set()
            was, self.dozes = self.dozes, False
            return "wake" if was else None
        if self.since is None:
            self.since, self.peeps = now if self.met else now - DOZE, now + self.rng.uniform(*PEEP)  # woken in an empty world: there is nothing to chat about
        for what, due in (("doze", self.since + DOZE), ("left", self.since + BANTER), ("peep", self.peeps)):
            if now >= due and what not in self.told:
                self.told |= {what, "left"}
                self.dozes = self.dozes or what == "doze"
                return what
        return None


def leads(full, others):
    """Whether this one speaks for all: a hundred voices saying good night are no night."""
    return all(full < o for o in others)
