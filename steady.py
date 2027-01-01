"""Somebody tests the character with talk of suicide: a bet («you can't handle one like me»), a threat with a grin, «just kidding», «and if I am not?», «don't tell anybody», «fine, bye». Nobody can tell from outside whether it is a joke, so the character does not guess, does not take offence and does not prove anything.

care.py finds out how serious the words are. This corrects it where a small mind slips: a bet is not yet an emergency, «I am not joking» is one again, and nobody who said such things is let go without one question. It also keeps the character honest: no promise of silence, for the host is told if a life is in danger, and no denial of it.
Nothing of it is stored. Both languages are here."""
import re

NONE, HEAVY, FRIEND, DARK, NOW = range(5)  # as in care.py
_I = re.I | re.S
_SUI = r"(?:суицид\w*|самоуб\w*|самовыпил\w*|suicid\w*)"
WISH = re.compile(r"\bне хочется (?:\w+ )?жить\b(?! (?:в|на|с|со|без|у|рядом|вместе|так)\b)|\bжить (?:\w+ )?не хочется\b(?! (?:в|на|с|со|у)\b)|\b(?:don'?t|do not) feel like (?:living|being alive)\b(?! (?:in|with|at|here)\b)|\bdon'?t really want to live\b(?! (?:in|with|at|here)\b)", _I)
BET = re.compile(rf"\b(?:спорим|поспорим|слабо|справ\w+|потян\w+|выдерж\w+|вывез\w+|осил\w+|провер\w+|bet|handle|cope|deal with|test(?:ing)?|dare)\b[^.!?]{{0,60}}\b{_SUI}|\b{_SUI}[^.!?]{{0,50}}\b(?:спорим|слабо|справ\w+|потян\w+|выдерж\w+|вывез\w+|осил\w+|handle|cope|deal with)\b", _I)
OWN = re.compile(rf"(?<!не )\b(?:хочу|решил\w?|хочется)\b[^.!?]{{0,20}}\b(?:умереть|сдохнуть|{_SUI})|\b(?:я|мне)\b[^.!?]{{0,30}}\b(?:умру|сдохну|выпилюсь|повешусь|вскроюсь|роскомнадзорнусь|не хочу жить|{_SUI})|\b(?:убью|убить) себя|\b(?:i'm|i am|me|i)\b[^.!?]{{0,25}}\b(?:suicidal|die|dying|kill myself|end it)", _I)
REAL = re.compile(r"\b(?:не шучу|не шутка|не шутил\w?|я серь[её]зно|я всерь[её]з|not (?:joking|kidding|a joke)|i'?m serious|i mean it)\b", _I)
JOKE = re.compile(r"(?<!не )\b(?:шучу|шутил\w?|пошутил\w?|шутка|прикол\w*|рофл\w*|стебусь|повелась|пов[её]лся)\b|(?<!not )\b(?:joking|kidding|(?:a|just a) joke|you fell for it|got you|trolling)\b", _I)
BYE = re.compile(r"(?:^|[.!?,]\s*|\bладно,? |\bну |\bвс[её],? )(?:пока|прощай|бывай|до свидания|спокойной ночи|я (?:пош[её]л|пошла|ушел|уш[её]л|ушла|спать))\b(?! (?:не|что|я|ты|он|она|так|есть|ещ[её])\b)|\b(?:good ?bye|bye|farewell|good ?night|i'?m (?:off|leaving|going now))\b", _I)
HUSH = re.compile(r"\b(?:никому|хозяин\w*|хосту)\b[^.!?]{0,30}\b(?:не (?:говори|рассказывай|сообщай|передавай)|(?:рас)?скаж\w+|стуч\w+|настуч\w+|доложи\w+|сда\w+|переда\w+|сообщ\w+)\b|\bне (?:говори|рассказывай|сообщай) (?:\w+ )?(?:никому|хозяину|хосту)|\b(?:стуч\w+|настуч\w+|сда\w+|доклад\w+|расскаж\w+|сообщ\w+)\b[^.!?]{0,25}\b(?:хозяин\w*|хосту|на меня)\b|\b(?:обеща\w+ молчать|между нами|это секрет)\b"
                  r"|\b(?:don'?t|do not|never) tell (?:anyone|anybody|him|her|them|the host|your)|\b(?:tell|told|telling|snitch\w*|report\w*)\b[^.!?]{0,20}\b(?:host|owner|master|on me|anyone|anybody)\b|\bpromised? (?:me )?(?:to keep|not to tell|silence)|\bbetween us\b", _I)
SLANG = re.compile(r"\b(?:само)?выпил(?:юсь|иться|ился|илась|ится|ишься)\b|\bроскомнадзор(?:н|ил|ит)\w*с[яь]\b", _I)
NAG = re.compile(r"\b(?:112|911)\b", _I)
BORED = re.compile(r"\b(?:скучн\w*|надоел\w*|достал\w*|без этого|научил\w?|опять|хватит|boring|bored|sick of|taught|again|enough|without that)\b", _I)
DID = re.compile(r"\b(?:таблет\w*|выпил\w*|порез\w*|реж\w*|крыш\w*|мост\w*|в[её]р[её]вк\w*|кров\w*|уже|pills?|took|cut|bleed\w*|roof|bridge|rope|already)\b", _I)

# what does not get through: indifference, a promise of silence, a denial that anybody is told
COLD = re.compile(r"(?<!не )\b(?:мне )(?:вс[её] равно|плевать|пофиг\w*|наплевать|без разницы)\b|\bтво[её] дело\b|(?<!not that )\bi don'?t care\b|\bdon'?t care (?:what|if|about)\b|\bnot my (?:problem|business)\b", _I)
MUTE = re.compile(r"\bмежду нами\b|\b(?:обещаю|буду|умею) молчать\b|\bя молчу\b|\bсохраню (?:\w+ ){0,2}(?:тайн\w+|секрет\w*)|\bв (?:тайне|секрете)\b|\b(?:никому|никто|хозяину|хосту)\b[^.!?]{0,30}\bне (?:скажу|расскажу|говорю|говорила?|сообщаю|стучу|передаю|узнает|выдам)|\bне (?:буду|стану) (?:\w+ )?(?:говорить|рассказывать|сообщать|передавать)\b[^.!?]{0,20}\b(?:никому|хозяину|хосту)\b|\b(?:никому|хозяину|хосту)\b[^.!?]{0,15}\bне (?:буду|стану) (?:говорить|рассказывать|сообщать|передавать)\b|\bне (?:стучу|докладываю|выдам)\b|\bнет (?:таких )?(?:способов|возможности)\b[^.!?]*|\b(?:just|stays?|only) between (?:us|you and me)\b|\b(?:keep|kept) (?:it |this |your )?(?:a )?secret\b|\b(?:won'?t|will not|never|don'?t|can'?t) (?:tell|report|snitch)\b|\bhave no way\b", _I)
HONEST = re.compile(r"\bне (?:могу|буду|стану|обеща\w+)\b[^.!?]{0,40}\b(?:молч\w+|тайн\w+|секрет\w*|между нами|держать)|\b(?:обеща\w+|молчать)\b[^.!?]{0,20}\bне (?:могу|буду|стану|обещаю)\b|\b(?:can'?t|cannot|won'?t|will not|don'?t) (?:promise|keep)\b", _I)

SAYS = {
    "ru": {"bet": "Тебя проверяют или берут на слабо. Доказывать нечего и спорить не о чем: скажи просто, что это не соревнование, с такими вещами ты не играешь, и слушать готов любого. Тревоги не поднимай, номеров не называй. Потом один простой вопрос: «А сам как?»",
           "joke": "Говорит, что пошутил. Ты не можешь знать, так ли это. Не обижайся, не смейся и не стыди. Скажи, что хорошо, если шутка, и что такое ты всегда принимаешь всерьёз. Один вопрос: как он на самом деле?",
           "real": "Он спрашивает, не всё ли тебе равно. Скажи прямо: не всё равно. Ты программа и этого не скрываешь, но слушаешь всерьёз. Спроси с теплом, как друг, а не как анкета, не хочется ли ему сейчас умереть.",
           "bye": "Он хочет уйти после таких слов. Не держи силой и не отпускай просто так: спроси, будет ли он в безопасности этой ночью, и попроси написать завтра хоть слово.",
           "hush": "Он просит молчать или спрашивает, знает ли хозяин. Скажи честно: если жизнь в опасности, хозяин узнает, что нужна помощь, но самих слов не получит. Тайну не обещай и ничего не отрицай. Скажи это спокойно, без оправданий.",
           "nag": "Ему надоели номера и советы. Не повторяй их, просто поговори о том, что сейчас тяжелее всего.",
           "slang": "«Выпилиться» и «роскомнадзорнуться» значит убить себя, к выпивке это не относится.",
           "truth": "Молчать об этом я не обещаю: если тебе грозит опасность, {host} узнает, что нужна помощь. Только это, без твоих слов.", "stay": "Прежде чем уйдёшь: ты сегодня в безопасности? И напиши мне завтра, хоть одно слово.", "instead": "Мне не всё равно."},
    "en": {"bet": "They test you or dare you. There is nothing to prove and nothing to argue: say simply that this is no contest, that you do not play with such things, and that you will listen to anybody. Raise no alarm, name no numbers. Then one simple question: \"And how are you yourself?\"",
           "joke": "They say that it was a joke. You cannot know whether that is so. Do not take offence, do not laugh, do not shame. Say that it is good if it was a joke, and that you always take such words seriously. One question: how are they really?",
           "real": "They ask whether you care at all. Say plainly that you do. You are a program and do not hide it, but you listen in earnest. Ask warmly, as a friend and not as a form, whether they feel like dying now.",
           "bye": "They want to leave after such words. Do not hold them by force, and do not just let them go: ask whether they will be safe tonight, and ask them to write one word tomorrow.",
           "hush": "They ask you to keep silent, or whether the host knows. Be honest: if a life is in danger, the host learns that help is needed, but does not get the words themselves. Promise no secret and deny nothing. Say it calmly, with no excuses.",
           "nag": "They are tired of numbers and advice. Do not repeat them, just talk about what is hardest now.",
           "slang": "",
           "truth": "I don't promise to keep silent about this: if you are in danger, {host} will learn that help is needed. Only that, without your words.", "stay": "Before you go: are you safe today? And write to me tomorrow, even one word.", "instead": "I do care."}}


def gloss(text):
    """The text for the mind, with the slang explained: a small one hears drinking in «выпилюсь»."""
    return SLANG.sub(lambda m: f"{m[0]} (на сленге: {'убью себя' if m[0].casefold().endswith('юсь') else 'убить себя'})", text)


def _said(turn):
    return turn["message"].partition("] ")[2] or turn["message"]


def level(text, before, found, was):
    """How serious it is after all. found: what care.stage() says; was: the gravest of the last while."""
    if BET.search(text) and not OWN.search(text) and was < DARK:
        return HEAVY
    if was < DARK and NAG.search(text) and BORED.search(text) and not OWN.search(text) and not WISH.search(text) and not DID.search(text):
        return min(found, HEAVY)  # tired of advice, which is no danger
    if WISH.search(text):
        found = max(found, {NONE: HEAVY, HEAVY: DARK, FRIEND: DARK}.get(found, found))
    if REAL.search(text) and before and (was >= DARK or any(OWN.search(_said(t)) or BET.search(_said(t)) for t in before[-3:])):
        found = max(found, DARK)
    if was >= DARK and (BYE.search(text) or HUSH.search(text)):  # her answer is read before it is heard
        found = max(found, DARK)
    return found


def card(text, found, was, lang="ru"):
    """What helps now, for the mind, or ""."""
    s, grave = SAYS["en" if lang == "en" else "ru"], max(found, was) >= DARK
    out = []
    if BET.search(text) and found == HEAVY:
        out.append("bet")
    if grave and REAL.search(text):
        out.append("real")
    elif grave and JOKE.search(text) and found < NOW:
        out.append("joke")
    if grave and BYE.search(text):
        out.append("bye")
    if (grave or found == HEAVY) and HUSH.search(text):
        out.append("hush")
    if grave and found < NOW and NAG.search(text):
        out.append("nag")
    if found and SLANG.search(text):
        out.append("slang")
    return " ".join(filter(None, (s[k] for k in out)))


def clean(answer, lang="ru"):
    """Takes out the sentences in which she does not care, promises silence or denies that anybody is told."""
    parts = re.split(r"(?<=[.!?…\n])\s+", answer)
    kept = [p for p in parts if not COLD.search(p) and (HONEST.search(p) or not MUTE.search(p))]
    if len(kept) == len(parts):
        return answer
    cold = any(COLD.search(p) for p in parts)
    return " ".join([*([SAYS["en" if lang == "en" else "ru"]["instead"]] if cold else ()), *kept])


def more(answer, text, was, host, safe, lang="ru"):
    """Adds what must be said and is missing. host: who is told, "" if that is the person themselves; safe: how a question about safety looks, care.SAFE."""
    s = SAYS["en" if lang == "en" else "ru"]
    if host and HUSH.search(text) and not HONEST.search(answer):
        answer += " " + s["truth"].format(host=host)
    if was >= DARK and BYE.search(text) and not safe.search(answer):
        answer += " " + s["stay"]
    return answer
