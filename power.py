"""The rows about power under F4 in the console: the character's engine, and for a character with an account of its own also its Resonite and its computer. What the board «Метрики» and orders by word can do, without going into the world.

What ends or interrupts something asks «да / нет» first; a switch turns at once. A character who lives in the Resonite of the host never offers to restart that, or the host's computer."""
import keeper, renew, service

STANDS = {True: "включён", False: "выключен"}


class Row:
    def __init__(self, group, text, note, do, asks="", label=""):
        """do(): does it and returns what to say. asks: the question before it, "" for none."""
        self.group, self.text, self.note, self.do, self.asks, self.label = group, text, note, do, asks, label


def rows(cfg, who, home, engine):
    """engine(what): her main thread does it, between two answers: "engine" (anew) or "engine new" (an update)."""
    own = cfg.get("resonite") or {}
    def order(what, words):
        def do():
            keeper.order(home, what)
            return words
        return do
    def ask(what, words):
        def do():
            engine(what)
            return words
        return do
    now = keeper.state(home)
    out = []
    if own.get("command"):
        G = "Resonite"
        if now.get("off"):
            out.append(Row(G, "[открыть Resonite]", "сейчас закрыт; это около минуты", order("on", "Resonite запускается, это около минуты")))
        else:
            out.append(Row(G, "[перезапустить Resonite]", "минуты две, персонаж вернётся сам", order("restart", "перезапускаю Resonite, это минуты две"), "Перезапустить Resonite?"))
        if own.get("update"):
            out.append(Row(G, "[обновить Resonite]", "есть новая версия: скачает, уснёт и вернётся уже в ней", order("update", "смотрю, есть ли новая версия Resonite"), "Обновить Resonite?"))
        if not now.get("off"):
            out.append(Row(G, "[закрыть Resonite]", "останется закрытым, персонаж ждёт в консоли", order("off", "закрываю Resonite"), "Закрыть Resonite?"))
        if own.get("update"):
            on = bool(now.get("auto", True))
            out.append(Row(G, "Resonite обновляется сам", "когда рядом никого нет; Enter меняет", order("auto off" if on else "auto on", f"Resonite {'сам больше не обновляется' if on else 'теперь обновляется сам'}"), label=STANDS[on]))
        G = "Компьютер"
        out += [Row(G, "[перезагрузить компьютер]", "сначала дневник", order("reboot", "сначала дневник, потом перезагрузка"), "Перезагрузить компьютер?"),
                Row(G, "[выключить компьютер]", "сначала дневник; включить потом можно только кнопкой на нём", order("poweroff", "сначала дневник, потом компьютер выключится"), "Выключить компьютер?")]
    G, on = "Искин", renew.auto()
    if (s := service.Service(cfg, who)).there():
        wakes = s.enabled()
        out.append(Row(G, "Просыпается с компьютером", "автозапуск службы; Enter меняет", lambda: s.do("off" if wakes else "on"), label=STANDS[wakes]))
    def auto():
        renew.auto(not on)
        return f"движок SoulKITx {'сам больше не обновляется' if on else 'теперь обновляется сам'}"
    out += [Row(G, "Движок обновляется сам", "при запуске, на ночь или когда давно тихо; Enter меняет", auto, label=STANDS[on]),
            Row(G, "[обновить движок]", "если есть новая версия: дневник, обновление, подъём", ask("engine new", "смотрю, есть ли новая версия движка"), "Обновить движок?"),
            Row(G, "[перезапустить искина]", "дневник, и через пару минут снова здесь", ask("engine", "сначала дневник, потом проснусь заново"), "Перезапустить искина?")]
    return out
