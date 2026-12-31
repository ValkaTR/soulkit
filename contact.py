"""The chat in Resonite's Contacts tab, for a character who is a real user: the host writes «пригласи меня» there and gets an invitation, from wherever he is.

It lives in keeper.py and not in the mind, so it also works while the character sleeps. Only the host is listened to, known by the account the message came from; what others write stays unread and unanswered here.
An invitation from the host is accepted: he goes there, or straight to the host when both are in the same world already, and home again on «иди домой» or when the host has left that world.
Every message counts once, also after a restart: «перезапусти Resonite» must not be found again by the Resonite it has started.
A message from Resonite's own account usually announces a new version: then keeper.py looks at once. What it says is not read."""
import datetime, re

import caretaker, orders, renew, teleport

NEWS = "U-Resonite"
EVERY, NEWS_EVERY, OLD, SURE = 4, 60, 900, 300  # seconds between two looks; so old may a command be; so long counts a «да»
INVITE = re.compile(r"пригла(?:с|ш)|инвайт|позови|впусти|пусти меня|\binvite|let me in", re.I)
COME = re.compile(r"(?:приходи|заходи|приезжай|загляни|зайди|иди|давай|перейди)\b.{0,20}\b(?:ко мне|сюда|в мой мир|к нам)|приглашаю|\bприходи\b|come (?:over|here|to)|join (?:me|my)|visit me", re.I)
HOME = re.compile(r"\bдомой\b|возвращайся|go (?:back )?home|come back", re.I)
WAKE = re.compile(r"просн(?:ись|ёшься|ешься)|просыпайся|разбуди|подъ[её]м\b|доброе утро|вставай|wake up|\bwake\b|good morning", re.I)
STATUS = re.compile(r"статус|как (?:ты|дела)|метрик|температур|\bstatus|how are you|metrics|temperature", re.I)
WHERE = re.compile(r"\bгде (?:же |сейчас )?ты\b|\bты (?:сейчас |вообще )?где\b|\bкуда ты\b|\bгде тебя\b|\b(?:потерял\w* тебя|тебя потерял\w*|не (?:вижу|могу найти) тебя|тебя не (?:вижу|могу найти))|where (?:are|did|have) you|lost you|can't (?:find|see) you", re.I)
SAYS = {
    "ru": {"invited": "Приглашение отправил. Заходи!", "no home": "Мой дом ещё не открылся. Попробуй через минуту.", "failed": "Не вышло. Почему, написано в моей консоли.",
           "restart": "Перезапускаю Resonite, вернусь минуты через две.", "update": "Смотрю, есть ли новая версия. Если есть, посплю, обновлюсь и вернусь.", "sure": "Перезагрузить весь компьютер? Напиши «да».",
           "reboot": "Перезагружаю компьютер. Вернусь через несколько минут.", "respawn": "Готово, появился заново на старте.", "there": "Готово, я уже там: ", "unknown": "Этого места мне ещё не показывали. Знаю: ", "wake": "Просыпаюсь! Минутку.", "awake": "А я и не сплю!", "asleep": "Я сплю. Напиши «проснись», и я встану.", "held": "Меня сейчас держат на руках, не могу.", "where": "Куда? Знаю: ", "spawn": "спавн", "coming": "Иду к тебе!", "ask me": "Пришли мне приглашение из своего мира (кнопка Invite), и я сразу приду.", "going": "Иду домой.",
           "help": "Здесь я понимаю команды: ты где? · пригласи меня · приходи ко мне · иди домой · телепортируйся к … · респавнись · проснись · статус · перезапусти или обнови Resonite · обнови движок · есть обновления? · перейди на стабильную ветку · включи автообновление · перезагрузи компьютер. Поговорить можно в моём мире.",
           "sure off": "Закрыть мой Resonite? Тогда написать мне сюда уже не выйдет, открыть его снова можно только на моём компьютере. Напиши «да».", "sure poweroff": "Выключить весь компьютер? Включить его потом можно только кнопкой на нём самом. Напиши «да».", "sure engine off": "Выключить меня совсем? Включить снова можно только на моём компьютере. Напиши «да».",
           "off": "Закрываю Resonite. До встречи!", "poweroff": "Выключаю компьютер. До встречи!", "on": "Resonite и так открыт.", "engine": "Перезапускаю свой движок, вернусь через пару минут.", "engine off": "Выключаюсь. До встречи!", "engine new": "Обновляю свой движок SoulKIT, вернусь через пару минут.", "update all": "Обновляю и Resonite, и движок SoulKIT. Посплю и вернусь.",
           "which": "Что обновить: Resonite, мой движок SoulKIT, или и то и то?", "no": "Хорошо, ничего не меняю.", "offline": "GitHub не отвечает, попробуй позже.", "engine fresh": "Движок у меня самый новый. ", "newer": "Можно обновить движок до ", "new things": ". Что нового: ",
           "stable": "Теперь беру только готовые версии SoulKIT. ", "latest": "Теперь беру всё самое новое из разработки SoulKIT. ", "auto which": "Для чего: для движка SoulKIT, для Resonite, или и то и то?", "auto engine on": "Движок SoulKIT теперь обновляется сам.", "auto engine off": "Движок SoulKIT сам больше не обновляется.", "auto resonite on": "Resonite теперь обновляется сам.", "auto resonite off": "Resonite сам больше не обновляется.",
           "where i am": "Я здесь: ", "other world": "Я в другом мире: ", "zone": "Я в другой части этого мира, ", "not in": "Я ещё загружаюсь.", "back": "Мне пришлось перезапустить Resonite. Возвращаюсь к тебе!", "call me": ". Позвать меня: «телепорт ко мне»", "fresh": "У меня уже самая новая версия Resonite.", "login": "Обновиться не вышло: Steam ждёт входа на моём компьютере.", "guests": "гостей"},
    "en": {"invited": "Invitation sent. Come in!", "no home": "My home is not open yet. Try again in a minute.", "failed": "That did not work. My console says why.",
           "restart": "Restarting Resonite, back in about two minutes.", "update": "Looking for a new version. If there is one, I sleep, update and come back.", "sure": "Reboot the whole computer? Write \"yes\".",
           "reboot": "Rebooting the computer. Back in a few minutes.", "respawn": "Done, I am back at the start of this world.", "there": "Done, I am there: ", "unknown": "Nobody has shown me that place yet. I know: ", "wake": "Waking up! One moment.", "awake": "I am awake already!", "asleep": "I am asleep. Write \"wake up\" and I get up.", "held": "Somebody is holding me right now, I cannot.", "where": "Where to? I know: ", "spawn": "spawn", "coming": "On my way!", "ask me": "Send me an invitation from your world (the Invite button) and I come at once.", "going": "Going home.",
           "help": "Here I understand commands: where are you? · invite me · come to me · go home · teleport to … · respawn · wake up · status · restart or update Resonite · update the engine · any updates? · switch to stable · enable auto updates · reboot the computer. For a talk, visit my world.",
           "sure off": "Close my Resonite? Then nobody can write to me here any more, and it can only be opened again on my computer. Write \"yes\".", "sure poweroff": "Shut down the whole computer? Only the button on its case turns it on again. Write \"yes\".", "sure engine off": "Shut me down completely? I can only be started again on my computer. Write \"yes\".",
           "off": "Closing Resonite. See you!", "poweroff": "Shutting down the computer. See you!", "on": "Resonite is open already.", "engine": "Restarting my engine, back in a few minutes.", "engine off": "Shutting down. See you!", "engine new": "Updating my engine, SoulKIT. Back in a few minutes.", "update all": "Updating both Resonite and SoulKIT. I sleep a little and come back.",
           "which": "What shall I update: Resonite, my engine SoulKIT, or both?", "no": "All right, I change nothing.", "offline": "GitHub does not answer, try again later.", "engine fresh": "My engine is the newest already. ", "newer": "My engine can be updated to ", "new things": ". What is new: ",
           "stable": "From now on I take only finished versions of SoulKIT. ", "latest": "From now on I take the newest development version of SoulKIT. ", "auto which": "For what: for the engine SoulKIT, for Resonite, or for both?", "auto engine on": "The engine SoulKIT now updates itself.", "auto engine off": "The engine SoulKIT no longer updates itself.", "auto resonite on": "Resonite now updates itself.", "auto resonite off": "Resonite no longer updates itself.",
           "where i am": "I am here: ", "other world": "I am in another world: ", "zone": "I am in another part of this world, ", "not in": "I am still loading.", "back": "I had to restart Resonite. Coming back to you!", "call me": ". To call me: \"teleport to me\"", "fresh": "I already have the newest version of Resonite.", "login": "Could not update: Steam waits for a login on my computer.", "guests": "guests"}}


def stamp(t):
    return datetime.datetime.fromtimestamp(t, datetime.timezone.utc).isoformat()


def when(text):
    try:
        return datetime.datetime.fromisoformat(re.sub(r"(\.\d{6})\d+", r"\1", text).replace("Z", "+00:00")).timestamp()
    except (TypeError, ValueError):
        return 0


class Chat:
    def __init__(self, keeper, host, asked, yes, numbers):
        """asked(text): which order is in it; numbers(): how the computer is, in one line."""
        self.keeper, self.host, self.asked, self.yes, self.numbers = keeper, host, asked, yes, numbers
        self.next, self.news_next, self.news, self.lang, self.sure, self.waits = 0, 0, None, "ru", (None, 0), False  # sure: what waits for a «да», since when

    def new(self, user, after):
        """[(when, type, text)] or None."""
        r = self.keeper.ask("contact_messages", user=user, after=after, markRead=user == self.host)
        return [(when(m["sent"]), m["type"], m.get("text") or m["id"], m["sent"]) for m in r["messages"]] if r and isinstance(r.get("messages"), list) else None

    def look(self):
        now, k = self.keeper.clock(), self.keeper
        if now < self.next:
            return
        self.next = now + EVERY
        if not k.state.get("heard"):  # what was written before is no command
            k.keep(heard=stamp(now))
        for at, kind, text, sent in self.new(self.host, k.state["heard"]) or ():
            k.keep(heard=sent)  # before it is done: it may end this very Resonite
            if now - at < OLD:
                self.obey(kind, text, now)
        if now >= self.news_next:
            self.news_next = now + NEWS_EVERY
            for *_, sent in self.new(NEWS, self.news or stamp(now)) or ():
                self.news = sent
                k.say("Resonite что-то пишет, посмотрю, нет ли новой версии")
                k.asked_at = -1e9
            self.news = self.news or stamp(now)

    def tell(self, what, more=""):
        text = SAYS[self.lang][what] if what in SAYS[self.lang] else what
        r = self.keeper.ask("contact_send", user=self.host, text=text + more)
        if not r or not r.get("sent"):
            self.keeper.say("сообщение в контактах не ушло")

    def result(self, what):
        """How the update went, for whoever asked for it here."""
        if self.waits:
            self.waits = False
            self.tell(what)

    def obey(self, kind, text, now):
        if kind == "Text" and re.search(r"[a-zа-яё]", text, re.I):
            self.lang = "ru" if re.search("[а-яё]", text, re.I) else "en"
        if kind == "Text" and (goal := teleport.asked(text)) is not None:
            self.sure = None, 0
            return self.jump(goal)
        order = self.asked(text) if kind == "Text" else None
        if kind == "Text" and WAKE.search(text) and not order and len(text) <= 60:
            self.sure = None, 0
            self.keeper.say("просят в контактах: проснуться")
            self.tell("wake" if self.keeper.asleep else "awake")
            return self.keeper.asleep and self.keeper.do("wake")
        (sure, since), self.sure = self.sure, (None, 0)
        if kind == "InviteRequest" or kind == "Text" and INVITE.search(text) and not COME.search(text) and not order:
            self.keeper.say("просят в контактах: приглашение")
            return self.invite()
        if kind == "SessionInvite":
            return self.come(message=text)
        if kind != "Text":
            return
        if WHERE.search(text) and not COME.search(text) and not order:
            how, what = self.keeper.whereabouts(self.lang)
            self.keeper.say("спрашивают в контактах: где он")
            return self.tell(how, what + (SAYS[self.lang]["call me"] if how in ("where i am", "zone") else ""))
        if HOME.search(text) and not order:
            if not (world := self.home()):
                return self.tell("no home")
            self.tell("going")
            self.keeper.keep(back=0)
            return self.keeper.ask("contact_leave", world=world)
        if COME.search(text) and not order:
            return self.come()
        if sure and now - since < SURE:
            if sure in ("which", "auto on", "auto off"):
                if (one := orders.picks(text)) == "no":
                    return self.tell("no")
                if one:
                    order = {"both": "both", "engine": "engine new", "resonite": "update"}[one] if sure == "which" else f"auto {one} {sure[5:]}"
            elif self.yes.search(text):
                self.keeper.say(f"просят в контактах: {sure}")
                self.tell(sure)
                return self.keeper.do(sure)
        if order in ("reboot", "poweroff", "off", "engine off"):
            self.sure = order, now
            return self.tell("sure" if order == "reboot" else "sure " + order)
        if order in ("which", "engine new", "auto status") or order and order.startswith(("branch", "auto")):
            return self.engine(order, now)
        order = "update all" if order == "both" else order
        if order:
            self.keeper.say(f"просят в контактах: {order}")
            if order == "respawn":
                return self.tell(order if self.keeper.respawn() else "failed")
            self.tell(order)
            self.waits = order == "update"
            return self.keeper.do(order)
        self.tell(self.numbers() if STATUS.search(text) else "asleep" if self.keeper.asleep else "help")

    def engine(self, order, now):
        """What has to do with the versions of SoulKIT, and with updates by themselves."""
        self.keeper.say(f"просят в контактах: {order}")
        if order.startswith("auto") and order != "auto status":
            _, what, on = order.split()
            if what == "?":
                self.sure = f"auto {on}", now
                return self.tell("auto which")
            if what != "resonite":
                renew.auto(on == "on")
            if what != "engine":
                self.keeper.do(f"auto {on}")
            return [self.tell(f"auto {x} {on}") for x in ("engine", "resonite") if what in (x, "both")]
        if order == "auto status":
            return self.tell(" ".join(SAYS[self.lang][f"auto {x} {'on' if on else 'off'}"] for x, on in (("engine", renew.auto()), ("resonite", self.keeper.state.get("auto", True)))))
        begin = ""
        if order.startswith("branch"):
            renew.choose(b := order.split()[1])
            begin = SAYS[self.lang][b]
        renew.SEEN["at"] = 0
        if not (v := renew.versions(wait=30)):
            return self.tell(begin, SAYS[self.lang]["offline"])
        if not v["newer"]:
            self.tell(begin, SAYS[self.lang]["engine fresh"] + v["used"])
        elif order == "engine new":
            self.tell(order)
            return self.keeper.do(order)
        else:
            news = v["news"][self.lang][:4]
            self.tell(begin, SAYS[self.lang]["newer"] + v["newer"] + (SAYS[self.lang]["new things"] + "; ".join(x.rstrip(".") for x in news) if news else "") + ".")
        if order == "which":
            self.sure = "which", now
            self.tell("which")

    def jump(self, goal):
        """«Телепортируйся к ёлке», in the world he is in."""
        how, what = self.keeper.jump(goal)
        self.keeper.say(f"просят в контактах: телепорт, {how}")
        if how == "ask me":  # the host is in another world
            return self.come()
        spawn = SAYS[self.lang]["spawn"]
        self.tell(how, what or spawn if how == "there" else ", ".join([*what, spawn]) if how in ("unknown", "where") else "")

    def home(self):
        info = self.keeper.ask("session_info") or {}
        own = [w["name"] for w in info.get("worlds") or () if w.get("isAuthority") and w["name"] not in caretaker.NOT_HIS]
        return info.get("focusedWorld") if info.get("focusedWorld") in own else next(iter(own), None)

    def come(self, **which):
        self.keeper.say("просят в контактах: прийти в гости")
        if self.keeper.with_host():  # in this very world, his own or not: nothing to join, only a few steps
            how, _ = self.keeper.jump(teleport.HERE)
            self.keeper.say(f"хост в этом же мире: {how}")
            if how != "ask me":
                return self.tell(how)
        r = self.keeper.ask("contact_join", user=self.host, **which)
        self.keeper.coming = self.keeper.clock() if r and r.get("joined") else 0
        self.tell("coming" if r and r.get("joined") else "failed" if which else "ask me")

    def invite(self):
        if not (world := self.home()):
            return self.tell("no home")
        r = self.keeper.ask("contact_invite", user=self.host, world=world)
        self.tell("invited" if r and r.get("sent") else "failed")
