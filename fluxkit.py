"""Puts the ProtoFlux that Claude built into order: fluxlay.py draws the scheme, this file reads the nodes from Resonite, moves them, adds relays and headings, and makes sure that the logic is the same as before.

The nodes are packed (no windows). Whoever unpacks them with the ProtoFlux tool finds them in this order."""
import math, re, threading, time

import fluxlay
from trouble import trouble

SHAPES = {}  # type -> (width, height without rows, rows it was seen with, whether it is a relay, rows of references)
CORE = "FrooxEngine.FrooxEngine.ProtoFlux.CoreNodes."
WIDE = re.compile(r"^(ValueObjectInput|RefObjectInput|AssetInput|ObjectFieldDrive|ValueFieldDrive|ReferenceDrive|ElementSource|ValueSource|ObjectValueSource|ReferenceSource)<")
BIG = 1.5  # headings are larger than nodes


def wired(target):
    """(node, which output) at the other end, or None."""
    return (target.get("node") or target["$ref"], target.get("member") or "(self)") if isinstance(target, dict) and target.get("$ref") else None


def rows(p):
    """The connectors on the left and on the right side of a node, top down."""
    return ["(self)"] * bool(p["operations"]) + [i["port"] for i in p["inputs"]], [i["port"] for i in p["impulses"]] + [o["port"] for o in p["outputs"]]


def measure(w, p):
    """How large the window of such a node is: built once in the empty world "Local", where nobody sees it."""
    kind = p["node"]["type"]
    if kind not in SHAPES:
        left, right = rows(p)
        got = (320 if WIDE.match(kind) else 128, 40, 1, False)
        if re.match(r"\w*Relay\b", kind):
            got = (32, 0, 1, True)
        elif hasattr(w, "ask"):
            slot = None
            ask = lambda tool, **a: w.ask(tool, world="Local", **a)
            try:
                slot = ask("add_slot", parentId="Root", name="measuring", persistent=False)["$ref"]
                ask("flux_build", parentSlotId=slot, ensureVisual=True, undoable=False, nodes=[{"id": "a", "type": (CORE if WIDE.match(kind) and "Input" not in kind else "") + kind}])
                node = ask("get_slot", id=slot, depth=0)["children"][0]["id"]
                view = ask("get_slot", id=node, depth=0)["children"][0]["id"]

                def high(i):
                    g = ask("get_slot", id=i, depth=0)
                    kinds = [c["type"].split(".")[-1] for c in g["components"]]
                    if "IgnoreLayout" in kinds or not g.get("active", True):
                        return 0
                    own = [ask("get_component", id=c["id"])["members"]["MinHeight"]["value"] for c in g["components"] if c["type"].endswith("LayoutElement")]
                    if own and own[0] >= 0:
                        return own[0]
                    below = [high(c["id"]) for c in g["children"]] if any("Layout" in k for k in kinds) else []
                    return (max if "OverlappingLayout" in kinds else sum)(below or [0])
                wide = next(ask("get_component", id=c["id"])["members"]["Size"]["value"]["x"] for c in ask("get_slot", id=view, depth=0)["components"] if c["type"].endswith("Canvas"))
                had = ask("flux_ports", id=ask("get_slot", id=node, depth=0)["components"][0]["id"])
                n = max(1, *map(len, rows(had)))
                got = (wide, high(view) - 32 * n, n, False)
            except Exception as e:  # then as most nodes are
                print("protoflux, размер:", kind, repr(e)[:200], flush=True)
            finally:
                if slot:
                    ask("destroy", id=slot, undoable=False)
        SHAPES[kind] = got
    return SHAPES[kind]


def box(w, p):
    """The node for fluxlay."""
    wide, more, _, relay = measure(w, p)
    left, right = rows(p)
    n = max(1, len(left), len(right))
    under = 32 * (len(p["references"]) + len(p["globalRefs"]))
    more = max(more, 0 if relay else 40 + under)
    high = more + 32 * n
    body = high - (0 if relay else 40 + under)
    top = high / 2 - (0 if relay else 24)
    row = lambda k, of: top - body * (k + .5) / of
    return {"w": wide, "h": high, "ins": [row(k, len(left)) for k in range(len(left))] + [top - body - 32 * (k + .5) for k in range(len(p["references"]))], "outs": [row(k, len(right)) for k in range(len(right))]}


def nodes(w, slot):
    """{id: (its slot, ports)} of the nodes directly in this slot."""
    out = {}
    for s in w.call("get_slot", id=slot, depth=0).get("children", ()):
        for c in w.call("get_slot", id=s["id"], depth=0).get("components", ()):
            if re.search(r"Proxy|GlobalValue|GlobalReference|Grabbable|Comment", c["type"]):
                continue
            try:
                p = w.call("flux_ports", id=c["id"])
            except Exception:  # no node
                continue
            if p.get("node"):
                out[p["node"]["$ref"]] = (s["id"], p)
                break
    return out


def wires(have):
    """[(from, out, to, in)] and what each stands for: {wire: (node, port, target, member, kind)}. Data runs from the one that gives it, an impulse from the one that sends it."""
    out = {}
    for i, (_, p) in have.items():
        left, right = rows(p)
        for kind in ("inputs", "impulses", "references"):
            for n, port in enumerate(p[kind]):
                t = wired(port.get("target"))
                if not t or t[0] not in have or t[0] == i:
                    continue
                if kind == "impulses":
                    wire = (i, right.index(port["port"]), t[0], 0)
                else:
                    ends = rows(have[t[0]][1])[1]
                    wire = (t[0], ends.index(t[1]) if t[1] in ends else 0, i, left.index(port["port"]) if kind == "inputs" else len(left) + n)
                out[wire] = (i, port["port"], t[0], t[1], kind, port)
    return out


def logic(w, slots):
    """What is connected to what, relays left out: must be the same before and after."""
    out = set()
    for s in slots:
        for i, (_, p) in nodes(w, s).items():
            if re.match(r"\w*Relay\b", p["node"]["type"]):
                continue
            for kind in ("inputs", "impulses", "references"):
                for port in w.call("flux_ports", id=i, resolveRelays=True)[kind]:
                    if t := wired(port.get("target")):
                        out.add((i, port["port"], *t))
    return out


def relay(port, kind):
    if kind == "impulses":
        call = port.get("impulseType") or port["refType"]
        return "AsyncCallRelay" if "Async" in call else "CallRelay" if "Call" in call or "ISync" in call else "ContinuationRelay"
    return ("ObjectRelay" if "Object" in port["refType"] else "ValueRelay") + f"<{port['valueType']}>"


def turned(yaw, x, y, z):
    s, c = math.sin(yaw), math.cos(yaw)
    return x * c + z * s, y, z * c - x * s


def arrange(w, groups, middle, eye=None):
    """groups: {slot with nodes in it: heading or ""}. middle: where the lower edge of the scheme has its middle. eye: who shall be able to read it. Returns what was done, for tests and pictures."""
    have, group = {}, {}
    for s in groups:
        mine = nodes(w, s)
        have.update(mine)
        if mine:
            group[s] = list(mine)
    if not have:
        return None
    lines = wires(have)
    boxes = {i: box(w, p) for i, (_, p) in have.items()}
    plan = fluxlay.scheme(boxes, list(lines), group, (320 * BIG, 72 * BIG), [k for k, v in lines.items() if v[4] == "references"])
    before = logic(w, group)
    f = plan["frames"].values()
    left, low, right = min(x[0] for x in f), min(x[1] for x in f), max(x[2] for x in f)
    yaw = math.atan2(middle["x"] - eye["x"], middle["z"] - eye["z"]) if eye else 0
    frames = {s: w.call("get_slot_transform", id=s)["global"] for s in group}

    def put(slot, up, at, size=1):
        """A node to its place on the board, however its parent stands."""
        x, y, z = turned(yaw, (at[0] - (left + right) / 2) * fluxlay.UNIT, (at[1] - low) * fluxlay.UNIT, 0)
        t = frames[up]
        q, p, k = t["rotation"], t["position"], t["scale"]
        x, y, z = back(q, (x + middle["x"] - p["x"], y + middle["y"] - p["y"], z + middle["z"] - p["z"]))
        a, b = math.sin(yaw / 2), math.cos(yaw / 2)  # the parent's turn taken off, then the turn of the board
        X, Y, Z, W = -q["x"], -q["y"], -q["z"], q["w"]
        k = {n: k[n] or 1 for n in "xyz"}
        w.call("update_slot", id=slot, position={"x": x / k["x"], "y": y / k["y"], "z": z / k["z"]}, scale={n: size / k[n] for n in "xyz"},
               rotation={"x": X * b - Z * a, "y": Y * b + W * a, "z": Z * b + X * a, "w": W * b - Y * a})
    for s, ids in group.items():
        for i in ids:
            put(have[i][0], s, plan["places"][i])
    made, set_back = {}, []
    try:
        for wire, path in plan["wires"].items():
            i, name, to, member, kind, port = lines[wire]
            if not path:
                continue
            last = to if kind == "impulses" else (to, member)
            set_back.append((i, name, to, member))
            if kind == "impulses":  # from the target back to the sender
                for d in reversed(path):
                    key = (d, wire[0], wire[1])
                    if key not in made:
                        made[key] = build(w, d[0] or next(s for s, m in group.items() if i in m), relay(port, kind), put, plan["bends"][d])
                        w.call("flux_connect", nodeId=made[key], port="Next" if "Continuation" in relay(port, kind) else first(w, made[key], "impulses"), toId=last, undoable=False)
                    last = made[key]
                w.call("flux_connect", nodeId=i, port=name, toId=last, undoable=False)
            else:
                for d in path:
                    key = (d, wire[0], wire[1])
                    if key not in made:
                        made[key] = build(w, d[0] or next(s for s, m in group.items() if to in m), relay(port, kind), put, plan["bends"][d])
                        w.call("flux_connect", nodeId=made[key], port=first(w, made[key], "inputs"), toId=last[0], undoable=False, **({"toMember": last[1]} if last[1] != "(self)" else {}))
                    last = (made[key], "(self)")
                w.call("flux_connect", nodeId=i, port=name, toId=last[0], undoable=False)
        if logic(w, group) != before:
            raise RuntimeError("the logic would change")
    except Exception as e:  # better a wire over a node than another logic
        print("protoflux, без реле:", repr(e)[:300], flush=True)
        for i, name, to, member in set_back:
            w.call("flux_connect", nodeId=i, port=name, toId=to, undoable=False, **({"toMember": member} if member != "(self)" else {}))
        for r in made.values():
            w.call("destroy", id=w.call("get_component", id=r)["slot"]["$ref"], undoable=False)
        made = {}
    for s in group:
        if groups[s]:
            i = w.call("flux_build", parentSlotId=s, undoable=False, nodes=[{"id": "t", "type": "ValueObjectInput<string>", "name": "Heading", "value": groups[s]}])["ids"]["t"]
            put(w.call("get_component", id=i)["slot"]["$ref"], s, plan["titles"][s], BIG)
            w.call("attach_component", slotId=s, type="FrooxEngine.Comment", members={"Text": groups[s]})
    return {"high": (max(x[3] for x in plan["frames"].values()) - low) * fluxlay.UNIT, "plan": plan, "boxes": boxes, "have": have, "lines": lines, "relays": len(made), "same": logic(w, group) == before}


def back(q, p):
    """A direction in the world as a slot with this rotation sees it."""
    x, y, z, w = -q["x"], -q["y"], -q["z"], q["w"]
    cross = lambda a, b: (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
    t = tuple(2 * c for c in cross((x, y, z), p))
    return tuple(a + w * b + c for a, b, c in zip(p, t, cross((x, y, z), t)))


def build(w, slot, kind, put, at):
    i = w.call("flux_build", parentSlotId=slot, undoable=False, nodes=[{"id": "r", "type": kind, "name": "Relay"}])["ids"]["r"]
    put(w.call("get_component", id=i)["slot"]["$ref"], slot, at)
    return i


def first(w, i, kind):
    return w.call("flux_ports", id=i)[kind][0]["port"]


def full(kind):
    """The names of the few nodes that the mod does not find by their short name."""
    return CORE + kind if re.match(r"(ObjectFieldDrive|ValueFieldDrive|ReferenceDrive|ElementSource|ValueSource|ObjectValueSource|ReferenceSource)<", kind) else kind


def grow(w, node, port):
    """Lists of connectors, as Sequence has them, start empty."""
    if m := re.fullmatch(r"(\w+)\[(\d+)\]", port):
        there = [p["port"] for kind in ("inputs", "impulses") for p in w.call("flux_ports", id=node)[kind] if p["port"].startswith(m[1] + "[")]
        if (more := int(m[2]) + 1 - len(there)) > 0:
            w.call("edit_list", id=node, member=m[1], ops=[{"action": "add"}] * min(more, 40), undoable=False)


def drive(w, node, target, field):
    """Lets a drive node move a field: Position, Rotation, Scale or ActiveSelf of a slot, or any field of a component."""
    if w.call("stat", id=target)["kind"] == "slot":
        f = w.call("reflect_get", target=target, path={"Active": "ActiveSelf"}.get(field, field) + "_Field")["value"]["$ref"]
    else:
        f = w.call("get_component", id=target, includeMemberIds=True)["members"][field]["id"]
    slot = w.call("get_component", id=node)["slot"]["$ref"]
    proxy = next(c["id"] for c in w.call("get_slot", id=slot, depth=0)["components"] if "Proxy" in c["type"])
    w.call("update_component", id=proxy, members={"Drive": {"$ref": f}})
    settle(w, [slot])


LATER = 1.5, 5, 30  # seconds after the last new drive: then she looks for twins, and again, for slow computers
waiting = {}  # world object -> the slots of its new drive nodes, and since when


def settle(w, slots):
    """While others are in the world a drive node may get two proxies: our computer makes one, and so does theirs at the same moment. It happens to a guest who builds, and also at home, when a guest looks on: then all is well here and stands still for the guest. Only one of them knows the field, and a node that has taken the other one drives nothing:
    the word on a button stands still, or some bars are dead. So a little later the empty twins are taken away, and the nodes are joined anew, for then they look for their proxy once more."""
    if not hasattr(w, "hosting") or not slots:  # a stand-in of the tests
        return
    with SETTLES:
        new = w not in waiting
        have = waiting.setdefault(w, {"slots": [], "at": 0})
        have["slots"] += slots
        have["at"] = time.time()
    if new:
        threading.Thread(target=settles, args=(w,), daemon=True).start()


SETTLES = threading.Lock()


def settles(w):
    while time.time() - waiting[w]["at"] < LATER[0]:
        time.sleep(.2)
    with SETTLES:
        slots = waiting.pop(w)["slots"]
    for wait in (0, *LATER[1:]):
        time.sleep(wait)
        try:
            if n := untwin(w, slots):
                print(f"protoflux: лишних посредников убрано {n}", flush=True)
        except Exception as e:  # the thing may be gone by now
            return trouble("protoflux, посредники:", e)


def untwin(w, slots):
    """Returns how many twins there were."""
    def batch(ops, size=100):
        return [x.get("result") or {} for n in range(0, len(ops), size) for x in w.call("run_batch", ops=ops[n:n + size])["results"]]
    get = lambda i: {"tool": "get_component", "args": {"id": i}}
    put = lambda i, **m: {"tool": "update_component", "args": {"id": i, "members": m}}
    found = []
    for s in batch([{"tool": "get_slot", "args": {"id": i, "depth": 0}} for i in dict.fromkeys(slots)]):
        proxies = [c["id"] for c in s.get("components", ()) if "Proxy" in c["type"]]
        node = next((c["id"] for c in s.get("components", ()) if re.search(r"Drive<", c["type"]) and "Proxy" not in c["type"]), None)
        if len(proxies) > 1 and node:
            found.append((node, proxies))
    if not found:
        return 0
    all_ = [p for _, ps in found for p in ps]
    knows = {i: bool(((x.get("members") or {}).get("Drive") or {}).get("target")) for i, x in zip(all_, batch([get(i) for i in all_]))}
    found = [(node, [p for p in ps if not knows[p]]) for node, ps in found if sum(knows[p] for p in ps) == 1]
    batch([{"tool": "destroy", "args": {"id": p, "undoable": False}} for _, ps in found for p in ps])
    giver = [((x.get("members") or {}).get("Value") or {}).get("target") for x in batch([get(node) for node, _ in found])]
    joined = [(node, v["$ref"]) for (node, _), v in zip(found, giver) if v]
    batch([put(node, Value=None) for node, _ in joined])
    time.sleep(.3)
    batch([put(node, Value={"$ref": v}) for node, v in joined])
    return sum(len(ps) for _, ps in found)
