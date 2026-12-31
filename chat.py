"""«Беседа»: several people talk with her and with each other.

She always sees one conversation, each message with its sender. In a «Беседа» she does not answer every line: she may keep silent, unless somebody calls her by name.
The button «Беседа» has three states. авто: it begins by itself when two people have written or spoken to her within "chat_minutes" (config.json), and ends when it is one again; вкл: always; выкл: never.
«Отправить без ответа» only adds to the conversation, in any state. «Ответь сейчас» asks for her word on what has been said, at most MOST times until somebody says something new.
Nothing here listens by itself: speech still begins with «Говорить»."""
import re, time
import limits

MODES = ("авто", "вкл", "выкл")
MINUTES, MOST = 5, 3
SILENT = "(молча слушает)"  # stands for her answer in her diary and notes; in the conversation there is simply none
NOW = "(просит тебя ответить сейчас)"


class Quiet(limits.Sign):
    """Her sign that she only listens."""
    SIGN = re.compile(r"\s*\[\s*(?:молчу|молчит|слушаю|слушает)\s*\]", re.I)


class Chat:
    def __init__(self, mode="авто", minutes=lambda: MINUTES, same=lambda a, b: a is b):
        self.mode, self.minutes, self.same = mode if mode in MODES else "авто", minutes, same
        self.seen, self.asked = [], 0  # [(who, when)], the latest last; asked: how often «Ответь сейчас» was used since the last message

    def said(self, who):
        """Somebody has written, spoken or shown something."""
        self.seen, self.asked = [x for x in self.seen if not self.same(x[0], who)] + [(who, time.time())], 0

    def people(self):
        """Who takes part just now."""
        return [w for w, at in self.seen if time.time() - at < max(1, self.minutes()) * 60]

    def on(self):
        return self.mode == "вкл" or self.mode == "авто" and len(self.people()) > 1

    def turn(self):
        self.mode = MODES[(MODES.index(self.mode) + 1) % len(MODES)]
        return self.mode

    def label(self):
        return f"Беседа\n{self.mode}" + (", идёт" if self.mode == "авто" and self.on() else "")

    def may_ask(self):
        return self.asked < MOST

    @staticmethod
    def note(names, free, now=False):
        """What she should know about the round for this answer. names: {name: (он or она, species)}; free: whether she may keep silent; now: somebody asks for her word."""
        out = ""
        if len(names) > 1:
            out = ("Сейчас с тобой беседуют несколько человек: " + "; ".join(f"{n} ({', '.join([he, *([f'по виду {kind}'] if kind else [])])})" for n, (he, kind) in names.items())
                   + ". Они говорят и с тобой, и между собой. Кто что сказал, видно по метке перед сообщением: не приписывай одному слова другого и не выдавай за их слова то, что сказала ты. "
                   "Отвечать можно и одному, назвав его по имени, и всем сразу. Просят подвести итог, перечисли главные доводы каждого его же словами, ни одного не пропуская, и отдельно скажи, что думаешь сама. Из прежних разговоров с одним из них ничего другим не пересказывай.\n")
        if now:
            out += "Тебя просят высказаться сейчас. Ответь на то, что было сказано после твоего последнего ответа; если нового нет, добавь мысль, которой ещё не было. Не повторяйся.\n"
        elif free:
            out += ("Идёт беседа, и отвечать на каждую реплику не нужно: ты больше слушаешь. Реши, ждут ли сейчас именно тебя. Ответь, если вопрос или просьба к тебе или ко всем, если с тобой здороваются или прощаются, если говорят о тебе. "
                    "Если человек отвечает другому, продолжает свою мысль или спорит не с тобой, промолчи: вместо ответа напиши только знак [молчу]. Знак никто не увидит. Думай об этом недолго.\n")
        return out

    @staticmethod
    def called(text, me):
        """Whether she is called by name: then she always answers. me: a character."""
        stem = re.escape(me.name[:-1] if len(me.name) > 3 and me.name[-1] in "аяь" else me.name)
        return bool(re.search(rf"\b{stem}\w{{0,2}}\b|\b(?:{'|'.join(re.escape(n) for n in filter(None, (me.latin, me.get('full_name'), *getattr(me, 'cases', ()), *me.get('also', ()))))})\b" + "".join(rf"|\b{p}\b" for p in me.get("pet_names", ())), text, re.I))

    @staticmethod
    def spoken_to(text, names):
        """Whom of these names she turns to in her answer: «Рустам, а ты...». The first one, or None."""
        found = [(m.start(), n) for n in names if (m := re.search(rf"(?:^|[.!?…:—-]\s*|\b(?:а|и|но|ну)\s+){re.escape(n)}\s*[,!?]", text, re.I))]
        return min(found)[1] if found else None
