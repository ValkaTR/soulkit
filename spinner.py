"""The little thing that moves behind «Думаю... 15 сек.» on her panel, so that waiting is less dull: | / - \\, notes, a mouse on its way to the cheese. She changes it when asked, see paint.py.

Everybody's own Resonite turns it with a few ProtoFlux nodes: a row of pictures in one text, of which one piece after the other is shown behind the words. The words stand there too, in letters that are all equally wide, so that nothing trembles, see pages.py. So it runs smoothly and costs the network nothing. Kept in spinner.json."""
import json, os, pathlib

import fluxkit, panels

CHOICES = {  # name: (the pictures one after the other, how many a second)
    "classic": (["|", "/", "-", "\\"], 8),
    "moon": (["◐", "◓", "◑", "◒"], 6),
    "bars": ([("▁▂▃▄▅▆▇█▇▆▅▄▃▂" * 2)[n:n + 7] for n in range(14)], 14),
    "ball": ([" " * n + "●" + " " * (6 - n) for n in (*range(7), *range(5, 0, -1))], 14),
    "notes": (["♪   ", " ♫  ", "  ♪ ", "   ♬", "  ♪ ", " ♫  "], 5),
    "arrow": (["↑", "↗", "→", "↘", "↓", "↙", "←", "↖"], 9),
    "static": (["░▒▓▒░▒", "▒▓▒░▒▓", "▓▒░▒▓▒", "▒░▒▓▒░", "░▒▓▒░▒"[::-1], "▒▓░▒▓▒"], 9),
    "mouse": ([" " * n + "~~(_^·>" + " " * (6 - n) + "▲" for n in range(7)] + ["      ~~(_^o>", "      ~~(_^->", "      ~~(_^o>", "      ~~(_^♥>", "      ~~(_^♥>"], 7),
}
USUAL, FILE = "classic", "spinner.json"
worn = {}  # the fields in the world that hold the present one


def load(home):
    try:
        name = json.loads((pathlib.Path(home) / FILE).read_text())["spinner"]
        return name if name in CHOICES else USUAL
    except (OSError, ValueError, KeyError, TypeError):
        return USUAL


def save(home, name):
    f = pathlib.Path(home) / FILE
    tmp = f.with_suffix(".tmp")
    tmp.write_text(json.dumps({"spinner": name}) + "\n")
    os.replace(tmp, f)


def parts(name):
    """(all pictures in one row, how many, how wide one is, how many a second)"""
    row, speed = CHOICES[name]
    wide = max(map(len, row))
    return "".join(x.ljust(wide) for x in row), len(row), wide, speed


def wear(w, name):
    for (i, v) in zip(worn["fields"], parts(name)):
        w.set(i, Value=float(v) if i == worn["fields"][3] else v)


def build(w, ids, home, font):
    """Joins it to the text "spin_t" of live.build(). font: the file of a font whose letters are all equally wide. Returns the field for the words before it."""
    row = parts(load(home))
    place = w.call("add_slot", parentId=ids["state"], name="Waiting")["$ref"]
    worn["fields"] = [w.call("attach_component", slotId=place, type=f"ValueField<{kind}>", members={"Value": float(v) if kind == "float" else v})["$ref"] for kind, v in zip(("string", "int", "int", "float"), row)]
    words = w.call("attach_component", slotId=place, type="ValueField<string>", members={"Value": ""})["$ref"]
    p, value = panels.Plan(), lambda c: w.members(c, True)["Value"]["id"]
    for i, kind, c in zip(("row", "many", "wide", "speed"), ("string", "int", "int", "float"), worn["fields"]):
        p.field(i, kind, value(c), *(("ObjectValueSource",) if kind == "string" else ()))
    p.field("words", "string", value(words), "ObjectValueSource")
    N = panels.NODE
    p.add("now", N + "FrooxEngine.Time.WorldTimeFloat")
    p.add("turns", "ValueMul<float>", A="now", B="speed")
    p.add("count", N + "Math.FloorToInt_Float", N="turns")
    p.add("which", "ValueMod<int>", A="count", B="many")
    p.add("from", "ValueMul<int>", A="which", B="wide")
    p.add("piece", N + "Strings.Substring", Str="row", StartIndex="from", Length="wide")
    p.add("line", N + "Strings.ConcatenateString", A="words", B="piece")
    p.nodes.append({"id": "put", "type": panels.CORE + "ObjectFieldDrive<string>"})
    p.joins.append({"node": "put", "port": "Value", "to": "line"})
    r = w.call("flux_build", undoable=False, parentSlotId=place, nodes=p.nodes, connections=p.joins)
    if bad := [c for c in r["connections"] if not c.get("connected")]:
        raise RuntimeError(f"spinner: {bad}"[:400])
    for n, member, kind, target in p.links:
        g = w.call("attach_component", slotId=place, type=f"FrooxEngine.ProtoFlux.GlobalReference<{kind}>", members={"Reference": target})
        w.set(r["ids"][n], **{member: g["$ref"]})
    fluxkit.drive(w, r["ids"]["put"], ids["spin_t"], "Content")
    w.set(ids["spin_f"], URL=w.call("import_file", world=None, path=str(font))["url"])
    return words
