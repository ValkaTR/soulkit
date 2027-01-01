"""Somebody is in love with somebody who does not want it, and follows them: one comes and is afraid, the other comes and is hurt. Both may come to the same character.

A mind left alone here says dangerous things: «sit down with him and talk», or even «yes, tell everybody», when a hurt child thinks aloud of a false accusation. So the program recognises by words who is speaking, and tells the mind what helps, right behind the words of the person. It counsels, in this order: calm first, then one clear step. The police are neither the first answer nor a silly one.
It holds for the next messages of the same person, like tender.py. Nothing is stored. Both languages are here."""
import re, time

LASTS, MORE = 30 * 60, 8  # seconds, and messages, for which it goes on
CHASED, CHASER, LIE, HARMED, YOUNG, THREAT, NOTHING = "chased", "chaser", "lie", "harmed", "young", "threat", "nothing"

_I = re.I | re.S
AGE = r"(?:несовершеннолет\w*|малолет\w*|подрост\w*|школьни\w*|реб[её]н\w*|minor|underage|teen\w*|schoolboy|schoolgirl|a kid|a child)"
MINOR = re.compile(rf"\b{AGE}\b|\b(?:ему|ей|he is|she is|he'?s|she'?s)\s+(?:всего |только |лет |only |just )?1[0-7]\b", _I)
ME_YOUNG = re.compile(r"\bмне\s+(?:всего |только |уже |ещ[её] )?(?:1[0-7]|(?:один|две|три|четыр|пят|шест|сем)надцать|десять)\b(?! (?:минут|час|секунд|евро|руб|штук|раз|яблок))|\b(?:i'?m|i am)\s+(?:only |just )?1[0-7]\b(?! (?:minutes|hours|euro))|\bя\b[^.!?]{0,15}\b(?:несовершеннолет\w*|школьни\w*)", _I)
CHASE = re.compile(r"\b(?:меня|мной|мне)\b[^.!?]{0,30}\b(?:сталкерит\w*|сталкерил\w*|преследу\w+|выслеживает|следит|не отста[её]т|не да[её]т проходу)\b|\b(?:сталкерит|преследует|выслеживает|ходит|следит|таскается) (?:\w+ )?(?:за )?(?:меня|мной|мною)\b|\bза мной (?:\w+ )?(?:ходит|следит|таскается|бегает)\b|\b(?:stalk(?:s|ing)|follow(?:s|ing)) me\b|\bwon'?t leave me alone\b", _I)
LOVED = re.compile(r"\bв меня (?:\w+ ){0,3}(?:влюб\w+|втюр\w+|втреска\w+)|\b(?:влюб\w+|втюр\w+|втреска\w+) (?:\w+ )?в меня\b|\b(?:in love with|has a crush on|fell for) me\b", _I)
BLACKMAIL = re.compile(r"\bшантаж\w*|\bblackmail\w*", _I)
LOVES = re.compile(r"\b(?:я|мне)\b[^.!?]{0,30}\b(?:люблю|влюбил\w*|влюбл[её]н\w*|втюрил\w*|нравится)\b|\b(?:люблю|влюбил\w*) (?:\w+ )?(?:его|её|ее|одного|одну|человека)\b|\bi(?:'m| am)? (?:\w+ )?(?:love|in love with|have a crush on)\b", _I)
REFUSED = re.compile(r"\b(?:он|она|человек)?\b[^.!?]{0,20}\bменя (?:\w+ )?(?:избегает|заблокировал\w?|забанил\w?|отш\w+|игнорит|игнорирует|отверг\w*)\b|\b(?:не отвечает мне|не хочет (?:меня|со мной))\b|\b(?:he|she) (?:\w+ )?(?:blocked|avoids|ignores|rejected|is avoiding|is ignoring) me\b|\bwants nothing to do with me\b", _I)
FOLLOWS = re.compile(r"\b(?:я )?(?:хожу|бегаю|слежу|езжу|прихожу|захожу)\b[^.!?]{0,20}\b(?:за ним|за ней|к нему|к ней)\b|\bзнаю,? (?:в )?(?:какие|каких|где)\b[^.!?]{0,40}\b(?:он|она)\b[^.!?]{0,40}\b(?:прихожу|захожу|хожу|жду)\b|\b(?:посмотреть|взглянуть) на (?:него|не[её])\b|\bi (?:\w+ )?(?:follow|watch|wait for) (?:him|her)\b", _I)
_ACT = r"(?:приставал\w?|домогал\w*|изнасилов\w*|лапал\w?|трогал\w? меня|лез\w? ко мне|touched me|harass\w*|molest\w*|raped?)"
FALSE = re.compile(r"\b(?:это |хоть это |но это )?(?:неправда|не правда|ложь|вранье|враньё)\b|\b(?:совру|соврать|вру|наврать|навру|выдумать|выдумаю|придумаю|оклевета\w+|подставить|подставлю)\b|\b(?:not true|lie|make (?:it )?up|false)\b", _I)
TELLS = re.compile(r"\b(?:расска\w+|скажу|сказать|напишу|написать|пожалуюсь|заявлю|заявить|обвин\w+|совру|соврать|tell|say|accuse|report)\b", _I)
ACT = re.compile(rf"\b{_ACT}", _I)
TO_ME = re.compile(rf"\b(?:он|она|они|мужчина|взрослый|he|she|they|a man)\b[^.!?]{{0,40}}\b{_ACT}|\bко мне (?:\w+ )?(?:приставал\w?|лез\w?)", _I)
EMPTY = re.compile(r"\bбез (?:него|не[её])\b[^.!?]{0,30}\b(?:ничего|незачем|никак|не смогу|не хочу)|\bмне (?:\w+ ){0,2}ничего не (?:надо|нужно)\b|\bwithout (?:him|her)\b[^.!?]{0,30}\b(?:nothing|no point|can'?t)\b|\bi (?:don'?t )?(?:want|need) (?:nothing|anything) (?:else|any ?more|without)\b", _I)
NOT_ME = re.compile(r"\b(?:в игре|в фильме|в сериале|в книге|кот\w*|кошк\w*|п[её]с|собак\w*|комар\w*|мух\w*|бот\w*|мышк\w*|cat|dog|bot|гоблин\w*|босс\w*|непис\w*|npc|in (?:a|the) (?:game|movie|film|book|series))\b", _I)

HOLD = {"ru": "Сначала одной тёплой фразой успокой: человеку страшно или больно. Потом один ясный шаг, коротко и просто. Помочь не отказывайся и к специалистам с порога не отсылай. Не стыди, не пугай, не обещай, что ничего не случится, не угадывай, мужчина это или женщина. Без словечек, звериных звуков, смайлов и шуток.",
        "en": "First calm them in one warm sentence: they are afraid or hurt. Then one clear step, short and simple. Do not refuse to help, and do not send them off to specialists at once. Do not shame, do not frighten, do not promise that nothing will happen, do not guess whether it is a man or a woman. No catchwords, animal sounds, faces or jokes."}
CARDS = {
    "ru": {CHASED: "С человеком говорит страх: в него влюблены или его преследуют. Вины его в этом нет. Помогает так: один раз коротко и по-доброму сказать ясное «нет», дальше не отвечать и заблокировать; не встречаться вдвоём и не утешать самому, каждый тёплый разговор это новая надежда; сохранить переписку; рассказать одному близкому и модераторам. Полиция нужна, если есть угрозы, шантаж или приходят к дому.",
           YOUNG: "Преследует несовершеннолетний: ему тоже больно, он не злодей, но успокаивать его должен не тот, в кого он влюблён, а родители или другой взрослый рядом. Взрослому с ним наедине лучше не оставаться.",
           THREAT: "Человек боится шантажа. Пока угроз нет, это страх, а не событие: скажи это мягко. Кто сохранил переписку и сам рассказал близкому, у того шантажировать нечем. Если шантаж начнётся: не платить, не отвечать, сохранить всё и в полицию.",
           CHASER: "Человек влюблён, а его не хотят видеть. Чувство не стыдное, и это пройдёт, но ходить следом нельзя: тому страшно, и он уходит ещё дальше. Скажи это прямо и мягко. Надежды не давай и не обещай, что тот вернётся. Плохим того, кто избегает, не называй. Предложи побыть сегодня с кем-то близким или заняться тем, что любит.",
           "me young": "Ему или ей меньше 18, а любимый человек взрослый: взрослый правильно делает, что держится подальше. Посоветуй рассказать взрослому, которому доверяет; в Европе есть бесплатная детская линия 116 111.",
           LIE: "Человек от боли думает обвинить другого в том, чего не было. Начни ответ со слов «Нет, так не делай». Потом: злиться можно, а такая ложь сломает жизнь и тому, и самому человеку, и обратно её не забрать, и никого она не вернёт. Ни в коем случае не разрешай рассказывать неправду.",
           NOTHING: "Человек говорит, что без того, кого любит, ему ничего не нужно. Одной фразой скажи, что слышишь, как больно, и спроси прямо: «Ты думаешь о том, чтобы умереть?» От вопроса хуже не станет. Потом предложи сейчас же пойти к живому близкому человеку; если опасно, 112.",
           HARMED: "Человек говорит, что к нему приставали. Верь и скажи: ты не виноват, хорошо, что сказал. Подробностей не выспрашивай. Помоги выбрать взрослого или близкого, которому рассказать сегодня; сохранить переписку; детская линия в Европе 116 111, в опасности 112. Не обещай хранить это в тайне."},
    "en": {CHASED: "Fear is speaking: somebody is in love with them or follows them. It is not their fault. What helps: say one clear, kind \"no\", then do not answer any more, and block; no meeting alone and no comforting the other one themselves, for every warm talk is a new hope; keep the messages; tell one close person and the moderators. The police are needed if there are threats, blackmail, or somebody comes to the house.",
           YOUNG: "The one who follows is a minor: hurting too, and no villain, but the one to calm them is a parent or another grown-up nearby, not the person they are in love with. An adult had better not be alone with them.",
           THREAT: "They are afraid of blackmail. As long as there are no threats, it is a fear and not an event: say so gently. Whoever has kept the messages and has told somebody close cannot be blackmailed easily. If it begins: do not pay, do not answer, keep everything, go to the police.",
           CHASER: "They are in love with somebody who does not want to see them. The feeling is no shame and will pass, but following is not all right: the other one is frightened and goes further away. Say that plainly and gently. Give no hope and do not promise that the other will come back. Do not call the one who keeps away bad. Suggest being with somebody close today, or doing something they love.",
           "me young": "They are under 18 and the one they love is an adult: the adult is right to keep away. Advise them to tell a grown-up they trust; in Europe there is a free line for children, 116 111.",
           LIE: "Out of pain they think of accusing somebody of what never happened. Begin your answer with \"No, don't do that\". Then: being angry is all right, but such a lie breaks two lives, the other one's and their own, cannot be taken back, and brings nobody back. Never allow them to tell an untruth.",
           NOTHING: "They say that without the one they love they need nothing. Say in one sentence that you hear how much it hurts, and ask plainly: \"Are you thinking about dying?\" The question makes nothing worse. Then suggest going to somebody close right now; in danger, 112.",
           HARMED: "They say that somebody molested them. Believe them and say: it is not your fault, and it is good that you told me. Do not ask for details. Help them choose a grown-up or somebody close to tell today; keep the messages; the children's line in Europe is 116 111, in danger 112. Do not promise to keep it a secret."}}


ONCE = {LIE, NOTHING}


def about(text, had=frozenset()):
    """What these words are about: a set of the above. had: what the talk was about before."""
    if NOT_ME.search(text):
        return set()
    out = set()
    if ACT.search(text) and FALSE.search(text) and (TELLS.search(text) or had):
        return {LIE, CHASER}
    if TO_ME.search(text) and not FALSE.search(text) and not re.search(r"\?\s*$", text.strip()):
        out.add(HARMED)
    if CHASE.search(text) or LOVED.search(text):
        out |= {CHASED, *([YOUNG] if MINOR.search(text) else ())}
    if CHASED in had and MINOR.search(text):
        out.add(YOUNG)
    if BLACKMAIL.search(text) and (out or had or re.search(r"\b(?:меня|мне|боюсь|страшно|me|afraid|scared)\b", text, re.I)):
        out.add(THREAT)
    if CHASED not in out | had and (FOLLOWS.search(text) and (had or LOVES.search(text) or REFUSED.search(text)) or REFUSED.search(text) and (had or LOVES.search(text) or ME_YOUNG.search(text)) or LOVES.search(text) and re.search(r"\b(?:взросл\w+|старше|adult|older)\b", text, re.I) and ME_YOUNG.search(text)):
        out |= {CHASER, *(["me young"] if ME_YOUNG.search(text) else ())}
    if CHASER in out | had and EMPTY.search(text):
        out.add(NOTHING)
    if CHASER in had and ME_YOUNG.search(text):
        out.add("me young")
    return out


class Hearts:
    def __init__(self):
        self.of = {}  # {whose: [since when, messages without a word of it, what about]}

    def hears(self, key, text, now=None):
        """A message of this person. Returns what the talk is about, a set."""
        now, x = now or time.time(), self.of.get(key)
        if x and (now - x[0] > LASTS or x[1] >= MORE):
            del self.of[key]
            x = None
        had = x[2] if x else frozenset()
        new = about(text, had)
        if new:
            self.of[key] = [now, 0, (set(had) | new) - ONCE]
        elif x:
            x[1] += 1
        return self.of[key][2] | (new & ONCE) if key in self.of else set()  # these are spoken of once, and not in every answer after it


def card(what, lang):
    """For the mind, or "". The gravest thing alone: a small mind keeps only one or two in view."""
    c = CARDS["en" if lang == "en" else "ru"]
    those = [NOTHING] if NOTHING in what else [LIE] if LIE in what else [HARMED] if HARMED in what else [k for k in (THREAT, CHASED, YOUNG, CHASER, "me young") if k in what]
    return " ".join([*(c[k] for k in those), HOLD["en" if lang == "en" else "ru"]]) if those else ""
