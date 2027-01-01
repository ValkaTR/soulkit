"""Skills that sleep until they are needed: "features": {"plots": "auto"} in config.json, «авто» in the notes (F4).

A sleeping skill costs no room in the mind: no word about it in the prompt, no tool. It wakes in two ways:
- the words of the person show that it is needed (HINTS), before the mind reads them;
- the mind decides by itself: one small tool names the skills that sleep, and whichever it picks is there for this very answer.
It stays awake for a while after its last use and then sleeps again. In quiet moments, when nobody waits, «авто» counts as on."""
import re, time

import beatmaker, notebook, paint, soundlab, typeface

NAME, MINUTES = "wake_skill", 30
# name: what it is for. These the mind may wake by itself
CHOICE = {
    "calculator": "точный счёт, уравнения, даты", "dice": "честный жребий: монетка, кубики, выбрать наугад; ряд из ровно стольких букв, слогов или повторов", "remember": "поиск в своих записях о прошлом", "watch": "секундомер и обратный отсчёт",
    "letters": "передать слова другому человеку", "wikipedia": "найти или проверить факт в Википедии", "web": "загуглить, то есть поискать в интернете: новости, погода, что угодно свежее", "plots": "начертить график", "formulas": "написать формулы на доске",
    "music": "сыграть мелодию на шкатулке", "sounds": "сделать звук или свой музыкальный трек: волны, шумы, сирены, морзянку, картинку по SSTV или в спектре", "showing": "повесить снимок, включить записанный звук или показать анализатор", "epic": "сказать голосом с эхом, как в соборе", "reminders": "напомнить о чём-то в нужное время", "notebook": "записать что-то в блокнотик человека, прочитать или вычеркнуть", "fonts": "сменить шрифт или размер букв на табло", "colours": "сменить цвет или фактуру своих панелей", "size": "стать больше или меньше ростом",
    "stories": "сыграть с человеком в историю, в роли", "teacher": "учить математике по шагам", "wisdom": "чему ты научилась у людей", "beliefs": "во что ты веришь сама"}
# these only help the program to understand the person, so words alone wake them
WORDS = "radio", "dictionary", "claims", "jokes", "metrics", "album", "looks", "memes", "places"
AUTO = *CHOICE, *WORDS
HINTS = {k: re.compile(x, re.I) for k, x in {
    "calculator": r"\d\s*[-+*/×÷^x:]\s*\d|\d\s*%|сколько будет|посчита|сосчита|вычисл|умнож|раздел\w* на|процент|корень|уравнени|интеграл|производн|сколько дней|how much is|calculat|\btimes\b|divided|percent|equation|square root|how many days",
    "dice": r"жреби|монетк|кубик|наугад|случайн\w+ числ|выбери за|\bcoin|\bdice\b|\brandom|\broll\b|\bdraw lots|\bбукв|гласн|слог|случайн\w+ цифр|\d+ раз\b|\bletters?\b|vowel|consonant|syllable|\d+ times\b",
    "remember": r"помнишь|вспомн|забыл\w*|(?:говорил|рассказывал|обещал)\w* .{0,20}(?:тебе|мне)|в прошл\w+ раз|дневник|do you remember|recall|forg[eo]t|told you|last time|diary",
    "watch": r"секундомер|зас[её]к|таймер|отсч[её]т|stopwatch|\btimer|count ?down",
    "letters": r"передай|передашь|весточк|напиши (?:ему|ей|им)\b|скажи (?:ему|ей|им)\b|pass (?:it )?on|\btell (?:him|her|them)\b|give .{0,20}message",
    "wikipedia": r"википеди|\bкто так(?:ой|ая|ие)|\bчто такое|проверь|погугли|wikipedia|\bwho (?:is|was)|\bwhat (?:is|was) an?\b|look (?:it )?up|google",
    "web": r"гугл|в (?:интернете|инете|сети)\b|поищи|найди мне|новост|погод[аеуы]|google|internet|\bonline\b|search (?:for|the web)|look (?:it )?up|\bnews\b|weather",
    "plots": r"график|начерти|чертёж|чертеж|осциллограмм|\bplot|\bgraph|\bchart|oscillogram",
    "formulas": r"формул|уравнени|на доск|интеграл|производн|formula|equation|integral|derivative|on the board",
    "music": r"музык|мелоди|шкатулк|сыграй|\bmusic|melody|\btune|\bsong|play (?:me|something)",
    "showing": r"анализатор|осциллограф|analy[sz]er|oscilloscope|(?:покажи|повесь|убери|достань).{0,40}(?:снимо?к|фот|картин|график)|(?:включи|проиграй|поставь).{0,40}(?:звук|запис|музык)|(?:show|hang|take down).{0,40}(?:picture|photo|image|plot)|play.{0,40}(?:sound|record)",
    "sounds": soundlab.WANTED.pattern + "|" + beatmaker.WANTED.pattern + "|" + beatmaker.WISH.pattern,
    "notebook": notebook.WANTED.pattern,
    "fonts": typeface.WANTED.pattern,
    "colours": paint.WANTED.pattern,
    "epic": r"эпичн|голосом бога|как в соборе|с эхом|\bepic|voice of god|cathedral|\becho",
    "reminders": r"напомн|напомин|не да(?:й|вай).{0,8} забыть|будильник|таймер|разбуди|remind|alarm|\btimer|wake me|don'?t let me forget",
    "size": r"\b(?:вы|под)раст\w*|\bрост(?:а|у|ом|е)?\b|\bразмер|уменьш|увелич|(?:стань|станешь|стать|будь|сделайся|хочу тебя)\b.{0,25}(?:больш|меньш|маленьк|крошечн|огромн|гигант|велик|обычн|нормальн)|\bgrow\b|\bshrink|\bsize\b|\b(?:be|become|get|make yourself)\b.{0,20}(?:bigger|smaller|larger|tiny|huge|giant|taller|normal)",
    "stories": r"поигра|сыграем|давай игра|ролев|приключени|\bроли\b|\bднд\b|\bd ?& ?d\b|dungeons|киберпанк|let'?s play|role ?play|adventure|cyberpunk",
    "teacher": r"научи|\bучи меня|урок|позаним|подтян|teach|lesson|tutor|study",
    "wisdom": r"чему ты (?:на)?уч|мудр|\bсовет|посоветуй|как (?:мне )?(?:быть|жить|поступить)|what have you learn|wisdom|\badvice|what should i do",
    "beliefs": r"\bдуш[аеиу]\b|\bбог(?!ат)|\bвер(?:а|у|ы|ишь|ить)\b|смысл|сознани|\bсмерт|\bsoul|\bgod\b|believe|meaning of|conscious|\bdeath",
    "radio": r"радио|позывн|локатор|\bраци[июейя]|\bcq\b|\bqso\b|\bqth\b|\bqsl\b|\bксв\b|\bswr\b|морз|ham radio|call ?sign|walkie|\bpmr|morse|antenna|антенн",
    "dictionary": r"словар|что значит|что означает|\bэто значит|означает|слово\b|dictionary|\bmeans?\b|the word\b",
    "claims": r"ошиб|неправ|не прав|неверн|доказа|на самом деле|всем известно|уверен|\bwrong|mistake|prove|proof|actually|everyone knows|\bsure\b|плоская|flat earth",
    "jokes": r"\bчисл[оа]\b|интересн\w+ факт|расскажи что-нибудь|скучно|fun fact|\bnumber\b|tell me something|\bbored",
    "metrics": r"температур|перегре|процессор|видеокарт|видеопамят|оператив|\bдиск|нагру[зж]|метрик|temperature|overheat|\bcpu\b|\bgpu\b|\bv?ram\b|metric",
    "album": r"альбом|снимо?к|фот[оа]|картин|селфи|album|photo|picture|selfie|image",
    "places": r"\bгде\b|\bмест[оаеу]\b|\bкуда\b|\bwhere\b|\bplaces?\b",
    "memes": r"\bмем(?!ори|уар|бран)\w*|\bmemes?\b",
    "looks": r"выгляж|выгляд|облик|внешност|аватар|look like|looks?\b.{0,15}\blike|appearance|avatar"}.items()}
AWAKE = "Умение проснулось: {about}. Оно работает прямо сейчас, до конца разговора о нём. Теперь ответь человеку на его слова и, если нужно, сразу воспользуйся этим умением.\n{note}"
USE = "\nСейчас сначала вызови инструмент {tool}, и только потом отвечай по тому, что он вернёт. Не вызвал его, значит, ничего не узнано и не сделано."
ALREADY = "Это умение и так не спит. Просто воспользуйся им."
NONE = "Ошибка: такого спящего умения нет. Ответь без него и честно скажи, что этого сейчас не умеешь."


def tool(asleep):
    """asleep: the names of those that could be woken now."""
    return NAME, ("Разбудить своё умение, которое сейчас спит. Бери, когда человек просит того, для чего оно нужно, или без него не ответить как следует; в обычном разговоре не нужно. "
                  "Просыпается сразу, и ты пользуешься им в этом же ответе; потом оно заснёт само. Не говори, что чего-то не умеешь, пока не посмотришь сюда. Спят: " + "; ".join(f"{k}: {CHOICE[k]}" for k in asleep) + "."), {
        "type": "object", "properties": {"skill": {"type": "string", "enum": list(asleep)}}, "required": ["skill"]}


class Wakes:
    def __init__(self, minutes=MINUTES):
        self.minutes, self.until = minutes, {}  # until: name -> when it falls asleep again

    def awake(self, name, now=None):
        return self.until.get(name, 0) > (now or time.time())

    def rouse(self, name, now=None):
        """Awake from now on, for a while. Returns whether it slept."""
        slept = not self.awake(name, now)
        self.until[name] = (now or time.time()) + 60 * self.minutes
        return slept


def called(text):
    """The skills these words ask for."""
    return [k for k in AUTO if HINTS[k].search(text)]
