#!/usr/bin/env python3
"""Makes Shoroh's body from the free "Better Hobkin" avatar in the private world of Resonite ("Local"), and saves it as shoroh_body.brson. Works on a copy and removes it afterwards.

  make_body.py AVATAR.brson FOLDER [--keep]    the avatar as saved from the inventory, and the folder with skeleton.json: characters/shoroh_ru/body

live.py loads the saved body, so this is only needed to change it. What it adds, by slot name (see body.py):
  Motion    Animator -> SmoothValue for each bone -> the bone, so a change of clip glides; the clips "idle" and "talk" get their files from live.py
  Skin      the materials, and a slot for each picture; live.py gives them their files
  Mood      SmoothValues for what body.py changes: glow, eyes, light
  Lips, Mouth, Tail light"""
import json, pathlib, sys, time
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
FILE, HOME, KEEP = pathlib.Path(sys.argv[1]).resolve(), pathlib.Path(sys.argv[2]).resolve(), "--keep" in sys.argv
sys.argv[1:] = [str(HOME)]
import live
SKELETON = json.loads((HOME / "skeleton.json").read_text())
TALL = .18406  # metres for one unit of the mesh: with this it is 1.5 m tall, ears included

w = live.World()
w.name = "Local"
col = lambda r, g, b, a=1: {"baseColor": {"r": r, "g": g, "b": b, "a": a}, "profile": "sRGB"}
xyz = lambda *a: dict(zip("xyzw", a))
ref = lambda i: {"$ref": i}
part = lambda i, t, **m: {"id": i, "type": t, "members": m}


def walk(s, path=()):
    yield path, s
    for c in s["children"] if isinstance(s.get("children"), list) else []:
        yield from walk(c, path + (s["name"],))


def tree(i):
    out = {}
    for _, s in walk(w.call("get_slot", id=i, depth=40)):
        out.setdefault(s["name"], s)
    return out


kinds = lambda s: [c for c in s.get("components") or [] if isinstance(c, dict)]
comp = lambda slot, kind: next(c["id"] for c in kinds(slot) if c["type"] == kind)
field = lambda c, m: w.members(c, True)[m]["id"]
move = lambda slot, what="Rotation": w.call("reflect_get", target=slot, path=what + "_Field")["value"]["$ref"]


def batch(ops):
    for k in range(0, len(ops), 60):
        bad = [x for x in w.call("run_batch", ops=ops[k:k + 60])["results"] if not x.get("success", True)]
        if bad:
            raise SystemExit(f"{len(bad)} steps failed: {json.dumps(bad[0], ensure_ascii=False)[:500]}")


# what only a person wearing the avatar needs
DROP = ("Haptics", "Anchor", "Toolshelf", "Colliders", "SOURCE", "_end_end")
WORN = {"HandPoser", "AvatarHandDataAssigner", "AvatarEyeDataSourceAssigner", "AvatarUserReferenceAssigner", "AvatarUserViewHeadOverride", "RenderTransformOverride", "LocomotionAnimationBodyCollider",
        "LocomotionAnimationColliderBlock", "TipTouchSource", "VibrationDeviceRelay", "SimpleAwayIndicator"}
SOFT = {"Leg_Jiggle_L", "Leg_Jiggle_R", "Boob_L", "Boob_R", "Butt_Left", "Butt_Right"}  # these stay still

worn = w.call("load_object", path=str(FILE), parentId="Root")["root"]["$ref"]
w.call("update_slot", id=worn, persistent=False)
body = w.call("bulk_build", undoable=False, spec={"slots": [{"id": "body", "name": "Shoroh Body", "parent": "Root", "components": []}]})["ids"]["body"]
try:
    T = tree(worn)
    # first of all what holds the bones: the IK and the programs of the tail and the ears
    batch([{"tool": "destroy", "args": {"id": c["id"], "undoable": False}} for c in kinds(next(iter(T.values()))) if c["type"] in ("VRIK", "VRIKAvatar", "BipedRig")])
    batch([{"tool": "destroy", "args": {"id": s["id"], "undoable": False}} for n, s in T.items() if "Logix" in n or "Clothing" in n])
    time.sleep(1)
    gone, ops = [], []
    for path, s in walk(w.call("get_slot", id=T["CenteredRoot"]["id"], depth=40)):
        if any(d in s["name"] for d in DROP):
            gone.append((len(path), s["id"]))
        else:
            ops += [c["id"] for c in kinds(s) if c["type"] in WORN or c["type"] == "DynamicBoneChain" and s["name"] in SOFT]
    batch([{"tool": "destroy", "args": {"id": i, "undoable": False}} for i in ops])
    for _, i in sorted(gone, reverse=True):
        w.call("destroy", id=i, undoable=False)
    root, node, armature, skin = (T[n]["id"] for n in ("CenteredRoot", "RootNode", "Armature", "Body"))
    still = xyz(0, 0, 0, 1)
    w.call("update_slot", id=root, parentId=body, position=xyz(0, 0, 0), rotation=still, scale=xyz(1, 1, 1))
    k = TALL / 100
    w.call("update_slot", id=node, position=xyz(0, .1268 * TALL, 0), rotation=still, scale=xyz(k, k, k))
    turned = xyz(-.7071068, 0, 0, .7071068)
    for i in (armature, skin):
        w.call("update_slot", id=i, position=xyz(0, 0, 0), rotation=turned, scale=xyz(100, 100, 100))
    w.call("update_slot", id=skin, name="Coat")
    w.call("destroy", id=worn, undoable=False)

    T = tree(body)
    slot = lambda b: T[SKELETON[b].get("name", b)]["id"]
    bones = [b for b in SKELETON if b != "Armature"]
    batch([{"tool": "update_slot", "args": {"id": slot(b), "position": xyz(*SKELETON[b]["position"]), "rotation": xyz(*SKELETON[b]["rotation"])}} for b in bones])
    for n, q in json.loads((HOME / "rest.json").read_text()).items():
        w.call("update_slot", id=T[n]["id"], rotation=xyz(*q))
    import body_motion
    bones = body_motion.BONES
    picture = lambda name, **m: {"id": "p_" + name, "name": f"Picture {name}", "parent": "@skin", "components": [part("t_" + name, "StaticTexture2D", **m)]}
    r = w.call("bulk_build", undoable=False, spec={"slots": [
        {"id": "motion", "name": "Motion", "parent": body, "components": [part("anim", "Animator"), part("idle", "StaticAnimationProvider"), part("talk", "StaticAnimationProvider"), part("keep1", "AssetLoader<Animation>", Asset="@idle"),
                                                                          part("keep2", "AssetLoader<Animation>", Asset="@talk"), *(part(f"s{k}", "SmoothValue<floatQ>", Speed=7.0) for k in range(len(bones)))]},
        {"id": "skin", "name": "Skin", "parent": body, "components": [
            part("fur", "PBS_Metallic", AlbedoTexture="@t_coat", EmissiveMap="@t_freckles", NormalMap="@t_normal", NormalScale=.7, EmissiveColor=col(.2, 1, .75), Smoothness=.15),
            part("eye", "PBS_Metallic", AlbedoTexture="@t_irises", EmissiveMap="@t_eyes", EmissiveColor=col(.05, .5, .4), Smoothness=.6),
            part("clear", "UnlitMaterial", TintColor=col(0, 0, 0, 0), BlendMode="Alpha")]},
        picture("coat"), picture("freckles"), picture("normal", IsNormalMap=True), picture("irises"), picture("eyes"),
        {"id": "mood", "name": "Mood", "parent": body, "components": [*(part(n, "SmoothValue<colorX>", Speed=s) for n, s in (("glow", 1.5), ("iris", 5.0), ("flame", 1.5), ("lamp", 1.5), ("mist", 1.5), ("spark", 1.5))),
                                                                      part("size", "SmoothValue<float3>", Speed=2.0, TargetValue=xyz(1, 1, 1)), part("turn", "SmoothValue<floatQ>", Speed=3.0, TargetValue=still)]},
        {"id": "lips", "name": "Lips", "parent": T["Head"]["id"], "components": [part("vis", "VisemeAnalyzer", Smoothing=.6)]},
        {"id": "voice", "name": "Mouth", "parent": T["Head"]["id"], "position": xyz(0, .1, .9), "components": []},
        {"id": "nose", "name": "Booper", "parent": T["Head"]["id"], "position": xyz(-.004, .24, .85), "components": [part("ball", "SphereCollider", Radius=.2), part("press", "TouchButton", AcceptPhysicalTouch=True, AcceptRemoteTouch=True)]},
        {"id": "tip", "name": "Tail light", "parent": T["Tail9"]["id"], "position": xyz(0, .45, -.3), "components": [part("light", "Light", LightType="Point", Intensity=.35, Range=1.2, Color=col(.2, 1, .75))]}]})
    if r.get("memberErrors"):
        raise SystemExit(r["memberErrors"])
    ids = r["ids"]
    coat = comp(T["Coat"], "SkinnedMeshRenderer")
    batch([{"tool": "edit_list", "args": {"id": coat, "member": "Materials", "values": [ref(ids[m]) for m in ("clear", "fur", "clear", "eye")], "undoable": False}},
           *({"tool": "update_component", "args": {"id": ids[f"s{k}"], "members": {"Value": ref(move(slot(b)))}}} for k, b in enumerate(bones))])
    time.sleep(.3)
    if loose := [b for k, b in enumerate(bones) if not w.members(ids[f"s{k}"])["Value"].get("target")]:
        raise SystemExit(f"these bones are still held by something: {loose}")
    targets = [field(ids[f"s{k}"], "TargetValue") for k in range(len(bones))] + [move(slot("Hips"), "Position")]
    batch([{"tool": "edit_list", "args": {"id": ids["anim"], "member": "Fields", "values": [ref(t) for t in targets], "undoable": False}}])
    for name, m in (("glow", (ids["fur"], "EmissiveColor")), ("iris", (ids["eye"], "EmissiveColor")), ("lamp", (ids["light"], "Color"))):
        w.set(ids[name], TargetValue=w.members(m[0])[m[1]]["value"], Value=ref(field(*m)))
    w.set(ids["turn"], Value=ref(move(body)))
    w.set(ids["size"], Value=ref(move(ids["tip"], "Scale")))
    w.set(comp(T["CenteredRoot"], "CapsuleCollider"), Enabled=False, Radius=.2, Height=1.1, Offset=xyz(0, .6, -.03))
    w.set(comp(T["Coat"], "DirectVisemeDriver"), Source=ref(ids["vis"]))
    w.set(ids["anim"], Clip=ref(ids["idle"]))
    w.set(coat, Mesh=ref(w.call("attach_component", slotId=ids["skin"], type="StaticMesh")["$ref"]))  # live.py brings coat.meshx
    for name in ("Left Eye Pivot", "Right Eye Pivot"):
        print(name, w.call("get_slot", id=T[name]["id"], depth=0)["rotation"])
    w.call("update_slot", id=body, persistent=True)
    w.call("save_object", id=body, path=str(HOME / "shoroh_body.brson"))
    print("saved", len(bones), "bones", (HOME / "shoroh_body.brson").stat().st_size)
finally:
    if not KEEP:
        w.call("destroy", id=body, undoable=False)
