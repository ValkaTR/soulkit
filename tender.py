"""When somebody is in grief, pain or fear, nobody meows at them: no catchwords, no faces, no little animal sounds, and no chirps, whims or laughter by itself, for a while after.

What may cost a life is care.py's; here are the many sadder days: the cat has died, she has left him, it hurts, he is afraid. Words decide, no mind is asked. It holds for the next few messages of the same person, for grief is not over with the next sentence, and ends when they laugh, say that it is better, or ask for the meow themselves. Everywhere else the meow stays as it is.
Nothing of it is stored. Both languages are here."""
import re, time

LASTS, MORE = 20 * 60, 4  # seconds, and messages without a sad word, for which it goes on

_CLOSE = r"(?:мо[йяеёи]\w*|мне|меня|у нас|наш\w*|сегодня|вчера|ночью|недавно|утром|только что|мам\w*|пап\w*|бабушк\w*|дедушк\w*|бабул\w*|дедул\w*|брат\w*|сестр\w*|сын\w*|доч\w*|муж\w*|жен\w*|друг\w*|подруг\w*|дяд\w*|т[её]т\w*|кот\w*|кошк\w*|собак\w*|п[её]с\w*|хомяк\w*|крыс\w*|питом\w*|my|our|we|today|yesterday|last night|mum|mom|dad|father|mother|grand\w+|brother|sister|son|daughter|wife|husband|friend|cat|dog|pet|hamster|rat)"
_GONE = r"(?:умер(?:ла|ли|ло)?|погиб(?:ла|ли)?|скончал\w*|не стало|похорон\w*|усыпил\w*|died|passed away|has died|funeral|put (?:him|her|it|them) (?:down|to sleep)|lost (?:my|our) \w+ (?:to|last|yesterday|today))"
DEATH = re.compile(rf"\b{_CLOSE}\b.*\b{_GONE}\b|\b{_GONE}\b.*\b{_CLOSE}\b", re.I | re.S)
THING = re.compile(r"\b(?:сервер\w*|телефон\w*|комп\w*|ноут\w*|батаре\w*|аккум\w*|диск\w*|процесс\w*|видеокарт\w*|ламп\w*|движ\w*|интернет\w*|вайфай\w*|наушник\w*|машин\w*|принтер\w*|микрофон\w*|ssd|босс\w*|моб\w*|гоблин\w*|персонаж\w*|игр[аеуы]\w*|фильм\w*|сериал\w*|книг\w*|мульт\w*|аниме|от (?:смеха|скуки|зависти|умиления|стыда)|со (?:смеху|стыда)|server|phone|laptop|battery|drive|disk|printer|boss|game|movie|film|series|book|laughing|boredom|cuteness)\b", re.I)
FEELS = re.compile(r"\b(?:мне|у меня на душе)\b(?! не\b)(?:(?!\b(?:не|ни|уже не|совсем не)\b)[^.!?,]){0,25}\b(?:грустно|тяжело|одиноко|больно|страшно|плохо|паршиво|хреново|хуёво|хуево|тоскливо|невыносимо|херово|жутко)\b(?! (?:интересно|красиво|весело|смешно|рад\w*|нрав\w+|хоч\w+|любопытно|видно|слышно|понятно))"
                   r"|(?<!не )\bя\b (?:(?!не\b)\w+ ){0,2}(?:плачу|рыдаю|болею|в отчаянии|в панике|в депрессии|боюсь(?!,? (?:что|ошиб|опозда|соврать)))\b|\b(?:она|он|жена|муж|девушка|парень|друг) (?:\w+ )?(?:меня )?(?:бросил\w?|предал\w?|избил\w?|ударил\w?)(?: меня)?\b(?=.*\b(?:меня|мне)\b|\W*$)|\bменя (?:\w+ )?(?:бросил\w?|предал\w?|избил\w?|уволил\w?|травят|бьют)\b"
                   r"|\bменя (?:\w+ )?(?:тряс[её]т|колотит)\b|\bу меня (?:\w+ )?(?:беда|горе|паника|истерика)\b|\b(?:мне|так) (?:\w+ )?(?:обидно|сыкотно|стр[её]мно)\b|\bникто меня не (?:пойм[её]т|понимает|любит)\b|\bno ?body (?:understands|loves) me\b|\b(?:мы )?(?:расстались|развелись|разводимся)\b|\bразвожусь\b|\bпаническ\w+ атак\w*|\b(?:у меня|у мамы|у папы|у брата|у сестры|у друга|у жены|у мужа)\b[^.!?]{0,20}\b(?:рак|инсульт|инфаркт|диагноз|депресси\w+|горе|беда)\b|\bв (?:больниц\w+|реанимаци\w+)\b|\b(?:сильно|очень|ужасно|жутко) болит\b"
                   r"|\b(?:i'?m|i am|i feel|feeling)(?: (?:so|very|really|just|quite|a bit|pretty))* (?:sad|lonely|scared|afraid|terrified|in pain|depressed|heartbroken|miserable|hopeless|grieving|crying|hurting|anxious)\b(?! (?:that|to say|not|i))|\b(?:she|he|they) (?:left|dumped|hit|beat|betrayed) me\b|\bwe (?:broke up|got divorced|are divorcing)\b|\bi (?:got|was|have been) (?:fired|dumped|beaten)\b|\bpanic attack|\bin (?:the )?(?:hospital|intensive care)\b|\bit hurts (?:so much|a lot|badly)\b|\b(?:have|has|got) (?:cancer|a stroke)\b", re.I | re.S)
LAUGH = re.compile(r"(?:а?ха){2,}|(?:хи){2,}|\bлол\b|\bкек\b|\bржу\b|\bшу(?:чу|тка|тил\w?)\b|\)\)\)|:D|[xX]D|[:=]3|😂|🤣|\bl(?:ol|mao)\b|\b(?:ha){2,}|\b(?:just )?kidding\b", re.I)
BETTER = re.compile(r"\b(?:мне |уже |теперь )+(?:намного |гораздо |немного |чуть )?(?:лучше|легче|полегчало)\b|\bполегчало\b|\bвс[её] (?:хорошо|в порядке|нормально|прошло)\b|\bдавай о (?:другом|ч[её]м-нибудь другом|хорошем)\b|\b(?:развесели|рассмеши|подбодри) меня\b|\b(?:i'?m|i feel|feeling) (?:much |a bit |a little )?(?:better|fine|okay|ok)\b|\blet'?s talk about something else\b|\bcheer me up\b", re.I)
WISH = re.compile(r"\bмяу\w*|\bмяук\w*|\bпик(?:ни)?\b|\bчирик\w*|\bme+ow\b|\bmew\b|\bsqueak\b", re.I)  # who meows wants one back

SOUND = r"(?:мя+у+|мяв|мур+|мр+|пи+к|чирик|гав|ня|фыр+|уру|me+ow|mew|pur+|squeak|chirp|woof|nya)"
HINT = {"ru": "человеку сейчас плохо: говори просто и тепло, без своих словечек, смайлов, звериных звуков и шуток", "en": "this person is having a hard time: speak simply and warmly, with none of your catchwords, faces, animal sounds or jokes"}
ALONE = {"ru": "Я рядом.", "en": "I am here."}  # if nothing else is left


def sad(text):
    """Whether these words speak of somebody's own grief, pain or fear."""
    if LAUGH.search(text):
        return False
    for s in re.split(r"(?<=[.!?\n])\s+", text):
        if FEELS.search(s) or DEATH.search(s) and not THING.search(s) and not re.search(r"\?\s*$", s):
            return True
    return False


class Tender:
    def __init__(self):
        self.of = {}  # {whose: [since when, messages without a sad word, whether it was about a life]}

    def hears(self, key, text, heavy=False, now=None, grave=False):
        """A message of this person. heavy: care.py takes it seriously; grave: it is about their life, and then a laugh ends nothing. Returns whether to be gentle in the answer."""
        now = now or time.time()
        if heavy or sad(text):
            self.of[key] = [now, 0, grave or bool((x := self.of.get(key)) and x[2])]
            return True
        if not (x := self.of.get(key)):
            return False
        x[1] += 1
        if now - x[0] > LASTS or x[1] > MORE or WISH.search(text) or not x[2] and (LAUGH.search(text) or BETTER.search(text)):
            del self.of[key]
            return False
        return True

    def now(self, now=None):
        """Whether anybody was sad a short while ago: then she does nothing silly by herself."""
        return any((now or time.time()) - at <= LASTS for at, *_ in self.of.values())


class Plainly:
    """Takes the meows and catchwords out of an answer while it is being written, sentence by sentence. Inside a sentence they stay: «твой кот говорил мяу»."""

    def __init__(self, on, own=(), lang="ru"):
        """own: the catchwords, as they stand in the list."""
        self.on, self.held, self.said, self.took, self.lang = on, "", False, False, lang
        bare = [r"\W+".join(map(re.escape, re.findall(r"\w+", p))) for p in own]
        words = "|".join([SOUND, *sorted(filter(None, bare), key=len, reverse=True)])
        self.whole = re.compile(rf"\W*(?:{words})(?:\W+(?:{words}))*\W*", re.I)
        self.first = re.compile(rf"(\s*)(?:{words})(?:[\s,-]+(?:{words}))*\s*[,—–-]+\s*(\w)", re.I)

    def feed(self, piece, final=False):
        if not self.on:
            return piece
        self.held += piece
        parts = re.split(r"(?<=[.!?…\n])(?=\s)|(?<=\n)", self.held)
        self.held = "" if final else parts.pop()
        out = ""
        for s in parts:
            if s.strip() and self.whole.fullmatch(s):
                self.took = True
                continue
            s = self.first.sub(lambda m: m[1] + m[2].upper(), s, count=1) if self.first.match(s) else s
            out += s if self.said or out else s.lstrip()
        self.said = self.said or bool(re.search(r"\w", out))
        if final and self.took and not self.said:
            out = ALONE["en" if self.lang == "en" else "ru"]
        return out
