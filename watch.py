"""Her stopwatch and her countdown. The stopwatch counts from the moment somebody pressed the button, not from when she has thought about it. The countdown begins after her answer: the program says the numbers, one a second."""
import threading, time

NAME, LONGEST = "watch", 60
WORDS = ("Один!", "Два!", "Три!", "Четыре!", "Пять!", "Шесть!", "Семь!", "Восемь!", "Девять!", "Десять!")


def tool():
    return NAME, ("Секундомер и обратный отсчёт. start: засечь время; check: сколько прошло; stop: остановить; countdown: обратный отсчёт вслух, для старта гонки. "
                  "Отсчёт начнётся сразу после твоего ответа, числа назовёт программа, сама их не называй. Время никогда не угадывай."), {
        "type": "object", "properties": {"do": {"type": "string", "enum": ["start", "check", "stop", "countdown"]}, "seconds": {"type": "integer", "description": "Для отсчёта: с какого числа, обычно 3"},
                                         "timing": {"type": "boolean", "description": "Для отсчёта: включить ли секундомер на старте"}}, "required": ["do"]}


def span(s):
    """12.3 seconds, for her."""
    h, m = int(s // 3600), int(s % 3600 // 60)
    return (f"{h} ч " if h else "") + (f"{m} мин " if h or m else "") + (f"{s % 60:.0f} с" if h else f"{s % 60:.1f} с")


class Watch:
    def __init__(self):
        self.since, self.count, self.turn, self.left = {}, None, 0, 0  # left: what the running countdown will say next; since: key -> when; count: the countdown that waits for the end of her answer, (seconds, key or None); turn: grows with each one

    def use(self, given, key, at):
        """at: when the person asked, in seconds. Returns what her mind reads."""
        do = given.get("do")
        if do == "start":
            again = key in self.since
            self.since[key] = at
            return "Секундомер " + ("запущен заново" if again else "запущен") + ", он считает с момента просьбы."
        if do in ("check", "stop"):
            if key not in self.since:
                return "Секундомер этого человека не запущен."
            passed = max(0, at - self.since[key])
            if do == "stop":
                del self.since[key]
            return f"Прошло {span(passed)}." + (" Секундомер остановлен." if do == "stop" else " Он идёт дальше.")
        if do == "countdown":
            n = given.get("seconds") or 3
            if not isinstance(n, int) or isinstance(n, bool) or not 1 <= n <= LONGEST:
                return f"Ошибка: отсчёт бывает от 1 до {LONGEST}. Для долгого времени предложи напоминание."
            self.count = n, key if given.get("timing") is True else None
            return f"Отсчёт с {n} начнётся сразу после твоего ответа. Ответь одним коротким предложением и сами числа не называй." + (" На старте включится секундомер." if self.count[1] else "")
        return "Ошибка: do бывает start, check, stop или countdown."

    def drop(self):
        """Somebody speaks to her: a running countdown ends."""
        self.count, self.turn = None, self.turn + 1

    def go(self, ready, show, say, over=lambda: None):
        """Begin the countdown she promised, if any. ready(): waits until she has finished speaking; show(text), say(text). Returns whether there is one."""
        if not self.count:
            return False
        (n, key), self.count, self.turn = self.count, None, self.turn + 1
        mine, self.left = self.turn, n

        def run():
            try:
                ready()
                at = time.monotonic()
                for left in range(n, -1, -1):
                    if mine != self.turn:
                        return
                    self.left = left
                    if not left and key is not None:
                        self.since[key] = time.time()
                    show(str(left) if left else "Старт!")
                    if left <= len(WORDS):
                        say(WORDS[left - 1] if left else "Старт!")
                    at += 1
                    time.sleep(max(0, at - time.monotonic()) if left else 0)
            except Exception as e:  # the world may be gone
                print("отсчёт:", repr(e)[:200], flush=True)
            finally:
                over()
        threading.Thread(target=run, daemon=True).start()
        return True
