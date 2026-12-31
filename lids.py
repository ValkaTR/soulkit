"""Eyelids. Some avatars have a shape for closed eyes, "blink", but nothing moves it: such a creature never blinks. Here Resonite's own eyes are joined to it, once for each body: from then on they blink by themselves, and shut() closes them for sleep.
An avatar without such a shape, or one whose lids move already, stays as it is."""
SHAPE = ("blink",)
HAPPY = "happyblink", "eyes_happy"  # closed with pleasure: when somebody boops the nose
PLEASED = 1.4  # seconds
FIRST = 60  # shapes that are looked through


def _parts(call, root, kind):
    return [c["id"] for c in call("find_components", rootId=root, typePattern=f"^{kind}$", limit=9)["matches"]]


def join(call, root):
    """call(tool, **arguments); root: the slot of the body. Returns whether the lids move now. False may also mean that the mesh is still being loaded."""
    eyes = _parts(call, root, "EyeLinearDriver")
    if not eyes:
        return False
    element = lambda list_, n: call("call_method", target=list_, method="GetElement", args=[n])["returned"]["$ref"]
    those = call("get_component", id=eyes[0], includeMemberIds=True)["members"]["Eyes"]
    if not those["count"]:
        return False
    # one shape closes both eyes, so one of the two drivers is enough
    lid = call("get_component", id=element(those["id"], 0), includeMemberIds=True)["members"]["OpenCloseTarget"]
    if lid.get("target"):
        return True
    if not (found := _shape(call, root, SHAPE)):
        return False
    call("reflect_set", target=lid["id"], path="Target", value={"$ref": element(found[1], found[2])})
    return True


def _shape(call, root, name):
    """(the mesh, its list of weights, which one) of a shape nothing moves, or None."""
    for mesh in _parts(call, root, "SkinnedMeshRenderer"):
        weights = call("get_component", id=mesh, includeMemberIds=True, listLimit=FIRST)["members"]["BlendShapeWeights"]
        many = min(weights["count"], FIRST)
        names = call("run_batch", ops=[{"tool": "call_method", "args": {"target": mesh, "method": "BlendShapeName", "args": [n]}} for n in range(many)])["results"] if many else []
        at = next((n for n, x in enumerate(names) if str((x.get("result") or {}).get("returned")).casefold() in name), None)
        if at is not None and not weights["elements"][at].get("driven"):
            return mesh, weights["id"], at


def happy(call, root, on):
    """Returns whether this face can do it."""
    if not (found := _shape(call, root, HAPPY)):
        return False
    call("edit_list", id=found[0], member="BlendShapeWeights", ops=[{"action": "set", "index": found[2], "value": 1.0 if on else 0.0}], undoable=False)
    return True


def shut(call, root, closed):
    """Closes the eyes for sleep, or opens them. Blinking goes on above that."""
    for eye in _parts(call, root, "EyeManager"):
        call("update_component", id=eye, members=dict.fromkeys(("LeftEyeCloseOverride", "RightEyeCloseOverride"), int(closed)))


def managers(call, root):
    """What shut() moves, for whoever wants to open them slowly."""
    return _parts(call, root, "EyeManager")
