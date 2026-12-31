"""«У тебя теперь новое имя: Облачко!» Only the host can say it, in the world or in the console (/имя). The character asks first, and only a plain "да" within five minutes counts.

What a name is and how it is found in the words: names.py. Who wears it: character.Character.rename(). The change itself: Life.rename() in live.py."""
import re, time
import character, names, people

YES = re.compile(r"\W*(?:да|ага|угу|конечно|точно|уверена?|подтверждаю|yes|yep|sure)(?:\W+(?:да|конечно|точно|я|уверена?|меняй|давай|пожалуйста|please|sure))*\W*", re.I)
NO = re.compile(r"\W*(?:нет|не надо|не хочу|не меняй|передумала?|отмена|оставь|no|nope)(?:\W+(?:нет|не надо|спасибо|передумала?|оставь|как было))*\W*", re.I)
MINUTES = 5


class Naming:
    def __init__(self, isk):
        self.isk, self.asked = isk, {}  # key -> (when she asked, the new name as names.new() makes it)

    def waits(self, who):
        """Whether she has just asked this person: then the next words are the answer, in whatever language."""
        return time.time() - self.asked.get(self.isk.people.key(who), (0,))[0] < MINUTES * 60

    def hears(self, who, text):
        """None: this is about something else. Otherwise ("ask" | "stranger" | "kept", what she says) or ("done", the new name)."""
        key = self.isk.people.key(who)
        at, new = self.asked.pop(key, (0, None))
        if time.time() - at < MINUTES * 60:
            if YES.fullmatch(text):
                return "done", new
            if NO.fullmatch(text):
                return "kept", f"Хорошо, остаюсь {character.me.cases[4] if character.me.get('tongue') != 'en' else character.me.name}."
        name = names.wanted(text)
        if name is None or self.isk.stories.inside(key, text):  # in a story it is the name of a hero
            return None
        if not who.host and not people.is_console(who):
            return "stranger", f"Имя мне может дать только {character.HOST}."
        return self.ask(who, names.new(name, character.me.he) if name else character.me.first_name())

    def ask(self, who, new):
        me = character.me
        name = me.made() if new.get("first") else new["latin"] if me.get("tongue") == "en" else new["name"]
        if name == me.name:
            return "kept", f"Меня и так зовут {me.name}."
        self.asked[self.isk.people.key(who)] = time.time(), new
        forms = f"Склоняется так: {', '.join(new['cases'][1:])}. " if me.get("tongue") != "en" and len(set(new["cases"])) > 1 else ""
        return "ask", f"Новое имя? Сейчас меня зовут {me.name}, а будут звать {name}. {forms}Память, характер и голос останутся. " + ("Ты уверен?" if character.HOST_HE else "Ты уверена?") + " Скажи «да» или «нет»."
