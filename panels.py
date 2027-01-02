"""Her panels, the answer, the message and the metrics, can be taken in the hand and made larger one by one, each without the other and without her. Let go, a panel stays in the world where it is, also when she goes elsewhere; when nobody has needed it for a while it glides home to her, straight through whatever is in the way. At home it follows her, see level.py.

As in level.py everybody's Resonite reckons it, with a few ProtoFlux nodes: it also works while the program is busy. The clock of a panel begins anew when it is let go, when its words change, and when somebody or her voice scrolls it, so nobody loses it in the middle of writing or reading.
The same nodes count the letters of the message, and keep the end of a long one in sight while it is written."""
import math

import fluxkit

STAYS = 90  # seconds that a panel waits where somebody has put it
GLIDES = 1.6  # seconds that it takes home
UNUSED = 3  # minutes after which panels that nobody uses fold by themselves
FOLDS, TINY = .7, .02  # seconds in which the panels fly into the small button, or out of it; how small they are then
LONGEST = 2000  # letters of a message that she reads; what is more is cut off
COUNT = f"Букв: 0 из {LONGEST}"  # below the message; the first 0 becomes the number
CORE, NODE = "FrooxEngine.FrooxEngine.ProtoFlux.CoreNodes.", "FrooxEngine.ProtoFlux.Runtimes.Execution.Nodes."
CALM, OVER = (.72, .74, .8), (1, .35, .3)  # the number, and too many


ALL = "pan", "bub", "metrics"
KEPT = {}  # slot of a panel -> what belongs to it at home


def names(her):
    """What they are called in the world: whoever takes them leaves them beside her and not in her, so after a crash they have to be found."""
    return f"{her}: answer", f"{her}: message", f"{her}: metrics"


def home(w, ids, those=ALL):
    """At once, before she goes."""
    for k in those:
        if kept := KEPT.get(ids.get(k)):
            if w.call("get_slot", id=ids[k], depth=0)["parent"] != kept["parent"]:
                w.call("update_slot", id=ids[k], parentId=kept["parent"], position=w.members(ids["home_" + k])["Value"]["value"], rotation=kept["rotation"], scale=kept["scale"])
                w.set(kept["out"], Value=False)


def count(words):
    """Those words as a format of .NET for a number: what is not the number stands in quotes."""
    a, b = words.split("0", 1)
    return f"'{a}'0'{b}'"


def turned(degrees):
    a = math.radians(degrees) / 2
    return {"x": 0, "y": math.sin(a), "z": 0, "w": math.cos(a)}


class Plan:
    """Nodes and what joins them, for flux_build; and what has to be told to them afterwards, because it points at a single field."""

    def __init__(self):
        self.nodes, self.joins, self.links, self.slots = [], [], [], []

    def add(self, i, kind, value=None, **joined):
        self.nodes.append({"id": i, "type": kind, **({} if value is None else {"value": value})})
        for port, source in joined.items():
            source, out = source if isinstance(source, tuple) else (source, None)
            self.joins.append({"node": i, "port": port, "to": source, **({"toMember": out} if out else {})})
        return i

    def field(self, i, kind, id, node="ValueSource", of="IValue"):
        """A node that knows a field: reads it, and lets others write it."""
        self.nodes.append({"id": i, "type": f"{CORE}{node}<{kind}>"})
        self.links.append((i, "Source", f"{of}<{kind}>", id))
        return i


def plan(w, ids, field):
    """ids: those of live.build(), which also gets the fields with the places of both panels; field: (component, member) -> the id of that field."""
    p = Plan()
    spot = lambda slot, name: w.call("reflect_get", target=ids[slot], path=name + "_Field")["value"]["$ref"]
    fresh = lambda slot, kind: w.call("attach_component", slotId=ids["state"], type=f"ValueField<{kind}>")["$ref"]
    value = lambda component, member="Value": w.members(component, True)[member]["id"]
    p.add("host", NODE + "FrooxEngine.Users.HostUser")  # one has to do it, and the host is always there
    p.add("now", NODE + "FrooxEngine.Time.WorldTimeFloat")
    p.add("stays", "ValueInput<float>", STAYS)
    p.add("glides", "ValueInput<float>", GLIDES)
    p.add("yes", "ValueInput<bool>", True)
    p.add("no", "ValueInput<bool>", False)
    for k, words, scrolls in (("pan", ("msg",), "typed_v"), ("bub", ("bubble", "asked_t"), "sheet_v"), ("metrics", (), None)):
        if k not in ids:
            continue
        t = w.call("get_slot_transform", id=ids[k])["local"]
        home, last, out = fresh(k, "float3"), fresh(k, "float"), fresh(k, "bool")
        w.set(home, Value=t["position"])
        ids["home_" + k] = home
        KEPT[ids[k]] = {"parent": w.call("get_slot", id=ids[k], depth=0)["parent"], "rotation": t["rotation"], "scale": t["scale"], "out": out, "last": last}
        p.field(k + "_last", "float", value(last)), p.field(k + "_out", "bool", value(out)), p.field(k + "_home", "float3", value(home))
        p.nodes.append({"id": k + "_grip", "type": CORE + "ElementSource<FrooxEngine.IGrabbable>"})
        p.links.append((k + "_grip", "Source", "FrooxEngine.IGrabbable", ids[k + "_grab"]))
        p.add(k + "_held", NODE + "FrooxEngine.Interaction.IsGrabbableGrabbed", Grabbable=k + "_grip")
        # whoever takes it or lets it go, and whatever is written or scrolled, starts the clock
        starts = [p.add(k + "_taken", NODE + "Actions.FireOnTrue", Condition=k + "_held", OnlyForUser="host"), p.add(k + "_left", NODE + "Actions.FireOnFalse", Condition=k + "_held", OnlyForUser="host")]
        for n, c in enumerate(words):
            p.field(f"{k}_w{n}", "string", field(c, "Content"), "ObjectValueSource")
            starts.append(p.add(f"{k}_new{n}", NODE + "Actions.FireOnObjectValueChange<string>", Value=f"{k}_w{n}", OnlyForUser="host"))
        if scrolls:
            p.field(k + "_at", "float2", field(scrolls, "NormalizedPosition"))
            starts.append(p.add(k + "_moved", NODE + "Actions.FireOnValueChange<float2>", Value=k + "_at", OnlyForUser="host"))
        p.add(k + "_note", NODE + "ValueWrite<FrooxEngineContext,float>", Value="now", Variable=k + "_last")
        p.add(k + "_goes", NODE + "ValueWrite<FrooxEngineContext,bool>", Value="yes", Variable=k + "_out")
        for s in starts[1:]:
            p.joins.append({"node": s, "port": "OnChanged", "to": k + "_note"})
        p.joins.append({"node": k + "_taken", "port": "OnChanged", "to": k + "_goes"})
        # home
        p.add(k + "_since", "ValueSub<float>", A="now", B=k + "_last")
        p.add(k + "_long", "ValueGreaterThan<float>", A=k + "_since", B="stays")
        p.add(k + "_free", NODE + "Operators.NOT_Bool", A=k + "_held")
        p.add(k + "_both", NODE + "Operators.AND_Bool", A=k + "_out", B=k + "_free")
        p.add(k + "_time", NODE + "Operators.AND_Bool", A=k + "_both", B=k + "_long")
        p.add(k + "_call", NODE + "Actions.FireOnTrue", Condition=k + "_time", OnlyForUser="host")
        p.add(k + "_in", NODE + "ValueWrite<FrooxEngineContext,bool>", Value="no", Variable=k + "_out")
        p.joins.append({"node": k + "_call", "port": "OnChanged", "to": k + "_in"})
        p.add(k + "_turned", "ValueInput<floatQ>", t["rotation"])
        p.add(k + "_sized", "ValueInput<float3>", t["scale"])
        for n, slot in ((k + "_slot", ids[k]), (k + "_hers", KEPT[ids[k]]["parent"])):
            p.add(n, "RefObjectInput<Slot>")
            p.slots.append((n, slot))
        p.add(k + "_back", NODE + "FrooxEngine.Slots.SetParent", Instance=k + "_slot", NewParent=k + "_hers", PreserveGlobalPosition="yes")
        p.joins.append({"node": k + "_in", "port": "OnWritten", "to": k + "_back"})
        before = (k + "_back", "Next")
        for what, kind, to in (("Position", "float3", k + "_home"), ("Rotation", "floatQ", k + "_turned"), ("Scale", "float3", k + "_sized")):
            i = f"{k}_{what}"
            p.nodes.append({"id": i + "_f", "type": f"{CORE}ElementSource<IField<{kind}>>"})
            p.links.append((i + "_f", "Source", f"IField<{kind}>", spot(k, what)))
            p.add(i + "_go", NODE + "FrooxEngine.Async.StartAsyncTask")
            p.add(i, NODE + f"FrooxEngine.Animation.TweenValue<{kind}>", To=to, Duration="glides", Target=i + "_f")
            p.joins += [{"node": before[0], "port": before[1], "to": i + "_go"}, {"node": i + "_go", "port": "TaskStart", "to": i}]
            before = (i + "_go", "OnStarted")
    if "mini" in ids:
        folding(w, p, ids, spot, value(ids.setdefault("fold", fresh("mini", "bool"))))
    # the message: how long it is, and its end in sight
    p.add("length", NODE + "Strings.StringLength", A="pan_w0")
    p.field("caret", "int", field("msg", "CaretPosition"))
    p.add("one", "ValueInput<int>", 1), p.add("none", "ValueInput<int>", 0), p.add("most", "ValueInput<int>", LONGEST)
    p.add("next", "ValueAdd<int>", A="caret", B="one")
    p.add("behind", "ValueLessThan<int>", A="next", B="length")  # somebody mends the middle of it
    p.add("end", NODE + "Operators.NOT_Bool", A="behind")
    p.add("typed", NODE + "Actions.FireOnObjectValueChange<string>", Value="pan_w0", OnlyForUser="host")
    p.add("writes", NODE + "If", Condition="end")
    p.add("down", "ValueInput<float2>", {"x": 0, "y": 1})
    p.add("show", NODE + "ValueWrite<FrooxEngineContext,float2>", Value="down", Variable="pan_at")
    p.joins += [{"node": "typed", "port": "OnChanged", "to": "writes"}, {"node": "writes", "port": "OnTrue", "to": "show"}]
    p.field("words", "string", value(ids["count_w"]), "ObjectValueSource")
    p.add("told", NODE + "ParsingFormatting.ToString_Int", V="length", Format="words")
    p.nodes.append({"id": "put", "type": CORE + "ObjectFieldDrive<string>"})
    p.joins.append({"node": "put", "port": "Value", "to": "told"})
    p.add("many", "ValueGreaterThan<int>", A="length", B="most")
    colour = lambda c: {"baseColor": {**dict(zip("rgb", c)), "a": 1}, "profile": "sRGB"}
    p.add("calm", "ValueInput<colorX>", colour(CALM)), p.add("over", "ValueInput<colorX>", colour(OVER))
    p.add("ink", "ValueConditional<colorX>", Condition="many", OnTrue="over", OnFalse="calm")
    p.nodes.append({"id": "dye", "type": CORE + "ValueFieldDrive<colorX>"})
    p.joins.append({"node": "dye", "port": "Value", "to": "ink"})
    return p


def folding(w, p, ids, spot, fold):
    """Panel and bubble shrink into the small button, which grows meanwhile, and the other way round. fold: the field that says which; the program sets it, see Life.folds(). A panel that somebody has put into the world stays out of it."""
    import mini  # it knows plate.py, which knows this one
    button = {**w.call("get_slot_transform", id=ids["mini"])["local"], "scale": dict.fromkeys("xyz", mini.LARGE)}
    p.field("fold", "bool", fold)
    p.add("folds", "ValueInput<float>", FOLDS)
    p.add("fold_at", "ValueInput<float3>", button["position"])  # its parent lies where theirs lies
    small = lambda i, scale: p.add(i, "ValueInput<float3>", {k: v * TINY for k, v in scale.items()})

    def tween(i, before, slot, moves):
        for what, to in moves:
            n = f"{i}_{what}"
            p.nodes.append({"id": n + "_f", "type": f"{CORE}ElementSource<IField<float3>>"})
            p.links.append((n + "_f", "Source", "IField<float3>", spot(slot, what)))
            p.add(n + "_go", NODE + "FrooxEngine.Async.StartAsyncTask")
            p.add(n, NODE + "FrooxEngine.Animation.TweenValue<float3>", To=to, Duration="folds", Target=n + "_f")
            p.joins += [{"node": before[0], "port": before[1], "to": n + "_go"}, {"node": n + "_go", "port": "TaskStart", "to": n}]
            before = (n + "_go", "OnStarted")

    def both(k, on, there, here):
        for i, kind, moves in ((k + "_shut", "FireOnTrue", there), (k + "_open", "FireOnFalse", here)):
            p.add(i, NODE + "Actions." + kind, Condition=on, OnlyForUser="host")
            tween(i, (i, "OnChanged"), k, moves)
    for k in ("pan", "bub"):
        if k in ids:
            small(k + "_tiny", KEPT[ids[k]]["scale"])
            p.add(k + "_folded", NODE + "Operators.AND_Bool", A="fold", B=p.add(k + "_in_place", NODE + "Operators.NOT_Bool", A=k + "_out"))
            both(k, k + "_folded", (("Position", "fold_at"), ("Scale", k + "_tiny")), (("Position", k + "_home"), ("Scale", k + "_sized")))
    p.add("mini_sized", "ValueInput<float3>", button["scale"]), small("mini_tiny", button["scale"])
    both("mini", "fold", (("Scale", "mini_sized"),), (("Scale", "mini_tiny"),))


def clocks(w, ids):
    """When each panel was last needed, and whether somebody has it: as long as this changes, people use them."""
    out = [(k, *(w.members(KEPT[ids[k]][x])["Value"]["value"] for x in ("last", "out"))) for k in ("pan", "bub") if ids.get(k) in KEPT]
    return tuple(out), any(o for _, _, o in out)


def settle(w, ids):
    """After they have unfolded: what was interrupted on its way gets its size and its place."""
    for k in ("pan", "bub"):
        kept = KEPT.get(ids.get(k))
        if kept and not w.members(kept["out"])["Value"]["value"]:
            now, place = w.call("get_slot_transform", id=ids[k])["local"], w.members(ids["home_" + k])["Value"]["value"]
            if max(abs(now[a][x] - b[x]) / (abs(b[x]) if a == "scale" else 1) for a, b in (("scale", kept["scale"]), ("position", place)) for x in "xyz") > .02:
                w.call("update_slot", id=ids[k], position=place, scale=kept["scale"])


def build(w, ids, field):
    """Lays the nodes for panels that have been built."""
    p = plan(w, ids, field)
    place = w.call("add_slot", parentId=ids["state"], name="Panels")["$ref"]
    r = w.call("flux_build", undoable=False, parentSlotId=place, nodes=p.nodes, connections=p.joins)
    if bad := [c for c in r["connections"] if not c.get("connected")]:
        raise RuntimeError(f"panels: {bad}"[:400])
    for n, member, kind, target in p.links:
        g = w.call("attach_component", slotId=place, type=f"FrooxEngine.ProtoFlux.GlobalReference<{kind}>", members={"Reference": target})
        w.set(r["ids"][n], **{member: g["$ref"]})
    for n, slot in p.slots:
        w.set(r["ids"][n], Target={"$ref": slot})
    fluxkit.drive(w, r["ids"]["put"], ids["count_t"], "Content")
    fluxkit.drive(w, r["ids"]["dye"], ids["count_t"], "Color")
    return r["ids"]
