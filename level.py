"""Her panels stay upright. Whoever takes her in the hand gets all of her, panels too, wherever they pull; but tip her over and the panels do not tip: they stay level beside her, and when she is turned around the vertical they come round after her, softly.

Everybody's own Resonite reckons it, with a few ProtoFlux nodes in the slot of her logic: so it is smooth for all, and the program has nothing to do while she is carried.
Which way she faces, without what is tipped, is the part of her rotation around the vertical (y and w of the quaternion). The panels keep their place from the middle of her body and not from her feet, which may be anywhere while she hangs upside down."""
import time

import fluxkit

MIDDLE = .75  # metres from her feet to the middle of her body
SPEED = 5     # how fast the panels come round; more is faster
PULL = 7      # how fast they come after her, as if a magnet drew them
NODE = "FrooxEngine.ProtoFlux.Runtimes.Execution.Nodes."


def hang(w, place, slot, her, up, world=False):
    """place: where the nodes go; slot: what shall stay level; her: whose body it follows; up: MIDDLE in the units of that body; world: the slot is not hers but stands in the world. Returns the field that says who she is, for follow()."""
    pipe = lambda node, port, src, out=None: {"node": node, "port": port, "to": src, **({"toMember": out} if out else {})}
    known = w.call("attach_component", slotId=place, type="ReferenceField<Slot>", members={"Reference": her})["$ref"]  # a field of its own: a node that holds a slot goes with it, and a user gets a new one at every respawn
    source = w.call("attach_component", slotId=place, type="FrooxEngine.ProtoFlux.GlobalReference<SyncRef<Slot>>", members={"Reference": w.members(known, True)["Reference"]["id"]})["$ref"]
    # the node that says who she is stands complete before the others join it: told only afterwards, it was sometimes missed in somebody else's world, and the panels hung over her head
    at_hers = w.call("add_slot", parentId=place, name="Whose")["$ref"]
    who = w.call("attach_component", slotId=at_hers, type="FrooxEngine.FrooxEngine.ProtoFlux.CoreNodes.ReferenceSource<Slot>", members={"Source": source})["$ref"]
    nodes = [{"id": "high", "type": "ValueInput<float3>", "value": {"x": 0, "y": up, "z": 0}}, {"id": "low", "type": "ValueInput<float3>", "value": {"x": 0, "y": -up, "z": 0}},
             {"id": "axis", "type": "ValueInput<float3>", "value": {"x": 0, "y": 1, "z": 0}}, {"id": "twice", "type": "ValueInput<float>", "value": 114.59156}, {"id": "speed", "type": "ValueInput<float>", "value": SPEED}, {"id": "pull", "type": "ValueInput<float>", "value": PULL}, {"id": "drawn", "type": NODE + "Math.ValueSmoothLerp<float3>"},
             {"id": "middle", "type": NODE + "FrooxEngine.Transform.LocalPointToGlobal"}, {"id": "now", "type": NODE + "FrooxEngine.Transform.GlobalTransform"},
             {"id": "parts", "type": NODE + "Operators.Unpack_FloatQ"}, {"id": "half", "type": NODE + "Math.Atan2_Float"}, {"id": "angle", "type": "ValueMul<float>"},
             {"id": "way", "type": NODE + "Math.Quaternions.AxisAngle_floatQ"}, {"id": "soft", "type": NODE + "Math.SmoothSlerp_floatQ"},
             {"id": "down", "type": "ValueMul<float3>"}, {"id": "feet", "type": "ValueAdd<float3>"},
             {"id": "at", "type": "FrooxEngine.FrooxEngine.ProtoFlux.CoreNodes.ValueFieldDrive<float3>"}, {"id": "turn", "type": "FrooxEngine.FrooxEngine.ProtoFlux.CoreNodes.ValueFieldDrive<floatQ>"}]
    joins = [pipe("middle", "Instance", who), pipe("middle", "LocalPoint", "high"), pipe("now", "Instance", who), pipe("parts", "V", "now", "GlobalRotation"),
             pipe("half", "Y", "parts", "Y"), pipe("half", "X", "parts", "W"), pipe("angle", "A", "half"), pipe("angle", "B", "twice"), pipe("way", "Axis", "axis"), pipe("way", "Angle", "angle"),
             pipe("soft", "Input", "way"), pipe("soft", "Speed", "speed"), pipe("down", "A", "now", "GlobalScale"), pipe("down", "B", "low"), pipe("feet", "A", "middle"), pipe("feet", "B", "down"), pipe("drawn", "Input", "feet"), pipe("drawn", "Speed", "pull")]
    if world:
        joins += [pipe("at", "Value", "drawn"), pipe("turn", "Value", "soft")]
    else:
        nodes += [{"id": "there", "type": NODE + "FrooxEngine.Transform.GlobalPointToLocal"}, {"id": "so", "type": NODE + "FrooxEngine.Transform.GlobalRotationToLocal"}]
        joins += [pipe("there", "Instance", who), pipe("there", "GlobalPoint", "drawn"), pipe("so", "Instance", who), pipe("so", "GlobalRotation", "soft"), pipe("at", "Value", "there"), pipe("turn", "Value", "so")]
    r = w.call("flux_build", undoable=False, parentSlotId=place, nodes=nodes, connections=joins)
    bad = [c for c in r["connections"] if not c.get("connected")]
    if bad:
        raise RuntimeError(f"панели без уровня: {bad}"[:300])
    for node, field in (("at", "Position"), ("turn", "Rotation")):
        fluxkit.drive(w, r["ids"][node], slot, field)
    heard(w, who, source)
    return known


def heard(w, who, source, tries=4):
    """Looks whether the node really knows her, and tells it again if not."""
    for n in range(tries):
        time.sleep(.3)
        if w.call("eval_output", id=who).get("value"):
            return True
        w.set(who, Source=None)
        w.set(who, Source={"$ref": source})
    print("панели не слышат, где тело", flush=True)
    return False


def follow(w, known, her):
    """She has a new body."""
    w.set(known, Reference=her)
