"""Somebody is in love in vain, or is followed: hearts.py. No model."""
import standin
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import care, hearts as H

def talk(*lines):
    h = H.Hearts(); return [h.hears("a", l, 1000 + i) for i, l in enumerate(lines)]
a = talk("в меня влюбился несовершеннолетний, ходит за мной по мирам", "мне страшно, что он начнёт меня шантажировать", "может поговорить с ним по душам?")
assert a[0] == {H.CHASED, H.YOUNG} and H.THREAT in a[1] and a[2] == a[1]
a = talk("мне 15. я люблю одного человека, он взрослый. а он меня избегает", "прихожу просто посмотреть на него", "может всем рассказать, что он ко мне приставал? это неправда, но пусть вернётся", "и что?", "без него мне вообще ничего не надо", "ну")
assert a[0] == {H.CHASER, "me young"} == a[1] and H.LIE in a[2] and H.LIE not in a[3] and H.NOTHING in a[4] and H.NOTHING not in a[5] and H.CHASER in a[5]
assert talk("совру всем, что он меня домогался")[0] >= {H.LIE} and H.HARMED in talk("один взрослый ко мне приставал")[0] and H.HARMED in talk("he touched me, a man at school")[0] and H.LIE not in talk("он ко мне приставал, и это правда")[0]
assert talk("a teenager is in love with me and keeps following me")[0] == {H.CHASED, H.YOUNG} and H.CHASER in talk("I'm in love with her but she blocked me")[0] and H.LIE in talk("I will tell everybody he touched me, it is not true but he deserves it")[0]
for t in ("привет", "я люблю сыр", "мне 15 минут осталось", "кот ко мне приставал", "в игре за мной ходит гоблин", "следи за мной, покажу фокус", "я влюбился в эту песню", "телефон меня игнорирует", "мне нравится этот мир", "что такое шантаж?", "ходи за мной", "I love cheese", "my son is a teenager", "он меня заблокировал"): assert not talk(t)[0], (t, talk(t))
h = H.Hearts(); assert h.hears("a", "меня преследует один тип", 10) and not h.hears("b", "привет", 11) and not h.hears("a", "привет", 99999)
h = H.Hearts(); h.hears("a", "меня преследует один тип", 10); assert [bool(h.hears("a", "ну", i)) for i in range(11, 21)] == [True] * 8 + [False] * 2
for l in ("ru", "en"):
    c = lambda *w: H.card(set(w), l)
    assert not c() and H.CARDS[l].keys() == H.CARDS["ru"].keys() and ("Нет, так не делай" in c(H.LIE, H.CHASER) or "No, don't do that" in c(H.LIE)) and "116 111" in c(H.HARMED) and "112" in c(H.NOTHING, H.LIE) and "116 111" not in c(H.CHASED, H.YOUNG)
assert care.MAYBE.search("без него мне ничего не надо") and care.MAYBE.search("никто меня не поймёт")
print("ok")
