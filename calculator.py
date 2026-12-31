"""Her calculator. She decides by herself when to use it: her mind writes an expression, sums.py calculates it, and she goes on speaking with the result before her eyes.

Sometimes she calculates for the joy of it: somebody mentions 800 horsepower, and she wonders how fast that would reach a hundred. The program only makes her curious now and then (Joy); what to find out, and whether at all, is hers.

It is a tool of the model (mind.py gives it with every message), not a sign in her text, so she thinks, calculates and only then answers. Without it she would guess, and a language model guesses long numbers wrong."""
import functools, importlib.util, json, pathlib, random, re, subprocess, sys, time

import character

NAME, PATIENCE, ROUNDS = "calculate", 8, 5  # seconds for one sum; how often she may calculate before she has to answer
INSIDE = pathlib.Path(__file__).resolve().parent / "sums.py"

AGAIN = 10 * 60  # seconds between two such moments
TEMPTING = re.compile(r"(?:\d|\b(?:сто|двести|триста|четыреста|\w+сот|тысяч\w*|миллион\w*|миллиард\w*)\b)[\d.,]*\s*(?:[^\W\d]+\s+)?(?:лошад|л\.\s?с|сил\b|км\b|километр|м\b|метр|см\b|сантиметр|кг\b|кило|тонн|грамм|литр|градус|ватт|квт|вольт|ампер|[гмт]б\b|гигабайт|мегабайт|терабайт|полигон|кадр|пиксел|шаг|ступен|этаж|страниц|секунд|минут|час(?:а|ов)?\b|дней|недел|лет\b|световы|человек|котов|кошек|мыш|печен|конфет|пицц|чаш|круж|штук)", re.I)
NOT_NOW = re.compile(r"посчитай|сосчитай|вычисли|сколько будет|умер|умир|погиб|похорон|болезн|болею|болен|больниц|диагноз|рак\b|авари|долг|уволи|груст|плачу|страшно|одинок|развод|суицид|таблет", re.I)  # asked for anyway, or no time to play


class Joy:
    """When a number catches her fancy."""

    def __init__(self, home):
        self.home, self.last = home, 0

    def chance(self):
        try:
            return min(1, max(0, float(character.settings(self.home).get("joy_chance", .4))))
        except (OSError, ValueError, TypeError):
            return .4

    def card(self, text):
        """What she should know for this answer: mostly nothing."""
        if not ready() or time.time() - self.last < AGAIN or not TEMPTING.search(text) or NOT_NOW.search(text) or random.random() >= self.chance():
            return ""
        self.last = time.time()
        return "Число в этом сообщении разожгло твоё любопытство: ты любишь считать ради удовольствия. Возьми первую же забавную мысль, долго не выбирай: за сколько такая машина разгонится до сотни, сколько это мышек, сколько это шагов. Сразу вызови калькулятор, один раз, с выражением, которое целиком даёт ответ. Потом коротко ответь человеку и одним-двумя предложениями поделись находкой, как радостью, без формул. Называй только число, которое вышло на калькуляторе, и то, что ты предположила для расчёта; других чисел не называй. Если в жизни выйдет иначе, скажи. Если разговор грустный или серьёзный, не считай и просто ответь.\n"


class Again:
    """What she said before she calculated she sometimes repeats word for word afterwards: lets through only what is new."""

    def __init__(self, before):
        self.before, self.held = re.sub(r"\s+", " ", before).strip(), ""

    def feed(self, p):
        if not self.before:
            return p
        self.held += p
        new = re.sub(r"\s+", " ", self.held).lstrip()
        if self.before.startswith(new.rstrip()) and len(new.rstrip()) < len(self.before):
            return ""  # it may be the same once more
        out, same = self.held, new.startswith(self.before)
        if same:  # as many letters as were said, whatever the spaces between them
            left, n = len(self.before.replace(" ", "")), 0
            while left:
                left, n = left - (not out[n].isspace()), n + 1
            out = out[n:]
        self.before = self.held = ""
        return out

    def rest(self):
        """At the end: what was held back and is no full repetition. Only the beginning of the old words again is nothing new."""
        self.before = self.held = ""
        return ""


@functools.cache
def ready():
    """Whether SymPy is there: without it she must not be promised a calculator."""
    return importlib.util.find_spec("sympy") is not None


def note():
    """For the system prompt."""
    return ("У тебя есть настоящий калькулятор, инструмент calculate. Он точен и умеет много: от деления и корней до уравнений, производных, интегралов и дней между датами. "
            "Любое вычисление, кроме совсем лёгкого вроде 2+3, делай на нём, а не в уме: в уме ты ошибаешься. Это касается и производных, интегралов, уравнений, и каждого числа, которое ты хочешь добавить от себя, например во сколько раз больше. Если человек называет свой ответ, проверь его на калькуляторе. "
            "Сначала посчитай всё, что нужно для ответа, и только потом начинай говорить: вслух идёт уже готовый ответ, без «подожди», «нет-нет» и исправлений на ходу. Результат говори своими словами, коротко и так, чтобы было легко понять на слух: длинные числа округляй и говори «примерно». Числа всегда пиши цифрами, а единицы коротко: 3,5 А, 12 см, 400 В. Так их легче прочесть на панели, а голос сам произнесёт их словами. Если калькулятор не справился, скажи честно и не называй никаких чисел, даже примерных. Говори, что посчитала или проверила на калькуляторе, только если вызвала его для этого самого ответа. "
            "\n") if ready() else ""


def tool():
    """(name, what it does, its JSON schema), for the model."""
    return NAME, ("Точный калькулятор. Считает одно математическое выражение и возвращает результат. Можно вызывать несколько раз подряд.\n"
            "Запись: + - * / ^ % (остаток), скобки, 5!, дробная часть через точку: 2.5. 15% от 80 это 80*15/100. Постоянные: pi, e, I, oo (бесконечность). Переменные: одна латинская буква.\n"
            "Числа: sqrt(x), cbrt(x), root(x, n), abs, round(x, знаков), floor, ceil, min, max, average(a, b, ...), gcd, lcm, factorial, binomial(n, k), isprime(n), primes(n) это разложение на простые.\n"
            "Функции: exp, ln, log10, log2, log(x, основание), sin, cos, tan, asin, acos, atan. Углы в радианах; 30 градусов это rad(30), обратно deg(x).\n"
            "Уравнения: 2x+3=7, x^2<4, solve([x+y=3, x-y=1]), solve(a*x=b, x). Алгебра: simplify, expand, factor. Анализ: diff(f, x), integrate(f, x), integrate(f, x, от, до), limit(f, x, к чему), sum(f, n, от, до), product(f, n, от, до).\n"
            'Даты: days("2026-12-31", "2027-05-01") это сколько дней от первой до второй, date("2026-12-31", 100) это дата через 100 дней и её день недели.'), {
                "type": "object", "properties": {"expression": {"type": "string", "description": "Выражение, например 4837*2911 или integrate(x^2, x, 0, 3)"}}, "required": ["expression"]}


def calculate(expression):
    """What her mind reads as the result; never raises."""
    if not isinstance(expression, str) or not expression.strip():
        return "Ошибка: нет выражения."
    try:
        r = subprocess.run([sys.executable, "-I", "-B", str(INSIDE)], input=expression, capture_output=True, text=True, timeout=PATIENCE)
        d = json.loads(r.stdout)
    except (subprocess.TimeoutExpired, ValueError):  # it stops itself, too, when it takes too much time or memory
        return "Ошибка: калькулятор не справился, это слишком большое или слишком трудное вычисление. О результате ничего не известно, и о его величине тоже."
    except (OSError, UnicodeError) as e:
        print("калькулятор:", repr(e)[:200], flush=True)
        return "Ошибка: калькулятор сломался."
    return f"{expression.strip()} → {d['result']}" if "result" in d else f"Ошибка: {d.get('error')}"
