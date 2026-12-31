"""The official Resonite wiki, for Claude: how components and ProtoFlux nodes work. Only the name he looks for leaves this PC."""
import html, json, re, urllib.parse, urllib.request

HOME, PATIENCE, ROOM = "https://wiki.resonite.com/api.php", 10, 7000  # seconds; letters of one page
NAME = "resonite_wiki"


def tool():
    return {"name": NAME, "description": "Read the official Resonite wiki: how a component, a ProtoFlux node or anything else in Resonite works. Give a page name like \"Component:Panner1D\", \"ProtoFlux:Lerp\" or a few search words. Returns the page, or the names of pages that may fit. It is written by people and may be incomplete.",
            "input_schema": {"type": "object", "properties": {"page": {"type": "string", "description": "Page name or search words"}}, "required": ["page"]}}


def ask(**a):
    q = urllib.parse.urlencode({"format": "json", "formatversion": 2, **a})
    with urllib.request.urlopen(urllib.request.Request(f"{HOME}?{q}", headers={"User-Agent": "wiki-lookup/1.0"}), timeout=PATIENCE) as r:
        return json.loads(r.read(6_000_000))


def plain(page):
    """The text of a page without its HTML; rows of tables stay rows."""
    t = re.sub(r"<!--.*?-->|<(script|style)\b.*?</\1>", "", page, flags=re.S)
    t = re.sub(r"</t[dh]>\s*<t[dh][^>]*>", " | ", t)
    t = re.sub(r"<(?:br|/p|/tr|/li|/h\d|/div|/dd|/dt)\b[^>]*>", "\n", t)
    t = html.unescape(re.sub(r"<[^>]*>", "", t)).replace("[edit | edit source]", "")
    t = "\n".join(l for l in (" ".join(l.split()) for l in t.splitlines()) if l and not re.fullmatch(r"edit|edit source|</?translate>|[\d.]+ .{1,80}|Contents", l))
    return t.replace("\n| ", " | ")


def read(name):
    name = " ".join(str(name).split())[:120]
    if not name:
        return "Give a page name or search words."
    tries = [name] if ":" in name or " " in name else [f"Component:{name}", f"ProtoFlux:{name}", name]
    for title in tries:
        d = ask(action="parse", page=title, prop="text", redirects=1)
        if "parse" in d:
            t = plain(d["parse"]["text"])
            return f"Page \"{d['parse']['title']}\":\n" + (t if len(t) <= ROOM else t[:ROOM] + " ...(cut)")
    found = [x["title"] for x in ask(action="query", list="search", srsearch=name.partition(":")[2] or name, srnamespace="*", srlimit=8, srprop="").get("query", {}).get("search", [])]
    return "No page of that name. " + ("Perhaps: " + "; ".join(found) if found else "The search found nothing either.")
