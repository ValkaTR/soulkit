"""She changes the colour of her panels herself: «сделай интерфейс зелёным», «хочу стальные панели», «поменяй фактуру». The looks and their textures are in hues.py; here is what her mind is told.

Anybody near may ask, for it can be changed back at once, and she may choose one by her own taste. «Верни как было» brings back the one before."""
import re

import hues

NAME = "change_look"
TELLING = {"night": "ночной синий с медью, на панелях дорожки печатной платы", "steel": "серая сталь: шлифованный металл и болты по углам", "ember": "тёмно-красный, как угли, с языками пламени", "moss": "тёмно-зелёный, как мох, с листьями",
           "violet": "фиолетовый, со звёздами", "ocean": "бирюзовый, как море, с волнами", "honey": "медово-коричневый, с сотами", "rose": "тёмно-розовый, со звёздами"}
DRAWN = {"circuit": "дорожки платы", "brushed": "шлифованный металл", "flames": "пламя", "leaves": "листья", "stars": "звёзды", "waves": "волны", "honeycomb": "соты"}
THING = r"(?:интерфейс|панел|табло|кнопо?к|окошк|окн[оаи]\b|рамк|расцветк|оттенок|оттенк|фактур|текстур|тем[уы] (?:оформлени|интерфейс)|оформлени)"
COLOUR = r"(?:цвет|расцветк|оттен|перекрас|покрас|красн|син(?:ий|ие|им|яя|юю|его)|сер(?:ый|ые|ым|ая|ую|ого)|стал|зел[её]н|фиолет|сирен|бирюз|морск|м[её]д|розов|коричнев|ж[её]лт|оранж|т[её]мн|светл|фактур|текстур|узор|оформлен|огн[её]нн|металл|болт)"
WANTED = re.compile(rf"{THING}\w*\b.{{0,60}}{COLOUR}|{COLOUR}\w*\b.{{0,60}}{THING}|\b(?:поменя\w*|смени\w*|меня\w*|верни\w*|друг\w*|выбери|выбрать|хочу|сделай)\b.{{0,40}}(?:расцветк|фактур|текстур|оттенок|оттенк|оформлени|цвет\w* (?:интерфейс|панел|табло))", re.I)


def wanted(text):
    return bool(WANTED.search(text))


def note():
    """For the system prompt."""
    return "Ты умеешь менять расцветку и фактуру всех своих панелей, инструментом change_look, когда об этом просят или когда речь об их цвете и тебе самой захотелось другой.\n"


def tool():
    return NAME, ("Сменить расцветку всех твоих панелей, сразу и для всех. look: " + "; ".join(f"{k}: {v}" for k, v in TELLING.items()) + ". texture: другая фактура на панелях, если просят: " + "; ".join(f"{k}: {v}" for k, v in DRAWN.items()) +
                  ". back=true: вернуть то, что было до последней смены. Точно такого цвета нет: возьми самый похожий и скажи, какой взяла. Просят «другой» или «красивый», не называя какой: выбери сама по вкусу."), {
        "type": "object", "properties": {"look": {"type": "string", "enum": list(TELLING)}, "texture": {"type": "string", "enum": list(DRAWN)}, "back": {"type": "boolean"}}}


class Paint:
    def __init__(self, home, wear):
        """home: the folder in which the choice is kept; wear(): paints everything in the world anew."""
        self.home, self.wear, self.before = home, wear, None

    def now(self):
        return hues.now, hues.pattern

    def card(self):
        return f"Сейчас твои панели в расцветке {hues.now} ({TELLING[hues.now]}), фактура {hues.texture()}. Чтобы сменить, сначала вызови change_look и только потом отвечай: без вызова ничего не изменится.\n"

    def use(self, given):
        """What her mind reads."""
        was = look, other = self.now()
        if given.get("back") in (True, "true", "True"):
            look, other = self.before or (hues.USUAL, None)
        else:
            want, drawn = given.get("look") or None, given.get("texture") or None
            if want and want not in TELLING or drawn and drawn not in DRAWN:
                return f"Ошибка: такого нет. Расцветки: {', '.join(TELLING)}; фактуры: {', '.join(DRAWN)}. Ничего не изменилось."
            if want:
                look, other = want, None if want != look else other
            if drawn:
                other = None if drawn == hues.LOOKS[look][6] else drawn
        if (look, other) == was:
            return f"Ничего не изменилось: и так {look}, фактура {hues.texture()}. Скажи об этом честно или выбери другую."
        try:
            hues.save(self.home, look, other)
            self.wear()
        except Exception as e:
            print("расцветка:", repr(e)[:200], flush=True)
            return "Ошибка: расцветка не сменилась. Скажи об этом честно."
        self.before = was
        print(f"расцветка: {look}, фактура {hues.texture()}", flush=True)
        return f"Готово: все твои панели теперь {look} ({TELLING[look]}), фактура: {DRAWN[hues.texture()]}. Скажи об этом одно-два коротких предложения."
