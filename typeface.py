"""She changes the letters of her panel herself: «поменяй шрифт», «сделай буквы крупнее», «пиши как пишущая машинка». The fonts are those of font.py, and so is the file that remembers the choice; the message above her answer wears the same.

Anybody near may ask, for it can be changed back at once, and she may choose one by her own taste. «Верни шрифт» brings back the one before."""
import re

import font

NAME = "change_font"
STYLES = {"serif": 0, "serif_bold": 1, "latex": 2, "resonite": 3, "sans_bold": 4, "mono": 5}  # the names her mind uses, and their places in font.FONTS
TELLING = {"serif": "с засечками, тонкий", "serif_bold": "с засечками, жирный, обычно он", "latex": "как в научных статьях", "resonite": "обычный шрифт Resonite, простой и круглый", "sans_bold": "без засечек, жирный, чёткий", "mono": "моноширинный, как в терминале"}
STEP = 10
WANTED = re.compile(r"шрифт|засечк|моноширин|\b(?:букв|текст|надпис|строч)\w*\b.{0,40}\b(?:крупн|больш|покрупн|побольш|мелк|мельч|меньш|помельч|поменьш|жирн)|\b(?:крупн|покрупн|побольш|больш|увелич|мельч|помельч|поменьш|меньш|уменьш)\w*\b.{0,25}\b(?:букв|текст|надпис)|\b(?:плохо видно|не (?:вижу|видно|могу прочитать|разобрать)|мелко)\b.{0,30}\b(?:букв|текст|пишешь|написан|ответ)|\b(?:пишешь|написано|буквы|текст)\b.{0,20}\b(?:мелко|крупно|мелковат\w*|крупноват\w*)|пиши .{0,25}(?:крупн|мельч|как (?:в терминал|в latex|в латех|пишущ))", re.I)


def wanted(text):
    return bool(WANTED.search(text))


def note():
    """For the system prompt."""
    return "Ты умеешь менять шрифт и размер букв на своём табло, инструментом change_font, когда об этом просят или когда речь о шрифтах и тебе самой захотелось другой.\n"


def tool():
    return NAME, ("Сменить буквы на твоём табло, сразу и для всех. font: " + "; ".join(f"{k}: {v}" for k, v in TELLING.items()) + f". size: точный размер от {font.SMALLEST} до {font.LARGEST}, обычно {font.SIZE}; или change: larger крупнее, smaller мельче. "
                  "Шрифт и размер можно менять вместе или по одному. back=true: вернуть то, что было до последней смены. Просят «другой» или «красивый», не называя какой: выбери сама по вкусу."), {
        "type": "object", "properties": {"font": {"type": "string", "enum": list(STYLES)}, "size": {"type": "integer"}, "change": {"type": "string", "enum": ["larger", "smaller"]}, "back": {"type": "boolean"}}}


class Typeface:
    def __init__(self, letters, wear):
        """letters: a font.Font; wear(): shows the choice in the world."""
        self.letters, self.wear, self.before = letters, wear, None

    def now(self):
        which, size = self.letters.load()
        return next(k for k, n in STYLES.items() if n == which), size

    def card(self):
        name, size = self.now()
        return f"Сейчас на твоём табло шрифт {name} ({TELLING[name]}), размер {size}. Чтобы сменить его, сначала вызови change_font и только потом отвечай: без вызова ничего не изменится.\n"

    def use(self, given):
        """What her mind reads."""
        was = name, size = self.now()
        if given.get("back") in (True, "true", "True"):
            name, size = self.before or ("serif_bold", font.SIZE)
        else:
            if (want := given.get("font")) not in (None, ""):
                if want not in STYLES:
                    return f"Ошибка: такого шрифта нет. Есть {', '.join(STYLES)}. Ничего не изменилось."
                name = want
            asked = given.get("size")
            if isinstance(asked, (int, float)) and not isinstance(asked, bool) and asked == asked and abs(asked) < 1e6:
                size = round(asked)
            elif given.get("change") in ("larger", "smaller"):
                size += STEP if given["change"] == "larger" else -STEP
        wish, size = size, max(font.SMALLEST, min(font.LARGEST, size))
        if (name, size) == was:
            return f"Ничего не изменилось: и так {name}, размер {size}." + ("" if wish == size else f" Дальше нельзя: размер бывает от {font.SMALLEST} до {font.LARGEST}.") + " Скажи об этом честно или выбери другой."
        try:
            self.letters.save(STYLES[name], size)
            self.wear()
        except Exception as e:
            print("шрифт:", repr(e)[:200], flush=True)
            return "Ошибка: шрифт не сменился. Скажи об этом честно."
        self.before = was
        print(f"шрифт: {name}, размер {size}", flush=True)
        return f"Готово: на табло теперь шрифт {name} ({TELLING[name]}), размер {size}; было {was[0]}, {was[1]}." + ("" if wish == size else f" Просили {wish}, но бывает от {font.SMALLEST} до {font.LARGEST}.") + " Этот твой ответ уже пишется новыми буквами. Скажи об этом одно-два коротких предложения."
