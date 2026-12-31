"""Honest dice: coins, dice, drawing lots. A language model has favourite numbers; here the computer's own randomness decides, and she only says what came out."""
import random

NAME, MOST = "roll", 20
DICE = random.SystemRandom()


def tool():
    return NAME, ("Честная случайность: монетка, кубик, жребий, случайное число. Всегда бери её, когда выбирать должен случай, и никогда не придумывай результат сама. "
                  "Либо options, варианты на выбор (монетка: орёл и решка), либо from и to, числа (кубик: 1 и 6)."), {
        "type": "object", "properties": {"options": {"type": "array", "items": {"type": "string"}}, "from": {"type": "integer"}, "to": {"type": "integer"},
                                         "count": {"type": "integer", "description": "Сколько раз бросить или сколько вариантов вытянуть; обычно 1"}}}


def roll(given):
    """What her mind reads as the result."""
    whole = lambda x: isinstance(x, int) and not isinstance(x, bool)
    n = given.get("count") or 1
    if not whole(n) or not 1 <= n <= MOST:
        return f"Ошибка: за один раз можно от 1 до {MOST}."
    if options := given.get("options"):
        if not isinstance(options, list) or not 1 < len(options) <= 100:
            return "Ошибка: нужно от двух вариантов."
        options = [str(x)[:100] for x in options]
        if len(options) == 2:  # a coin can fall the same way twice
            return "Выпало: " + ", ".join(DICE.choice(options) for _ in range(n))
        if n > len(options):
            return "Ошибка: вариантов меньше, чем нужно вытянуть."
        return "Выпало: " + ", ".join(DICE.sample(options, n))
    a, b = given.get("from"), given.get("to")
    if not whole(a) or not whole(b) or not a < b or b - a > 10**12:
        return "Ошибка: нужны варианты options или целые числа from и to, первое меньше второго."
    out = [DICE.randint(a, b) for _ in range(n)]
    return "Выпало: " + ", ".join(map(str, out)) + (f", вместе {sum(out)}" if n > 1 else "")
