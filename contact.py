"""The chat in Resonite's Contacts tab, for a character who is a real user: the host writes «пригласи меня» there and gets an invitation, from wherever he is.

It lives in keeper.py and not in the mind, so it also works while the character sleeps. Orders are taken only from the host, known by the account the message came from.
Everything that is no order goes to his mind as a letter, from the host and from all friends (accepted contacts), and is answered here; see friends.py. Friends may also invite him into their worlds, and friend requests are accepted by himself unless the host has switched that off.
An invitation from the host is accepted: he goes there, or straight to the host when both are in the same world already, and home again on «иди домой» or when the host has left that world.
Every message counts once, also after a restart: «перезапусти Resonite» must not be found again by the Resonite it has started.
A message from Resonite's own account usually announces a new version: then keeper.py looks at once. What it says is not read."""
import datetime, re, types

import caretaker, circle, dials, errand, friends, limits, messenger, orders, presence, renew, rights, settings, teleport

NEWS = "U-Resonite"
LATER, HOURLY = 1800, 40  # so long he remembers an invitation he could not follow; so many letters of one friend in an hour are answered: two characters would never stop
ANYWAY = re.compile(r"вс[её] равно|вс[её]-таки|\banyway\b|телепорт|\bteleport", re.I)
HELP = re.compile(r"^\W*(?:\w+\W+)?(?:помощь|команды|список команд|что ты умеешь|help|commands)\W*$", re.I)
EVERY, NEWS_EVERY, OLD, SURE = 4, 60, 900, 300  # seconds between two looks; so old may a command be; so long counts a «да»
INVITE = re.compile(r"пригла(?:с|ш)|инвайт|позови|впусти|пусти меня|\binvite|let me in", re.I)
COME = re.compile(r"(?:приходи|заходи|приезжай|загляни|зайди|иди|давай|перейди)\b.{0,20}\b(?:ко мне|сюда|в мой мир|к нам)|приглашаю|\bприходи\b|come (?:over|here|to)|join (?:me|my)|visit me", re.I)
STEP = re.compile(r"\bподойди(?:те)?\b.{0,20}\b(?:ко мне|сюда|к нам)\b|\b(?:walk|step) (?:over )?(?:to me|here)\b|\bcome closer\b", re.I)  # from somebody in another world it means the same; in this one he walks, see Life.beckoned() in live.py
HOME = re.compile(r"\bдомой\b|возвращайся|go (?:back )?home|come back", re.I)
WAKE = re.compile(r"просн(?:ись|ёшься|ешься)|просыпайся|разбуди|подъ[её]м\b|доброе утро|вставай|wake up|\bwake\b|good morning", re.I)
STATUS = re.compile(r"статус|метрик|температур|\bstatus|metrics|temperature", re.I)
WHERE = re.compile(r"\bгде (?:же |сейчас )?ты\b|\bты (?:сейчас |вообще )?где\b|\bкуда ты\b|\bгде тебя\b|\b(?:потерял\w* тебя|тебя потерял\w*|не (?:вижу|могу найти) тебя|тебя не (?:вижу|могу найти))|where (?:are|did|have) you|lost you|can't (?:find|see) you", re.I)
SAYS = {
    "ru": {"busy here": "Мне тут не скучно, со мной общаются. Всё равно телепортироваться к тебе?", "bye first": "Ок, только скажу им, что мне пора телепортироваться.", "idle": "Ок, телепортируюсь к тебе. Всё равно тут скучно, никто не разговаривает.", "stays": "Хорошо, побуду ещё тут.",
           "sleep": "Спокойной ночи! Запишу дневник и усну. Понадоблюсь, напиши «проснись».", "night": "Я сплю. Проснусь и отвечу!", "later": "Сейчас не могу уйти, со мной разговаривают. Освобожусь и сразу приду!", "coming friend": "Уже иду!",
           "friends now": "Привет! Вот мы и друзья :) Пиши мне сюда, можно и голосовым, или приглашай в свой мир, с радостью приду. / Hi! We are friends now :) Write to me here, voice messages work too, or invite me to your world, I would love to come.",
           "friend?": "Ко мне в друзья просится ", "accept?": ". Принять? Напиши «да».", "accepted": "Теперь мы друзья: ", "nobody": "Сейчас никто не просится в друзья.", "friends on": "Теперь принимаю заявки в друзья сам.", "friends off": "Теперь о каждой заявке в друзья сначала спрошу тебя.",
           "plan": "Понял задание так: ", "plan?": ". Всё верно? Напиши «да».", "plan odd": ". Не понял и пропущу: ", "plan go": "Приступаю! Список записан, перезагрузку он переживёт.", "plan done": "Всё сделано!", "plan asleep": ". После перезагрузки я сам не проснусь: автозапуск выключен",
           "invited": "Приглашение отправил. Заходи!", "no home": "Мой дом ещё не открылся. Попробуй через минуту.", "failed": "Не вышло. Почему, написано в моей консоли.",
           "restart": "Перезапускаю Resonite, вернусь минуты через две.", "update": "Смотрю, есть ли новая версия. Если есть, посплю, обновлюсь и вернусь.", "sure": "Перезагрузить весь компьютер? Напиши «да».",
           "reboot": "Перезагружаю компьютер. Вернусь через несколько минут.", "respawn": "Готово, появился заново на старте.", "there": "Готово, я уже там: ", "unknown": "Этого места мне ещё не показывали. Знаю: ", "wake": "Просыпаюсь! Минутку.", "awake": "А я и не сплю!", "asleep": "Я сплю. Напиши «проснись», и я встану.", "held": "Меня сейчас держат на руках, не могу.", "where": "Куда? Знаю: ", "spawn": "спавн", "coming": "Иду к тебе!", "ask me": "Пришли мне приглашение из своего мира (кнопка Invite), и я сразу приду.", "going": "Иду домой.",
           "help": "Поговорить со мной можно прямо здесь, текстом или голосовым. А ещё я понимаю команды: ты где? · пригласи меня · приходи ко мне · иди домой · телепортируйся к … · респавнись · проснись · статус · перезапусти или обнови Resonite · обнови движок · есть обновления? · перейди на стабильную ветку · включи автообновление · принимай заявки в друзья сам · перезагрузи компьютер. Можно несколько сразу: обнови движок, потом перезагрузи компьютер, а когда вернёшься, телепортируйся ко мне.",
           "sure off": "Закрыть мой Resonite? Тогда написать мне сюда уже не выйдет, открыть его снова можно только на моём компьютере. Напиши «да».", "sure poweroff": "Выключить весь компьютер? Включить его потом можно только кнопкой на нём самом. Напиши «да».", "sure engine off": "Выключить мой движок? Ум и голос выключатся, память и видеокарта освободятся, а Resonite останется открытым. Разбудить меня можно словом «проснись» здесь, или нажать на меня в мире и держать 3 секунды. Напиши «да».",
           "off": "Закрываю Resonite. До встречи!", "poweroff": "Выключаю компьютер. До встречи!", "on": "Resonite и так открыт.", "engine": "Перезапускаю свой движок, вернусь через пару минут.", "engine off": "Выключаю движок. Понадоблюсь, напиши «проснись».", "engine new": "Обновляю свой движок SoulKITx, вернусь через пару минут.", "update all": "Обновляю и Resonite, и движок SoulKITx. Посплю и вернусь.",
           "yours not": "Это мне разрешает только мой хост.", "which": "Что обновить: Resonite, мой движок SoulKITx, или и то и то?", "no": "Хорошо, ничего не меняю.", "offline": "GitHub не отвечает, попробуй позже.", "engine fresh": "Движок у меня самый новый. ", "newer": "Можно обновить движок до ", "new things": ". Что нового: ",
           "stable": "Теперь беру только готовые версии SoulKITx. ", "latest": "Теперь беру всё самое новое из разработки SoulKITx. ", "auto which": "Для чего: для движка SoulKITx, для Resonite, или и то и то?", "auto engine on": "Движок SoulKITx теперь обновляется сам.", "auto engine off": "Движок SoulKITx сам больше не обновляется.", "auto resonite on": "Resonite теперь обновляется сам.", "auto resonite off": "Resonite сам больше не обновляется.",
           "where i am": "Я здесь: ", "other world": "Я в другом мире: ", "zone": "Я в другой части этого мира, ", "not in": "Я ещё загружаюсь.", "back": "Мне пришлось перезапустить Resonite. Возвращаюсь к тебе!", "call me": ". Позвать меня: «телепорт ко мне»", "fresh": "У меня уже самая новая версия Resonite.", "login": "Обновиться не вышло: Steam ждёт входа на моём компьютере.", "guests": "гостей"},
    "en": {"busy here": "Somebody is having fun with me here. Teleport to you anyway?", "bye first": "Ok, I just tell them that I gotta teleport.", "idle": "Ok, I'm teleporting to you. I'm idling here anyway, boring.", "stays": "All right, I stay here a little longer.",
           "sleep": "Good night! I write my diary and sleep. When you need me, write \"wake up\".", "night": "I am asleep. I answer when I wake up!", "later": "I cannot leave just now, somebody is talking with me. I come as soon as I am free!", "coming friend": "On my way!",
           "friends now": "Hi! We are friends now :) Write to me here, voice messages work too, or invite me to your world, I would love to come.",
           "friend?": "Somebody wants to be friends with me: ", "accept?": ". Accept? Write \"yes\".", "accepted": "We are friends now: ", "nobody": "Nobody is asking to be friends just now.", "friends on": "From now on I accept friend requests by myself.", "friends off": "From now on I ask you about every friend request first.",
           "plan": "I understood the task like this: ", "plan?": ". Is that right? Write \"yes\".", "plan odd": ". I did not understand this and will skip it: ", "plan go": "Starting! The list is saved and survives a reboot.", "plan done": "All done!", "plan asleep": ". After the reboot I will not wake by myself: the autostart is off",
           "invited": "Invitation sent. Come in!", "no home": "My home is not open yet. Try again in a minute.", "failed": "That did not work. My console says why.",
           "restart": "Restarting Resonite, back in about two minutes.", "update": "Looking for a new version. If there is one, I sleep, update and come back.", "sure": "Reboot the whole computer? Write \"yes\".",
           "reboot": "Rebooting the computer. Back in a few minutes.", "respawn": "Done, I am back at the start of this world.", "there": "Done, I am there: ", "unknown": "Nobody has shown me that place yet. I know: ", "wake": "Waking up! One moment.", "awake": "I am awake already!", "asleep": "I am asleep. Write \"wake up\" and I get up.", "held": "Somebody is holding me right now, I cannot.", "where": "Where to? I know: ", "spawn": "spawn", "coming": "On my way!", "ask me": "Send me an invitation from your world (the Invite button) and I come at once.", "going": "Going home.",
           "help": "You can talk with me right here, in text or with voice messages. I also understand commands: where are you? · invite me · come to me · go home · teleport to … · respawn · wake up · status · restart or update Resonite · update the engine · any updates? · switch to stable · enable auto updates · accept friend requests by yourself · reboot the computer. Several at once work too: update your engine, then reboot the computer, and when you are back, teleport to me.",
           "sure off": "Close my Resonite? Then nobody can write to me here any more, and it can only be opened again on my computer. Write \"yes\".", "sure poweroff": "Shut down the whole computer? Only the button on its case turns it on again. Write \"yes\".", "sure engine off": "Switch my engine off? Mind and voice end, memory and graphics card are free, and Resonite stays open. To wake me, write \"wake up\" here, or press on me in the world for 3 seconds. Write \"yes\".",
           "off": "Closing Resonite. See you!", "poweroff": "Shutting down the computer. See you!", "on": "Resonite is open already.", "engine": "Restarting my engine, back in a few minutes.", "engine off": "Switching my engine off. When you need me, write \"wake up\".", "engine new": "Updating my engine, SoulKITx. Back in a few minutes.", "update all": "Updating both Resonite and SoulKITx. I sleep a little and come back.",
           "yours not": "Only my host may allow me that.", "which": "What shall I update: Resonite, my engine SoulKITx, or both?", "no": "All right, I change nothing.", "offline": "GitHub does not answer, try again later.", "engine fresh": "My engine is the newest already. ", "newer": "My engine can be updated to ", "new things": ". What is new: ",
           "stable": "From now on I take only finished versions of SoulKITx. ", "latest": "From now on I take the newest development version of SoulKITx. ", "auto which": "For what: for the engine SoulKITx, for Resonite, or for both?", "auto engine on": "The engine SoulKITx now updates itself.", "auto engine off": "The engine SoulKITx no longer updates itself.", "auto resonite on": "Resonite now updates itself.", "auto resonite off": "Resonite no longer updates itself.",
           "where i am": "I am here: ", "other world": "I am in another world: ", "zone": "I am in another part of this world, ", "not in": "I am still loading.", "back": "I had to restart Resonite. Coming back to you!", "call me": ". To call me: \"teleport to me\"", "fresh": "I already have the newest version of Resonite.", "login": "Could not update: Steam waits for a login on my computer.", "guests": "guests"}}


def is_order(text, names=()):
    """Whether these words of the host are something this chat does by itself: for a voice message."""
    import keeper
    return bool(presence.asked(text, names) or settings.asked(text, names) or dials.asked(text, names) or circle.asked(text, names) or messenger.asked(text, names) or errand.plan(text, names) or errand.tour(text, names) or rights.asked(text, names) or orders.friends(text) or teleport.asked(text) is not None or keeper.wanted(text, names) or len(text) <= 60 and any(x.search(text) for x in (INVITE, COME, HOME, WHERE)))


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
        self.steps, self.which, self.asks, self.later, self.count, self.slept, self.busy, self.trust = [], {}, None, None, {}, set(), set(), {}  # what else waits for a «да»: a list of orders, an invitation, who asks to be friends; the invitation of a friend for later; {friend: when their letters came}; who knows that he sleeps; who, that he is busy; {friend: what waits for their «да», since when}
        self.next, self.news_next, self.news, self.lang, self.sure, self.waits = 0, 0, None, "ru", (None, 0), False  # sure: what waits for a «да», since when

    def new(self, user, after):
        """[(when, type, text)] or None."""
        r = self.keeper.ask("contact_messages", user=user, after=after, markRead=user == self.host)
        return [(when(m["sent"]), m["type"], m.get("text") or m["id"], m["sent"]) for m in r["messages"]] if r and isinstance(r.get("messages"), list) else None

    def shared(self, now):
        """Whether this Resonite is logged in with the account of the host. Then the Contacts tab is the host's, and nothing of it is read or answered."""
        if now >= self.checks or self.theirs is None:
            front = (self.keeper.ask("session_info") or {}).get("focusedWorld")
            me = next((u.get("id") for u in (self.keeper.ask("users", world=front) or {}).get("users", ()) if u.get("isLocal")), None) if front else None
            if not me:
                return self.theirs
            self.theirs, self.checks = me == self.host, now + 60
            if self.theirs:
                self.keeper.once("этот Resonite открыт под аккаунтом хоста: контакты его, их не трогаю")
        return self.theirs

    theirs, checks = None, 0

    def look(self):
        now, k = self.keeper.clock(), self.keeper
        if now < self.next:
            return
        self.next = now + EVERY
        if self.shared(now):
            return
        if not k.state.get("heard"):  # what was written before is no command
            k.keep(heard=stamp(now))
        for at, kind, text, sent in self.new(self.host, k.state["heard"]) or ():
            k.keep(heard=sent)  # before it is done: it may end this very Resonite
            if kind == "Sound":
                self.letter({"user": self.host, "name": "", "host": True, "kind": kind, "message": text, "at": at})
            elif now - at < OLD:
                self.obey(kind, text, now)
        if self.theirs is False:  # until it is known whose account this is, nobody else's letters are touched
            self.friends(now)
        if now >= self.news_next:
            self.news_next = now + NEWS_EVERY
            for *_, sent in self.new(NEWS, self.news or stamp(now)) or ():
                self.news = sent
                k.say("Resonite что-то пишет, посмотрю, нет ли новой версии")
                k.asked_at = -1e9
            self.news = self.news or stamp(now)

    def tell(self, what, more=""):
        text = SAYS[self.lang][what] if what in SAYS[self.lang] else what
        r = self.keeper.ask("contact_send", user=self.to or self.host, text=text + more)
        if not r or not r.get("sent"):
            self.keeper.say("сообщение в контактах не ушло")

    # --- friends

    def friends(self, now):
        """What other accepted contacts have written, and who asks to be one."""
        k = self.keeper
        if not k.state.get("news"):
            k.keep(news=stamp(now))
        mode = presence.mode(k.home)
        if mode == presence.INVISIBLE:  # nothing is even marked as read; it is all still there afterwards
            return
        if mode != presence.BUSY:
            self.busy.clear()
        r = k.ask("contact_news", after=k.state["news"], **{"except": [self.host, NEWS]}, markRead=True)
        if not r or not isinstance(r.get("messages"), list):  # the mod is older
            return
        self.modern = True
        for m in r["messages"]:
            k.keep(news=m["sent"])
            try:
                self.friend(m, when(m["sent"]), now)
            except (KeyError, TypeError) as e:
                k.say(f"письмо друга не прочиталось: {e!r}"[:200])
        for x in r.get("requests") or ():
            self.request(x["user"], x.get("name") or x["user"], now)
        if self.later and (now - self.later["at"] > LATER or mode != presence.BUSY and not k.asleep and not self.occupied()):
            x, self.later = self.later, None
            if now - x["at"] <= LATER:
                self.visit(x)

    def write(self, user, what, lang=None):
        r = self.keeper.ask("contact_send", user=user, text=SAYS[lang or self.lang].get(what, what))
        return bool(r and r.get("sent"))

    def rests(self, user, name):
        """Whether he takes a break from this person."""
        return limits.Limits(self.keeper.home).left(types.SimpleNamespace(name=name, uid=user, host=False))

    def occupied(self):
        return self.keeper.with_host() or self.keeper.entertained()

    def friend(self, m, at, now):
        user, name, kind, text = m["user"], re.sub(r"<[^>]*>", "", m.get("name") or "")[:40], m["type"], m.get("text") or ""
        lang = ("ru" if re.search("[а-яё]", text, re.I) else "en") if re.search(r"[a-zа-яё]", text, re.I) else circle.prefers(self.keeper.home, user) or self.lang
        self.count[user] = [t for t in self.count.get(user, ()) if now - t < 3600] + [now]
        if len(self.count[user]) > HOURLY:
            return self.keeper.once(f"{name} пишет слишком часто, час не отвечаю")
        if self.rests(user, name) and kind != "Text":
            return None
        short = kind == "Text" and len(text) <= 60 and (COME.search(text) or STEP.search(text)) and not re.search(r"завтра|потом|позже|вечером|tomorrow|later|tonight", text, re.I) and not self.keeper.beside(user)
        if kind == "SessionInvite" or short:
            if now - at > OLD:
                return None
            x = {"user": user, "name": name, "lang": lang, "at": now, **({"message": m["id"]} if kind == "SessionInvite" else {})}
            if self.keeper.asleep:
                return self.write(user, "night", lang)
            if presence.mode(self.keeper.home) == presence.BUSY:
                return self.write(user, presence.SAYS[lang]["busy"], lang)
            if not short or (self.keeper.ask("contact_join", user=user, dry=True) or {}).get("can"):
                if self.occupied():
                    self.later = x
                    self.keeper.say(f"{name} зовёт в гости, но сейчас я не один")
                    return self.write(user, "later", lang)
                return self.visit(x)
        if kind == "InviteRequest":  # his home, his decision: his mind has the tool for it, see friends.invite()
            text, kind = "Пригласи меня, пожалуйста, к себе домой! (Нажал кнопку «Попроситься в гости».)" if lang == "ru" else "Please invite me to your home! (Pressed the button that asks for an invitation.)", "Text"
        if kind not in ("Text", "Sound"):
            text, kind = "(Прислал предмет из Resonite. Открыть его отсюда ты не можешь.)" if lang == "ru" else "(Sent an object from Resonite. You cannot open it from here.)", "Text"
        if kind == "Text" and now - at < OLD and self.trusted(user, name, text, now, lang):
            return None
        self.letter({"user": user, "name": name, "host": False, "kind": kind, "text": text, "message": m["id"], "at": at})
        if self.keeper.asleep and user not in self.slept:
            self.slept.add(user)
            self.write(user, "night", lang)
        elif not self.keeper.asleep:
            self.slept.clear()
            if presence.mode(self.keeper.home) == presence.BUSY and user not in self.busy:
                self.busy.add(user)
                self.write(user, presence.SAYS[lang]["busy"], lang)

    def allowed(self, order):
        """Whether whoever writes just now may order this."""
        return not self.to or rights.may(self.keeper.home, rights.key(self.to), "sleep" if order == "sleep" else order)

    def trusted(self, user, name, text, now, lang):
        """An order from a friend to whom the host has given the right, see rights.py. Returns whether it was one: everything else is for his mind."""
        if not (has := rights.of(self.keeper.home, rights.key(user))):
            return False
        order, mine = self.asked(text), self.trust.get(user, (None, 0))
        waking = not order and len(text) <= 60 and bool(WAKE.search(text)) and self.keeper.asleep and "sleep" in has
        answers = mine[0] and now - mine[1] < SURE and not order and (self.yes.search(text) or orders.NO.search(text) or mine[0] in ("which", "auto on", "auto off") and orders.picks(text))
        if order == "which" and not {"engine new", "update"} <= has:
            order = next((r for r in ("engine new", "update") if r in has), order)
        self.to = user
        try:
            if not (waking or answers or order and self.allowed(order)):
                return False
            before, self.sure, self.lang = (self.sure, self.lang, self.last), mine, lang
            try:
                self.keeper.say(f"по праву, которое дал хост: {name}: {order or ('wake' if waking else mine[0])}")
                self.order(text, order, now)
            finally:
                self.trust[user] = self.sure
                self.sure, self.lang, self.last = before
        finally:
            self.to = None
        return True

    def visit(self, x):
        """Into the world of a friend who has invited him."""
        k = self.keeper
        if not k.asleep and k.company():
            k.goodbye(True)
        r = k.ask("contact_join", user=x["user"], **({"message": x["message"]} if x.get("message") else {}))
        if r and r.get("joined"):
            k.keep(friend=x["user"], back=0)
            k.coming, k.goal = 0, None
            k.say(f"иду в гости: {x['name']}")
        self.write(x["user"], "coming friend" if r and r.get("joined") else "failed", x["lang"])

    def request(self, user, name, now):
        """Somebody asks to be friends."""
        k, name = self.keeper, re.sub(r"<[^>]*>", "", name)[:40]
        asked = k.state.get("requests") or {}
        if self.rests(user, name):
            return
        if k.state.get("friends", k.how.get("friends", True)):
            if now - asked.get(user, 0) > 600:  # if it did not work, not every four seconds
                k.keep(requests={**asked, user: now})
                self.befriend(user, name)
        elif user not in asked and not self.sure[0]:
            k.keep(requests={**asked, user: now})
            self.asks, self.sure = (user, name), ("befriend", now)
            self.tell("friend?", name + SAYS[self.lang]["accept?"])

    def befriend(self, user, name):
        r = self.keeper.ask("contact_befriend", user=user, name=name)
        if good := bool(r and r.get("state") == "friend"):
            self.keeper.say(f"новый друг: {name}")
            self.write(user, "friends now")
        return good

    def accept(self):
        """All who ask just now."""
        r = self.keeper.ask("contact_news", after=stamp(self.keeper.clock()), markRead=False) or {}
        those = [re.sub(r"<[^>]*>", "", x.get("name") or x["user"])[:40] for x in r.get("requests") or () if self.befriend(x["user"], x.get("name") or x["user"])]
        self.tell("accepted" if those else "nobody", ", ".join(those))

    def letter(self, d):
        """For his mind, which answers when it is awake and has time."""
        friends.post(self.keeper.home, d)

    def leave(self):
        """Home, from wherever he is."""
        if not (world := self.home()):
            return self.tell("no home")
        self.keeper.keep(back=0, friend="")
        return self.keeper.ask("contact_leave", world=world)

    def arrives(self, goal):
        """The last step of a list of orders: to the host, wherever they are now."""
        self.keeper.goal = None if goal == teleport.HERE else goal
        if self.keeper.with_host():
            self.tell("plan done")
            return self.keeper.to_host()
        r = self.keeper.ask("contact_join", user=self.host) or {}
        if r.get("joined"):
            self.keeper.keep(friend="")
            self.keeper.coming = self.keeper.clock()
            return self.tell("plan done")
        self.tell("plan done", " " + SAYS[self.lang]["ask me"])  # keeper.goal is kept for the invitation

    def result(self, what):
        """How the update went, for whoever asked for it here."""
        if self.waits:
            self.to, self.waits = self.waits, False
            try:
                self.tell(what)
            finally:
                self.to = None

    to = None  # the friend whose order is being done just now, see trusted(); None: the host
    modern = False  # whether the mod knows contact_news, and so "dry" of contact_join
    last, names = "", ()  # the last words of the host; what he is called

    def obey(self, kind, text, now):
        self.last = text if kind == "Text" else ""
        if kind == "Text" and re.search(r"[a-zа-яё]", text, re.I):
            self.lang = "ru" if re.search("[а-яё]", text, re.I) else "en"
        if self.sure[0] == "come" and now - self.sure[1] < SURE and kind == "Text":  # he has asked whether to leave those he is talking with
            if orders.NO.search(text):
                self.sure = None, 0
                self.keeper.goal = None
                return self.tell("stays")
            if self.yes.search(text) or ANYWAY.search(text) or COME.search(text):
                self.sure = None, 0
                return self.come(True, **self.which)
        if kind == "Text" and (one := presence.asked(text, self.names)):
            self.sure = None, 0
            presence.choose(self.keeper.home, one)
            self.keeper.say(f"статус: {presence.NAMES[one]}")
            return self.tell(presence.says(one, self.lang))
        if kind == "Text" and (one := settings.asked(text, self.names)):
            self.sure = None, 0
            said = settings.SAYS[self.lang]["awake"] if one[0] == "gender" else settings.do(self.keeper.home, one, self.lang)
            self.keeper.say(f"настройка: {said}")
            return self.tell(said)
        if kind == "Text" and (one := dials.asked(text, self.names)):
            self.sure = None, 0
            said = dials.listed(self.keeper.home, self.lang) if one[0] == "list" else dials.do(self.keeper.home, one, self.lang) if one[0] == "dial" else dials.phrases(self.keeper.home, *one, self.lang)
            self.keeper.say(f"настройка: {said}")
            return self.tell(said)
        if kind == "Text" and (one := circle.asked(text, self.names)) and (said := circle.do(self.keeper.home, one, rights.known(self.keeper.home), self.lang, self.sends)):
            self.sure = None, 0
            return self.tell(said)
        if kind == "Text" and (one := messenger.asked(text, self.names)):
            self.sure = None, 0
            if self.keeper.asleep:
                return self.tell("asleep")
            self.tell(messenger.SAYS[self.lang]["go"].format(who=one["who"], world=messenger.SAYS[self.lang]["in"].format(one["world"]) if one["world"] else ""))
            return self.keeper.begin([{"call": {**one, "lang": self.lang}}])
        if kind == "Text" and not self.keeper.asleep and (those := errand.tour(text, self.names)):  # only jumps: nothing to ask about
            self.sure = None, 0
            return self.keeper.begin(those)
        if kind == "Text" and self.sure[0] != "plan" and (those := errand.plan(text, self.names)):
            (self.steps, odd), self.sure = those, ("plan", now)
            wakes = not any(x.get("do") == "reboot" for x in self.steps) or self.keeper.wakes_again()
            return self.tell("plan", errand.told(self.steps, self.lang) + (SAYS[self.lang]["plan odd"] + ", ".join(f"«{x}»" for x in odd) if odd else "") + ("" if wakes else SAYS[self.lang]["plan asleep"]) + SAYS[self.lang]["plan?"])
        if kind == "Text" and (one := orders.friends(text)):
            self.sure = None, 0
            on = self.keeper.state.get("friends", self.keeper.how.get("friends", True))
            if one == "friends status":
                return self.tell("friends on" if on else "friends off")
            if one != "friends take":
                self.tell(one)
            return self.keeper.do(one)
        if kind == "Text" and (goal := teleport.asked(text)) is not None:
            self.sure = None, 0
            return self.jump(goal)
        if kind == "Text" and (one := rights.asked(text, self.names)) and (said := rights.do(self.keeper.home, one, rights.known(self.keeper.home), self.lang)):
            self.sure = None, 0
            return self.tell(said)
        self.order(text, self.asked(text) if kind == "Text" else None, now, kind)

    def order(self, text, order, now, kind="Text"):
        """The rest of obey(): what a friend with the right to it may order as well."""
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
            return self.leave()
        if (COME.search(text) or STEP.search(text) and not (self.keeper.asleep or self.keeper.with_host())) and not order:
            return self.come()
        if sure and now - since < SURE:
            if sure in ("which", "auto on", "auto off"):
                if (one := orders.picks(text)) == "no":
                    return self.tell("no")
                if one:
                    order = {"both": "both", "engine": "engine new", "resonite": "update"}[one] if sure == "which" else f"auto {one} {sure[5:]}"
            elif orders.NO.search(text) and not order:
                return self.tell("no")
            elif self.yes.search(text) and sure == "plan":
                self.tell("plan go")
                return self.keeper.begin(self.steps)
            elif self.yes.search(text) and sure == "befriend":
                good = self.befriend(*self.asks)
                return self.tell("accepted" if good else "failed", self.asks[1] if good else "")
            elif self.yes.search(text) and self.allowed(sure):
                self.keeper.say(f"просят в контактах: {sure}")
                self.tell(sure)
                return self.keeper.do(sure)
        if order and not self.allowed(order):  # «и то и то», and only one of them is allowed
            return self.tell("yours not")
        if order in ("reboot", "poweroff", "off", "engine off"):
            self.sure = order, now
            return self.tell("sure" if order == "reboot" else "sure " + order)
        if order in ("which", "engine new", "auto status") or order and order.startswith(("branch", "auto")):
            return self.engine(order, now)
        if order == "sleep":
            if self.keeper.asleep:
                return self.tell("asleep")
            self.keeper.say("просят в контактах: уснуть")
            self.tell("sleep")
            return self.keeper.do("engine off")  # the same: his mind ends with the diary, and the keeper goes on listening
        order = "update all" if order == "both" else order
        if order:
            self.keeper.say(f"просят в контактах: {order}")
            if order == "respawn":
                return self.tell(order if self.keeper.respawn() else "failed")
            self.tell(order)
            self.waits = (self.to or self.host) if order == "update" else False
            return self.keeper.do(order)
        if STATUS.search(text) and len(text) <= 40:
            return self.tell(self.numbers())
        if self.keeper.asleep:
            self.letter({"user": self.host, "name": "", "host": True, "kind": "Text", "text": text, "at": now})
            return self.tell("asleep")
        if HELP.search(text):
            return self.tell("help")
        self.letter({"user": self.host, "name": "", "host": True, "kind": "Text", "text": text, "at": now})

    def engine(self, order, now):
        """What has to do with the versions of SoulKITx, and with updates by themselves."""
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
        if how in ("unknown", "where") and re.search(r"\bсюда\b|\bhere\b|ко мне|to me", self.last, re.I) and not self.keeper.with_host():  # «сюда к зеркалу»: a place in the world of the host
            self.keeper.goal = goal
            return self.come()
        spawn = SAYS[self.lang]["spawn"]
        self.tell(how, what or spawn if how == "there" else ", ".join([*what, spawn]) if how in ("unknown", "where") else "")

    def sends(self, user):
        """Invites somebody home because the host says so."""
        if not (world := self.home()):
            return "failed"
        if (self.keeper.ask("contact_state", user=user) or {}).get("state") not in ("friend", None):
            return "stranger"
        return "sent" if (self.keeper.ask("contact_invite", user=user, world=world) or {}).get("sent") else "failed"

    def home(self):
        info = self.keeper.ask("session_info") or {}
        own = [w["name"] for w in info.get("worlds") or () if w.get("isAuthority") and w["name"] not in caretaker.NOT_HIS]
        return info.get("focusedWorld") if info.get("focusedWorld") in own else next(iter(own), None)

    def come(self, sure=False, **which):
        """To the host. sure: also away from people he is talking with; he tells them first."""
        if not sure:
            self.keeper.say("просят в контактах: прийти в гости")
        if self.keeper.with_host():  # in this very world, his own or not: nothing to join, only a few steps
            how, _ = self.keeper.jump(teleport.HERE)
            self.keeper.say(f"хост в этом же мире: {how}")
            if how != "ask me":
                return self.tell(how)
        busy = not self.keeper.asleep and self.keeper.entertained()
        if busy and self.modern and (self.keeper.ask("contact_join", user=self.host, dry=True, **which) or {}).get("can") is False:
            return self.tell("ask me")
        if busy and not sure:
            self.which, self.sure = which, ("come", self.keeper.clock())
            return self.tell("busy here")
        if busy:
            self.tell("bye first")
            self.keeper.goodbye()
        elif not self.keeper.asleep and self.keeper.company() and (which or not self.modern or (self.keeper.ask("contact_join", user=self.host, dry=True) or {}).get("can")):
            self.keeper.goodbye()  # nobody has talked with him lately, but there is somebody to say it to
        r = self.keeper.ask("contact_join", user=self.host, **which)
        there = bool(r and r.get("joined"))
        self.keeper.coming = self.keeper.clock() if there else 0
        if there:
            self.keeper.keep(friend="")
        if not (there and busy):
            self.tell(("coming" if self.keeper.asleep else "idle") if there else "failed" if which else "ask me")

    def invite(self):
        if not (world := self.home()):
            return self.tell("no home")
        r = self.keeper.ask("contact_invite", user=self.host, world=world)
        self.tell("invited" if r and r.get("sent") else "failed")
