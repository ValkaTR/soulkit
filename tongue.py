"""Two selves in one body: a Russian Soul and an English one. They share the code, the body and the panel, and nothing else: each has her own folder in characters/, so neither knows what the other was told.

The program is written once, with its prompts, phrases and word patterns in Russian. lang/en/<module>.json is the phrase book: every Russian text of that module and its English counterpart.
family("en") loads all modules a second time with the texts exchanged, so the English Soul has complete modules of her own, with her own character.me, and not a word of Russian reaches her mind.
In an f-string the parts in braces are numbered: "Привет, {0}!". What only goes to the terminal (print) stays Russian.

of(text) says in which language somebody speaks, so that the right one of the two answers: see Life.become() in live.py.
After every change of a Russian text:  .venv/bin/python tongue.py   lists what has no English counterpart yet (tests/test_tongue.py fails until it has one)."""
import ast, builtins, importlib, json, pathlib, re, sys, types

HERE = pathlib.Path(__file__).resolve().parent
RUSSIAN = re.compile("[а-яё]", re.I)
MODULES = ("models", "typeface", "afk", "character", "album", "around", "beliefs", "board", "body", "calculator", "care", "chance", "rows", "chat", "chronicle", "claims", "compass", "crowd", "dictionary", "dnd", "epic", "exam", "eyes", "facts", "photo", "places", "forget", "formula", "friends", "gaze", "grim", "growth", "guards", "guide", "gulp", "ham", "healing", "homeworld", "junk", "letters", "limits", "listen", "live", "mini", "locator", "looks", "master", "metrics", "memes", "mind", "mouth", "musicbox", "newname", "notebook", "owner", "pages", "paint", "panels", "people", "plate", "plot", "recordings", "red", "remember", "reminders", "renew", "roam", "showing", "smiley", "soundlab", "state", "stories", "street", "sulk", "teacher", "teleport", "together", "tone", "trail", "wakes", "watch", "web", "things", "wiki", "wisdom")


def book(lang, module):
    file = HERE / "lang" / lang / f"{module}.json"
    return json.loads(file.read_text()) if file.exists() else {}


class Exchange(ast.NodeTransformer):
    """Puts the texts of another language into the tree of a module."""

    def __init__(self, words):
        self.words, self.missing, self.used = words, [], set()

    def find(self, text):
        if not RUSSIAN.search(text):
            return None
        if text not in self.words:
            self.missing.append(text)
            return None
        self.used.add(text)
        return self.words[text]

    def body(self, node):
        """Without the docstring."""
        if node.body and isinstance(node.body[0], ast.Expr) and isinstance(node.body[0].value, ast.Constant):
            node.body = [node.body[0], *(self.visit(x) for x in node.body[1:])]
            return node
        return self.generic_visit(node)

    visit_Module = visit_ClassDef = body

    def visit_FunctionDef(self, node):
        node.args = self.visit(node.args)
        node.decorator_list = [self.visit(x) for x in node.decorator_list]
        return self.body(node)

    def visit_Call(self, node):
        return node if isinstance(node.func, ast.Name) and node.func.id in ("print", "trouble") else self.generic_visit(node)

    def visit_Constant(self, node):
        if isinstance(node.value, str) and (new := self.find(node.value)) is not None:
            return ast.copy_location(ast.Constant(new), node)
        return node

    def visit_JoinedStr(self, node):
        text, parts = "", []
        for v in node.values:
            if isinstance(v, ast.Constant):
                text += v.value
            else:
                text += "{%d}" % len(parts)
                v.value = self.visit(v.value)
                if v.format_spec:
                    v.format_spec = self.visit(v.format_spec)
                parts.append(v)
        if (new := self.find(text)) is None:
            return node
        values = [parts[int(p[1:-1])] if re.fullmatch(r"\{\d+\}", p) and int(p[1:-1]) < len(parts) else ast.Constant(p) for p in re.split(r"(\{\d+\})", new) if p]
        return ast.fix_missing_locations(ast.copy_location(ast.JoinedStr(values), node))


def exchanged(module, lang="en"):
    """(The tree of a module in that language, the Exchange that knows what is missing)."""
    x = Exchange(book(lang, module))
    return x.visit(ast.parse((HERE / f"{module}.py").read_text())), x


FAMILIES = {}


def native(module):
    """The Russian module. live.py is the program itself when it runs."""
    main = sys.modules.get("__main__")
    return main if module == "live" and hasattr(main, "Life") else importlib.import_module(module)


class Family:
    """The modules of one self: family.mind, family.live ... For the Russian one these are the modules themselves."""

    def __init__(self, lang):
        self.lang, self.own = lang, {}

    def __getattr__(self, module):
        if module not in MODULES:
            raise AttributeError(module)
        if self.lang == "ru" or not book(self.lang, module):  # nothing in it is said to anybody: both use the same
            return native(module)
        if module not in self.own:
            self.own[module] = self.load(module)
        return self.own[module]

    def load(self, module):
        tree, x = exchanged(module, self.lang)
        if x.missing:
            print(f"{module}.py: без перевода осталось {len(x.missing)}, см. tongue.py", flush=True)
        ru, new = native(module), types.ModuleType(f"{self.lang}.{module}")
        new.__file__ = str(HERE / f"{module}.py")

        def bring(name, *a, **k):
            return getattr(self, name) if name in MODULES else builtins.__import__(name, *a, **k)
        new.__dict__["__builtins__"] = {**vars(builtins), "__import__": bring}
        exec(compile(tree, new.__file__, "exec"), new.__dict__)
        for k, v in list(vars(new).items()):  # one "except" catches the failures of both
            if isinstance(v, type) and issubclass(v, Exception) and v.__module__ == new.__name__:
                setattr(new, k, getattr(ru, k))
        return new


def family(lang):
    return FAMILIES.setdefault(lang, Family(lang))


# --- which language is this?

# words by which English is known at once; none that is also common in a chat of Russians (ok, lol, yes, no), or a word of German, French or Spanish
ENGLISH = set("""the a and is are am i i'm it's that's what's you're don't doesn't didn't can't won't isn't aren't wasn't i've i'll i'd we're they're let's you your yours he she they them their his her its we our this that these those there here
what who whom where when why how which because if then than but or not of to from with without about into for by at be been being were have has had having do does did done doing can could would should will shall must may might
hi hello hey thanks thank please sorry good morning evening night bye goodbye nice cool great love like want need know think feel see look hear listen tell say said show give make made take come go going get got play sing
my mine myself yourself very really too also just only more most some any many much every all nothing something anything everything someone anyone everyone people friend friends name mouse cute little big new old again never always now today tomorrow yesterday
beautiful favorite favourite weather world tail cheese secret question answer speak english language understand remember forget sleep dream happy sad funny stop wait help""".split())
LINK = re.compile(r"\b(?:https?|res\w+|neos\w*)://\S+|\bwww\.\S+|\S+@\S+", re.I)


def of(text, names=()):
    """"ru", "en", or None: too short, mixed or foreign, then she stays who she is. names: words that say nothing about the language, her own above all."""
    words = [w.lower() for w in re.findall(r"[^\W\d_]+(?:'[a-z]+)?", LINK.sub(" ", text).replace("’", "'"))]
    words = [w for w in words if w not in {n.lower() for n in names}]
    russian = sum(1 for w in words if RUSSIAN.search(w))
    english = sum(1 for w in words if w in ENGLISH and w != "a")
    if russian and russian >= english:
        return "ru"
    return "en" if english and english > russian else None


def main():
    bad = 0
    for m in MODULES:
        x = exchanged(m)[1]
        for t in x.missing:
            bad += 1
            print(f"{m}: {t!r}")
        for t in book("en", m).keys() - x.used:
            print(f"{m}, больше не нужно: {t[:80]!r}")
    print("не переведено:", bad)
    return bad


if __name__ == "__main__":
    sys.exit(bool(main()))
