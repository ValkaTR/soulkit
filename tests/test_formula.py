"""A calculation on the board: when she is asked for one, and whether its numbers agree. Needs no model."""
import standin
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import formula as F, tongue

ASK = "Посчитай, пожалуйста, трёхфазную мощность, если сеть европейская и ток 16 А."
for x in (ASK, "какое сопротивление, если 12 вольт и 2 ампера?", "what is the power of 230 V at 16 A?", "сколько ватт при 5 А и 12 В", "Покажи, как рассчитывается длина волны внутри камеры микроволновой печи.", "покажи расчёт мощности", "how do you calculate the wavelength?"):
    assert F.reckons(x), x
for x in ("Посчитай 5 + 7", "сколько тебе лет?", "какая ты красивая", "мощность это что?", "у меня ток 16 ампер", "what is your name", "сколько сейчас градусов на улице", "как дела?", "покажи картинку", "как ты считаешь, мы друзья?"):
    assert not F.reckons(x), x
for x in ("рассчитай остывание кружки горячего чая", "рассчитай остывание кружки горячего чай", "посчитай разряд конденсатора", "calculate how a cup of tea cools"):
    assert F.reckons(x) and F.course(x), x
# heard wrong by a letter
for x in ("Привет. Рассчитай, пожалуйста, оставание горячего чая.", "посчитай охлождение процессора", "рассчитай разредку конденсатора"): assert F.course(x) and F.reckons(x), x
assert "40 минут" in F.steps("рассчитай оставание горячего чая", True) and not any(F.reckons(x) for x in ("посчитай заседания", "рассчитай, сколько дней до нового года", "горячий чай остаётся", "посчитай овец"))
# one set of numbers for a drink
for x, want in (("чашка зелёного чая", ("80 °C", "= 30 ", "12 минут")), ("кружка кофе", ("90 °C", "= 40 ", "22 минут")), ("чай под крышкой", ("90 °C", "= 60 ")), ("кофе без крышки", ("= 30 ",)), ("я заварил зелёный чай", ("80 °C", "= 30 ", "12 минут")), ("a cup of green tea", ("80 °C", "= 30 "))): assert all(w in F.brew(x) for w in want), (x, F.brew(x))
assert F.figures(r"t = 30 \cdot \ln\frac{80 - 20}{T_1 - T_{12}} \approx 12{,}2") == {30, 80, 20, 12.2}
# logarithms are checked as well
for x in (r"t=20\cdot \ln \frac{70}{40}\approx 11.2\ \text{мин}", r"t=20\ln\left(\frac{90-20}{60-20}\right)\approx 11{,}2\,\text{мин}", r"t = 40 \cdot \ln(1.75) = 22.4", r"\ln 1 = 0", r"20 \lg 10 = 20", r"t=-40\cdot\ln\frac{60-20}{90-20}\approx 22.4\ \text{мин}", r"t=\tau\ln\frac{T_0}{T}", r"\ln(e^{2})=2", r"t = 20 \ln 1{,}75 \approx 11{,}2", r"2-2=0", r"2x=8\quad\Rightarrow\quad x=4,\ y=3", r"20\ln\frac{3}{2}\approx 8.1"): assert F.disagree(x) is None, (x, F.disagree(x))
for x in (r"t=20\cdot \ln \frac{70}{40}\approx 8.1\ \text{мин}", r"t=20\cdot\ln\left(\frac{70}{40}\right)\approx 8{,}1", r"t = 20 \ln(1.75) = 8.1", r"20 \lg 10 = 25", r"\ln 1 = 3", r"x=1\quad 2+2=5"): assert F.disagree(x), x
# «how long» asks for it, too
for x in ("Привет, Душа. Я сегодня заварил себе чашку зелёного чая. Как долго оно будет остывать?", "Когда остынет мой чай?", "через сколько минут остынет кофе", "чай остывает долго ли?", "Сколько времени чай будет горячим?", "за сколько зарядится конденсатор", "сколько часов заряжается аккумулятор?", "как быстро нагреется вода в чайнике",
          "How long will my tea take to cool down?", "when will the coffee cool", "how long does the battery take to charge?", "How long will my tea stay warm?"): assert F.reckons(x) and F.course(x), x
assert "40 минут" in F.steps("Я заварил чашку чая. Как долго он будет остывать?", True) and "plot" in F.steps("Как долго он будет остывать?", True)
for x in ("как долго ты будешь остывать после ссоры?", "когда остынут чувства", "How long have you been in charge?", "чай остыл", "that's cool, how long is the film?", "когда ты придёшь пить чай", "как долго идёт фильм", "Когда будет чай?", "when will you charge me", "сколько времени?", "how long is your tail"): assert not F.reckons(x), x
assert not F.course(ASK) and not F.reckons("чай остывает, пей скорее") and not F.reckons("у меня разряд по шахматам")
assert F.reckons("а если 32 ампера?", ASK) and not F.reckons("а если 32 ампера?", "привет") and not F.reckons("спасибо!", ASK)

good = (r"P = \sqrt{3} \cdot U_{л} \cdot I_{л} = \sqrt{3} \cdot 400 \cdot 16 = 11085\,\text{Вт} \approx 11{,}1\,\text{кВт}", r"\sqrt{3} \cdot 400\,\text{В} \cdot 16\,\text{А} \approx 11\,085\,\text{Вт}", r"P = 3 \cdot 230 \cdot 16 = 11040", r"\cos\varphi = 1",
        r"R = \frac{U}{I} = \frac{12}{2} = 6\,\text{Ом}", r"E = mc^2", r"x^2 + y^2 = 1", r"I = \frac{230}{\sqrt{2}} = 162{,}6", r"t = 90\,\text{мин} = 1.5\,\text{ч}", r"i\hbar \frac{\partial}{\partial t} \psi = H\psi", r"2^{10} = 1024", r"U_л = \sqrt{3} \cdot 230 = 398 \approx 400", r"\begin{pmatrix}1&2\\3&4\end{pmatrix} = 5", r"9^{9^{9}} = 1", r"T(300) = 20 + 70 e^{-5/8} \approx 57{,}5^\circ\text{C}", r"20 + 70 \cdot e^{-\frac{10}{40}} \approx 74{,}5\,^{\circ}\mathrm{C}", r"T(t) = 20 + 70 e^{-t/40}", r"20 + 70\exp\left(-\frac{5}{8}\right) = 57.5", "=", "", "\\", r"\frac{1}{0} = 2")
good += (r"t = \sqrt{\frac{2h}{g}} = \sqrt{\frac{2 \cdot 10}{9.8}} \approx 1.43 \text{ c}", r"\sqrt{\frac{20}{9.8}} = \frac{10}{7} \approx 1.43 \text{ с}", r"v = \sqrt{2 \cdot 9{,}81 \cdot 10} \approx 14{,}0\,\text{м/с} \approx 50\text{ км/ч}", r"\frac{1001}{1000} \cdot 2 = 2{,}002", r"\frac{100}{99} = 1{,}0101", r"0{,}05 \cdot 100 = 5")
for x in good:
    assert F.disagree(x) is None, (x, F.disagree(x))
for x in (r"P = \sqrt{3} \cdot 400 \cdot 16 = 2771\,\text{Вт}", r"3 \cdot 230 \cdot 16 = 11{,}5\,\text{кВт}", r"\frac{12}{5} = 2", "2 + 2 = 5", r"T(300) = 20 + 70 e^{-300/240} \approx 36{,}9^\circ", r"T = 20 + 70 \cdot e^{-1.25} = 36.9\,^{\circ}\text{C}", r"20 + 70\exp(-1.25) = 50", *(rf"T(15)=20+(90-20)e^{{-15/40}}=76{{,}}3{c}" for c in (r"\,^\circ\text{C}", r"\,^\circ\,\mathrm{C}", r"~^{\circ}C", r"\;{}^\circ\mathrm C", r"\ °C", r"\text{ °C}"))):
    assert F.disagree(x), x
hung = []; B = F.Boards.__new__(F.Boards) if hasattr(F, "Boards") else None
if B:
    B.write = lambda title, lines: "x.png"
    assert "не сходятся" in B.use({"lines": ["2 + 2 = 5"]}, False, lambda *a: hung.append(a)) and not hung and B.use({"lines": ["2 + 2 = 4"]}, False, lambda *a: hung.append(a)).startswith("Готово") and hung
assert "plot" in B.use({"lines": ["2 + 2 = 4"]}, False, lambda *a: None, True)
E = tongue.family("en").formula; assert E.course("How long will my tea take to cool down?") and E.course("How long will my tea stay warm?") and not E.reckons("How long have you been in charge?") and E.reckons("How much power is 230 V at 16 A?") and "calculator" in E.STEPS and not any("а" <= c <= "я" for c in E.STEPS.lower())
assert F.unescaped("5~м") == r"5\,м" and F.unescaped("e^{-t/\tau} \frac{1}{2} \beta \rho \nu") == r"e^{-t/\tau} \frac{1}{2} \beta \rho \nu" and F.unescaped(r"\tau + \frac{a}{b}") == r"\tau + \frac{a}{b}"
TEA = "Рассчитай остывание кружки горячего чая"
assert F.reckons("А если накрыть крышкой?", TEA) and "под крышкой" in F.steps("А если накрыть крышкой?", True, TEA) and "plot" in F.steps("А если накрыть крышкой?", True, TEA) and not F.reckons("А если накрыть крышкой?", "привет") and not F.reckons("спасибо, красиво", TEA)
assert "plot" not in F.steps(TEA, False) and "термос" in F.steps(TEA, True) and "термос" not in F.steps("посчитай разряд конденсатора", True)
print("ALL OK")
