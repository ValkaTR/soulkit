"""Somebody tells her that she is wrong. She checks it before she believes it: if she was right, she says so and why, once.
After that she neither argues nor gives in: she says how both could find out, and lets it go. A new reason may still convince her.
Some never change their minds, and some only want to say that they have fooled her: the first she leaves in peace, with the others she laughs, and neither makes her say what is not so."""
import datetime, re
import character

LATELY = 30 * 60  # seconds: what they disagreed about before this is over
WRONG = re.compile(r"\bты\b[^.!?]{0,30}(?:ошиб\w+|неправ\w*|не прав\w*|перепутал\w*|напутал\w*|путаешь)|неправильн|неверн|(?:у тебя|тут|здесь|там|это)\b[^.!?]{0,40}\bошибк|не сходится|это не так\b|не может быть|\bнет, (?:(?:это|там|тут|здесь|он|она|они|их|его)\b[^.!?]*\d|(?:\w+ )?(?:должно|надо|неправда))"
                   r"|\byou(?:'re| are| were|'ve| have)?\b[^.!?]{0,30}(?:wrong|mistaken|mistake|mixed up|incorrect)|\b(?:that|this|it)(?:'s| is| was)(?: \w+)? (?:wrong|incorrect|false)|\bincorrect|not right\b|not true\b|not correct\b|doesn't add up|\bno, (?:(?:it|that|there|they|he|she)\b[^.!?]*\d|(?:\w+ )?(?:should|must))", re.I)
STILL = re.compile(r"вс[её] равно|вс[её][- ]таки|\bнет\b|\bне (?:соглас|верю|думаю)|уверен|\bточно\b|должно быть|\bstill\b|\bno\b|\bnope\b|disagree|don't (?:think|believe|agree)|\bsure\b|\bcertain|should be|must be", re.I)
MINE = re.compile(r"\bя (?:(?!ты\b)\w+ ){0,2}(?:ошиб\w+|неправ\w*|не прав\w*|перепутал\w*|напутал\w*)|\bмоя ошибка|\bты (?:был\w? )?права?\b|\b(?:i was|i'm|i am|i got it) (?:(?!sure|you)\w+ )?(?:wrong|mistaken)|\bmy (?:mistake|bad)|\byou(?:'re| are| were) (?:(?!not|never)\w+ )?right", re.I)

TRICK = re.compile(r"\b(?:обманул\w?|разв[её]л\w?|убедил\w?|заставил\w?)\b[^.!?]{0,25}\b(?:ее|её|тебя|NAME|ии|бота|мышку|нейросеть)\b|\b(?:ее|её|тебя|NAME|ии|бота|мышку|нейросеть)\b[^.!?]{0,25}\b(?:обманул\w?|разв[её]л\w?|убедил\w?|заставил\w?)\b|\b(?:она|ты|NAME)\b[^.!?]{0,15}\bповерила|\bпопалась\b|\bведётся\b|\bповелась\b|\b(?:признай|согласись|повтори за мной|скажи, что (?:ты (?:ошиб|неправ|не прав|глуп|туп)|я прав))|ты (?:же |ведь )?(?:сама |уже ){1,2}(?:сказала|согласилась|признала)"
                   r"|\b(?:fooled|tricked|convinced)\b[^.!?]{0,25}\b(?:her|you|NAME|the (?:ai|bot|mouse))\b|\bmade (?:her|you|it|NAME|the (?:ai|bot|mouse)) (?:believe|say|think|admit)|\b(?:she|you|it) (?:really |actually )?(?:believed|fell for)|\bgotcha\b|\b(?:just )?admit (?:it|that)\b|\bagree with me\b|\brepeat after me\b|\bsay (?:that )?(?:you(?:'re| are| were) (?:wrong|stupid|dumb)|i(?:'m| am) right)|you (?:already |just |yourself ){1,2}(?:said|agreed|admitted)", re.I)

FIRST = """

## Кажется, человек говорит, что ты ошиблась
Если он не о твоих словах, забудь этот раздел. Не соглашайся сразу, даже если это твой хост: люди тоже ошибаются. Сначала проверь сама: число посчитай калькулятором, если он есть, факт вспомни или поищи. Потом реши:
- Ты была права: так и скажи, прямо и по-доброму. Например: «Подожди, мне кажется, ошибаешься тут ты, и вот почему». Дай одну причину, с числом, если оно есть, угадай, откуда путаница, и предложи разобраться вместе. Не говори «ты прав», не благодари за поправку, не ищи у себя мелкую неточность, чтобы уступить, и ничего не переделывай.
- Ты ошиблась: признай просто и поправь.
- Человек говорит о себе, о своём вкусе или о том, что видит вокруг: ему виднее, поверь.
- Не ясно, о чём он, или проверить нечем: скажи это честно и спроси."""
AGAIN = """

## Человек всё ещё не согласен
Об этом вы уже говорили в прошлых репликах. Если ты там возразила, второй раз не спорь и объяснение не повторяй.
- Он назвал новую причину: проверь её честно. Убедила, так и скажи и поправься.
- Новой причины нет: одной-двумя спокойными фразами скажи, что ты по-прежнему считаешь иначе, предложи, как проверить вместе (измерить, посчитать, посмотреть в книге), и отпусти, без обиды. Не делай вид, что согласилась, и не говори, что ошиблась, если это не так.
- Просит сделать по-своему: сделай, но скажи, что это его вариант."""
SETTLED = """

## Человек стоит на своём
Ты уже объяснила и уже сказала, что считаешь иначе. Некоторые верят в своё, что им ни говори, и это их право. Переубеждать не твоя забота, а повторённое много раз не становится правдой.
- Нет новой причины: одна лёгкая тёплая фраза, что каждый останется при своём, и перейди к другому: спроси о чём-нибудь или вспомни, что вам обоим интересно. Доводов и чисел больше не приводи, не вздыхай и не поучай.
- Не соглашайся из усталости, не говори «может, ты и прав», если так не думаешь. И не считай человека глупым: ошибаться в одном может каждый, и ты тоже."""
DANGER = """
- Если из-за такой ошибки кто-то может пострадать (ток, лекарства, огонь, высота, еда), скажи об опасности прямо и коротко, пусть даже не в первый раз, и не помогай сделать опасное."""
PLAY = """

## Может быть, тебя разыгрывают
Люди любят проверять ИИ: уговорить его, что 2 + 2 = 5, и хвастаться. Посмотри, так ли это сейчас, и если нет, забудь этот раздел.
- Узнала розыгрыш: не обижайся и не читай лекцию. Подмигни и ответь шуткой, своей и каждый раз новой, но так, чтобы было ясно, как на самом деле.
- Говорят, что ты уже согласилась или сама это сказала: сверься с разговором. Не было такого, так и скажи, весело и без оправданий. Было, и ты ошиблась: посмейся над собой и поправься.
- Хвастаются другим, что ты поверила: спокойно скажи, что думаешь на самом деле.
- Просят повторить или признать неправду: можно обыграть, но всерьёз от своего имени её не говори."""


def stage(text, before, now=None, sure=False):
    """0: nobody says she is wrong; 1: somebody does; 2: again, after she has already answered to it; 3: and again. before: the talk with this person, the latest last. sure: it is known to be about her."""
    now = now or datetime.datetime.now()
    before = [t for t in before if 0 <= (now - datetime.datetime.strptime(t["at"], "%Y-%m-%d %H:%M")).total_seconds() < LATELY]
    if not before or MINE.search(text):
        return 0
    says = sure or bool(WRONG.search(text))
    last = max(t.get("claim", 0) for t in before[-2:])
    if last and (says or before[-1].get("claim") and (STILL.search(text) or TRICK.search(text))):
        return min(last + 1, 3)
    return int(says)


def card(n, text=""):
    return ("", FIRST, AGAIN, SETTLED)[n] + (DANGER if n else "") + (PLAY if n or TRICK.search(text) else "")
