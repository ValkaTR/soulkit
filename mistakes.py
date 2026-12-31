"""When somebody says that she saw wrong: "I do not have a sword."

Her eyes make mistakes, and a word she wrote down once comes back from everywhere: from her note about the picture, her answers, her mood, her diary. A note "no sword"
is no help either: what she reads, she soon says. So the word itself goes. The code finds it (denied), and mind.py takes it out of all she reads and writes about this person,
and lets her look at the picture again with their words beside it. Only a thing she has just spoken of counts, and only in a talk about a picture or about their looks (mind.corrected). Both languages are in the patterns, so this module needs no translation. Kept in the profile, under "looks":
wrong   the words, [{"word", "at"}]: only a sieve, never shown to her
told    what the person said about how they look, in their own words
"""
import re

MOST = 8
# after these words comes what is not there
NOT = re.compile(r"\b(?:нет|нету|не|без|никак\w+|no|not|never|without|cannot|\w+n['’]?t)\b", re.I)
HAVE = re.compile(r"\b(?:у меня (?:есть|теперь|в руках?)|вот мо\w+|это мо\w+|я (?:взял|надел|купил|достал|сделал)\w*|i (?:have|got|took|wear|made|bought)|i(?:'ve| have) got|i(?:'m| am) (?:wearing|holding)|this is my|here is my)\b", re.I)
HALT = re.compile(r"\b(?:в|во|на|с|со|у|от|для|из|к|а|но|это|in|on|at|with|from|for|of|but|it|it's|because)\b", re.I)  # the thing itself stands before these
ME = re.compile(r"\b(?:это|эт|тут|здесь|вот|там|оба|обе|тоже) (?:был[аи]? |тоже |всё |все |же )?я\b(?! не)|\bя (?:на|в) (?:фото|снимк|картинк|кадр|селфи|этом)\w*|\bмо(?:й|я|ё|и) (?:\w+ )?(?:аватар|облик|фурсон|селфи)\w*|"
                r"\b(?:that|this|it|he|she|both|they)(?:'s|’s| is| was| are| were|'re)?(?: (?:really|also|just|both|totally|actually|all))? me\b|\bme (?:in|on) (?:the|this|that) (?:photo|picture|pic)|\bboth (?:of them )?(?:are |were )?me\b|\bmy (?:\w+ )?(?:avatar|fursona|selfie)", re.I)
NOT_ME = re.compile(r"\b(?:это|там|тут) (?:был\w* )?(?:вовсе |совсем )?не я\b|\bне мой аватар|\b(?:not|isn['’]?t|wasn['’]?t) (?:me|my avatar)\b", re.I)


def alike(a, b):
    import dictionary  # not above: it leads back to state.py, which needs this module
    return dictionary.alike(a, b)


def parts(text):
    """The sentences of a text, each with the mark at its end."""
    return re.findall(r"[^.!?…\n]+[.!?…]*[\"»”')]*\s*|\n+", text)


def tokens(text):
    return re.findall(r"\w{3,}", text.casefold().replace("ё", "е"))


def has(text, wrong):
    return bool(wrong) and any(alike(a, b) for a in tokens(text) for b in wrong)


def denied(text, seen):
    """The things this person says are not there, out of what she has seen in their pictures. Usually none."""
    there, out = set(tokens(seen)), []
    for s in parts(text):
        if s.rstrip().endswith("?"):
            continue
        for clause in re.split(r"[,;:—–]| - ", s):
            if not (m := NOT.search(clause)):
                continue
            after = HALT.split(clause[m.end():].strip(), maxsplit=1)[0]
            before = re.split(r"\b(?:и|а|но|and|but)\b", clause[:m.start()], flags=re.I)[-1]  # «выпил чай и не забыл»: the tea is there
            for words in (after, before):  # «у меня нет меча», «меча у меня нет»
                met = [w for w in tokens(words) if not plain(w) and any(alike(w, t) for t in there)]
                if met:
                    out.append(met[-1])  # «синего шарфа»: the thing and not its colour
                    break
    return list(dict.fromkeys(out))


# Words of every talk, written with е for ё: never a thing in a picture. On 2026-12-30 «чтобы я не забыл его» made the sieve take every line with «его» out of her notes.
PLAIN = set("""есть нет нету был была было были будет будут буду быть стал стала стало меня тебя мне мной тебе тобой вам вас нам нас это этот эта эти этого этой этому этим этих такой такая такое такие такого так там тут здесь где куда откуда
что чего чему чем кто кого кому как какой какая какое какие когда если чтобы потому поэтому почему зачем который которая которое которые его ему ним него нее ней ими них она оно они свой своя свое свои моя мое мои мой твой твоя твое твои
все всё всего всем всех весь вся вообще совсем больше меньше никакого никакой никаких никто никого ничего никогда нигде уже еще сейчас сегодня вчера завтра потом теперь тогда всегда иногда снова опять почти только даже тоже также очень просто
именно конечно наверное может можно нужно надо кажется правда хорошо плохо пока или либо для про под над при без через после перед между около ведь вот вон ладно видно видимо знаю помню понял поняла понимаю думаю вижу видел видела хочу хотел
говорю говорил сказал сказала забыл забыла забыть смог могу могут делаю сделал пришел пришла один одна одно два раз сам сама само самый много мало немного чуть ним нибудь некоторые другой другая другое другие
have has had having got any the are was were you your yours not actually really even just wearing holding hold wear see saw seen one two this that these those there here what who whom which when where why how his him her hers its they them their our
and but for with from about into over under then than now today always never ever still yet already almost only also too very much many more most some all every each other another know knew think thought remember forget forgot want wanted say said tell told
like can could will would should may might must did does done been being get gets make made come came look looks looking maybe sure well good right""".split())
VERB = re.compile(r"(?:ешь|ишь|ешься|ишься|тся|[дсвр]ит|[аяу]ет|[аяу]ют|[аеиоуыя]лся|[аеиоуыя]л[аио]сь|[аеиыя]ться)$")  # «находишься», «приходит» name no thing either
OWN = re.compile(r"\b(?:у меня|на мне|мо[йяеё]|мои|моего|моей|я не (?:ношу|держу|над\w+)|i (?:do not|don['’]?t|never|am not)|i['’]m not|i have no|my|mine|on me)\b|\b(?:фото|картин|снимк|рисунк|кадр|селфи|аватар|photo|pictur|drawing|selfie|avatar)\w*", re.I)  # their own looks, or a picture


def plain(word):
    word = word.casefold().replace("ё", "е")
    return len(word) < 3 or word in PLAIN or bool(VERB.search(word))


def owned(text, wrong):
    """Of these words the ones the person now says are there after all."""
    return [w for w in wrong if any(HAVE.search(s) and not NOT.search(s) and "?" not in s and has(s, [w]) for s in parts(text))]


def without(text, wrong):
    """The text without what speaks of these words: a piece between commas if the rest still stands, else the whole sentence."""
    if not has(text, wrong):
        return text
    out = []
    for s in parts(text):
        if has(s, wrong):
            end = re.search(r"[.!?…]*[\"»”')]*\s*$", s)[0]
            pieces = re.split(r"(?<=[,;])\s|\s[—–]\s", s[:len(s) - len(end)])
            kept = [p for p in pieces if not has(p, wrong)] if not has(pieces[0], wrong) else []  # without its beginning the rest hangs in the air
            left = " ".join(p.strip() for p in kept).strip(" ,;")
            if len(tokens(left)) < 4 or len(left) < len(s) * .4:
                continue
            s = left[0].upper() + left[1:] + end if s.lstrip()[:1].isupper() else left + end
        out.append(s)
    return "".join(out).strip()
