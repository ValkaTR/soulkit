"""Checks without a model what Soul knows about amateur radio: callsigns, spelling, words, doubts about a locator, lessons."""
import standin
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import geo, ham as H, tongue
E = tongue.family("en").ham

# --- callsigns
for call, cc in {"ES1ABC": "EE", "OH2ABC": "FI", "R1AB": "RU", "UA9XYZ": "RU", "YL2AB": "LV", "LY3AB": "LT", "W1AW": "US", "N0CALL": "US", "JA1ABC": "JP", "DL1ABC": "DE", "G4ABC": "GB", "2E0ABC": "GB", "HB9AB": "CH", "HB0AB": "LI", "PA3ABC": "NL", "UR5AB": "UA", "EW1AB": "BY", "SM0AB": "SE", "VK2AB": "AU", "3DA0AB": "SZ", "Q1AB": None, "1A0AB": None}.items():
    assert H.country(call) == cc, (call, H.country(call))
codes = set(geo.countries()); assert len(H.prefixes()) > 290 and all(p[2] in codes for p in H.prefixes())
assert H.calls("я ES1ABC", False) == [("ES1ABC", "", "")] and H.calls("es1abc/8 вызывает", True) == [("ES1ABC", "8", "")] and H.calls("ES8/OH1ABC", True) == [("OH1ABC", "", "ES8")]
for t in ("MP3HD", "PS5PRO", "H2O", "R2D2", "RTX5090", "KO29JK", "в 5 утра", "ES1QQ", "U-AB12CD34EF"): assert not H.calls(t, False), (t, H.calls(t, False))
assert not H.calls("H2OO", False) and not H.calls("KO29JK", True), H.calls("KO29JK", True)

# --- spelling and back, for every sign in every alphabet
for table in H.SPELL.values():
    assert len(table) == 36 and len(set(table.values())) == 36
    assert H.heard(" ".join(table.values())) == ["".join(table)], H.heard(" ".join(table.values()))
assert H.heard("CQ! This is Echo Sierra One Alpha Bravo Charlie, over") == ["ES1ABC"] and H.heard("здесь Елена Сергей 1 Анна Борис Центр") == ["ES1ABC"]
for t in ("Роман, Анна и Сергей пришли", "Роман Анна Сергей Иван", "Виктор и Майк", "мне пять, ему семь", "", None): assert not H.heard(t), t
assert H.spelling("ES1AB") == "ES1AB по буквам: Эко Сьерра Уан Альфа Браво, или по-русски: Елена Сергей один Анна Борис" and E.spelling("ES1AB") == "ES1AB spelled out: Echo Sierra One Alfa Bravo"

# --- words
for lang, h in ("ru", H), ("en", E):
    words, districts, lesson = h.book(lang); assert len(words) > 30 and len(districts) == 10 and all(m for _, _, m in words) and all(x in lesson for x in ("{call}", "{spelled}", "PMR446", "ERAÜ"))
assert not tongue.RUSSIAN.search((H.HERE / "en.md").read_text())
sure = lambda t: H.Radio().note("k", t)
assert "место, где находится" in sure("что такое QTH?") and "Таллин" in sure("мой позывной ES1ABC") and not sure("слушаю FM радио") and not sure("мне 73 года") and "наилучшие" in sure("в радиосвязи говорят 73?")
assert not sure("привет, как дела?") and not sure("что такое GPU?")

# --- a locator where nobody is at home
n = sure("вызывал ES1AB, я ES1ABC. он сказал S58LKO28JK"); assert "KO28JK не там, где дома" in n and "KO29JK: Эстония" in n and "kaheksa" in n and "только спроси" in n
for t in ("ES1ABC из KO29JK", "ES1ABC/P из KO28JK", "ES1ABC/8 из KO28JK", "OH2ABC из KP20LE", "ES8/OH2ABC из KO28JK", "ES1ABC вызвал OH2ABC из KP20LE"): assert "не там" not in sure(t), t
n = sure("DL1ABC из KP20LE"); assert "не там" in n and "kaheksa" not in n
R = H.Radio(); R.note("k", "мой позывной ES1ABC", now=0); assert "не там" in R.note("k", "мой локатор KO28JK", now=60) and "не там" not in H.Radio().note("k", "мой локатор KO28JK")

# --- whose callsign: only what is said for certain
for t, want in {"мой позывной ES1ABC": "ES1ABC", "Мой позывной - es1abc/8": "ES1ABC", "[пн, голосом, x] мой позывной Елена Сергей один Анна Борис Центр, приём": "ES1ABC", "вызывал ES1AB на 145 МГц, я ES1ABC": "ES1ABC", "my callsign is ES1ABC": "ES1ABC", "мой позывной теперь ES2ABC": "ES2ABC", "забудь мой позывной": "", "у меня пока нет позывного": ""}.items(): assert H.own(t) == want, (t, H.own(t))
for t in ("мой позывной ЕС1АВС", "он сказал, говорит ES1QX", "твой позывной ES1ABC", "мой позывной не скажу", "я купил RTX4090", "я PS5PRO по радио", "какой мой позывной?", "мой позывной N0CALL", "я ES1ABC", "", None): assert H.own(t) is None, t
assert "самого человека" in sure("мой позывной ES1ABC") and all("Не угадывай" in sure(t) for t in ("мой позывной ЕС1АВС", "мой позывной ес один а бэ цэ")) and "Не угадывай" not in sure("мой позывной не скажу") + sure("какой мой позывной?")
assert E.own("I'm ES1ABC, a ham") == E.own("my callsign is Echo Sierra One Alpha Bravo Charlie") == "ES1ABC" and E.own("forget my callsign") == "" and E.own("your callsign is ES1ABC") is None and "own callsign" in E.Radio().note("k", "my callsign is ES1ABC") and "Do not guess" in E.Radio().note("k", "my callsign is e s one a b c")
R = H.Radio(known=lambda key: "ES1ABC" if key == "k" else ""); assert "ES1ABC, Эко" in R.note("k", "научи меня вызывать CQ", now=0) and "N0CALL" in R.note("anna", "научи меня вызывать CQ", now=0)

# her own, and nobody's profile
R = H.Radio(hers="Q1MSH"); assert "Q1MSH по буквам: Квебек Уан Майк Сьерра Хотел" in R.note("k", "какой у тебя позывной?") and not R.note("k2", "привет, как дела?") and not H.country("Q1MSH") and "самой позывной" not in sure("какой у тебя позывной?")
assert "нет карточки" in R.note(None, "мой позывной ES1ABC") and "нет карточки" not in R.note("k", "мой позывной ES1ABC") + R.note(None, "что такое QTH?")

# spoken: one by one, and still what it means; only when the talk is about radio
R = H.Radio(); assert R.tidy("k", "Это Echo, Sierra 1, Alpha, Bravo Charlie. Рапортирую 5 9. Спасибо за куесо 7 3.") == "Это Echo, Sierra 1, Alpha, Bravo Charlie. Рапортирую 59. Спасибо за QSO 73." and R.tidy("k", "дай 5 9 рублей") == "дай 5 9 рублей"
assert R.tidy("k", "Сикью, сикью, это эко, сиерра 1 альфа браво-чарли") == "CQ, CQ, это эко, сиерра 1 альфа браво-чарли" and H.heard("эко, сиерра 1 альфа браво-чарли") == ["ES1ABC"] and E.Radio().tidy("k", "my call sign is fine, your report is 5 9, thanks for the cue ess oh") == "my call sign is fine, your report is 59, thanks for the QSO"
assert H.band("пусть будет 145.5.") == ["145.5 МГц это любительский диапазон 2 метра"] and H.band("14,2 МГц и 3.6 вольта") == ["14,2 МГц это любительский диапазон 20 метров"] and not H.band("446.05 МГц") and "2 metre" in E.band("145.5 MHz")[0]

# --- lessons
R = H.Radio(); n = R.note("k", "научи меня вызывать CQ", now=0); assert "терпеливый учитель" in n and "N0CALL" in n and "проверила" not in n
n = R.note("k", "CQ CQ CQ! Здесь ES1ABC, Елена Сергей один Анна Борис Центр, приём", now=60); assert "учебная станция" in n and "сказано верно" in n and "N0CALL" not in n and "Здесь ES1ABC, Эко" in n
n = R.note("k", "CQ CQ здесь ES1ABC, Елена Сергей один Анна Борис Михаил", now=120); assert "вместо C (Чарли или Центр) сказано M (Майк или Михаил)" in n and "ES1ABX: позывной" not in n
assert "своего позывного или имени" in R.note("k", "CQ CQ CQ!", now=130) and "не сказан по буквам" in R.note("k", "CQ CQ здесь ES1ABC", now=140)
assert "учитель" in R.note("k", "а потом что?", now=200) and "учитель" not in R.note("anna", "а потом что?", now=200)
assert "учитель" not in R.note("k", "всё, хватит уроков", now=210) and "учитель" not in R.note("k", "а потом что?", now=220) and "73" in R.note("k", "ну пока!", now=230) and not R.note("k", "ну пока!", now=9999)
R.note("k", "хочу научиться говорить по рации", now=20000); assert not R.note("k", "а потом что?", now=20000 + 9999)
assert "учитель" not in sure("научи меня танцевать")
n = E.Radio().note("k", "Teach me ham radio! CQ CQ CQ this is ES1ABC, Echo Sierra One Alpha Bravo Charlie. QTH KO28JK"); assert not tongue.RUSSIAN.search(n) and "training station" in n and "Estonia" in n and "correctly" in n, n
print("ok")
