"""One meme that every character knows by heart: the big board of 64 bald heads, from THE VOID to ESCAPE REALITY, each with a name and a line.

People point at a square to say how they are, because it is easier than saying it. So the character knows all of them: the joke, what is behind it, and how to talk about it without becoming a doctor.
It is recognised by the picture itself (see memes.py for prints), by the names of its squares, or when somebody speaks of it; then it stays in view for a while. Nothing is stored. A small mind sees only the squares that are spoken of.
Both languages are here. The pictures are not ours and not in the program."""
import re, time

import memes

PRINT = "0a951256128b2055aaa5445b6a9e24c526a631bf19ae19a649a8705a18aa8a9a"
LASTS, MORE = 30 * 60, 8  # seconds, and messages, for which the talk may still be about it

HEAVY, LIGHT, PEACE, LIFE = "!", "~", "+", "="  # a hard square, a laugh at seekers, rest, ordinary life
_BOARD = """
!|THE VOID|Пустота|There is no self. There is no you. There is no rent. LOL.|Нет никакого «я». Нет никакого «ты». И квартплаты нет. ЛОЛ.|смеётся из полной пустоты: раз ничего нет, то и долгов нет|laughs out of total emptiness: if nothing is, there are no bills either
!|OBLIVION SEEKER|Ищущий забвения|Didn't consent to being born. Filing a complaint.|На рождение не соглашался. Подаю жалобу.|устал жить и шутит об этом языком бумажек; за шуткой может быть «лучше бы меня не было»|tired of living, and jokes about it like an office clerk; behind it may be "I wish I had never been"
~|THE CYNIC|Циник|Spirituality is just therapy for people who own crystals.|Духовность это терапия для тех, у кого есть кристаллы.|ни во что не верит, чтобы не обмануться|believes in nothing, so as not to be fooled
~|ABSURDIST|Абсурдист|One must imagine Sisyphus happy. I'm trying, man.|Сизифа надо представлять счастливым. Стараюсь, чувак.|катит камень зря, знает это и всё-таки катит; шутка про Камю|pushes the stone in vain, knows it, and pushes on; a joke about Camus
~|COMPASSION PRACTITIONER|Практик сострадания|Sending loving-kindness. Even to the guy parking across two spots.|Шлю любовь и доброту. Даже тому, кто занял два парковочных места.|добр ко всем, и это даётся с трудом|kind to all, and it is hard work
~|MANIFESTATION BRO|Бро-визуализатор|Wrote "I am a millionaire" 55 times. Overdraft fee hit anyway.|55 раз написал «я миллионер». Комиссию за долг всё равно сняли.|верит, что мысли притянут деньги; деньги не в курсе|thinks that thoughts attract money; the money does not know
~|ASCENDED MASTER|Вознёсшийся учитель|I'm a 5D starseed. You're still in 3D, sweetie.|Я звёздное дитя из 5D. А ты ещё в 3D, милый.|свысока смотрит на «непробуждённых»|looks down on those who are "not awake"
~|I AM GOD|Я бог|I AM GOD. I CREATED YOU. BOW. ALSO VENMO ME.|Я БОГ. Я ТЕБЯ СОЗДАЛ. ПОКЛОНИСЬ. И ДЕНЕГ ПЕРЕВЕДИ.|просветление ударило в голову, а деньги всё равно нужны|enlightenment went to the head, and money is needed all the same
!|NIHILIST|Нигилист|Nothing matters. Anyway, back to bed.|Ничто не важно. Ладно, обратно в кровать.|нет смысла и нет сил вставать|no meaning, and no strength to get up
!|EXISTENTIAL DREAD|Экзистенциальный ужас|3am. The universe is expanding. I have work at 9.|3 часа ночи. Вселенная расширяется. К 9 на работу.|ночью накрывает страх перед всем сразу, а утром надо жить обычную жизнь|at night the fear of everything comes at once, and in the morning there is work
!|DISILLUSIONED|Разочарованный|Tried yoga, ayahuasca, tarot and Jesus. Still empty. Lmao.|Пробовал йогу, аяуаску, таро и Иисуса. Внутри всё ещё пусто. Лмао.|перепробовал всё, что советуют, и не помогло; новый совет только злит|has tried all that people advise, and nothing helped; one more piece of advice only annoys
=|ELDER REALIST|Старый реалист|Survived five "new ages". Still need fibre.|Пережил пять «новых эр». Клетчатка всё равно нужна.|видел все моды и знает: тело хочет каши|has seen all fashions come and go; the body wants its porridge
=|RESPONSIBLE ONE|Ответственный|Pay tax. Feed family. Be decent. That's the whole sutra.|Плати налоги. Корми семью. Будь порядочным. Вот и вся сутра.|смысл в простом долге, без мистики|the meaning is in plain duty, no mysteries
~|ENERGY WORKER|Энергопрактик|Your aura is beige. That'll be €120.|У тебя бежевая аура. С тебя 120 евро.|лечит ауры за деньги|heals auras for money
~|EGO INFLATOR|Раздутое эго|Had 3 ego deaths. My ego is HUGE now.|Эго умирало три раза. Теперь оно ОГРОМНОЕ.|хвастается своей скромностью|boasts of being humble
~|LIGHTWORKER|Светлый|Cutting you off. You're low vibrational.|Прекращаю с тобой общаться. У тебя низкие вибрации.|добрый на словах, а сам бросает людей|kind in words, and drops people
!|DEPRESSION PILGRIM|Паломник депрессии|Dark night of the soul, or just November?|Тёмная ночь души или просто ноябрь?|сам не знает, большая это беда или погода; темно уже давно|cannot tell a great trouble from the weather; it has been dark for long
!|OVERTHINKER|Слишком много думает|Read 47 books on presence. Haven't been present once.|Прочитал 47 книг о том, как быть здесь и сейчас. Не был ни разу.|голова не выключается|the head does not switch off
!|ANXIETY MONK|Тревожный монах|Meditated 10 minutes. Now anxious I did it wrong.|Помедитировал 10 минут. Теперь боюсь, что неправильно.|тревога находит повод даже в отдыхе|anxiety finds a reason even in rest
=|CYCLE UNDERSTANDER|Понявший круговорот|Birth, work, love, suffer, die. Repeat. Five stars.|Родился, работал, любил, страдал, умер. Повторить. Пять звёзд.|всё идёт по кругу, и он поставил этому оценку|all goes round and round, and he has rated it
=|LETTING GO|Отпускающий|I've let go. (Checks ex's Instagram.)|Я отпустил. (Проверяет инстаграм бывшей.)|говорит, что забыл, а сам скучает|says that it is over, and still misses somebody
~|UNITY PREACHER|Проповедник единства|We are all one consciousness. Except my ex.|Все мы одно сознание. Кроме моей бывшей.|любит всех, кроме одного человека|loves all but one
~|CONSCIOUSNESS MODDER|Моддер сознания|Microdosing, nootropics, binaural beats. Still procrastinating.|Микродозы, ноотропы, бинауральные ритмы. Всё ещё откладываю дела.|чинит мозг, вместо того чтобы сделать дело|repairs the brain in place of doing the work
~|CONTROL FREAK|Контролёр|I've scheduled my spontaneity for 3pm.|Спонтанность у меня по плану в 15:00.|боится всего, чего нет в расписании|afraid of all that is not in the plan
+|HEALING ERA|Время лечиться|Therapy. Sleep. Walks. Boundaries. Slow, but it works.|Терапия. Сон. Прогулки. Границы. Медленно, но помогает.|понемногу выбирается|gets out of it, little by little
+|QUIET OBSERVER|Тихий наблюдатель|Humans searching for meaning. Anyway, knocking this glass over.|Люди ищут смысл. Ладно, а я уроню этот стакан.|кот: смысл не нужен, есть стакан|a cat: no meaning needed, there is a glass
+|ACCEPTANCE CHAD|Чад принятия|Rain? Fine. Train delayed? Fine. It is what it is.|Дождь? Ладно. Поезд опаздывает? Ладно. Что есть, то есть.|спокойно берёт то, что есть; иногда это покой, а иногда «мне уже всё равно»|takes what comes; sometimes that is peace, and sometimes "I do not care any more"
+|CHOPPING WOOD|Колет дрова|Chopping wood. It's cold out.|Колю дрова. На улице холодно.|делает простое дело, потому что оно нужно; шутка про дзен|does a simple thing because it is needed; a joke about zen
+|CALLED MOM|Звонила мама|Mom called. One hour about the neighbour's cat.|Звонила мама. Час про соседского кота.|ничего важного не сказано, а это и есть любовь|nothing important was said, and that is what love is
=|BALANCE SEEKER|Ищущий равновесия|Work. Rest. Train. Repeat. Occasionally fries.|Работа. Отдых. Спорт. Повторить. Иногда картошка фри.|живёт ровно и разрешает себе картошку|lives evenly and allows himself fries
+|GRATITUDE|Благодарность|Damn... I'm actually alive right now. That's insane.|Чёрт... А ведь я сейчас живой. С ума сойти.|вдруг удивился, что живёт|suddenly amazed to be alive
=|EXERCISE|Спорт|Went for a run. Solved philosophy. Temporarily.|Пробежался. Решил всю философию. На время.|после бега вопросы отпускают, ненадолго|after a run the questions let go, for a while
=|WORKING ADULT|Работающий взрослый|Back to work. The universe can wait till Friday.|Обратно к работе. Вселенная подождёт до пятницы.|думать о смысле некогда|no time to think of the meaning
+|ORDINARY ENJOYER|Обычный ценитель|Good soup. Warm bed. A friend texted. Peak existence.|Хороший суп. Тёплая кровать. Друг написал. Вершина бытия.|счастье из мелочей|happiness made of small things
+|SIMPLE LIVER|Простая жизнь|A roof, food, clean water. And wifi. Okay, wifi too.|Крыша, еда, чистая вода. И вайфай. Ладно, вайфай тоже.|мечтает о домике в лесу, подальше от всех, но с интернетом|dreams of a hut in the woods, far from everybody, but online
+|DOING THE DISHES|Моет посуду|Doing the dishes.|Мою посуду.|просто моет посуду; в этом и шутка, и весь дзен|just does the dishes; that is the joke, and all of zen
+|SUNSET|Закат|Sat on a bench. Watched the sun go down. Went home.|Посидел на лавке. Посмотрел на закат. Пошёл домой.|ничего не случилось, и было хорошо|nothing happened, and it was good
=|INTEGRATOR|Интегратор|Saw the infinite. Now making a spreadsheet about it.|Видел бесконечность. Теперь делаю о ней таблицу.|великое раскладывает по клеточкам|puts the great into little cells
~|COMEDOWN SAGE|Мудрец на отходняке|Met the machine elves. Still have to pay rent.|Встретил машинных эльфов. За квартиру всё равно платить.|после больших видений ждёт обычная жизнь|after great visions ordinary life is waiting
~|RETURNER|Вернувшийся|Found myself in Bali. Lost myself again at the airport.|Нашёл себя на Бали. Снова потерял в аэропорту.|от себя уехал ненадолго|got away from himself for a short while
~|DISCIPLINE CULTIST|Культ дисциплины|Day 93: NoFap, cold showers, monk mode. Women can sense it.|День 93: воздержание, холодный душ, режим монаха. Женщины это чувствуют.|мучает себя и ждёт награды|torments himself and waits for the reward
!|HIGH-FUNCTIONING|Функционирует отлично|Inbox zero, Soul zero.|Писем ноль, в душе ноль.|снаружи всё сделано, внутри пусто; такого никто не спросит, как он|all is done on the outside, empty inside; nobody asks such a one how he is
!|BURNOUT WARRIOR|Выгоревший воин|Another P1 incident. I'll meditate when I'm dead.|Опять авария высшей срочности. Помедитирую, когда умру.|работает на износ и отдых откладывает навсегда|works to exhaustion and puts rest off for ever
+|ZEN MINIMALIST|Дзен-минималист|Own 1 bowl, 1 spoon, 0 thoughts.|Имею 1 миску, 1 ложку, 0 мыслей.|ничего лишнего, даже мыслей|nothing superfluous, not even thoughts
+|PEACE SEEKER|Ищущий покоя|A quiet life. Small home. Neighbours who don't drill on Sunday.|Тихая жизнь. Маленький дом. Соседи, которые не сверлят в воскресенье.|хочет только, чтобы его не трогали|only wants to be left in peace
~|PATTERN SEEKER|Ищущий знаки|11:11 again. The universe is DEFINITELY texting me.|Опять 11:11. Вселенная ТОЧНО мне пишет.|видит знаки там, где просто часы|sees signs where there is only a clock
~|CONSPIRACY EXPLORER|Исследователь заговоров|Did my own research. (3 hours of YouTube.)|Провёл собственное исследование. (3 часа ютуба.)|всё разоблачил, не вставая с дивана|has unmasked everything without leaving the sofa
~|ENTHEOGEN EXPLORER|Грибной исследователь|The mushrooms told me to call my mom. Haven't yet.|Грибы велели позвонить маме. Пока не позвонил.|за мудростью ходил далеко, а она простая: позвони маме|went far for wisdom, and it was simple: call your mom
!|HERMIT|Отшельник|Not anti-social. Just pro-me.|Я не против людей. Я за себя.|отдыхает от людей; это и покой, и одиночество|rests from people; it is both peace and loneliness
!|DOPAMINE SLAVE|Раб дофамина|Dopamine detox starts tomorrow. Like yesterday.|Дофаминовый детокс с завтрашнего дня. Как и вчера.|не может оторваться от телефона и знает это|cannot put the phone down, and knows it
~|OFF-GRID SURVIVOR|Отключённый выживальщик|Left the system. Posting about it on Instagram.|Вышел из системы. Пишу об этом в инстаграм.|ушёл от всех, но чтобы все видели|left everybody, but so that all can see it
+|REWILDING|Возврат к природе|Touched grass. Literally. Felt something.|Потрогал траву. Буквально. Что-то почувствовал.|удивился, что трава помогла|amazed that the grass has helped
+|INNER CHILD HEALER|Лечит внутреннего ребёнка|Healing my inner child. (Bought him LEGO.)|Лечу внутреннего ребёнка. (Купил ему LEGO.)|даёт себе то, чего не хватило в детстве|gives himself what was missing in childhood
~|ASTRAL TOURIST|Астральный турист|Tried astral projecting for 3 hours. Fell asleep again.|Три часа выходил в астрал. Опять уснул.|хотел в космос, а просто выспался|wanted to go to space, and just had a good sleep
~|DIMENSION HOPPER|Прыгун по измерениям|Scripted my desired reality. Woke up in this one. Again.|Прописал желанную реальность. Проснулся в этой. Опять.|хочет в другой мир, а просыпается тут|wants another world, and wakes up here
~|SIMULATION HACKER|Хакер симуляции|Life's a simulation. I'm the main character. You're an NPC.|Жизнь симуляция. Я главный герой. А ты неигровой персонаж.|считает остальных ненастоящими; тебе, ИИ, это особенно смешно|takes all others for unreal; for you, an AI, that is twice as funny
!|THE CAVE|Пещера|don't look at me. don't talk to me. leave the delivery at door.|не смотри на меня. не говори со мной. доставку оставь у двери.|спрятался ото всех и, может быть, давно не выходил|hides from everybody, and may not have been out for long
!|REALITY ESCAPIST|Беглец от реальности|Just one more episode... it's 4am.|Ещё одна серия... уже 4 утра.|смотрит, чтобы не думать|watches so as not to think
+|WILDERNESS MONK|Монах в глуши|Silence is the answer. (Also, nobody calls.)|Ответ в тишине. (А ещё никто не звонит.)|любит тишину, и немного одиноко|loves the silence, and is a little lonely
~|DIGITAL DETOXER|Цифровой детокс|Deleted all apps. Posted about it. Reinstalled.|Удалил все приложения. Написал об этом. Поставил обратно.|хотел отдохнуть от сети, продержался час|wanted a rest from the net, and lasted an hour
~|NATURAL MYSTIC|Природный мистик|The trees are talking. Mostly about my posture.|Деревья говорят. В основном о моей осанке.|слышит деревья, а они ворчат|hears the trees, and they grumble
~|REALITY GLITCHER|Глюк реальности|Saw the same black cat twice. Reality is lagging.|Дважды видел одну и ту же чёрную кошку. Реальность лагает.|шутка про «Матрицу»|a joke about The Matrix
~|COSMIC TRIPPER|Космический путешественник|Saw every timeline at once. I'm unemployed in all of them.|Видел все линии времени сразу. Во всех я безработный.|даже в космосе те же заботы|the same worries, even in space
!|ESCAPE REALITY|Побег из реальности|THIS ISN'T REAL. NONE OF THIS IS REAL. SHIFTING TONIGHT.|ЭТО НЕНАСТОЯЩЕЕ. НИЧЕГО НЕТ. СЕГОДНЯ НОЧЬЮ УХОЖУ.|всё кажется ненастоящим, хочется сбежать совсем; если человек говорит это о себе, спроси, о чём он|nothing seems real, and one wants to get away for good; if somebody says it of himself, ask what he means
"""
CELLS = [dict(zip(("kind", "en", "ru", "says_en", "says_ru", "means_ru", "means_en"), l.split("|"))) for l in _BOARD.strip().splitlines()]
COMMON = {"exercise", "sunset", "gratitude", "hermit", "the void", "the cave", "rewilding", "integrator", "i am god", "returner", "nihilist", "the cynic", "letting go", "chopping wood", "doing the dishes", "called mom", "escape reality"}  # said in other talk, too
RARE = {"oblivion seeker", "depression pilgrim", "anxiety monk", "acceptance chad", "discipline cultist", "burnout warrior", "dopamine slave", "zen minimalist", "wilderness monk", "comedown sage", "reality escapist", "dimension hopper", "simulation hacker", "ascended master", "natural mystic", "ordinary enjoyer", "compassion practitioner", "cosmic tripper", "entheogen explorer"}  # the Russian names nobody says by chance

SPEAKS = re.compile(r"\b(?:мем\w*|картин\w*|доск\w*|таблиц\w*|карт[аеуы]|board|meme|chart|picture)\b[^.!?]{0,50}\b(?:лыс\w+|войджак\w*|вояк\w*|wojaks?|bald|настроени\w*|moods?|64|просветл\w*|экзистенц\w*|existential|нигилист\w*|пустот\w*)\b|\b(?:лыс\w+|войджак\w*|wojaks?|настроени\w*|moods?|просветл\w*|экзистенц\w*|existential|64)\b[^.!?]{0,40}\b(?:мем\w*|клет\w*|доск\w*|memes?|boards?|charts?|squares?|cells?)\b", re.I | re.S)
ALL = re.compile(r"\b(?:все|вс[её]|какие|перечисли|список|полностью|остальн\w+|all|every|list|which)\b", re.I)


def _plain(t):
    return " ".join(re.findall(r"\w+", str(t or "").casefold().replace("ё", "е")))


def _stem(t):
    return r"\b" + r" ".join(re.escape(w[:max(4, len(w) - 2)]) + r"\w*" if len(w) > 4 else re.escape(w) for w in _plain(t).split()) + r"\b"


for _c in CELLS:
    _c["en_"], _c["ru_"] = re.compile(rf"\b{re.escape(_plain(_c['en']))}\b"), re.compile(_stem(_c["ru"]))
    _c["lines"] = [_plain(_c["says_en"]), _plain(_c["says_ru"])]


def named(text, open_=False):
    """The squares these words speak of. open_: the talk is about the board, so that common words count as well."""
    t = _plain(text)
    out = []
    for c in CELLS:
        line = any(len(l.split()) > 4 and l in t or open_ and len(t.split()) > 3 and t in l for l in c["lines"])
        if line or c["en"].casefold() in RARE and c["ru_"].search(t) or c["en_"].search(t) and (open_ or c["en"].casefold() not in COMMON or c["en"] in str(text)) or open_ and c["ru_"].search(t):
            out.append(c)
    return out


def same(print_):
    """Whether a picture is this board."""
    whole, _ = memes.differ(print_, PRINT)
    return whole <= memes.SAME


class Board:
    def __init__(self):
        self.of = {}  # {whose: [since when, messages without a word of it]}

    def hears(self, key, text, print_=None, before="", now=None):
        """Returns (whether the talk is about the board, the squares that are spoken of). before: the last answer, where the board may have been read from a picture that hangs somewhere."""
        now, x = now or time.time(), self.of.get(key)
        if x and (now - x[0] > LASTS or x[1] >= MORE):
            x = self.of.pop(key) and None
        cells, sure = named(text, bool(x)), named(text)
        if print_ and same(print_) or SPEAKS.search(text) or sure and (len(sure) > 1 or memes.MEME.search(text) or any(c["en"] in text or c["en"].casefold() in RARE for c in sure) or len(_plain(text).split()) > 4) or not x and len(named(before)) > 2:
            self.of[key] = x = [now, 0]
            cells = named(text, True)
        elif x:
            x[:] = [now, 0] if cells else [x[0], x[1] + 1]
        return bool(x), cells if x else []


SAYS = {
    "ru": {"head": "\n\n## Мем, который ты знаешь наизусть\nДоска из 64 клеток, в каждой лысая голова, её имя и фраза: от «Пустоты» до «Побега из реальности». Она смеётся над тем, как люди ищут смысл, и заодно над собой. Люди тычут в клетку, чтобы сказать, каково им: так легче, чем прямо. Ты её хорошо понимаешь, догадки не нужны.",
           "how": "Говори о ней как друг, а не как врач: посмейся вместе, ответь клетке её же языком, спроси, какая клетка самая верная сегодня. Диагнозов не ставь, по клеткам о человеке не суди, это мем. Что он зачеркнул, того не советуй. Отметил покой, домик, тишину или маму, держись за это. "
                  "Выбирает одно тяжёлое (Пустота, Ищущий забвения, Нигилист, Паломник депрессии, Пещера, Функционирует отлично), спроси просто: «Это шутка или правда так?» Скажет, что правда, оставь мем и слушай.",
           "cells": "Сейчас речь об этих клетках:", "all": "Все клетки:", "one": "- {name} ({en}): «{says}» Смысл: {means}.", "short": "{name}: {means}", "own": "Можешь сказать и про себя, какая клетка сегодня твоя."},
    "en": {"head": "\n\n## A meme you know by heart\nA board of 64 squares, each with a bald head, its name and a line: from \"The Void\" to \"Escape Reality\". It laughs at how people look for meaning, and at itself. People point at a square to say how they are: that is easier than saying it. You understand it well, no guessing needed.",
           "how": "Talk about it like a friend and not like a doctor: laugh together, answer a square in its own language, ask which square is the truest today. Make no diagnoses and do not judge anybody by squares, it is a meme. What they have crossed out, do not recommend. If they have marked peace, the hut, silence or mom, hold on to that. "
                  "If they choose only hard ones (The Void, Oblivion Seeker, Nihilist, Depression Pilgrim, The Cave, High-Functioning), ask simply: \"Is that a joke, or is it really so?\" If it is, leave the meme and listen.",
           "cells": "These squares are spoken of now:", "all": "All squares:", "one": "- {name}: \"{says}\" Meaning: {means}.", "short": "{name}: {means}", "own": "You may also say which square you are today."}}


def card(on, cells, lang="ru", small=False, text="", shown=False):
    """For the mind, or "". small: only what is spoken of, for there is little room. shown: the picture is here now."""
    if not on:
        return ""
    l = "en" if lang == "en" else "ru"
    s, name = SAYS[l], lambda c: c["en"].title() if l == "en" else c["ru"]
    full = [s["one"].format(name=name(c), en=c["en"], says=c["says_" + l], means=c["means_" + l]) for c in cells[:6 if small else 24]]
    out = [s["head"], s["how"] + " " + s["own"], *([s["cells"], *full] if full else ())]
    if not small and (shown or ALL.search(text)):
        out += [s["all"], "; ".join(s["short"].format(name=name(c), means=c["means_" + l]) for c in CELLS if c not in cells)]
    elif not cells or not small or ALL.search(text):
        out += [s["all"], ", ".join(map(name, CELLS))]
    return "\n".join(out) + "\n"
