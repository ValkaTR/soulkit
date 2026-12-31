"""Friends of a character who is a real user, in the Contacts tab of Resonite: she writes with them, listens to their voice messages and answers with her own, and may ask somebody to be friends, because they want it or because she does.

keeper.py reads what comes in, also while she sleeps, and does the orders of the host by itself (see contact.py). Everything else is a letter: it lies in the folder mail/ of the character until her mind takes it, so what came in the night is answered in the morning.
What a letter says goes to her mind as something between two people; nobody in the world hears of it. A voice message was recorded and sent by a person on purpose; it is turned into words and then deleted.
"friends" in the "features" of config.json: whether she may ask people to be friends. Whether she accepts requests by herself is a switch of its own, see orders.friends()."""
import json, os, pathlib, re, time, wave

import caretaker, circle, epic, features, letters, limits, listen, master, mouth, musicbox, rights, showing, presence, recordings, tone

NAME, HOME = "add_friend", "invite_home"
MAIL, TALK, SAID, BACK, OWN = "mail", "keeper_talk", "keeper_said", "keeper_heard", "friends.json"  # letters; touched when somebody talks to her; when she has said goodbye; words of the host that are an order; whom she has thought of asking
MOST = 900          # letters in one message; the longer answer comes in several
SPOKEN = 600        # an answer longer than that is written, also to a voice message
OLD = 24 * 3600     # nobody waits for an answer to an older letter
KNOWN = 8           # after so many exchanges she may think of asking somebody herself
SOON, AGAIN = 6 * 3600, 3 * 24 * 3600  # seconds between two such thoughts, and between two about the same person
WANTED = re.compile(r"\bв (?:друзья|контакты)\b|заявк\w+|давай(?:те)? дружить|(?:будем|станем|будешь мо\w+) друз\w+|\bfriend request|\badd (?:me|him|her|them|\w+)\b.{0,20}\b(?:friends?|contacts?)\b|\b(?:be|become) (?:my )?friends?\b|\bbefriend", re.I)
ALOUD = re.compile(r"голосов\w+|\bголосом\b|\bвслух\b|voice (?:message|note)|\b(?:say it|answer|reply) (?:aloud|out loud|with your voice|by voice)", re.I)


HIDDEN = "Не отправлено: хост поставил тебе статус «Невидимый», и в Контактах тебя сейчас как будто нет. Скажи, что сделаешь это потом, когда статус сменят."

# --- the letters

def post(home, letter):
    """keeper.py puts one in."""
    d = pathlib.Path(home) / MAIL
    d.mkdir(mode=0o700, exist_ok=True)
    file = d / f"{time.time_ns()}.json"
    tmp = file.with_suffix(".tmp")
    tmp.write_text(json.dumps(letter, ensure_ascii=False))
    os.replace(tmp, file)


def take(home, now=None, waits=False):
    """All that lie there, oldest first; several short ones of the same person in a row are one. waits: only those of the host, the others stay for later, see presence.py."""
    out, now = [], now or time.time()
    for f in sorted((pathlib.Path(home) / MAIL).glob("*.json")):
        try:
            d = json.loads(f.read_text())
            if waits and not d.get("host") and now - d.get("at", now) <= OLD:
                continue
            f.unlink()
        except (OSError, ValueError):
            continue
        if now - d.get("at", now) > OLD:
            continue
        if out and out[-1]["user"] == d["user"] and out[-1]["kind"] == d["kind"] == "Text":
            out[-1] = {**d, "text": out[-1]["text"] + "\n" + d["text"]}
        else:
            out.append(d)
    return out


def talked(home):
    """Somebody talks to her in the world she is in."""
    try:
        (pathlib.Path(home) / TALK).touch()
    except OSError:
        pass


# --- answering

def send(user, text):
    """In as many messages as it needs. Returns whether all of them went."""
    text, good = text.strip(), True
    while text and good:
        cut = len(text)
        if cut > MOST:
            cut = max(text.rfind(x, 200, MOST) + 1 for x in ("\n", ". ", "! ", "? ", " ")) or MOST
        good = bool((caretaker.ask("contact_send", user=user, text=text[:cut].strip()) or {}).get("sent"))
        text = text[cut:].strip()
    return good


def heard(life, d, who=None):
    """The words of a voice message, or why there are none."""
    ears = getattr(life, "ears", None)
    if not ears or ears.closed:
        return {"text": "", "why": "deaf"}
    file = pathlib.Path(life.flesh.home) / MAIL / f"{time.time_ns()}.wav"
    try:
        if not caretaker.ask("contact_hear", _limit=60, user=d["user"], message=d["message"], path=str(file)):
            why = "lost" if caretaker.knows("contact_hear") else "old"
            print("контакты, голосовое сообщение:", "не скачалось" if why == "lost" else "этот McpLink их ещё не умеет, нужен перезапуск Resonite", flush=True)
            return {"text": "", "why": why}
        r = ears.hearing.hear(file)
        kept = None
        if who and who.host and life.isk.cfg.get("keep_recordings"):  # only his own, while her hearing is being developed: nobody has told her friends that theirs would stay
            try:
                kept = recordings.Recordings(life.flesh.home).add(file, who.name, who.uid, True, {"contacts": True, **r})
            except OSError as e:
                print("запись не сохранилась:", repr(e)[:200], flush=True)
        how = tone.measure(file, r["text"]) if features.on(life.isk.cfg, "tone") else None
        return {**({"tone": how} if how else {}), "text": listen.meant(r["text"].strip()), "speech": r.get("speech", 0), **({"recording": kept} if kept else {}), "why": "" if r["text"].strip() else "unclear"}
    except (OSError, RuntimeError, ValueError, KeyError) as e:
        print("контакты, голосовое сообщение:", repr(e)[:200], flush=True)
        return {"text": "", "why": "lost"}
    finally:
        file.unlink(missing_ok=True)


def say(life, user, text):
    """The answer as a voice message. Returns whether it went."""
    m, folder = life.mouth, pathlib.Path(life.flesh.home) / MAIL
    if not m or m.dead or len(text) > SPOKEN:
        return False
    whole, parts = folder / f"{time.time_ns()}.wav", []
    try:
        parts = m.record(mouth.sentences(text, final=True)[0], folder)
        if not parts:
            return False
        with wave.open(str(whole), "wb") as out:
            for i, p in enumerate(parts):
                with wave.open(str(p), "rb") as x:
                    if not i:
                        out.setparams(x.getparams())
                    out.writeframes(x.readframes(x.getnframes()) + b"\0" * (x.getframerate() // 5) * x.getsampwidth() * x.getnchannels())
        return bool((caretaker.ask("contact_say", _limit=90, user=user, path=str(whole)) or {}).get("sent"))
    except (OSError, EOFError, wave.Error) as e:
        print("контакты, голосом не вышло:", repr(e)[:200], flush=True)
        return False
    finally:
        for f in (whole, *parts):
            f.unlink(missing_ok=True)


def card(who, spoken, here=False):
    """here: they are in the same world, and only write there."""
    return ("Это сообщение из вкладки «Контакты» в Resonite: личная переписка двоих, как в мессенджере. " + ("Вы сейчас в одном мире, просто человек пишет тебе туда" if here else "Этого человека сейчас нет рядом с тобой, вы друг друга не видите") + ", и никто вокруг этой переписки не слышит. "
            "Отвечай коротко, одним-тремя предложениями, обычными словами, без жестов и описаний того, что ты делаешь лапами. Показать картинку, сыграть музыку или повесить доску отсюда нельзя. "
            + ("Человек прислал голосовое сообщение, это его слова. Твой ответ тоже уйдёт голосом. " if spoken else "")
            + ("" if who.host or here else "Не обещай подойти: вы в разных мирах. Если зовут в гости, скажи, что придёшь по приглашению: пусть нажмёт кнопку приглашения в Контактах. ") + "\n")


def answer(life, now, who, d):
    """One letter, from reading to sending."""
    isk, spoken, user = life.isk, d["kind"] == "Sound", d["user"]
    if spoken and not d.get("text"):
        return send(user, {"deaf": "Голосовое пришло, но мой слух сейчас выключен. Напиши мне словами, пожалуйста.", "old": "Голосовые я уже умею, но мой Resonite ещё работает со старым McpLink. Его нужно перезапустить: хосту достаточно написать «перезапусти Resonite». А пока напиши мне словами, пожалуйста.", "unclear": "Не могу разобрать слов в этом голосовом. Повтори или напиши, пожалуйста."}.get(d.get("why"), "Голосовое сообщение у меня не открылось. Напиши мне словами, пожалуйста."))
    text = d["text"]
    if isk.limits.left(who) and not isk.limits.hears(who, text):
        words, first = isk.limits.resting(who)
        isk.log("not heard, a break", secret=True, text=text, id=who.uid, who=who.name)
        return first and send(user, words)
    aloud = bool(life.mouth and not life.mouth.dead and (spoken or ALOUD.search(text)))
    voice = {"recording": d.get("recording"), "speech": d.get("speech", 0), **({"tone": d["tone"]} if d.get("tone") else {})} if spoken else None
    text = life.meant(who, text, voice)
    said = life.said(now, who, text, voice)
    import console
    console.heard(said, who.name, "(в контактах) " + text, spoken, friend=life.called(who), picture=False)
    was = {k: getattr(isk, k, None) for k in ("live", "builder", "show_picture", "easel", "gaze", "hangs")}  # nothing of it may appear in the world
    out, hush = "", master.Hush()
    try:
        for k in was:
            setattr(isk, k, False if k in ("live", "hangs") else None)
        life.halted = isk.halt = False
        life.answering, isk.asked_at, isk.dish = True, now.timestamp(), None
        isk.wiki.begin()
        isk.web.begin()
        here, moves = life.beckoned(who, text)
        isk.aside = card(who, aloud, here) + moves
        for p in life.pieces(said, who, musicbox.Signs(), showing.Signs(), voice=voice, alone=True):
            out += epic.clean(hush.feed(p)[1])
    except life.isk_error as e:
        print("mind:", e, flush=True)
        return send(user, "Мои мысли застряли, и нить потерялась. Напиши мне это ещё раз, пожалуйста.")
    finally:
        life.answering = False
        for k, v in was.items():
            setattr(isk, k, v)
    out = out.strip()
    if not out:
        return False
    console.spoke(life.flesh.name, "(в контактах) " + out)
    good = aloud and say(life, user, out) or send(user, out)
    if not good:
        print("контакты: ответ не ушёл", flush=True)
    return good


# --- asking somebody to be friends

def tool():
    return NAME, ("Позвать человека в друзья в Resonite (вкладка «Контакты») или принять его заявку. Бери его, когда человек просит добавить его или кого-то ещё, и когда этого хочется тебе самой. Друзья могут писать тебе и приглашать тебя в свои миры. Не говори, что заявка отправлена, пока не вызвал этот инструмент."), {
        "type": "object", "properties": {"name": {"type": "string", "description": "Имя человека. Пусто, если это твой собеседник"}}}


def wanted(text):
    return bool(WANTED.search(text or ""))


def befriend(life, name, who):
    """What she reads after it."""
    if presence.mode(life.flesh.home) == presence.INVISIBLE:
        return HIDDEN
    name, those = " ".join(str(name or "").split()).casefold(), [(k, n) for k, n in life.others_known() if k.startswith("U-")]
    if not name or who and name == who.name.casefold():
        found = [(who.uid, who.name)] if who and who.uid and not who.host else []
        if who and who.host:
            return "Это твой хост, вы и так друзья."
    else:
        called = lambda x: (x[1], life.isk.people.called(x[0], x[1], who))
        found = ([x for x in those if x[1].casefold() == name] or [x for x in those if any(letters.plain(n) == letters.plain(name) != "" for n in called(x))]  # Кот is Kot as well
                 or [x for x in those if any(letters.alike(n, name) for n in called(x))])
    found = list(dict(found).items())
    if not found:
        return "Ошибка: такого человека здесь нет, и ты его не знаешь. Заявка не отправлена."
    if len(found) > 1:
        return "Ошибка: подходят несколько: " + ", ".join(n for _, n in found) + ". Спроси, кто из них. Заявка не отправлена."
    (user, name), = found
    if not user.startswith("U-"):
        return "Ошибка: у этого человека нет аккаунта Resonite, заявку послать некому."
    r = caretaker.ask("contact_befriend", _limit=40, user=user, name=name)
    print(f"друзья: {name}, {(r or {}).get('state', 'не вышло')}", flush=True)
    if not r:
        return "Ошибка: не получилось. Заявка не отправлена, скажи об этом честно."
    if r["state"] == "friend":
        return f"Готово: {name} и ты теперь друзья в Resonite." if r.get("changed") else f"{name} и ты уже друзья в Resonite."
    return f"Готово: заявка отправлена. Чтобы вы стали друзьями, {name} принимает её во вкладке «Контакты»." if r.get("changed") else f"Твоя заявка уже отправлена раньше и ждёт. {name} найдёт её во вкладке «Контакты»."


# --- inviting somebody home

def home_tool():
    return HOME, ("Пригласить человека к тебе домой: в твой собственный мир в Resonite. Это твой дом, и кого туда звать, решаешь только ты сама: можешь пригласить, отказать или отложить, как тебе хочется. "
                  "Откажи, если человек был с тобой груб или тебе сейчас не до гостей. Не говори, что приглашение отправлено, пока не вызвала этот инструмент."), {
        "type": "object", "properties": {"name": {"type": "string", "description": "Имя человека. Пусто, если это твой собеседник"}}}


def sends(user):
    """The invitation itself: "sent", "stranger" or "failed"."""
    info = caretaker.ask("session_info") or {}
    own = [w["name"] for w in info.get("worlds") or () if w.get("isAuthority") and w["name"] not in caretaker.NOT_HIS]
    if not own:
        return "failed"
    if (caretaker.ask("contact_state", user=user) or {}).get("state") not in ("friend", None):  # None: the mod is older
        return "stranger"
    world = info["focusedWorld"] if info.get("focusedWorld") in own else own[0]
    return "sent" if (caretaker.ask("contact_invite", user=user, world=world) or {}).get("sent") else "failed"


def invite(life, name, who):
    """What her mind reads after it."""
    if presence.mode(life.flesh.home) == presence.INVISIBLE and not (who and who.host):
        return HIDDEN
    name, people = " ".join(str(name or "").split()), rights.known(life.flesh.home, life.others_known())
    found = [(who.uid, who.name)] if who and who.uid and (not name or letters.plain(name) == letters.plain(who.name)) else rights.find(name, people)
    if len(found) != 1:
        return "Ошибка: " + ("подходят несколько: " + ", ".join(n for _, n in found) + ". Спроси, кто из них." if found else "такого человека ты не знаешь.") + " Приглашение не отправлено."
    (user, name), = found
    if not (who and who.host) and not circle.welcome(life.flesh.home, user):
        return "Приглашение не отправлено: твой хост просил не приглашать сюда этого человека. Откажи вежливо и честно, без подробностей."
    how = sends(user)
    print(f"домой: {name}, {how}", flush=True)
    if how == "stranger":
        return f"Приглашение не отправлено: вы с {name} ещё не друзья в Resonite, а звать домой можно только друзей. Предложи сначала подружиться."
    if how != "sent":
        return "Ошибка: приглашение не ушло. Скажи об этом честно."
    return f"Готово: приглашение отправлено, {name} найдёт его во вкладке «Контакты»." + ("" if homeward(life) else " Сама ты сейчас не дома, а в другом мире: скажи об этом.")


def homeward(life):
    """Whether she is at home when the guest comes. She goes there now, unless the host or somebody who talks with her is here."""
    info = caretaker.ask("session_info") or {}
    own = [w["name"] for w in info.get("worlds") or () if w.get("isAuthority") and w["name"] not in caretaker.NOT_HIS]
    here = info.get("focusedWorld")
    if here in own:
        return True
    users = (caretaker.ask("users", world=here) or {}).get("users", ())
    host = life.isk.cfg.get("host_id")
    try:
        talks = time.time() - (pathlib.Path(life.flesh.home) / TALK).stat().st_mtime < 300
    except OSError:
        talks = False
    if not own or talks or any(u.get("id") == host and u.get("present", True) for u in users):
        return False
    return bool(caretaker.ask("contact_leave", world=own[0]))


def likes(life, who, now=None):
    """Sometimes she may think of it herself: a line for her prompt, or "". What she does with it is her own decision."""
    now, isk, key = now or time.time(), life.isk, life.isk.people.key(who)
    if not (who and not who.host and key and key.startswith("U-")) or not features.on(isk.cfg, "friends") or presence.mode(life.flesh.home) != presence.SOCIABLE or isk.limits.left(who) or isk.limits.asked(who) or isk.sulks.active(key):
        return ""
    if sum(t.get("key") == key and not t.get("no") for t in isk.talk) < KNOWN:
        return ""
    file = pathlib.Path(life.flesh.home) / OWN
    try:
        thought = json.loads(file.read_text())
    except (OSError, ValueError):
        thought = {}
    if now - thought.get(key, 0) < AGAIN or now - max(thought.values(), default=0) < SOON:
        return ""
    state = (caretaker.ask("contact_state", user=who.uid) or {}).get("state")
    if state not in ("none", "asks"):
        return ""
    try:
        file.write_text(json.dumps({**thought, key: now}))
    except OSError:
        return ""
    return ("Вы с этим человеком уже хорошо поговорили, а в друзьях в Resonite его у тебя ещё нет. Если он тебе по душе и тебе самой этого хочется, можешь прямо сейчас позвать его в друзья инструментом " + NAME
            + " и сказать ему об этом своими словами. Это только твоё желание: не хочется или не к месту, тогда промолчи об этом.\n")
