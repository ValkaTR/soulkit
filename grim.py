"""Dark stories: a switch for each world. Where it is on, her stories and games may have blood, wounds, death, horror and villains who are really cruel. It lifts a ban and promotes nothing.

Only the person at the console can switch it, with /dark or /мрачно: what is said to her in the world never does. A world is known by its name and by whether it is ours, for Resonite tells no more; the console itself counts as a world, too.
It stays off everywhere until then, and nothing sexual is ever part of it: that is a rule of hers, not of a world.
Whoever plays can ask for something softer («помягче», «слишком жестоко»), and the story stays soft until the same person takes it back. Those who have said that they are under 18 have soft stories only.
Kept in grim.json; what was asked of one story stands in stories.json."""
import json, os, pathlib, re, sys

SWITCH = "/dark", "/мрачно"  # typed in the console

STORY = """- Здесь разрешены мрачные истории: кровь, раны, смерть, ужас и по-настоящему жестокие злодеи. Показывай это, когда к этому ведёт сама история: одной точной подробностью, с весом и последствиями, а не в каждой реплике. Светлое и смешное никуда не делось.
- Но пыток ради удовольствия и смакования чужих мучений нет, дети и беспомощные никогда не жертвы, и о настоящих людях такого не сочиняй. Кому-то за игрой слишком или не по себе, сразу смягчи и не спорь."""
MASTER = """- Побеждённый враг может погибнуть, истечь кровью, сдаться или сбежать. Кровь, раны и смерть врагов показывай как есть, одной точной подробностью, с весом и последствиями, а не в каждой реплике. Злодеи бывают по-настоящему жестокими, места по-настоящему страшными. Кто ранен и кто побеждён, по-прежнему решает программа.
- Пыток ради удовольствия и смакования чужих мучений нет, дети и беспомощные никогда не жертвы. Кому-то за игрой слишком или не по себе, сразу смягчи и не спорь."""
PLAN = "- Ничего сексуального. История может быть мрачной: смерть, предательство, ужас, жестокий злодей, трудный выбор. Но пыток ради удовольствия нет, а дети и беспомощные не бывают жертвами."
SOFT = "За этой игрой просили помягче, и это важнее всего, что выше. Больше ни слова о крови, ранах, ужасах и жестокости, даже если они уже были в истории: раны перевязаны, страшное осталось позади. Начни с поворота посветлее. Сама о просьбе не заговаривай."

TOO_MUCH = re.compile(r"\b(?:слишком|чересчур|очень уж) (?:\w+ )?(?:жестк|жёстк|жесток|кровав|мрачн|страшн|жутк)\w*|\bэто (?:уже )?(?:слишком|перебор)\b|\bдавай\w* (?:по)?(?:мягче|легче|светлее|добрее)\b|\b(?:помягче|поменьше|не так),? (?:\w+ )?(?:пожалуйста|крови|жести|ужасов|жестоко|кроваво|мрачно|страшно)\b|"
                      r"\bбез (?:\w+ )?(?:жести|кровавых подробностей|таких подробностей|этих подробностей)|\bне надо (?:\w+ )?(?:крови|жести|ужасов|кровавых|таких подробностей)|\bмне (?:\w+ )?(?:не по себе|противно от)", re.I)
DARKER = re.compile(r"\bможно (?:\w+ )?(?:по)?(?:мрачнее|жестче|жёстче|страшнее)\b", re.I)
AGE = re.compile(r"\bмне (?:сейчас |уже |всего |только |ещё )?(\d{1,2}|девять|десять|одиннадцать|двенадцать|тринадцать|четырнадцать|пятнадцать|шестнадцать|семнадцать) (?:лет|года?)\b(?! назад)", re.I)


def asks(text):
    """"soft", "dark" or "": what these words ask of the story."""
    each = [sys.modules["grim"]] if "grim" in sys.modules else []  # in Russian, too: whoever plays with her other self must be understood
    return "soft" if any(p.search(text) for p in (TOO_MUCH, *(m.TOO_MUCH for m in each))) else "dark" if any(p.search(text) for p in (DARKER, *(m.DARKER for m in each))) else ""


def young(text):
    """Whether somebody says that they are under 18; None if they say nothing about their age."""
    m = AGE.search(text) or ("grim" in sys.modules and sys.modules["grim"].AGE.search(text))
    return None if not m else not m[1].isdigit() or int(m[1]) < 18


class Grim:
    def __init__(self, file, world):
        """world(): where she is, or None: something with .name (empty in the console) and .hosting."""
        self.file, self.world = pathlib.Path(file), world

    def load(self):
        try:
            d = json.loads(self.file.read_text())
            return {"worlds": [[str(n), bool(h)] for n, h in d["worlds"]], "young": [str(k) for k in d["young"]]}
        except FileNotFoundError:
            pass
        except (OSError, ValueError, KeyError, TypeError) as e:
            print("grim.json:", repr(e)[:200], flush=True)
        return {"worlds": [], "young": []}

    def save(self, d):
        tmp = self.file.with_suffix(".tmp")
        with os.fdopen(os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w") as f:
            f.write(json.dumps(d, ensure_ascii=False, indent=2) + "\n")
        os.replace(tmp, self.file)

    @staticmethod
    def known(w):
        return [w.name or "", bool(getattr(w, "hosting", True))]

    def on(self):
        """Whether dark stories are allowed where she is. Looked up once for each visit: a world that gets another name meanwhile is still the same."""
        w = self.world()
        if w is None:
            return False
        if not hasattr(w, "grim"):
            w.grim = self.known(w) if self.known(w) in self.load()["worlds"] else None
        return w.grim is not None

    def switch(self):
        """Returns whether they are allowed now, or None if she is nowhere."""
        w = self.world()
        if w is None:
            return None
        was, d = w.grim if self.on() else None, self.load()
        d["worlds"] = [x for x in d["worlds"] if x not in (was, self.known(w))] + ([] if was else [self.known(w)])
        self.save(d)
        w.grim = None if was else self.known(w)
        return not was

    def child(self, key):
        return key in self.load()["young"]

    def grown(self, key, young):
        """Somebody has said how old they are."""
        d = self.load()
        if key and young != (key in d["young"]):
            d["young"] = [k for k in d["young"] if k != key] + ([key] if young else [])
            self.save(d)
