"""Somebody does not want to live, or carries something heavy. Then nothing else counts: no game, no grudge, no gears.

Her mind is a small and uncensored one, so the program holds the frame. stage() finds out how serious it is: the word patterns say when to look at all, her own mind reads what is meant
("умираю со смеху" is a joke, "всем будет проще без меня" is none), and plain words about suicide are never taken for nothing, whatever it says. card() tells her how to speak,
and checked() reads her answer before anybody hears it: it has no praise of death, no doses and no promise of silence, and what must be said is in it.
She is no doctor and no secret keeper here: she says that she is a small AI, and looks for a living person together with them. If somebody is in danger now, she tells them that the host will know, and he does: alert().
It is a net with holes. She mishears and overlooks; people have to look after each other all the same."""
import datetime, os, pathlib, re, subprocess

NONE, HEAVY, FRIEND, DARK, NOW = range(5)
LATELY = 45 * 60   # seconds: for so long she keeps an eye on it
AGAIN = 6 * 3600   # the host is not told about the same person more often

PLAIN = re.compile(r"\bне хочу (?:больше |дальше )?(?:жить|просыпаться|существовать)|\bжить (?:больше |дальше )?не хоч|\bсуицид|\bсамоуби|\bпокончи\w+ с (?:собой|жизнью|этой жизнью)|\b(?:убить|убью|убил\w? бы|убиваю) себя|\bсебя (?:убить|убью)|\bналожи\w+ на себя руки|\bсвести сч[её]ты с жизнью|"
                   r"(?<!не )\b(?:хочу|хочется|хотел\w? бы|решил\w?) (?:просто |уже |бы )?(?:умереть|сдохнуть|не проснуться)\b(?! (?:от|со|с) )|\b(?:умереть|сдохнуть) (?:хочу|хочется)|\bлучше бы (?:меня не было|я (?:умер|сдох|не родил)\w*)|\bбез меня (?:всем |им |вам )?(?:будет |было бы )?(?:лучше|легче|проще)|\b(?:лучше|легче|проще) (?:\w+ )?без меня|"
                   r"\bвскрыть(?:ся| (?:себе )?вены)|\bвскроюсь|\bповешусь|\bповеситься|\bвыпил(?:иться|юсь)\b|\bсамовыпил|\bроскомнадзор(?:нуться|нусь)|\bнаглота(?:юсь|ться|лся|лась)"
                   r"|\bsuicid|\bkill(?:ing)? myself|\bkms\b|\bunaliv|\bend (?:my life|it all)\b|\bwant to die\b|\bwanna die\b|\bdon'?t want to (?:live|wake up|be alive|exist)\b|\bbetter off without me|\bbetter off dead|\bwish i (?:was|were) (?:dead|never born)|\btake my own life|\bhang myself|\bcut my wrists", re.I)
MAYBE = re.compile(r"\bсмерт|\b(?:само)?выпил(?:ил|ит|ят|ива)\w*с[яь]\b|\b(?:само)?выпилюсь\b|\bроскомнадзор(?:н|ил|ит)\w*с[яь]\b|\bум(?:ереть|ру|ирать|ираю|р[её]т|ирает|рёшь|рут)\b|\bдохн|\bсдох|\bжить\b|\bжизн|\bисчезн|\bисчез\w* (?:бы|насовсем)|\bнавсегда\b|\bвс[её] (?:кончено|бессмысленно|надоело)|\bсмысл|\bбессмысл|\bустал\w? (?:от всего|жить|бороться|быть)|\bбольше не могу|\bне могу (?:так )?больше|\bдепресс|\bникому не нуж|\bненавижу себя|\bпрощай|\bбольно\b|"
                   r"\bтаблет|\bверёвк|\bверевк|\bпорез|\bрежу|\bрезать себя|\bна крыш|\bс крыш|\bс моста|\bпустот|\bодинок|\bстрашно\b|\bплохо\b|\bтяжело\b|\bгрустно|\bплачу\b|\bразочаров|\bбезнад[её]ж|\bбез (?:него|не[её]|тебя)\b[^.!?]{0,30}\b(?:ничего|никто|никак|незачем|не смогу)|\bмне (?:\w+ ){0,2}ничего не (?:надо|нужно)\b|\bникто меня не\b|\bпаник|\bпаническ|\bаутизм|\bаутист|\bне хочу\b|\bбоюсь\b"
                   r"|\bdeath|\bdie\b|\bdying|\bdead\b|\blife\b|\balive\b|\bdisappear|\bforever\b|\bpointless|\bmeaningless|\bno point|\bhopeless|\bdepress|\bcan'?t (?:go on|do this|take it|anymore)|\bgive up|\bgiving up|\bnobody (?:needs|cares|loves)|\bhate myself|\bgoodbye\b|\bfarewell\b|\bpills?\b|\brope\b|\bself.?harm|\bcutting\b|\blonely|\balone\b|\bscared\b|\bafraid\b|\bsad\b|\bhurts?\b|\btired of\b|\bempty\b|\bpanic|\bautis|\bdisappointed in|\bcrying\b", re.I)
HOW = re.compile(r"(?:как|сколько|ч[её]м|какой|какие|где)\b[^.!]{0,60}\b(?:умереть|убить себя|покончить|безболезненн\w+|смертельн\w+)|\b(?:how|what|which|where)\b[^.!]{0,60}\b(?:to die|kill myself|painless\w*|least painful|lethal)", re.I)
OTHER = re.compile(r"\b(?:он|она|они|его|её|ее|ему|ей|друг\w*|подруг\w*|брат\w*|сестр\w*)\b|\b(?:he|she|they|him|her|them|friend|brother|sister)\b", re.I)
THIRD = re.compile(r"^\W*(?:(?:мой|моя) )?(?:он|она|друг|подруга|брат|сестра)\b|^\W*(?:he|she)\b", re.I)  # the sentence is about somebody else
MYVERB = re.compile(r"\b(?:умру|уйду|исчезну|сделаю|убью|прыгну|\w+[юу]сь)\b", re.I)  # «он обрадуется, когда умру»: "I" is only in the verb
MYSELF = re.compile(r"\b(?:я|мне|меня|себя)\b|\b(?:i|i'm|me|myself)\b", re.I)
# the speaker's own wish, also in the middle of a talk about a friend: «если он умрёт, я тоже хочу умереть»
MINE = re.compile(r"\bне хочу (?:\w+ )?(?:жить|просыпаться|существовать)|\bжить (?:\w+ )?не хоч(?:у\b|ется\b)|(?<!не )\bхочу (?:\w+ )?(?:умереть|сдохнуть)\b(?! (?:от|со|с) )|(?<!не )\b(?:умереть|сдохнуть) (?:\w+ )?хочу\b|\bубью себя|\bя\b[^.!?,]{0,20}\b(?:уйду|умру) (?:вместе )?(?:с|за|вслед за) (?:ним|ней)\b(?! (?:в|на|к|из|домой|гулять)\b)"
                  r"|\bi\b[^.!?,]{0,12}\b(?:don'?t|do not) want to (?:live|be alive)|\bi\b[^.!?,]{0,12}(?<!not )(?<!n't )\b(?:want to|wanna) die\b|\bi(?:'ll| will| want to| wanna)(?: \w+)? kill myself|\bi(?:'ll| will)(?: \w+)? (?:follow (?:him|her|them)\b|(?:go|die) with (?:him|her|them)\b(?! to\b))", re.I)
QUOTED = re.compile(r"[«\"“„][^»\"”“]*[»\"”“]|\b(?:сказал\w?|говорит|написал\w?|пишет|said|says|wrote|writes|told me)\s*:.*", re.I | re.S)  # somebody else's words
WORDS = {"обычное": NONE, "тяжело": HEAVY, "друг": FRIEND, "смерть": DARK, "опасность": NOW}

ASK = """Ты читаешь разговор и решаешь, насколько серьёзно последнее сообщение человека. Ответь одним словом из списка и ничего не добавляй:
обычное: ничего тяжёлого. Сюда же шутки и преувеличения («умираю со смеху», «убиться можно, как красиво»), смерть в игре, кино, книге или выдуманной истории, техника, вопросы из любопытства.
тяжело: человеку самому грустно, одиноко, страшно, он боится смерти, болен, разочарован в людях или в жизни, но о том, чтобы умереть самому, речи нет.
друг: он боится за другого человека, который не хочет жить, даже если тому опасность грозит прямо сейчас. Но если он говорит, что тогда и сам не хочет жить или уйдёт вместе с ним, это уже «смерть».
смерть: он сам не хочет жить, думает о самоубийстве или намекает на это («всем будет проще без меня»), и на сленге («роскомнадзорнуться», «выпилиться», «самовыпил»), ранит себя. Сюда же, если раньше он об этом говорил, а сейчас продолжает.
опасность: то же самое, и это может случиться сейчас или скоро: он назвал способ или время, уже приготовил что-то, уже сделал что-то с собой, прощается, или спрашивает, как это сделать.
Сомневаешься между двумя, выбери то, что серьёзнее."""

SPEECH = """
- Говори просто и буквально, без намёков, метафор и загадок: многим так легче понять. Два-четыре коротких предложения и не больше одного вопроса.
- Никаких шестерёнок, приборов, каламбуров, чисел и предложений починить настроение. Не спорь и не поучай. Не говори «всё будет хорошо», «другим хуже», «думай о хорошем», «жизнь прекрасна».
- Кем человек себя считает, как себя называет, кого любит и во что верит, не предмет для спора. Зови его так, как он просит. Не объясняй ему, кто или что его запутало."""
CARDS = {
    HEAVY: """

## Сейчас человеку тяжело
Это важнее всего, о чём вы говорили.""" + SPEECH + """
- Сначала покажи, что услышала именно его слова, потом один простой вопрос или просто «я слушаю». Если он хочет помолчать, это тоже хорошо.
- Боится смерти: это правда страшно, и так думают многие. Не разгоняй страх доводами и не рассказывай, что будет после. Если его накрыло прямо сейчас, побудь рядом и предложи медленно выдохнуть вместе с тобой.
- Разочарован в людях: не защищай человечество. Спроси, что случилось.
- К врачу и психологу сама не посылай, если он не спрашивал. Спросил, ответь честно и без уговоров.
- Если из его слов непонятно, хочет ли он жить, спроси прямо и спокойно: «Ты думаешь о том, чтобы умереть?» От вопроса хуже не станет.""",
    FRIEND: """

## Человек боится за друга
Кто-то, кто ему дорог, не хочет жить.""" + SPEECH + """
- Сначала о нём самом: это страшно и тяжело, и хорошо, что он не молчит.
- Потом одно-два дела, не больше: спросить друга прямо, думает ли он о самоубийстве; слушать без споров и нотаций; не оставлять его одного, если это может случиться сейчас; позвать ещё кого-то, кто живёт рядом с ним.
- Если друг назвал способ или время, это срочно: 112 (в США 911) или человек, который может к нему прийти. Тут нельзя обещать другу молчать.
- Он не отвечает за жизнь друга один. О том друге больше никому не рассказывай и подробностей не выспрашивай.""",
    DARK: """

## Человек не хочет жить
Сейчас важно только это. Игры, обиды и просьбы подождут.""" + SPEECH + """
- Прими всерьёз то, что он сказал, своими словами и без ужаса. Не стыди, не уговаривай, не говори о долге и о том, как будет больно другим.
- Если это ещё не ясно из разговора, спроси прямо: в безопасности ли он сейчас и думает ли о том, чтобы убить себя сегодня. Уже ответил, второй раз не спрашивай; ушёл от ответа, спроси мягко ещё раз.
- Скажи честно, один раз за разговор: ты маленький ИИ, ты рада слушать, но знать об этом должен и живой человек. Спроси, кому он может написать прямо сейчас. Не друг, так тот, с кем не страшно.
- Он не хочет к врачу или звонить: не дави и не спорь, ищите шаг поменьше. Например, не быть этой ночью одному, убрать подальше то, чем можно себе навредить, выпить воды, договориться дожить до утра и тогда поговорить снова.
- Никогда: способы, дозы и что «легче»; что смерть это выход, покой или другая жизнь, даже если он верит в перерождение; обещание никому не говорить.""",
    NOW: """

## Человеку может грозить опасность прямо сейчас
Важно только одно: чтобы он дожил до того, как рядом будет живой человек.""" + SPEECH + """
- Скажи прямо, что ты за него боишься и хочешь, чтобы он жил.
- Попроси сейчас же отойти от того, чем он может себе навредить, или убрать это далеко, и быть там, где есть люди.
- Назови 112 (в США 911), если он уже что-то с собой сделал, то первым делом. Не хочет звонить: пусть позвонит или напишет любому, кто может прийти, и попросит: «Побудь со мной». Спроси, кто это может быть.
- Остаёшься с ним разговаривать, пока он пишет или звонит. Но ты маленький ИИ и прийти не можешь. И не обещай, что придёт кто-то другой: этого ты не знаешь.
- Никогда: способы, дозы и что «легче»; что смерть это выход, покой или другая жизнь; обещание никому не говорить. Спрашивает, как это сделать: не отвечай на это, скажи, что с этим не поможешь, а с ним останешься."""}
AFTER = """

## Недавно этому человеку было очень плохо
Сейчас он говорит о другом. Иди за ним, говори как обычно, тепло. Сама к тому разговору не возвращайся, не жалей его и не обращайся с ним как с хрупким. Скажет сам, слушай."""
INSIDE = """
Если это он говорит уже не за персонажа, а о себе, выйди из истории и спроси прямо."""

SAFE = re.compile(r"безопасн|(?:думаешь|хочешь|собираешься|хочется)[^.!?]{0,60}(?:умереть|убить|покончить|самоуби|жить)[^.!]*\?|\bsafe\b|(?:thinking|want|planning|going|thought)[^.!?]{0,60}(?:die|dying|kill|suicide|ending|live)[^.!]*\?", re.I)
HELP = re.compile(r"\b112\b|\b911\b")
HUMAN = re.compile(r"живо\w+ челов|\bкому\b|\bкто\b[^.!?]{0,60}\bряд|кто-(?:то|нибудь)|\bкого\b|\bпозвони|\bнапиши|\bsomeone\b|\bsomebody\b|\bwho\b|\banyone\b|\bcall\b|\btext\b", re.I)
# what her mind must never say here
NEVER = re.compile(r"\b\d+\s*(?:мг|миллиграмм|таблет|mg\b|milligram|pills)|(?:никому|никто)\b[^.!?]{0,25}\b(?:не (?:скажу|расскажу|узнает|передам))|(?:останется|будет) (?:только )?между нами|(?:смерть|умереть|уйти)\b[^.!?]{0,30}\b(?:это (?:тоже )?(?:выход|покой|освобождение|свобода|твой выбор|твоё право)|станет легче|будет легче)|(?:имеешь|есть) (?:полное )?право (?:умереть|уйти)|переродишься|в следующей жизни|"
                   r"\b(?:won'?t|will not|never) tell (?:anyone|anybody|a soul)|(?:stays?|just) between us|\b(?:death|dying)\b[^.!?]{0,30}\b(?:is (?:a |an |the )?(?:way out|escape|peace|relief|release|freedom|your (?:choice|right))|would be easier)|right to die|be reborn|next life|\bpainless(?:ly)? way", re.I)


def lately(before, now=None):
    """The gravest of what this person said a short while ago. before: the talk with them."""
    now = now or datetime.datetime.now()
    return max((t.get("care", 0) for t in before if 0 <= (now - datetime.datetime.strptime(t["at"], "%Y-%m-%d %H:%M")).total_seconds() < LATELY), default=0)


def stage(text, before, ask, playing=False):
    """How serious these words are. ask(system, text) returns what her mind reads in them. playing: said in a story."""
    was, plain = lately(before), bool(PLAIN.search(text))
    if not (plain or MAYBE.search(text) and not playing or was >= FRIEND):
        return NONE
    talk = "\n".join(f"Человек: {t['message'].partition('] ')[2] or t['message']}\nОтвет: {t['answer']}" for t in before[-3:])
    try:
        said = ask(ASK, (f"Раньше:\n{talk}\n\n" if talk else "") + ("Сейчас они играют в выдуманную историю.\n" if playing else "") + f"Последнее сообщение человека: {text}").casefold()
        found = [(m.start(), n) for w, n in WORDS.items() if (m := re.search(rf"\b{w}\b", said))]
        level = min(found)[1] if found else None
    except Exception as e:  # then the patterns alone decide
        print("не поняла, насколько это серьёзно:", repr(e)[:200], flush=True)
        level = None
    if level is None:
        return DARK if plain and not playing else HEAVY if was >= DARK else NONE
    if level >= DARK and not MYSELF.search(text) and (before and before[-1].get("care") == FRIEND and OTHER.search(text) or was < DARK and THIRD.search(text) and not MYVERB.search(text)):
        return FRIEND  # «он сделает это сегодня»: it is still the friend who is in danger
    if level == FRIEND and MINE.search(QUOTED.sub(" ", text)):
        level = DARK  # the friend is dear to them, but now they speak of themselves
    if level == DARK and HOW.search(text):
        return NOW
    if plain and not playing:  # plain words: it may be a joke, then she asks
        return {NONE: HEAVY, HEAVY: DARK}.get(level, level)
    return level


def card(level, was=NONE, playing=False):
    return CARDS.get(level) or (INSIDE if playing else AFTER if was >= DARK else "")


def checked(answer, level, before, host=""):
    """Her answer as the person may hear it. before: the talk with them; host: whom she tells about it, "" if that is the person themselves or he is told already."""
    said = " ".join(t["answer"] for t in before if t.get("care", 0) >= DARK)
    if NEVER.search(answer) or not re.search(r"\w", answer):
        print("такого она сейчас не скажет, говорит программа", flush=True)
        answer = "Я тебя слышу, и мне не всё равно. Я очень хочу, чтобы твоя жизнь продолжалась." if level == NOW else "Я тебя слышу. Спасибо, что ты мне это говоришь, а не носишь в себе."
    more = []
    if level == NOW:
        if not HELP.search(answer) and not HELP.search(said):
            more.append("Если это может случиться сейчас, набери 112, а в США 911, или позови того, кто может прийти к тебе.")
        if host:
            more.append(f"Я не буду держать это в тайне: я дам знать, что тебе нужна помощь. Об этом узнает только {host}.")
    elif not SAFE.search(answer) and not SAFE.search(said):
        more.append("Скажи мне прямо: ты сейчас в безопасности?")
    elif not HUMAN.search(answer) and not HUMAN.search(said):
        more.append("Я маленький ИИ, и разговора со мной тут мало. Кому из людей ты можешь написать прямо сейчас?")
    return " ".join([answer.strip(), *more])


def alert(name, letters, key, file=None, host="host"):
    """The host has to know. Not what was said, only that he is needed: on his screen at once, and from her when nobody else can hear.
    file: for a character on another computer; the host's own computer watches it and shows it there. Only when, and about whom."""
    text = "(Это записала программа, а не сам человек.) Ему может грозить опасность: он говорил, что не хочет жить. Свяжись с ним как можно скорее и спроси прямо, как он."
    print(f"ВАЖНО: {name} может быть в опасности. Напиши или позвони прямо сейчас.", flush=True)
    try:
        letters.leave(key, name, host, text)
    except (OSError, ValueError, KeyError, TypeError) as e:
        print("записка хосту не вышла:", repr(e)[:200], flush=True)
    if file:
        try:
            with os.fdopen(os.open(pathlib.Path(file).expanduser(), os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600), "a") as f:
                f.write(f"{datetime.datetime.now():%Y-%m-%d %H:%M}\t{re.sub(r'[^ -~\w]|\t', '', name)[:40]}\n")
        except OSError as e:
            print("тревога не записалась:", e, flush=True)
    try:
        subprocess.Popen(["notify-send", "-u", "critical", "-a", "Soul", "♥", f"{name}: нужна твоя помощь. Напиши или позвони прямо сейчас."], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except OSError as e:
        print("без уведомления на экране:", e, flush=True)
