"""Which town and country a pair of coordinates belongs to, from a list of towns on this PC (places/, made by tools/make_towns.py). Nothing is asked on the internet: where somebody's photo was taken is nobody else's business.
It is the nearest town, not a map with borders: close to a border the country may be the neighbour's."""
import functools, gzip, json, math, pathlib

HERE = pathlib.Path(__file__).resolve().parent / "places"
FAR = 150  # km: beyond this no town says anything about the place


@functools.cache
def towns():
    try:
        with gzip.open(HERE / "towns.tsv.gz", "rt", encoding="utf-8") as f:
            return [(cc, name, float(a), float(b), int(n)) for cc, name, a, b, n in (l.rstrip("\n").split("\t") for l in f)]
    except OSError:
        return []


@functools.cache
def countries():
    try:
        return json.loads((HERE / "countries.json").read_text())
    except OSError:
        return {}


def apart(a, b, c, d):
    """Kilometres between two places."""
    a, b, c, d = map(math.radians, (a, b, c, d))
    return 12742 * math.asin(min(1, math.sqrt(math.sin((c - a) / 2) ** 2 + math.cos(a) * math.cos(c) * math.sin((d - b) / 2) ** 2)))


def nearest(a, b):
    """{"town", "km", "country": its two letters, "border": another country is near, "city", "city_km"} or None. The city is a big one nearby, if the town itself is small: people know that one."""
    by = sorted((apart(a, b, t[2], t[3]), t) for t in towns() if abs(t[2] - a) < 1.6 and (abs(a) > 80 or min(abs(t[3] - b), 360 - abs(t[3] - b)) < 1.6 / math.cos(math.radians(a))))
    if not by or by[0][0] > FAR:
        return None
    # inside a big city the nearest dot may be a village at its edge: a town reaches as far as its people need room
    within = [x for x in by if x[0] < math.sqrt(x[1][4] / 2500 / math.pi)]
    km, t = max(within, key=lambda x: x[1][4]) if within and by[0][1][4] < 50_000 else by[0]
    out = {"town": t[1], "km": round(km), "country": t[0], "border": any(x[0] < 30 and x[1][0] != t[0] for x in by)}
    big = [x for x in by if x[0] < 50 and x[1][4] >= 100_000 and x[1][4] > 3 * t[4] and x[1][0] == t[0]]
    if big:
        d, c = min(big)
        out |= {"city": c[1], "city_km": round(d)}
    return out


def country(cc, lang):
    return countries().get(cc, {}).get(lang, cc)
