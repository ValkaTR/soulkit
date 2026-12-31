"""Where a picture comes from, read from its file name alone: FurAffinity, DeviantArt and Inkbunny put the artist and more into the names of their files. Nothing is asked on the internet here.

FurAffinity   1587612032.shikaro_2020shikrefsfw.png        seconds since 1970, who posted it, the name the file had
DeviantArt    dek_by_akineza-d5gnqqf.png                   title, artist, and the number of the page in base 36
Inkbunny      1986570_FireEagle2015_comm0001.jpg           the number of the file, who posted it, the name the file had

Who posted a picture did not always draw it: "wing_it_icon_by_britishviper", posted by biskysquirrel, is by britishviper."""
import datetime, re

ENDING = re.compile(r"(?:\.(?:png|jpe?g|jpe|webp|gif|bmp|tiff?|tga|mp4|webm))+$", re.I)
FURAFFINITY = re.compile(r"(?:^|(?<=[\s_]))(\d{9,10})\.([a-z0-9~-][a-z0-9.~`^\[\]-]*?)_(.+)$", re.I)
OURS = re.compile(r"(?:^|_)(\d{10})_([a-z0-9][a-z0-9.~-]*)_-_(.+)$", re.I)  # the same, renamed by hand
CODE = r"d[a-z0-9]{6}"
DEVIANTART = re.compile(rf"^(.+)_by_([a-z0-9][a-z0-9_-]*?)[-_]({CODE})(?=$|[-_. ])", re.I)
BARE = re.compile(rf"^({CODE})-[0-9a-f]{{8}}-[0-9a-f]{{4}}-[0-9a-f]{{4}}-[0-9a-f]{{4}}-[0-9a-f]{{12}}", re.I)
INKBUNNY = re.compile(r"^(\d{4,8})_([a-z0-9]{2,})_(.+)$", re.I)
BY = re.compile(r"^(.+?)[_ ]by[_ ]([a-z0-9][a-z0-9.~-]*)_*$", re.I)
FIRST = datetime.datetime(2005, 1, 1, tzinfo=datetime.timezone.utc).timestamp()  # FurAffinity began in 2005


def spoken(text):
    """A file name as a title: "mousey_sisters" is "mousey sisters"."""
    return " ".join(re.sub(r"[_\s]+", " ", ENDING.sub("", text)).split()).strip(" -.")


def when(seconds):
    return seconds if FIRST <= seconds <= datetime.datetime.now().timestamp() + 86400 else None


def deviantart(name):
    """(title, artist, link) or None."""
    if m := DEVIANTART.match(name):
        return spoken(m[1]), m[2].replace("_", "-"), f"https://www.deviantart.com/deviation/{int(m[3][1:], 36)}"
    return None


def read(name):
    """{"site", "artist", "title", "date" as seconds, "poster" if somebody else posted it, "link"}: what the name tells, or None."""
    name = ENDING.sub("", str(name or "").strip())
    m = FURAFFINITY.search(name) or OURS.search(name)
    if m and (at := when(int(m[1]))):
        out = {"site": "FurAffinity", "date": at, "artist": m[2], "title": spoken(m[3])}
        if inner := deviantart(m[3]):
            out |= {"title": inner[0], "artist": inner[1], "link": inner[2]}
        elif (deeper := read(m[3])) and deeper["site"] == "FurAffinity":
            out |= {"title": deeper["title"], "artist": deeper["artist"]}
        elif by := BY.match(ENDING.sub("", m[3])):
            out |= {"title": spoken(by[1]), "artist": by[2]}
        return out | ({"poster": m[2]} if out["artist"].lower() != m[2].lower() else {})
    if d := deviantart(name):
        return {"site": "DeviantArt", "title": d[0], "artist": d[1], "link": d[2]}
    if m := BARE.match(name):
        return {"site": "DeviantArt", "link": f"https://www.deviantart.com/deviation/{int(m[1][1:], 36)}"}
    if (m := INKBUNNY.match(name)) and not re.match(r"(?:19|20)\d\d(?:0[1-9]|1[0-2])(?:0[1-9]|[12]\d|3[01])_", name) and re.search("[a-z]", m[2], re.I) and m[2].lower() not in ("orig", "original", "image", "img", "photo", "full", "large", "small"):
        out = {"site": "Inkbunny", "artist": m[2], "title": spoken(m[3])}
        if by := BY.match(m[3]):
            out |= {"title": spoken(by[1]), "artist": by[2], "poster": m[2]}
        return out
    return None
