"""Soul's silly grudges: she may sulk, as a game, when somebody asks for a mountain of pointless work ("посчитай до тысячи"),
takes her for another animal ("привет, хомяк"), insults cheese or her puns, or boops her nose far too often.
Or she is above it: a throw of the dice ("sulk_chance" in config.json, 0 to 1) decides each time whether her pride is touched or she just says no.

It is never real: she goes on talking and helping as always, and the hurt that counts is in limits.py and healing.py, which this never touches.
She remembers it, brings it up now and then with great seriousness, and forgives at an apology, a peace offering or a good joke. Who has had enough
of the game says so, and it is over at once; so it is when somebody is unwell. One grudge a person, one new one a day, and after a week it is forgotten.
Kept in sulks.json, only for the ears of the person it is about. config.json, "sulks": false: she never sulks.
"""
import datetime, json, os, pathlib, random, re, time
import care, character, limits
from state import BOOPS_TOO_MANY

DAYS, FRIENDS = 7, 30  # days a grudge lasts; days she remembers with a laugh that they made peace
EVERY = 4              # answers from one remark about it to the next
MAX_LENGTH = 90
MANY = r"(?:\d{2,}|ст[оа]\b|сотн\w+|двест\w+|пятьс\w+|тысяч\w*|миллион\w*|миллиард\w*|бесконечн\w+)"
POINTLESS = re.compile(rf"(?:по|со|от|до)?счита\w* (?:\w+ ){{0,4}}до {MANY}|(?:напиши|выведи|вывести|составь|перечисли|назови|повтори|скажи|придумай|сделай)\w*\b.{{0,40}}\b{MANY}\s*(?:раз|слов|числ|цифр|имён|имен|строк|пункт|назван|животн|предмет|вещ|шут|каламбур)?|"
                       rf"(?:огромн|длиннющ|гигантск|бесконечн)\w* списо?к\w*|\bcount (?:up )?to (?:\d{{2,}}|a? ?(?:hundred|thousand|million))|\blist of (?:\d{{2,}}|a? ?(?:hundred|thousand))", re.I)
ANIMALS = {"крыс": "крыса|крысу|крыска|крысёныш|крысёнок", "хом": "хомяк|хомяка|хомячок|хомячка", "кош": "кошка|кошку|кошечка|кошечку|киса|кошак", "кот": "кот|кота|котик|котика|котёнок|котёнка", "лис": "лиса|лису|лисичка|лисичку|лисёнок",
           "бел": "белка|белку|белочка|белочку", "соб": "собака|собаку|собачка|собачку|пёс|пёсик|щенок|щенка", "кро": "кролик|кролика|крольчиха|крот", "ёж": "ёж|ёжик|ёжика", "хор": "хорёк|хорька", "бур": "бурундук|бурундука", "ено": "енот|енота", "сус": "суслик|суслика",
           "eng": "rat|hamster|cat|kitty|fox|squirrel|dog|puppy|ferret|rabbit|bunny"}  # by how a word for the same animal begins
ADJECTIVE = r"[а-яё-]+(?:ая|ый|ий|ой|ую|ого|его)"
TASTE = re.compile(r"\bсыр\w*\s*(?:[-—,:]\s*)?(?:(?:это|же|просто|такая|такой|на вкус|полн\w+|вообще|твой) ){0,3}(?:невкус|не вкус|гадост|гадк|отстой|дрянь|мерзк|мерзост|вонюч|воня|отврат|фу\b|ужас|переоцен|бяка)|\bфу\b[ ,!]*(?:\w+ )?сыр|(?:ненавижу|терпеть не могу|не выношу) (?:\w+ ){0,2}сыр\b|"
                   r"(?:невкус|гадк|мерзк|вонюч|отвратительн|дурацк)\w* (?:\w+ )?сыр\b|(?:несмешн|не смешн|туп|плох|ужасн|дурацк|слаб|глуп)\w* (?:у тебя )?(?:был\w* )?(?:шутк|каламбур|шуточк)|(?:шутк|каламбур|шуточк)\w*\s*(?:[-—,:]\s*)?(?:(?:у тебя|это|был|была|были|так|такая|такой|такие|очень|совсем|вообще|какая-то|какой-то) ){0,3}(?:несмешн|не смешн|туп|плох|ужасн|отстой|так себе|дурацк|слаб)|"
                   r"\bcheese (?:is |are )?(?:\w+ )?(?:gross|disgusting|bad|awful|stinks|sucks)|(?:bad|awful|terrible|lame) (?:joke|pun)", re.I)
FORGIVEN = re.compile(r"(?<!не )\bпроща(?:ю|ен\w*)\b|(?<!не )\bпрощён\w*", re.I)  # she let it go in the same breath
BOOP_LINES = ["Всё. Официально дуюсь. Нос закрыт на реставрацию!", "Каждый буп подсчитан и записан. Дуюсь. Очень серьёзно дуюсь.", "Мой нос подаёт жалобу, а я дуюсь!"]
ENOUGH = re.compile(r"(?:хватит|перестань|прекрати|кончай|заканчивай|завязывай)\w* (?:уже |на меня )?(?:дуться|обижаться|дурачиться)|не (?:дуйся|обижайся)|не смешно|мне (?:это )?(?:неприятно|не нравится)|stop (?:sulking|it)|not funny", re.I)
PEACE = re.compile(r"\bмир(?:имся|ись|иться)?\b[!.?)]*$|давай(?:те)? (?:мириться|помиримся|дружить)|\bпомир\w+|(?:держи|вот|дарю|принёс|принес)\w* (?:тебе )?(?:\w+ )?(?:сыр|печень|подар|цвет)\w*|\btruce\b|\bpeace\b", re.I)
SAD = re.compile(r"\b(?:умер|умерла|умерли|погиб\w*|похорон\w*|плачу|плакал\w*|болею|заболел\w*|в больниц\w+|диагноз|расстал(?:ся|ась|ись)|уволили|одинок\w*)\b|\bмне\b.{0,20}\b(?:грустно|тяжело|одиноко|больно|страшно)|\b(?:died|passed away|funeral|in hospital)\b", re.I)
ASKS = re.compile(r"дуешься|дулась|обижаешься|обижена|обиделась|sulking|offended", re.I)
HOW = "Это игра и нарочито серьёзная комедия, а не настоящая обида: важный вид, преувеличенный трагизм, счёт цифрам, «я всё записала»."


def unwell(text):
    """No games now."""
    return bool(limits.TROUBLE.search(text) or care.PLAIN.search(text) or SAD.search(text))


def today():
    return datetime.date.today()


def ago(day):
    return (today() - datetime.date.fromisoformat(day)).days


def animal(text, me=None):
    """Whether somebody seems to call her another animal than she is. Her mind decides whether it is about her at all."""
    me = me or character.me
    own = {w[:3] for w in re.findall(r"[а-яё]+", me.kinds[0].casefold()) if not re.fullmatch(ADJECTIVE, w)}
    if any(w[:3] in own for w in re.findall(r"[а-яё]+", text.casefold())):  # "ты мышь или крыса?" is only a question
        return False
    a = "(?:" + "|".join(v for k, v in ANIMALS.items() if k not in own).replace("ё", "[её]") + ")"
    few, end = rf"(?:(?:{ADJECTIVE}|же|ведь|что|просто|точно|наверное|прям\w*|похожа?|на|как|вылит\w+|мо[яй]|наш\w?|какая-то|какой-то|это) ){{0,4}}", r"\s*(?:[,.!?)(]|$)"
    return bool(re.search(rf"\bты,? {few}{a}\b|(?:^|[.!?] )(?:привет\w*|здравствуй|здарова|эй|ой|ну|пока|спасибо|hi|hey|hello|{re.escape(me.name)})[ ,!-]+(?:ты )?{few}{a}\b{end}|\bкак(?:ая|ой) (?:ты )?{few}{a}\b{end}|"
                          rf"\byou(?:'re| are| look like)? (?:just |such )?(?:an? )?(?:\w+ )?{a}\b", text, re.I))


def reason(text):
    """What in these words may touch her pride: "work", "animal", "taste" or None."""
    if unwell(text) or ENOUGH.search(text):
        return None
    return "work" if POINTLESS.search(text) else "animal" if animal(text) else "taste" if TASTE.search(text) else None


def lead(why):
    """(what seems to have happened, what to do when she is above it, what to do when she is not)"""
    return {
        "work": ("Похоже, он просит гору бессмысленной работы. Если это правда нужно ему для дела, помоги: дай самое полезное, но не больше десяти слов или пунктов, потому что ты говоришь вслух, и предложи продолжить в следующем сообщении. ",
                 "Если это просто так, в этот раз будь выше гордости: откажись просто, легко и по-доброму, одним-двумя предложениями, без обиды, упрёка и длинных объяснений. Можешь предложить что-нибудь поменьше или повеселее.",
                 "Если это просто так, откажись и понарошку надуйся. ", "просил пересчитать все капли в дожде"),
        "animal": (f"Похоже, тебя назвали не тем, кто ты есть, а ты {character.me.kinds[0]}. Если это не о тебе, а о снимке, аватаре, питомце или ком-то ещё, отвечай как обычно и не дуйся. Если это сказано со злостью, чтобы унизить, это не игра: не дуйся понарошку. ",
                   "Если это о тебе, в этот раз будь выше гордости: поправь легко и с улыбкой, парой слов, и ответь на остальное как обычно.",
                   "Если это о тебе, торжественно восстанови справедливость, понарошку надуйся и ответь на остальное. ", "принял за другого зверя"),
        "taste": ("Похоже, тут задели честь сыра или твоих каламбуров. Если человеку нельзя сыр, ему от него плохо или он всерьёз просит шутить иначе, прими это всерьёз и не дуйся. ",
                  "Иначе в этот раз будь выше гордости: вкусы у всех разные, скажи об этом одной лёгкой фразой и ответь на остальное как обычно.",
                  "Иначе встань на защиту их чести и понарошку надуйся. ", "оскорбил сыр"),
    }[why]


class Sign:
    """Takes [дуюсь: за что] and [мир] out of the stream, so that nobody sees or hears them."""
    SIGN = re.compile(r"\s*\[\s*(дуюсь|мир)\s*(?::\s*([^\]]*))?\]", re.I)

    def __init__(self):
        self.held, self.sulks, self.why, self.peace = "", False, "", False

    def feed(self, piece, final=False):
        text, self.held = self.held + piece, ""
        for m in self.SIGN.finditer(text):
            if m[1].lower() == "мир":
                self.peace = True
            else:
                self.sulks, self.why = True, (m[2] or "").strip()
        text = self.SIGN.sub("", text)
        m = re.search(r"\s*\[\s*(?:д|м|$)[^\]]{0,130}$|\s+$", text, re.I)
        if m:  # perhaps the beginning of a sign; at the very end one that was cut off
            if final and re.match(r"\s*\[\s*(?:дуюсь|мир)", m[0], re.I):
                text = text[:m.start()]
            elif not final:
                text, self.held = text[:m.start()], text[m.start():]
        return text


class Sulks:
    def __init__(self, home):
        self.home, self.file, self.broken = home, pathlib.Path(home) / "sulks.json", False
        self.proud = set()  # whose latest request touched her pride
        self.noses = {}  # key -> when this person booped her lately
        self.since = {}  # key -> answers since she last brought it up

    def on(self):
        try:
            return character.settings(self.home).get("sulks", True) is True
        except (OSError, ValueError):
            return False

    def chance(self):
        try:
            return min(1, max(0, float(character.settings(self.home).get("sulk_chance", .5))))
        except (OSError, ValueError, TypeError):
            return .5

    def load(self):
        """{key: {why, since, peace: day or "", how}}"""
        self.broken = False
        try:
            d = json.loads(self.file.read_text()) if self.file.exists() else {}
            return {k: x for k, x in d.items() if x["why"] and (ago(x["peace"]) < FRIENDS if x["peace"] else ago(x["since"]) < DAYS)}
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as e:
            print("sulks.json:", repr(e), flush=True)
            self.broken = True
            return {}

    def save(self, d):
        if self.broken:
            return
        tmp = self.file.with_suffix(".tmp")
        try:
            with os.fdopen(os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w") as f:
                f.write(json.dumps(d, ensure_ascii=False, indent=2) + "\n")
            os.replace(tmp, self.file)
        except OSError as e:
            print("sulks.json:", e, flush=True)

    def active(self, key):
        x = key and self.on() and self.load().get(key)
        return x if x and not x["peace"] else None

    def card(self, key, text, serious=False):
        """For the card of the person speaking. text: their message; serious: a real hurt, a secret or a sad talk is going on, no games now."""
        self.proud.discard(key)
        if not key or not self.on() or serious or unwell(text):
            return ""
        all_ = self.load()
        x = all_.get(key)
        if not (x and not x["peace"]) and ASKS.search(text) and any(not o["peace"] for k, o in all_.items() if k != key):
            return "\nНа одного человека ты понарошку дуешься, это игра. На этого собеседника нет. На кого и за что, не говори, но и не отрицай."
        if x and not x["peace"]:
            what = f"\nТы понарошку дуешься на этого человека: {x['why']} ({x['since']}). {HOW} "
            if ENOUGH.search(text):
                return what + "Он просит прекратить игру: прекрати сразу, легко и без упрёка."
            if limits.SORRY.search(text) or PEACE.search(text):
                return what + "Он мирится: прости его прямо в этом ответе, торжественно и смешно, и дальше говори как обычно."
            if self.since.get(key, EVERY) < EVERY:
                return what + "Только что ты об этом уже вспоминала, в этом ответе не вспоминай. Говори и помогай как обычно."
            return what + ("Вставь об этом одну короткую смешную шпильку, не длиннее десяти слов, а потом ответь на его слова как обычно, по-доброму и по делу. Не требуй извинений и не проси ничего взамен. "
                           "Если он пишет о чём-то грустном или важном, про игру забудь. Если он рассмешил тебя или загладил вину, прости его и закончи ответ знаком [мир]. Знак никто не увидит.")
        old = f"\nКогда-то ты понарошку дулась на этого человека: {x['why']}, и вы помирились. Вспоминай об этом редко и со смехом." if x else ""
        if x and ago(x["since"]) < 1:
            return old
        if why := reason(text):
            seems, calm, proud, example = lead(why)
            old += "\n" + seems
            if random.random() >= self.chance():
                return old + calm
            self.proud.add(key)
            return old + (proud + HOW + f" Одно-два предложения, без настоящего упрёка. Если надулась, последним в ответе, после всех слов и вопросов, обязательно поставь знак [дуюсь: за что, коротко], например [дуюсь: {example}]. Без знака ты сама об этом забудешь. Знак никто не увидит.")
        return old

    def spoke(self, key, text, answer, sign, private=False):
        """After each answer. Returns what changed: "sulks", "peace" or None."""
        if not key or not self.on():
            return None
        d = self.load()
        x = d.get(key)
        if x and not x["peace"]:
            over = "enough" if ENOUGH.search(text) else "trouble" if unwell(text) else "sorry" if limits.SORRY.search(text) or PEACE.search(text) else "sign" if sign.peace else ""
            if over:
                x.update(peace=f"{today()}", how=over)
                self.since.pop(key, None)
                self.save(d)
                return "peace"
            self.since[key] = 1 if self.since.get(key, EVERY) >= EVERY else self.since[key] + 1
            return None
        if not sign.sulks or key not in self.proud or private or not reason(text) or FORGIVEN.search(answer) or x and ago(x["since"]) < 1:
            return None
        why = " ".join(sign.why.split())[:MAX_LENGTH].rstrip(".")
        start = lambda t: {w[:4] for w in re.findall(r"[^\W\d_]{3,}|\d+", t.casefold())}
        if not start(why) & start(f"{text} {answer}"):  # not about what was said
            why = f"слова «{' '.join(text.split())[:MAX_LENGTH]}»"
        return self.begin(d, key, why)

    def begin(self, d, key, why):
        d[key], self.since[key] = {"why": why, "since": f"{today()}", "peace": "", "how": ""}, 1
        self.save(d)
        return "sulks"

    def boop(self, key, free=True):
        """Somebody boops her nose. free: she could say something now. Returns whether this was one too many and she sulks. One throw for each heap of boops."""
        if not key or not self.on():
            return False
        t = time.time()
        self.noses[key] = [x for x in self.noses.get(key, []) if t - x < 600] + [t]
        if len(self.noses[key]) <= BOOPS_TOO_MANY or not free:
            return False
        del self.noses[key]
        d = self.load()
        x = d.get(key)
        if x and (not x["peace"] or ago(x["since"]) < 1) or random.random() >= self.chance():
            return False
        return bool(self.begin(d, key, "слишком много бупов в нос"))

    def unname(self, key):
        """«Забудь меня»."""
        d = self.load()
        if self.broken:
            raise ValueError("sulks.json не читается")
        if d.pop(key, None):
            self.save(d)
