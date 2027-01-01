"""Checks what her voice is given to read: numbers, units and cases, callsigns, and Estonian in Russian letters. No voice needed."""
import standin
import pathlib, sys
sys.path[:0] = [str(pathlib.Path(__file__).resolve().parents[1] / "voice"), str(pathlib.Path(__file__).resolve().parents[1])]
import aloud as A
for t, r in {"Новая версия 1.0 готова.": "Новая версия один точка ноль готова.", "Проверю версию 1.1.": "Проверю версию один точка один.", "версия SoulKITx 1.1": "версия SoulKITx один точка один", "версия 1.0.2": "версия один точка ноль точка два", "Это 1.5 метра": A.words("Это 1,5 метра")[0]}.items(): assert A.words(t)[0] == r, (t, A.words(t)[0])

RU = {"Вопрос 5 из 20: Что это?": "Вопрос пять из двадцати: Что это?", "Счёт: верно 18 из 20.": "Счёт: верно восемнадцать из двадцати.", "верно 3 из 3": "верно три из трёх", "1 из 1": "один из одного",
      "на 145,500 МГц": "на сто сорок пять, пятьсот мегагерц", "145.500 МГц": "сто сорок пять, пятьсот мегагерц", "446,05625 МГц": "четыреста сорок шесть, ноль пятьдесят шесть, двадцать пять мегагерц",
      "3-30 МГц": "от трёх до тридцати мегагерц", "от 3 до 30 МГц": "от трёх до тридцати мегагерц", "1) 1000 ватт": "Один. тысяча ватт", "0,001 ватта": "ноль целых одна тысячная ватта", "1,5 вольта": "одна целая пять десятых вольта",
      "300 000 километров за 1 секунду": "триста тысяч километров за одну секунду", "в 80 метрах": "в восьмидесяти метрах", "на 2 минуты": "на две минуты", "2 метра": "два метра", "21 минута": "двадцать одна минута",
      "в 02:05": "в два ноль пять", "28 декабря": "двадцать восьмого декабря", "в 1987 году": "в тысяча девятьсот восемьдесят седьмом году", "5-й канал": "пятый канал", "к 5 часам": "к пяти часам", "с 2 друзьями": "с двумя друзьями",
      "около 40 минут": "около сорока минут", "из 200 вопросов": "из двухсот вопросов", "до 1000 герц": "до тысячи герц", "2 000 000 герц": "два миллиона герц", "11 минут": "одиннадцать минут", "12 В": "двенадцать вольт", "В 12 вышли": "В двенадцать вышли",
      "5 с половиной": "пять с половиной", "50%": "пятьдесят процентов", "-5 °C": "минус пять градусов", "№5": "номер пять", "1200×900": "тысяча двести на девятьсот", "1,4 МБ": "одна целая четыре десятых мегабайта",
      "позывной ES1ABC/8": "позывной е... эс... один... а... бэ... цэ... дробь... восемь", "локатор KO29JK": "локатор ка... о... двадцать девять... йот... ка", "КТ315": "КТ триста пятнадцать", "это 5.": "это пять.", "Привет, Душа!": "Привет, Душа!", "0 ошибок": "ноль ошибок"}
for t, want in RU.items(): got, lang = A.words(t); assert " ".join(got.split()) == want and lang == "Russian", (t, got)
EN = {"Question 5 of 20: What is 145.500 MHz?": "Question five of twenty: What is one hundred forty-five point five megahertz?", "1) Volts": "One. Volts", "born in 1987.": "born in nineteen eighty-seven.", "300,000 km": "three hundred thousand kilometres", "Hello, I'm Soul!": "Hello, I'm Soul!", "only 1 W": "only one watt", "at 14:05": "at fourteen oh five"}
for t, want in EN.items(): assert A.words(t) == (want, "English"), (t, A.words(t))
assert A.words("3.", "English") == ("three.", "English") and A.words("3.") == ("три.", "Russian")  # no letters: as the sentence before
ET = {"Mida mõõdetakse voltides?": "Мида мыыдэтаксэ вольтидэс?", "2) Pinget": "какс. Пингэт", "Tere õhtust!": "Тэрэ ыхтуст!", "Jüri": "Юри", "300 000 kilomeetrit": "кольмсада тухат киломээтрит"}
MEME = "Jäääär Öötöö Töööö Ööbik Pööripäev Üür Õueaiaäär Võõrtööline Töörõõm Tööpäev Jüriöö Käärid ÖÖ", "Яэээр Ээтё Тё Ээбик Пёрипяэв Уур Ыуэаиаээр Выыртёлинэ Тёрыым Тёпяэв Юриээ Кяэрид Ээ"
ET |= {"Kuidas läheb?": "Куйдас ляхэб?", "Kuidas ühendada?": "Куйдас ухэндада?", "Raadioamatöör kuuleb hästi.": "Раадиоаматёр куулеб хясти.", "Head ööd!": "Хэад ээд!", MEME[0]: MEME[1]}  # his ear: ööd was heard as йод
for t, want in ET.items(): assert A.words(t) == (want, "Russian"), (t, A.words(t))
for t, want in {"«Milleks ajale?» — На какое время?": "«Миллекс аяле?» — На какое время?", "«Ma sooviksin pitsa tellida.» — Я хочу пиццу": "«Ма соовиксин питса тэллида.» — Я хочу пиццу", "скажи «kaardiga»": "скажи «каардига»", "Ma sooviksin pitsa tellida.": "Ма соовиксин питса тэллида.", "Minu nimi on Valk, ja ma elan siin.": "Мину ними он Вальк, я ма элан сиин."}.items(): assert A.words(t) == (want, "Russian"), (t, A.words(t))  # words that are in no list: a phrase is judged as a whole
for t in ("Слушаю Groove Salad на SomaFM", "Maidenhead locator это сетка", "Life и Uncensored", "Это Sweet talk", "Играем в Beat Saber", "Пишу на Python под Linux в Telegram"): assert A.words(t)[0] == t, A.words(t)
for t in ("Hello world", "I can see you, my friend.", "No problem at all!", "Life is good, tell me more."): assert A.words(t) == (t, "English"), A.words(t)
# on the air everything is said one by one, a report too; ranges and ages stay what they are
AIR = {"Q1MSH, это Щука один Михаил Сергей Харитон.": "ку... один... эм... эс... аш, это Щука... один... Михаил... Сергей... Харитон.", "5-9 в ответ, Кот!": "пять... девять в ответ, Кот!", "Слышу тебя 599.": "Слышу тебя пять... девять... девять.", "слышу тебя уже 59 минут": "слышу тебя уже пятьдесят девять минут",
       "детям 5-9 лет": "детям от пяти до девяти лет", "Мне 59.": "Мне пятьдесят девять.", "Сигнал 59 из 100": "Сигнал пятьдесят девять из ста", "Роман, Анна, Сергей и Иван пришли": "Роман, Анна, Сергей и Иван пришли"}
for t, want in AIR.items(): got = A.words(t)[0]; assert got == want and A.slow(got) == ("..." in want), (t, got)
assert A.words("Q1MSH, your report is 59.")[0] == "Q... one... M... S... H, your report is five... nine." and not A.slow("Хорошо, кот. Да!")
# formulas are read in words, and nothing else is changed by it
F = lambda t, before="Russian": " ".join(A.words(A.formulas(t, before), before)[0].split())
for t, want in {"T(t) = T_комнаты + (T_начальная − T_комнаты) × e^(−k·t)": "тэ от тэ равно тэ комнаты плюс тэ начальная минус тэ комнаты на е в степени минус ка на тэ", "40 = 20 + 60·e^(−t/12), и t ≈ 7 минут.": "сорок равно двадцать плюс шестьдесят на е в степени минус тэ делить на двенадцать, и тэ примерно семь минут.",
                "P = √3 · U_л · I_л · cos φ = 11,1 кВт": "пэ равно корень из трёх на у линейное на и линейное на косинус фи равно одиннадцать целых одна десятая киловатта", "E = mc²": "е равно эм цэ в квадрате", "U = 5 В, I = 2 А": "у равно пять вольт, и равно два ампера", "C_1 = 10 мкФ": "цэ один равно десять микрофарад", "температура −5 °C": "температура минус пять градусов"}.items(): assert F(t) == want, (t, F(t))
assert F("P = U·I·cos φ, about 5 kW.", "English") == "P equals U times I times cosine phi, about five kilowatts."
for t in ("Ходи - не бойся (это шутка)", "Масса m, это не вес", "Привет! *машет лапкой* Как дела?", "скорость 20 м/с и 3-30 МГц", "Файл my_file.txt", "локатор KO29JK, 1200×900", "it's a well-known fact (maybe)"): assert A.formulas(t) == t, A.formulas(t)
import ham; assert {w.casefold() for table in ham.SPELL.values() for w in table.values()} <= A.ALPHABET
assert A.words("Вечер это õhtu.")[0] == "Вечер это ыхту." and A.words("Это Resonite и Discord")[0] == "Это Resonite и Discord"
# every line of the exam can be read: no digit is left, and each language is known by its words
for lang, spoken in (("ru", "Russian"), ("et", "Russian"), ("en", "English")):
    if not (A.QUESTIONS / f"d_{lang}.txt").exists(): continue  # not in the public copy
    lines = [l.partition(" ")[2] for l in (A.QUESTIONS / f"d_{lang}.txt").read_text().splitlines() if l and l[0] != "#"]; wrong = [l for l in lines if len(A.re.findall(r"[^\W\d_]{2,}", l)) > 2 and A.words(l, spoken)[1] != spoken]
    left = [l for l in lines if A.re.search(r"\d", A.words(l, spoken)[0])]; assert not left and len(wrong) <= len(lines) * .02, (lang, left[:5], wrong[:9])
    if lang == "et": odd = [A.words(l)[0] for l in lines if A.re.search("[a-zõäöü]", A.words(l)[0])]; assert len(odd) < 12, odd
for n in range(0, 3000): assert all(A.number(n, c) and "_" not in A.number(n, c) for c in A.CASES) and A.ordinal(n, "pre") and A.count(n) and A.arv(n)
for t, want in {"сечением 0,5 мм² при токе 0,5 А измерили 2,2 В": "сечением ноль целых пять десятых квадратных миллиметра при токе ноль целых пять десятых ампера измерили две целых две десятых вольта", "10 мкФ и 50 мГн": "десять микрофарад и пятьдесят миллигенри", "1500 об/мин": "тысяча пятьсот оборотов в минуту"}.items(): assert A.russian(t) == want, A.russian(t)
assert A.english("4 kΩ, 10 µF, 314 rad/s") == "four kiloohms, ten microfarads, three hundred fourteen radians per second"
# --- dates
for t, r in {"31.12.2026": "тридцать первое декабря две тысячи двадцать шестого года", "Сегодня 31.12.2026.": "Сегодня тридцать первое декабря две тысячи двадцать шестого года.", "Сегодня четверг, 31 декабря 2026 года.": "Сегодня четверг, тридцать первое декабря две тысячи двадцать шестого года.",
             "Он родился 03.03.1999.": "Он родился третьего марта тысяча девятьсот девяносто девятого года.", "Успею к 05.01.2027.": "Успею к пятому января две тысячи двадцать седьмого года.", "до 31 декабря": "до тридцать первого декабря", "с 01.01.2027 по 05.01.2027": "с первого января две тысячи двадцать седьмого года по пятое января две тысячи двадцать седьмого года",
             "31 декабря мы празднуем": "тридцать первого декабря мы празднуем", "Завтра будет 1 января.": "Завтра будет первое января.", "31 декабря 2026": "тридцать первого декабря две тысячи двадцать шестого года", "Это было 2 мая 2000 года": "Это было второго мая двухтысячного года", "31.12.26": "тридцать первое декабря две тысячи двадцать шестого года",
             "Версия 1.2.3": "Версия один точка два точка три", "2026-12-31": "тридцать первое декабря две тысячи двадцать шестого года"}.items(): assert A.words(t) == (r, "Russian"), (t, A.words(t))
for t, r in {"Today is 31.12.2026.": "Today is December thirty-first, twenty twenty-six.", "on 31 December 2026": "on the thirty-first of December, twenty twenty-six", "December 31, 2026": "December thirty-first, twenty twenty-six", "It was May 2, 2005": "It was May second, two thousand five", "since 1 May": "since the first of May"}.items(): assert A.words(t) == (r, "English"), (t, A.words(t))
print("ALOUD OK")
