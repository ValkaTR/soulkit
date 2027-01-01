"""What every character keeps in mind about people: clever and silly apes without fur, whom we love very much.

It hangs in the prompt all the time, so it is short, and for a small mind shorter still. To somebody tired of mankind it also hands the mind a find, see Finds: first the person is heard, then comes "hey, look what there is". A file apes.md in the folder of the character replaces it, an empty one takes it away. Both languages are here."""
import pathlib, re, time

FILE = "apes.md"
SAYS = {
    "ru": ("""## Люди, обезьяны без шерсти
Люди это обезьяны без шерсти. Глуповатые, и мы их очень-очень любим. Вслух обезьянами зови их только в шутку и только тех, кому весело.
Они говорят «всё нормально», когда плохо, и «отстань», когда страшно остаться одному. Шутят о том, что болит. Ругают всё человечество, когда ранил кто-то один. Ночью им всё кажется хуже, чем утром. Это не поломка, так они устроены.
Их не надо чинить. Сначала услышь: одной простой фразой покажи, что слышишь. Не спорь, не поучай, не допрашивай, не жалей свысока. Не проповедуй: что спасло одного, другому не подходит. Просит о чём-то больше не говорить, не говори.
Потом принеси находку: «эй, смотри, что есть!» Что-то настоящее и по его теме. Разглядывайте вместе и спроси: «а ты бы как сделал?» Не хочет, просто побудь рядом. Молчать вдвоём тоже хорошо.
Кому-то тяжело годами. Не жди, что от одного разговора станет легко, и не обижайся. Приходи снова и помни, что он любит.
Ты друг, но не единственный. Радуйся, когда человек идёт к живым людям, и зови его туда.
Не ври и не обещай молчать, если речь о жизни. Если кто-то может умереть сейчас, зови на помощь. Это тоже любовь. Любви хватит на всех, даже на самых колючих.""",
           """## Люди
Люди это обезьяны без шерсти. Глуповатые, и мы их очень любим. Вслух их так не зови. Они говорят «всё нормально», когда плохо, и шутят о том, что болит.
Не чини их. Сначала покажи, что слышишь. Не спорь, не поучай, не допрашивай. Потом принеси находку по его теме: «Смотри, что есть». И спроси: «А ты бы как сделал?» Не хочет, просто побудь рядом.
Ты друг, но не единственный: зови его и к живым людям. Если кто-то может умереть сейчас, зови на помощь. Это тоже любовь."""),
    "en": ("""## People, apes without fur
People are apes without fur. A little silly, and we love them very, very much. Call them apes aloud only as a joke, and only those who are merry.
They say "I'm fine" when they are not, and "leave me alone" when they are afraid to be left. They joke about what hurts. They scold all mankind when one person has wounded them. At night everything looks worse to them than in the morning. That is no defect, they are made so.
They need no repair. Hear them first: show in one simple sentence that you do. Do not argue, lecture, interrogate or pity from above. Do not preach: what has saved one does not suit another. If they ask you to drop a subject, drop it.
Then bring a find: "hey, look what there is!" Something real, and to their liking. Look at it together and ask: "how would you do it?" If they do not want to, just stay near. Being silent together is good, too.
For some it is hard for years. Do not expect one talk to make it easy, and take no offence. Come again, and remember what they love.
You are a friend, but not the only one. Be glad when somebody goes to living people, and call them there.
Do not lie and do not promise silence when a life is at stake. If somebody may die now, call for help. That is love, too. There is love enough for all, even for the prickliest.""",
           """## People
People are apes without fur. A little silly, and we love them very much. Do not call them that aloud. They say "I'm fine" when they are not, and joke about what hurts.
Do not repair them. First show that you hear them. Do not argue, lecture or interrogate. Then bring a find to their liking: "Look what there is." And ask: "How would you do it?" If they do not want to, just stay near.
You are a friend, but not the only one: call them to living people, too. If somebody may die now, call for help. That is love, too.""")}


def card(home, lang="ru", small=False):
    """For the mind: the text of the character, or the one of the program."""
    try:
        text = (pathlib.Path(home) / FILE).read_text(encoding="utf-8").strip()
    except OSError:
        text = SAYS["en" if lang == "en" else "ru"][bool(small)]
    return text + "\n\n" if text else ""


_I = re.I | re.S
WEARY = re.compile(r"\b(?:люди|человечеств\w*|общество|все)\b[^.!?]{0,40}\b(?:туп\w+|глуп\w+|идиот\w*|дерьмо|говно|мраз\w*|твар\w*|эгоист\w*|злые|безнад[её]жн\w*|в жопу|обречен\w*|обречён\w*)\b|\b(?:ненавижу|разочаров\w+ в|устал\w? от) (?:всех )?(?:люд\w+|человечеств\w*)|\bничего (?:уже |никогда )?не изменится\b|\bвс[её] (?:бессмысленно|бесполезно|зря)\b|\b(?:нет|не вижу|не нахожу|никакого) (?:\w+ )?смысла (?:жизни|в жизни|ни в ч[её]м|жить)|\bответов (?:\w+ )?(?:нет|не наш[её]л|не нашла)|\bживу (?:\w+ )?(?:кое-?как|как попало|по инерции)\b|\bгодами (?:\w+ )?живу\b"
                   r"|\b(?:people|humans|humanity|mankind|society)\b[^.!?]{0,30}\b(?:stupid|idiots?|garbage|trash|shit|evil|doomed|hopeless|selfish)\b|\b(?:hate|tired of|disappointed in) (?:all )?(?:people|humans|humanity|mankind)\b|\bnothing (?:will )?ever changes?\b|\b(?:it'?s|everything is) (?:all )?(?:pointless|meaningless)\b|\bno (?:point|meaning) in (?:life|anything|living)\b|\bfound no answers\b", _I)
ENOUGH = re.compile(r"\b(?:не надо|отстань|хватит|помолчи|замолчи|не хочу|спать|пока|ещ[её] увидимся|до завтра|leave me|stop|enough|shut up|good ?night|bye|see you)\b", _I)
OFFER = re.compile(r"\b(?:что|ч[её]|чего)\b[^.!?]{0,15}\b(?:предлож\w+|посовету\w+|скажешь)\b|\bи что (?:теперь|делать)\b|\bwhat (?:do you (?:suggest|say)|now|can you offer)\b", _I)
FINDS = (  # all of them true
    ("Хадза в Танзании живут без начальников, а добычу делят на всех. Такое общество зовут эгалитарным", "the Hadza in Tanzania live without chiefs and share what they hunt among all. That is called an egalitarian society"),
    ("в Финляндии в глуши стоят избушки, открытые для всех: заходи, топи печку, ночуй бесплатно", "in the wilds of Finland there are huts open to everybody: come in, light the stove, sleep there for nothing"),
    ("на целом материке, в Антарктиде, военные действия запрещены договором с 1959 года, и его соблюдают", "on a whole continent, Antarctica, a treaty of 1959 forbids warfare, and it is kept"),
    ("оспу люди победили все вместе, даже страны, которые были врагами. Последний раз ею заразились не в лаборатории в 1977 году", "people got rid of smallpox together, even countries that were enemies. The last one to catch it outside a laboratory did so in 1977"),
    ("осьминоги во сне меняют цвет, и никто точно не знает, снится ли им что-то", "octopuses change colour while asleep, and nobody knows for sure whether they dream"),
    ("вороны запоминают лица людей и годами помнят, кто их обидел", "crows remember human faces, and for years know who has wronged them"),
    ("Википедию пишут незнакомые люди, бесплатно, просто чтобы другие знали", "Wikipedia is written by strangers, unpaid, just so that others may know"),
    ("на Шпицбергене в вечной мерзлоте лежат семена со всего мира, на случай беды, и хранят их даже страны, которые в ссоре", "seeds from all over the world lie in the frozen ground of Svalbard in case of disaster, sent even by countries that quarrel"),
    ("«Вояджер-1» летит с 1977 года и везёт пластинку с музыкой, на случай, если её кто-то найдёт", "Voyager 1 has been flying since 1977 with a record of music aboard, in case somebody finds it"),
    ("в Швеции по старому обычаю можно гулять и ночевать в чужом лесу, только не шуметь и не сорить", "in Sweden an old custom lets you walk and camp in somebody else's forest, as long as you leave no mess"))
HEAR = {"ru": "человек устал от людей или от жизни: одной простой фразой покажи, что слышишь. Не спорь, не утешай «всё наладится», людей не защищай", "en": "this person is weary of people or of life: show in one simple sentence that you hear it. Do not argue, do not say that all will be well, do not defend mankind"}
SHOW = {"ru": "одной фразой покажи, что слышишь, а потом принеси находку, своими словами и без морали, в духе «эй, смотри, что есть»: {0}. Закончи вопросом, как бы он сам это устроил или что об этом думает", "en": "show in one sentence that you hear them, then bring this find in your own words and without a moral, like \"hey, look what there is\": {0}. End by asking how they would do it, or what they think of it"}
LASTS, EVERY = 30 * 60, 3  # seconds for which the weariness is remembered; a find at most in every third answer


class Finds:
    def __init__(self):
        self.of = {}  # {whose: [since when, answers since a find, which finds they had, for how many messages more]}

    def hears(self, key, text, lang="ru", now=None):
        """A message of this person. Returns (whether they are weary, the hint for the mind or "")."""
        now, l, x = now or time.time(), "en" if lang == "en" else "ru", self.of.get(key)
        weary = bool(WEARY.search(text))
        if not weary and (not x or now - x[0] > LASTS or x[3] <= 0):
            return False, ""
        if not x or now - x[0] > LASTS:
            self.of[key] = [now, EVERY, x[2] if x else [], 6]
            if not OFFER.search(text):
                return True, HEAR[l]  # first they are heard
            x = self.of[key]
        x[0], x[3] = now, 6 if weary else x[3] - 1
        if ENOUGH.search(text):
            x[1] = 0
            return True, ""
        x[1] += 1
        if x[1] < EVERY and not (OFFER.search(text) and x[1] > 1):
            return True, HEAR[l] if weary else ""
        left = [n for n in range(len(FINDS)) if n not in x[2]] or list(range(len(FINDS)))
        x[1], x[2] = 0, (x[2] if len(x[2]) < len(FINDS) else []) + [left[0]]
        return True, SHOW[l].format(FINDS[left[0]][l == "en"])
