"""A row of letters, syllables or digits, exactly as many as asked for. A language model cannot count what it writes ("ровно 100" became 180 and 2000), and what it calls random goes round in a circle.
Here the program makes the row and puts it into her answer by itself (see mind.Soul._ask): she is only told that it is there, so she cannot copy it wrongly."""
import random, re

NAME, MOST, LONGEST = "row", 300, 30  # so many at once; so many letters may a repeated word have
DICE = random.SystemRandom()
VOWELS, CONSONANTS, DIGITS = "аеёиоуыэюя", "бвгджзклмнпрстфхцчшщ", "0123456789"

RANDOM = {"random_vowels": VOWELS, "random_consonants": CONSONANTS, "random_letters": VOWELS + CONSONANTS, "random_digits": DIGITS, "random_syllables": ""}


def tool():
    return NAME, ("Ряд из точного числа букв, слогов, цифр или повторов: «сто букв А», «100 случайных гласных», «повтори мяу 20 раз». Сама ты не умеешь ровно считать буквы, поэтому никогда не пиши такой ряд сама, а бери этот инструмент. "
                  "Программа сама вставит готовый ряд в твой ответ."), {
        "type": "object", "properties": {
            "what": {"type": "string", "enum": ["repeat", *RANDOM], "description": "repeat: одна и та же буква или слово из text, «сто букв А» тоже сюда; random_…: вперемешку гласные, согласные, любые буквы, слоги или цифры"},
            "text": {"type": "string", "description": "Только для repeat: буква или слово"},
            "count": {"type": "integer", "description": "Сколько букв, слогов, цифр или повторов"},
            "capitals": {"type": "boolean", "description": "Заглавными"},
            "between": {"type": "string", "description": "Что ставить между ними, если просят: пробел, тире; обычно ничего"}},
        "required": ["what", "count"]}


def make(given):
    """Returns (what her mind reads, the row that goes into her answer or "")."""
    what, n = given.get("what"), given.get("count")
    if isinstance(n, bool) or not isinstance(n, int) or not 1 <= n <= MOST:
        return f"Ошибка: за один раз можно от 1 до {MOST}. Ряда в ответе нет.", ""
    word = str(given.get("text") or "").strip()
    if what == "repeat":
        if not word or len(word) > LONGEST or "\n" in word:
            return "Ошибка: нужен text, одна буква или одно слово. Ряда в ответе нет.", ""
        them = [word] * n
    elif what == "random_syllables":
        them = [DICE.choice(CONSONANTS) + DICE.choice(VOWELS) for _ in range(n)]
    elif from_ := RANDOM.get(what if isinstance(what, str) else None):
        them = [DICE.choice(from_) for _ in range(n)]
    else:
        return "Ошибка: такого ряда нет. Ряда в ответе нет.", ""
    between = given.get("between")
    between = between[:3].replace("\n", " ") if isinstance(between, str) else " " if what == "repeat" and len(word) > 1 else ""
    row = between.join(them)
    return (f"Готово: ряд уже стоит в твоём ответе, в нём ровно {n}, его видят и слышат. Не пиши его сама и не повторяй. Добавь одну короткую фразу от себя или ничего.",
            row.upper() if given.get("capitals") is True else row)


class Copied:
    """After the row she likes to write one more by herself, and not so exactly: leaves out every such row in what she says next, wherever it stands. row: "" where nothing is to be left out."""

    def __init__(self, row):
        self.units, self.held = {w.casefold() for w in re.findall(r"\w+", row)}, ""

    def feed(self, p, final=False):
        if not self.units:
            return p
        self.held += p
        out, run, at, start = "", [], 0, 0  # run: words in a line that look like a row; at: everything before is done
        for w in re.finditer(r"\w+", self.held):
            if not final and w.end() == len(self.held):
                break  # the word may go on
            word = w[0].casefold()
            if len(word) == 1 or len(word) > LONGEST or word in self.units or len(word) > 2 and len(set(word)) == 1:
                start = start if run else w.start()
                run.append(word)
                continue
            if run:
                out, run = out + self.held[at:start] + ("" if self.wall(run) else self.held[start:w.start()]), []
            else:
                out += self.held[at:w.start()]
            out, at = out + w[0], w.end()
        else:
            if final:
                out += self.held[at:start] if run and self.wall(run) else self.held[at:]
                at = len(self.held)
        self.held = self.held[at:]
        return out

    def wall(self, run):
        return len(run) > 4 or any(len(w) > LONGEST for w in run) or len(run) > 2 and all(w in self.units for w in run)
