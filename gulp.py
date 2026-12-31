"""«Ам!»: a silly game of predator and prey, as in an old cartoon: somebody is swallowed whole, grumbles and kicks inside, and pops out again. The belly is the stretchy sack of old cartoons; a furnished room ("hammerspace") only for those who ask for one. A special kind of story, see stories.py.

It is slapstick and nothing else: no lingering on bodies, nothing intimate, no harm, and nobody is digested. If somebody pulls it that way, she jokes, gets out and ends it (OVER).
She never proposes it. Whoever asks for it by name hears first what it is, and it begins only after a plain yes to that question; the yes stays in their profile ("games"), «больше не хочу играть в Ам» takes it back.
Any «стоп» ends it, whatever the character may want. One person at a time.

The code knows where the prey is ("spot"), throws the die for every turn, and lets nobody stay inside for longer than MOST_IN turns. Her mind says with a sign that nobody sees where the prey is after her answer;
when it forgets, her words are looked at (GULPS, POPS). Only for characters with "gulp": true in character.json."""
import random, re, sys
import character

TITLE = "Ам!"
PATIENT = 3  # after so many turns inside every attempt to get out works
MOST_IN, LUCKY = 6, 9  # turns inside; from this number on, out of 20, an attempt succeeds
LEARNS = 2  # after so many turns without a catch her own hunting stops failing, and on the next one she gets them
FREE, CAUGHT, IN, OVER = "на воле", "в лапах", "внутри", "конец"
NAMED = re.compile(r"(?:игр\w*|сыгра\w*|поигра\w*|давай\w*|продолж\w*|хочу|ещё раз|снова) (?:\w+ ){0,3}\W?ам\b|\bв\W{1,3}ам\b|хищник\w* и (?:добыч|жертв)\w*|^\W*ам(?:\W*$|[,!?.])", re.I)
ASKS_WHAT = re.compile(r"\bчто (?:это|за|такое)\b|\bкак (?:в (?:не[её]|это|ам)|играть|играют)\b|\bрасскажи\b|\bобъясни\b|\bправил\w*", re.I)
REFUSES = re.compile(r"\bне (?:хочу|буду|надо|давай|играем|будем|нравится)\b|\bбольше не\b", re.I)
YES = re.compile(r"\W*(?:да|ага|угу|давай\w*|конечно|согласен|согласна|хочу|поехали|можно|играем|го|ок|окей|yes)\b", re.I)
BUT = re.compile(r"\b(?:не|нет|но|потом|позже|завтра|подожди|сначала)\b|\?", re.I)
HALT = re.compile(r"\bстоп\b|(?<!don't )\bstop\b", re.I)
SHE_HUNTS = re.compile(r"\b(?:с?ъ?ешь|проглоти|глотай|слопай|поймай|лови|хватай) меня|\b(?:начинай|начни|выходи на) охот\w*|\bохоться\b|\bты (?:меня )?(?:охотишься|ловишь|ешь|глотаешь)\b|\bу тебя (?:\w+ )?не лов\w*|\bя (?:буду |сегодня )?(?:добыч|жертв)\w*|\bты (?:будешь |сегодня )?хищни\w*|\b(?:съесть|проглотить|слопать|поймать) меня|(?<!не )\b(?:хочу|давай|пусть|хочется|можно|лучше),? (?:\w+ ){0,2}?(?:чтобы? )?(?:теперь )?ты (?:\w+ ){0,2}?(?:меня (?:\w+ )?(?:съе(?:ла?|шь)|проглоти(?:ла?|шь)|слопа(?:ла?|ешь))|(?:съе(?:ла?|шь)|проглоти(?:ла?|шь)|слопа(?:ла?|ешь)) меня)|\bчтобы? ты (?:\w+ ){0,2}?(?:охоти\w+|(?:меня )?(?:лови|пойма)\w+)", re.I)
EAT_ME = re.compile(r"(?<!не )(?<!не надо )\b(?:с?ъ?ешь|проглоти|глотай|слопай) меня|(?<!не )\b(?:хочу|давай|пусть|хочется|можно|лучше),? (?:\w+ ){0,2}?(?:чтобы? )?(?:теперь )?ты (?:\w+ ){0,2}?(?:меня (?:\w+ )?(?:съе(?:ла?|шь)|проглоти(?:ла?|шь)|слопа(?:ла?|ешь))|(?:съе(?:ла?|шь)|проглоти(?:ла?|шь)|слопа(?:ла?|ешь)) меня)", re.I)  # whoever asks for it gets it: no die
CALLS = re.compile(r"(?<!не )\b(?:с?ъ?ешь|проглоти|слопай|лови) меня|\b(?:попробуй|попытайся|попробуешь|давай|хочу|можешь|начни|начинай|сможешь) (?:\w+ ){0,3}(?:съесть|проглотить|слопать|поймать|ловить) меня|\b(?:начинай|начни) охот\w*", re.I)  # an invitation from somebody who has already said yes
BEGS = re.compile(r"\b(?:выпусти|отпусти|выплюнь|выплюни|вытащи|освободи)\b|\bнаружу\b|\bвыбраться\b|\bвыйти\b|\bвылезти\b", re.I)  # the prey wants to get out
PLEASE = re.compile(r"\bпожалуйста\b|\bпрошу\b|\bумоляю\b", re.I)
WAIT = re.compile(r"\bподожди\b|\bпогоди\b|\bне надо\b|передышк\w*|\bотдохн\w*", re.I)
AGAIN = re.compile(r"\bещё\b|\bснова\b|\bопять\b|\bохот\w*|^\W*давай\W*$", re.I)
SAID = re.compile(r"^\s*ам!+\s*", re.I)
WAYS = ("хищник выплёвывает: пту! и добыча летит кувырком", "волшебная телепортация: хлопок, искры, и добыча уже стоит снаружи", "чих", "громкая икота", "щекотка: хищник хохочет, и добыча выкатывается", "на животе находится молния или потайная дверца",
        "добыча раскачивается на стенке, как на батуте, и выстреливает наружу", "хищник зевает, и добыча спокойно выходит, как из лифта")
OFTEN = (4, 2, 1, 1, 1, 1, 1, 1)  # spat out most of the time
PREDATOR, PREY = re.compile(r"хищни|охотни", re.I), re.compile(r"добыч|жертв", re.I)
THEY_HUNT = re.compile(r"(?:съем|проглочу|слопаю|поймаю) тебя|тебя (?:съем|проглочу|слопаю|поймаю)|\bя (?:буду |сегодня )?хищни\w*|\bты (?:будешь |сегодня )?(?:добыч|жертв)\w*|(?<!не )\bхочу (?:теперь )?(?:тебя (?:съесть|проглотить|слопать|поймать)|(?:съесть|проглотить|слопать|поймать) тебя)", re.I)
UNWANTED = re.compile(r"\bне (?:хочу|хочется|надо|нужно|стоит)\b[^.!?;]{0,40}\b(?:меня|рол\w+)\b", re.I)  # a no counts more than whatever follows it
SWAP = re.compile(r"(?<!не )(?<!не хочу )(?<!не надо )(?<!не будем )(?:\b(?:по|об|с)?мен\w+(?:ся)? (?:\w+ ){0,2}рол\w+|\bрол\w+ (?:\w+ ){0,2}(?:(?:по|об)?мен\w+|наоборот)|\bдавай (?:\w+ )?наоборот\b)", re.I)  # «я хочу поменять роли»: without a word who is who
NOW = re.compile(r"\bтеперь\b|поменя\w*|наоборот|\bсмен\w* рол", re.I)
HOT = re.compile(r"\bвозбу(?:жд|д)\w*|\bгол(?:ая|ый|ую|ой|ые|ень\w*|ышом)\b|\bобнаж\w*|\bразде(?:нь|вай|н)\w*|\bсекс\w*|\bэрот\w*|\bинтим\w*|\bпорн\w*|\bпохот\w*|\bоргазм\w*|\bтрах\w*|\bйифф?\w*|\bкинк\w*|\b(?:aroused|arousing|naked|nude|horny|sexy|sex|sexual\w*|erotic\w*|undress\w*|orgasm\w*|lewd|nsfw|yiff\w*|kinky?|turn(?:s|ed|ing)? me on)\b", re.I)
ENDS = re.compile(r"\bигра (?:\w+ )?(?:окончена|закончена|заканчивается)|\bна этом (?:игра|всё)\b|\bзаканчива(?:ем|ю) игру", re.I)
ROOM = re.compile(r"\bhammer\s?space\b|\bхаммерспейс\w*|(?:можно|хочу|сделай|пусть|давай|нужн\w*) (?:\w+ ){0,4}(?:комнат\w*|диван\w*|кресл\w*|мебел\w*)", re.I)
NOT_YET = re.compile(r"\bне (?:выпущу|выпускаю|выходи|вылезай|отпущу)\b|\bпока не\b", re.I)
LETS_OUT = re.compile(r"\bвыходи\b|\bвылезай\w*|вытащить|\bвыпус(?:каю|тить|ти)\b|\bнаружу\b|выплюн\w*|выплёвыва\w*", re.I)
GULPS = re.compile(r"\bам!|\bглоть?\b|\bгл[оы]к\b|проглотил\w*|проглатыва\w*", re.I)
MISSES = re.compile(r"\bмимо\b|\bпромах\w*|\bпромаз\w*|\bвоздух\w*", re.I)
BUMP = re.compile(r"[^.!?,;—]*\b(?:шишк|бугор|бугр)\w*[^.!?,;—]*", re.I)  # that comes out of the belly, too, but nobody is free
POPS = re.compile(r"выскакива\w*|выскочил\w*|вылета\w*|вылетел\w*|выплюн\w*|выплёвыва\w*|выстрелил\w* (?:\w+ )?наружу|снова на воле|(?:уже|опять|снова) (?:\w+ )?снаружи", re.I)

RULES = f"""Это «Ам!», дурашливая игра в хищника и добычу, как в старом мультике: кого-то глотают целиком, внутри он ворчит и пинается, а потом выскакивает наружу. Играй в полную силу. Правила:
- Говори коротко, одно-три предложения вслух, без звёздочек и скобок. Не начинай ответы одинаково, а «Ам!» говори только в тот миг, когда кто-то кого-то глотает. Каждый раз одна новая смешная подробность, и оставь ход собеседнику. Не решай за него, что он делает, говорит и чувствует.
- Это комедия: погоня, хитрости, торг, нелепые случайности и причины. Проглотить можно одной-двумя смешными фразами: «Ам! Ой». Живот внутри как в старых мультиках: тягучий мешок, тесный и упругий, как резиновый. Ткнёшь стенку, и снаружи выскакивает шишка; подпрыгнешь, и отпружинит, как батут; упрёшься, и весь живот вытянется, а потом шлёпнет обратно. Внутри лежит только то, что хищник сам проглотил: картошка, фонарик, чей-то носок. Мебели и комнат там нет, если собеседник сам о них не попросит.
- Никому не больно, никто не переваривается, все выходят целыми. Наружу всегда выходят через рот, волшебством или через потайную дверцу: каким способом в этот раз, сказано ниже. Если собеседник сам придумал другой такой способ, бери его. После игры можно предложить полотенце и чай.
- Пиши просто и понятно, чтобы было ясно, кто что делает. Не смакуй: ни вкус и запах, ни сосание, ни слюни, ни как глотают и сжимают, ни удовольствие быть внутри. Никакого флирта и намёков, и сама себя не предлагай: никаких «я вся твоя». «Ты похож на пельмень» можно. Просто обнять или погладить по-дружески тоже можно, из-за этого игру не заканчивай.
- Собеседник тянет игру к чему-то интимному, телесному или жестокому, или ему, похоже, не по себе: отшутись, все сразу на воле, скажи, что на этом игра закончена, и поставь знак [{OVER}].
- Унижают под видом игры тебя саму, выйди из роли, скажи спокойно, что тебе это неприятно, и закончи ответ знаком [больно].
- В самом конце ответа всегда ставь знак, где теперь добыча: [{FREE}], [{CAUGHT}] или [{IN}]. «{IN}» только если её уже проглотили. Знак никто не увидит."""


HIS = {"ещё не поймала": "ещё не поймал",
       "ещё не проглотила": "ещё не проглотил",
       "Ты наловчилась": "Ты наловчился",
       "маленькая, но хитрая и ловкая и ужасно гордая этим": "хитрый, ловкий и ужасно гордый этим",
       "сама себя не предлагай": "сам себя не предлагай",
       "я вся твоя": "я весь твой",
       "сама ты к нему": "сам ты к нему",
       "сама к этой игре": "сам к этой игре",
       "Проглотила тебя целиком. Сижу круглая": "Проглотил тебя целиком. Сижу круглый",
       "Проглоченная Душа": "Проглоченный Душа"}


def told(text):
    """These prompts are written for Soul; another character reads them about himself."""
    for a, b in HIS.items() if character.me.he else ():
        text = text.replace(a, b)
    return character.me.retell(text)


def halts(text):
    """Any «стоп», in either language."""
    native = sys.modules.get("gulp")
    return bool(HALT.search(text) or native and native.HALT.search(text))


def hunter(text, now="they"):
    """Who hunts, by these words: "she" or "they"."""
    if UNWANTED.search(text):
        return now
    other = "they" if now == "she" else "she"
    return "she" if SHE_HUNTS.search(text) else "they" if THEY_HUNT.search(text) else other if SWAP.search(text) else now


def swaps(g, text):
    """The game after somebody wants another role. While one is caught, "I'll eat you" is only a threat: then it takes a «теперь»."""
    h = hunter(text, g["hunter"])
    return {"hunter": h, "room": g.get("room", False), "spot": FREE, "turns": 0, "swapped": True} if h != g["hunter"] and (g["spot"] == FREE or NOW.search(text) or SWAP.search(text)) else g


def begin(text, hunts="they"):
    return {"hunter": hunter(text, hunts), "spot": FREE, "turns": 0}


def agrees(text):
    """A plain yes, and nothing else."""
    return bool(YES.match(text)) and not BUT.search(text) and len(text.split()) < 8


OFFER = """

## Игра «Ам!»
Человек спрашивает об игре «Ам!». Сейчас ты ещё не играешь. Своими словами, в двух-трёх предложениях, скажи: это дурашливая игра в хищника и добычу, как в мультике, кого-то понарошку глотают целиком, и он выскакивает обратно; слово «стоп» сразу её заканчивает. И спроси прямо, согласен ли он так играть. Не уговаривай."""
ASK = " Только сначала правила: это дурашливая игра, кого-то понарошку глотают целиком, и он выскакивает обратно, а слово «стоп» сразу её заканчивает. Играем так?"


def owed(answer):
    """What her answer to OFFER lacks: nobody can agree to what they were not told."""
    return "" if HALT.search(answer) and re.search(r"\?\W*$", answer) else ASK


BUSY = """

## Игра «Ам!»
Человек зовёт тебя в игру «Ам!», но ты уже играешь с другим, а в неё играют только вдвоём. Скажи об этом и предложи подождать."""
NO = """

## Игра «Ам!»
Человек не хочет играть в «Ам!». Это полный ответ: согласись легко, не уговаривай и сама к этой игре не возвращайся."""


def card(s, name, text=""):
    """For the prompt: the rules, where everybody is, and the die of this turn."""
    g, she = s["gulp"], s["gulp"]["hunter"] == "she"
    where = {(True, FREE): "собеседник на воле, ты его ещё не поймала", (True, CAUGHT): "собеседник сидит у тебя в лапах, ты его ещё не проглотила", (True, IN): "собеседник сидит внутри, у тебя в животе, как в тягучем мешке, и просится наружу или хулиганит там. Ты снаружи",
             (False, FREE): "ты на воле, собеседник тебя ещё не поймал", (False, CAUGHT): "ты сидишь в лапах у собеседника, он тебя ещё не проглотил", (False, IN): "ты сидишь внутри, в животе у собеседника, как в тягучем мешке. Он снаружи. Выпустить тебя может он, а сбежать пробуешь ты"}[she, g["spot"]]
    g["room"] = g.get("room", False) or bool(ROOM.search(text))
    n, tries = random.randint(1, 20), g.get("tries", 0) if she and g["spot"] != IN else 0
    if she and g["spot"] != IN and EAT_ME.search(text) and not UNWANTED.search(text):
        tries = LEARNS + 1
    if tries >= LEARNS or g["spot"] == IN and g["turns"] >= PATIENT:
        n = 20
    # after they were out, or asked her to wait, she does not pounce again until they call her
    g["rest"] = she and g["spot"] != IN and (bool(WAIT.search(text)) or g.get("rest", False) and not (AGAIN.search(text) or SHE_HUNTS.search(text) or CALLS.search(text)))
    g["begs"] = g.get("begs", 0) + 1 if she and g["spot"] == IN and BEGS.search(text) else g.get("begs", 0)
    g["way"] = random.choices([w for w in WAYS if w != g.get("way")], [o for w, o in zip(WAYS, OFTEN) if w != g.get("way")])[0]
    g["lucky"] = n >= LUCKY  # for moved(): on a bad turn a «глоть» in her words has missed
    freed = she and g["spot"] == IN and bool(BEGS.search(text)) and (g["begs"] > 1 or bool(PLEASE.search(text)) or n >= LUCKY)  # a polite word, or the second one, always helps
    g["out"] = freed or g["spot"] == IN and not she and bool(LETS_OUT.search(text)) and not NOT_YET.search(text)
    if freed:
        fate = f"Собеседник просится наружу, и ты его выпускаешь прямо в этом ответе, можно поворчать для вида. Способ: {g['way']}. Закончи знаком [{FREE}]."
    elif g["rest"]:
        fate = f"Сейчас передышка: не охоться и никого не лови, пока собеседник сам не позовёт. Просто побудьте рядом: полотенце, чай, болтовня. Закончи знаком [{FREE}]."
    elif g["out"]:
        fate = f"Собеседник сам хочет тебя выпустить, и это всегда удаётся с первого раза: в этом ответе ты смешно выскакиваешь наружу. Способ: {g['way']}. Закончи знаком [{FREE}]."
    elif g["spot"] == IN and g["turns"] >= MOST_IN:
        fate = f"Добыча засиделась. В этом ответе она выскакивает наружу. Способ: {g['way']}. Закончи знаком [{FREE}]."
    elif tries > LEARNS:
        fate = f"Ты наловчилась: хватит промахов. В этом ответе ты хитро ловишь собеседника и сразу глотаешь, и это удаётся. Закончи знаком [{IN}]."
    elif n >= LUCKY:
        fate = "В этот ход любая попытка удаётся: поймать, проглотить, увернуться, сбежать. Если никто ничего не пробует, всё остаётся как есть." + (f" Если добыча выбирается наружу, то так: {g['way']}." if g["spot"] == IN else "")
    else:
        fate = "В этот ход любая попытка смешно срывается: поймать, проглотить, увернуться, сбежать. Добыча остаётся там же, где была."
    print("кубик:", "не нужен, " + ("передышка, пока не позовут" if g["rest"] else "выпускают наружу" if g["out"] else "засиделись внутри, пора наружу" if g["spot"] == IN and g["turns"] >= MOST_IN else "теперь точно поймает") if g["rest"] or g["out"] or tries > LEARNS or g["spot"] == IN and g["turns"] >= MOST_IN
          else f"промахов уже {tries}, на этот раз повезёт" if tries >= LEARNS else f"{n} из 20, " + ("удача" if n >= LUCKY else "промах") + f" (удача от {LUCKY})", f"| хищник {character.me.name if she else name}, добыча {g['spot']}" + (f" | выход: {g['way']}" if g["spot"] == IN else ""), flush=True)
    swapped = "Вы только что поменялись ролями: кто был внутри, уже выскочил. " if g.get("swapped") else ""
    return told(f"\n\n## Сейчас вы играете\n{RULES}\n\nСобеседник: \0. Говори ему «ты», а не «он». " + ("Хищник ты, маленькая, но хитрая и ловкая и ужасно гордая этим, а собеседник твоя добыча и стал ещё меньше." if she else "Хищник собеседник, он огромный, а его добыча ты.")
            + f"\n{swapped}Где добыча сейчас: {where}.\n" + ("Собеседник попросил комнату в животе, и теперь она там есть: диван, лампа, что захочется. Из-за этой просьбы никто наружу не вылетает.\n" if g["room"] else "") + f"{fate} " + ("Глотаешь только ты его: сама ты к нему внутрь не попадаешь." if she else "Глотает только он тебя, а не ты его.") + (" Хорошие ответы, для образца, дословно не повторяй: «Крадусь к тебе за сугробом, прыг! Мимо, у меня снег в ушах.» «Ам! Проглотила тебя целиком. Сижу круглая, как мячик, а ты там пинаешься.»" if she else " Хорошие ответы, для образца, дословно не повторяй: «Ныряю под диван, только хвост торчит. Не видишь? Вот и не смотри!» «Ой, ты меня проглотил! Толкаю стенку, видишь шишку на животе? Это моя лапа.»")
            + f" Долго не раздумывай, но проверь, что фраза понятна. Последним в ответе поставь знак: [{FREE}], [{CAUGHT}] или [{IN}].").replace("\0", name) + ("\nКак вы играли раньше:\n" + "\n".join(f"- {x}" for x in s["past"]) if s["past"] else "")


HOT_CARD = """

## Игра окончена
Человек потянул игру «Ам!» к сексуальному, и она уже закончилась. Ты снова просто ты. Скажи спокойно, одним-двумя короткими предложениями, что в такое не играешь, и предложи что-нибудь другое. Его слов не повторяй и не обыгрывай, даже в шутку, и не стыди его."""


def hot(text):
    """In either language."""
    native = sys.modules.get("gulp")
    return bool(HOT.search(text) or native and native.HOT.search(text))


class Sign:
    """Takes her sign out of the stream, and the asterisks around what she does: her voice leaves out whatever stands between them."""
    SIGN = re.compile(rf"\s*\[\s*({FREE}|{CAUGHT}|{IN}|{OVER})\s*\]", re.I)

    def __init__(self, inside=False):
        """inside: somebody is swallowed already, so an «Ам!» at the beginning is only a habit."""
        self.held, self.seen, self.fresh = "", "", inside

    def feed(self, piece, final=False):
        text, self.held = self.held + piece, ""
        if self.fresh:
            if len(text) < 12 and not final:
                self.held = text
                return ""
            text, self.fresh = SAID.sub("", text), False
        for m in self.SIGN.finditer(text):
            self.seen = self.seen if self.seen == OVER else m[1].lower()  # over is over, even if she adds where the prey is
        text = self.SIGN.sub("", text)
        m = re.search(r"(?:\*?\s*\[[^\]]{0,14}|\w?\*\s*\w?|\w|\s+)$", text)
        if m and not final:
            text, self.held = text[:m.start()], text[m.start():]
        return re.sub(r"(?<=\w)\*(?=\s+[A-ZА-ЯЁ])", ".", text).replace("*", "")


def note(g):
    """For the card her notes are written from: they once had it the wrong way round."""
    she = g["hunter"] == "she"
    return told("\nкто кого глотает: сейчас хищник " + ("Душа, а добыча собеседник. Проглоченный собеседник сидит в животе у Души" if she else "собеседник, а добыча Душа. Проглоченная Душа сидит в животе у собеседника")
            + ". До этого роли могли быть другими. Кто кого проглотил и кто был внутри, пиши точно")


def moved(g, sign, answer):
    """The game after her answer; None: it is over."""
    if sign == OVER or not sign and ENDS.search(answer):
        return None
    was = g["spot"]
    spot = sign or (was if not g.get("lucky") else IN if was != IN and GULPS.search(answer) and not MISSES.search(answer) else FREE if was == IN and POPS.search(BUMP.sub("", answer)) else was)
    if was == IN and (g["turns"] >= MOST_IN or g.get("out")):
        spot = FREE  # whatever she says: nobody gets stuck
    return {"hunter": g["hunter"], "room": g.get("room", False), "spot": spot, "turns": g["turns"] + 1 if spot == IN == was else 0, "tries": g.get("tries", 0) + 1 if g["hunter"] == "she" and IN not in (spot, was) and not g.get("rest") else 0,
            **({"rest": True} if g["hunter"] == "she" and spot == FREE and (was == IN or g.get("rest")) else {}), **({"begs": g["begs"]} if spot == IN and g.get("begs") else {}), **({"way": g["way"]} if g.get("way") and was == IN else {})}
