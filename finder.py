"""Who drew a picture, if its file name does not tell: asks FuzzySearch (https://fuzzysearch.net), which knows the pictures of FurAffinity, Weasyl, e621, Twitter and Bluesky. It needs a free key in ~/.config/soulkit/fuzzysearch_key; without one nothing is asked.
What is sent is her own copy from the album, without hidden notes. facts.py decides when: only if somebody asks, never for a secret picture. The answer is kept in the album, so each picture is asked about once."""
import datetime, json, pathlib, re, time, urllib.error, urllib.request, uuid

KEY = pathlib.Path.home() / ".config/soulkit/fuzzysearch_key"
URL = "https://api.fuzzysearch.net/v1/image"
SURE, NEAR = 3, 7  # how many of 64 bits of the fingerprint may differ
NOBODY = re.compile(r"(?:conditional_dnp|avoid_posting|unknown_artist|anonymous_artist|third-party_edit|sound_warning|epilepsy_warning)(?:_signature)?", re.I)  # e621 has these among its artists
wait_until = 0.0  # the service asks for a pause


def key():
    try:
        return KEY.read_text().strip()
    except OSError:
        return ""


def ready():
    return bool(key())


def ask(file):
    """The answer of the service: a list of pictures that look the same."""
    b = uuid.uuid4().hex
    body = f'--{b}\r\nContent-Disposition: form-data; name="image"; filename="image.jpg"\r\nContent-Type: image/jpeg\r\n\r\n'.encode() + pathlib.Path(file).read_bytes() + f"\r\n--{b}--\r\n".encode()
    with urllib.request.urlopen(urllib.request.Request(URL, body, {"x-api-key": key(), "Content-Type": f"multipart/form-data; boundary={b}", "User-Agent": "picture-lookup/1.0"}), timeout=12) as r:
        return json.loads(r.read(2_000_000))


def link(x):
    n = re.sub(r"[^\w-]", "", str(x.get("site_id_str") or ""))
    return {"FurAffinity": f"https://www.furaffinity.net/view/{n}/", "e621": f"https://e621.net/posts/{n}", "Weasyl": f"https://www.weasyl.com/submission/{n}", "Twitter": f"https://twitter.com/i/status/{n}"}.get(x.get("site"), "") if n else ""


def same(name):
    """Kiva~, _kiva_ and kiva are one."""
    return re.sub(r"[\W_]", "", name.casefold()) or name


def choose(found):
    """{"artist", "site", "others", "date", "link", "sure", "adult", "named"} from the answer, or {} if nothing looks like it.
    One picture is often there several times: posted by the artist and by whoever ordered it. e621 names the artist (named: True); else it is most likely who has it on several sites, or who posted it first."""
    word = lambda t: "" if NOBODY.fullmatch(str(t)) else re.sub(r"_\(artist\)$", "", " ".join(str(t).replace("<", " ").split())[:60])
    near = [x for x in found if isinstance(x, dict) and isinstance(x.get("distance"), int) and x["distance"] <= NEAR and any(map(word, x.get("artists") or []))]
    if not near:
        return {}
    best, on = min(x["distance"] for x in near), {}
    most = SURE if best <= SURE else best  # the same picture, saved again by another site, is a little different
    who = lambda x: [word(a) for a in x["artists"] if word(a)]
    for x in near:
        for a in who(x) if x["distance"] <= most else ():
            on.setdefault(same(a), set()).add(x.get("site"))
    near = sorted((x for x in near if x["distance"] <= most), key=lambda x: (x.get("site") != "e621", -len(on[same(who(x)[0])]), str(x.get("posted_at") or "9")))
    first = near[0]
    names = list({same(a): a for x in near[::-1] for a in who(x)[::-1]}.values())[::-1]
    names = [who(first)[0], *(n for n in names if same(n) != same(who(first)[0]))]
    others = names[1:4]
    out = {"artist": names[0], "site": word(first.get("site")), "link": link(first), "sure": best <= SURE, "adult": any(x.get("rating") == "adult" for x in near if x.get("site") not in ("Twitter", "Bluesky")), "others": others, "named": first.get("site") == "e621"}  # Twitter calls harmless pictures adult too
    try:
        out["date"] = int(datetime.datetime.fromisoformat(first["posted_at"].replace("Z", "+00:00")).timestamp())
    except (KeyError, ValueError, AttributeError, TypeError):
        pass
    return {k: v for k, v in out.items() if v not in ("", [], None)}


def find(file):
    """What is known about the picture, {} if the service does not know it, None if it could not be asked."""
    global wait_until
    if not ready() or time.time() < wait_until:
        return None
    try:
        return choose(ask(file))
    except urllib.error.HTTPError as e:
        if e.code == 429:
            wait_until = time.time() + 60
        print("поиск художника не вышел:", e.code, flush=True)
    except (OSError, ValueError) as e:
        print("поиск художника не вышел:", type(e).__name__, flush=True)
    return None
