"""Her own inventory: «сохрани это себе» for whatever lies on her plate, «достань лампу» later, in any world.

A thing is kept as a file of Resonite's own kind (.resonitepackage, with its pictures and sounds inside), in myobjectbank/ of her folder, never in anybody's cloud. The inventory of the host is neither read nor written.
Not kept: what its maker does not let out of Resonite (License), protected avatars, and what is too heavy. What was given to her in secret is only shown to whoever gave it, when they are alone.
Both her selves share it, as they share the body. Whoever put a thing there, and the host, may have it thrown away; «Забудь меня» does so too.
The tool is only offered when the words sound like it, for it costs room in her mind, see called()."""
import datetime, json, os, pathlib, re, threading, time
import character
from trouble import trouble

NAME, FOLDER = "inventory", "myobjectbank"
MOST, HEAVY, ALL = 200, 100_000_000, 4_000_000_000  # things; bytes of one; bytes of all
REACH, DOWN, PATIENCE = .8, .35, 50_000  # metres before whoever asked, and below their eyes; milliseconds for packing
CALLED = re.compile(r"инвентар|хранилищ|\bбанк\w* (?:предмет|вещ)|\bсундук|\bрюкзак|\bсохрани|\bсохранить|\bсохранишь|\bоставь (?:это |её |его )?себе|\bзабери\b|возьми (?:это |её |его )?себе|\bприбереги|\bположи\b.{0,20}\bсебе|\bполк[аеиу]\b|\bдостань|\bдостать|\bдостанешь|\bвытащи|\bверни мо|\bзагрузи|\bзаспавни|\bотдай|\bвыложи|\bвыброси|\bубери\b|\bубрать\b|\bспрячь|\bчто у тебя (?:есть|там|лежит)|\binventor|\bstorage\b|\bitem bank|\bbackpack|\bsave\b|\bkeep (?:it|this|that)\b|\bstore\b|\btake (?:it |this |that )?out\b|\bbring back|\bgive .{0,20}back|\bload\b|\bspawn (?:me |us )?(?:a|an|the|my)\b|\bput .{0,20}away\b|\bremove\b|\bthrow .{0,20}away\b|\bwhat do you have", re.I)
SAVES = re.compile(r"\bсохран|\b(?:убери|закинь|спрячь)\b.{0,20} (?:в|к себе в) |\bоставь\b|\bзабери\b|\bвозьми\b|\bприбереги|\bположи\b|\bsave\b|\bkeep\b|\bstore\b|\bput\b", re.I)


def called(text):
    """Whether these words may be about her inventory."""
    return bool(CALLED.search(text))


def tool():
    return NAME, ("Твой инвентарь, он же хранилище или банк предметов: вещи из Resonite, которые ты хранишь. save: сохранить то, что сейчас лежит на твоём пьедестале; load: достать вещь, копия появится перед тем, кто просит; away: убрать из мира копию, которую доставали; list: что у тебя есть; delete: выбросить насовсем, только если прямо просят. "
                  "Сделано лишь то, о чём инструмент ответил «Готово»."), {
        "type": "object", "properties": {"do": {"type": "string", "enum": ["save", "load", "away", "list", "delete"]},
                                         "name": {"type": "string", "description": "Название вещи. Для save: как её назвал человек, иначе пусто"}}, "required": ["do"]}


def note():
    """For the system prompt."""
    return "У тебя есть свой инвентарь: любую вещь с пьедестала ты можешь сохранить себе и потом достать снова, в любом мире («сохрани это», «достань лампу», «что у тебя в инвентаре?»). В инвентари людей ты не заглядываешь.\n"


def plain(text):
    return " ".join(re.findall(r"\w+", str(text or "").casefold().replace("ё", "е")))


class Things:
    def __init__(self, w, home, plate=lambda: None, spot=lambda who: None):
        """home: the folder of her body; plate(): her plate or None; spot(who): (where this person's eyes are, which way they look in degrees), or None."""
        self.w, self.home, self.plate, self.spot, self.lock = w, pathlib.Path(home), plate, spot, threading.RLock()
        self.out = []  # the copies she took out: {"name", "slot", "key", "secret"}

    @property
    def folder(self):
        new = self.home / FOLDER
        for old in (self.home / "MyObjectBank", self.home / "things"):  # its names until 2026-12-31
            if (old / "things.json").exists() and not new.exists():
                os.rename(old, new)
        return new

    def begin(self):
        """The folder, which git is not to look into."""
        self.folder.mkdir(mode=0o700, parents=True, exist_ok=True)
        if not (self.folder / ".gitignore").exists():
            (self.folder / ".gitignore").write_text("*\n")

    def load(self):
        try:
            return json.loads((self.folder / "things.json").read_text(encoding="utf-8"))
        except FileNotFoundError:
            return []

    def keep(self, all_):
        file = self.folder / "things.json"
        tmp = file.with_suffix(".tmp")
        with os.fdopen(os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w", encoding="utf-8") as f:
            json.dump(all_, f, ensure_ascii=False, indent=1)
        os.replace(tmp, file)

    @staticmethod
    def seen(all_, key, alone):
        """What this person may hear of now."""
        return [x for x in all_ if not x["secret"] or x["by"]["key"] == key and alone]

    @staticmethod
    def find(name, among):
        """The things that are meant: of that very name, or else those that have all its words, the endings aside."""
        said = plain(name)
        if not said:
            return []
        if same := [x for x in among if plain(x["name"]) == said]:
            return same
        stem = lambda t: t[:max(3, len(t) - 2)]
        return [x for x in among if all(any(t.startswith(stem(s)) or s.startswith(stem(t)) for t in plain(x["name"]).split()) for s in said.split())]

    def use(self, given, who, key, secret, alone):
        """What her mind reads as the result. who: people's Who; key: their profile; secret: whether this talk is one; alone: whether nobody else hears it."""
        do, name = given.get("do"), " ".join(re.sub(r"[<>\[\]«»\"\n]", " ", str(given.get("name") or "")).split())[:80]
        try:
            with self.lock:
                all_ = self.load()
                mine = self.seen(all_, key, alone or secret)
                match do:
                    case "save":
                        out = self.save(all_, name, who, key, secret)
                    case "load":
                        out = self.fetch(mine, name, who, key)
                    case "away":
                        out = self.away(name, who, key, alone or secret)
                    case "list":
                        out = "В инвентаре: " + "; ".join(f"«{x['name']}», от {x['by']['name']}, {x['at'][:10]}" for x in mine[-40:]) + "." + (f" И ещё {len(mine) - 40}, более старых." if len(mine) > 40 else "") if mine else "В инвентаре пока пусто."
                    case "delete":
                        out = self.drop(all_, mine, name, who, key)
                    case _:
                        out = "Ошибка: do бывает save, load, away, list или delete."
        except Exception as e:
            if getattr(e, "closed", False):
                raise
            trouble("инвентарь:", e, 300)
            out = "Ошибка: не получилось, Resonite не дал этого сделать. Скажи об этом честно."
        return character.me.gender(out)

    def save(self, all_, name, who, key, secret):
        plate = self.plate()
        if not plate or not (lies := plate.there()):
            return "Ошибка: на пьедестале ничего нет. Попроси положить вещь на пьедестал (кнопка «Пьедестал») и сказать ещё раз."
        thing = lies["id"]
        r = self.w.call("find_components", rootId=thing, typePattern="^(License|SimpleAvatarProtection|AvatarRoot)$", limit=20)
        for c in next(v for v in r.values() if isinstance(v, list)):
            if c["type"] != "License":
                return "Ошибка: это чей-то аватар, такое ты не хранишь."
            may = self.w.members(c["id"]).get("CanExport")
            if not (may.get("value") if isinstance(may, dict) else may):
                return "Ошибка: автор этой вещи не разрешил её копировать наружу, это записано в ней самой. Скажи об этом честно; в обычный инвентарь Resonite человек может сохранить её сам."
        if len(all_) >= MOST:
            return f"Ошибка: инвентарь полон, в нём {MOST} вещей. Что-то нужно сначала выбросить."
        name = name or lies["name"] or "вещь"
        taken = {plain(x["name"]) for x in all_}
        if plain(name) in taken:
            name = next(f"{name} {n}" for n in range(2, MOST + 3) if plain(f"{name} {n}") not in taken)
        on = plate.table.on if plate.table else None  # a picture is made small there: its own size is the one from before
        t = on["was"]["global"] if on and on["id"] == thing else self.w.call("get_slot_transform", id=thing)["global"]
        self.begin()
        file = self.folder / f"{time.strftime('%Y-%m-%d_%H-%M-%S')}-{time.time_ns() // 1000 % 10**6:06}.resonitepackage"
        try:
            self.w.call("export_package", id=thing, path=str(file), timeoutMs=PATIENCE)
            file.chmod(0o600)
            size = file.stat().st_size
            if size > HEAVY or size + sum(x["bytes"] for x in all_) > ALL:
                file.unlink()
                return f"Ошибка: вещь слишком тяжёлая, {size // 1_000_000} МБ, в инвентарь не влезет."
        except BaseException:
            file.unlink(missing_ok=True)  # half a thing is worse than none
            raise
        self.keep([*all_, {"name": name, "file": file.name, "bytes": size, "at": f"{datetime.datetime.now():%Y-%m-%d %H:%M}", "by": {"key": key, "id": who.uid, "name": who.name}, "secret": bool(secret), "scale": t["scale"], "rotation": t["rotation"]}])
        print("инвентарь: сохранено", "(секрет)" if secret else f"«{name}»", f"{size / 1e6:.1f} МБ", flush=True)
        return f"Готово: «{name}» теперь в твоём инвентаре. Сама вещь осталась на пьедестале, человек может её забрать."

    def fetch(self, mine, name, who, key):
        found = self.find(name, mine)
        if not found:
            return ("Ошибка: такой вещи в инвентаре нет. Есть: " + ", ".join(f"«{x['name']}»" for x in mine[-20:]) + "." if mine else "Ошибка: в инвентаре пока пусто.")
        if len(found) > 1:
            return "Ошибка: подходит несколько вещей, спроси, которую: " + ", ".join(f"«{x['name']}»" for x in found[:8]) + "."
        x, at = found[0], self.spot(who)
        file = self.folder / pathlib.Path(x["file"]).name
        if not file.exists():
            return "Ошибка: файл этой вещи пропал. Скажи об этом честно."
        if not at:
            return "Ошибка: непонятно, перед кем её положить: этого человека нет в мире."
        root = self.w.call("import_package", path=str(file), parentId="Root", position=at, timeoutMs=PATIENCE)["root"]
        slot = root["$ref"] if isinstance(root, dict) else root
        self.out = [*self.out, {"name": x["name"], "slot": slot, "key": key, "secret": x["secret"]}][-MOST:]
        self.w.call("update_slot", id=slot, position=at, rotation=x["rotation"], scale=x["scale"], active=True)
        print("инвентарь: достала", "(секрет)" if x["secret"] else f"«{x['name']}»", flush=True)
        return f"Готово: «{x['name']}» перед человеком, это копия, а в инвентаре вещь осталась."

    def away(self, name, who, key, alone):
        """Take a copy out of the world again that came from here. Only such a copy, and not out of anybody's hand."""
        mine = [x for x in self.out if (not x["secret"] or x["key"] == key and alone) and (who.host or x["key"] == key)]
        found = self.find(name, mine) if name else mine
        if not found:
            return "Ошибка: убрать можно только копию, которую доставали из твоего инвентаря, и такой сейчас нет. Остальное человек убирает сам. Скажи об этом честно."
        x = found[-1]  # the one taken out last
        try:
            path = self.w.call("stat", id=x["slot"])["path"]
        except Exception as e:
            if getattr(e, "closed", False):
                raise
            if "No element" not in str(e):
                raise
            self.out.remove(x)
            return f"Ошибка: копии «{x['name']}» в этом мире уже нет."
        if "/User " in path:
            return f"Ошибка: «{x['name']}» у кого-то в руках или надета. Попроси сначала отпустить."
        self.w.call("destroy", id=x["slot"])
        self.out.remove(x)
        print("инвентарь: убрано", "(секрет)" if x["secret"] else f"«{x['name']}»", flush=True)
        return f"Готово: копии «{x['name']}» в мире больше нет, а в инвентаре вещь осталась."

    def drop(self, all_, mine, name, who, key):
        found = self.find(name, mine)
        if len(found) != 1:
            return "Ошибка: подходит несколько вещей, спроси, которую: " + ", ".join(f"«{x['name']}»" for x in found[:8]) + "." if found else "Ошибка: такой вещи в инвентаре нет."
        x = found[0]
        if not who.host and x["by"]["key"] != key:
            return f"Ошибка: выбросить её может только тот, кто её дал, или {character.HOST}."
        self.keep([y for y in all_ if y is not x])
        (self.folder / pathlib.Path(x["file"]).name).unlink(missing_ok=True)
        print("инвентарь: выброшено", "(секрет)" if x["secret"] else f"«{x['name']}»", flush=True)
        return f"Готово: «{x['name']}» больше нет."

    def forget(self, key, uid=None):
        """«Забудь меня»: what this person gave her goes."""
        with self.lock:
            all_ = self.load()
            gone = [x for x in all_ if x["by"]["key"] == key or uid and x["by"].get("id") == uid]
            if gone:
                self.keep([x for x in all_ if x not in gone])
            for x in gone:
                (self.folder / pathlib.Path(x["file"]).name).unlink(missing_ok=True)
