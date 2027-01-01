"""Looking around by herself. The button «Автоглаза» on her panel lets her: only the host switches it on, and anybody may switch it off. What the host chose is remembered for the next time, see curious.py. Meanwhile her eyes are red, as with her camera.

Then she can take a look in the middle of an answer (a tool of her mind), and now and then, when somebody is near and nothing goes on, she looks for no reason and says something if it is worth it; with her ears open as well, about both together.
These pictures are kept nowhere: people did not hand them to her. What stays is what she said about them."""
import base64, math, pathlib, tempfile

NAME, SIZE, FOV, HIGH = "look_around", (768, 576), 70, 1.0
WAYS = {"person": 0, "left": -90, "right": 90, "behind": 180}  # seen from her, facing the person


def tool():
    return NAME, "Посмотреть своими глазами прямо сейчас: ты получишь снимок. Бери, когда спрашивают, что ты видишь вокруг, или самой любопытно. person: на собеседника и то, что за ним; left, right, behind: в сторону.", {
        "type": "object", "properties": {"where": {"type": "string", "enum": list(WAYS)}}, "required": ["where"]}


def toward(here, head, way):
    """The point she looks at. here: her place; head: where the person's head is, or None."""
    dx, dz = (head["x"] - here["x"], head["z"] - here["z"]) if head else (0, 1)
    far = math.hypot(dx, dz)
    dx, dz = (dx / far, dz / far) if far > .01 else (0, 1)
    a = math.radians(WAYS[way])
    x, z = dx * math.cos(a) + dz * math.sin(a), dz * math.cos(a) - dx * math.sin(a)
    far = max(far, .5)
    return {"x": here["x"] + x * far, "y": head["y"] if head and way == "person" else here["y"] + HIGH, "z": here["z"] + z * far}


def shoot(w, root, high, head, way, leave=()):
    """A picture from her eyes, as base64. leave: slots that are not in it, herself above all."""
    here = w.call("get_slot_transform", id=root)["global"]["position"]
    at, to = {**here, "y": here["y"] + high}, toward({**here, "y": here["y"] + high - HIGH}, head, way)
    with tempfile.TemporaryDirectory(prefix="soulkit_gaze_") as d:
        file = pathlib.Path(d) / "gaze.jpg"
        w.call("render_view", position=[at[k] for k in "xyz"], lookAt=[to[k] for k in "xyz"], fov=FOV, width=SIZE[0], height=SIZE[1], nearClip=.05, path=str(file), exclude=[root, *leave])
        return base64.b64encode(file.read_bytes()).decode()


def senses(eyes, world, voices):
    """What a remark of her own is based on, in the words that stand before it in the bubble and on the console; they are not spoken."""
    return {(True, True, True): "смотрю, слушаю мир и голоса", (True, True, False): "смотрю и слушаю мир", (True, False, True): "смотрю и слушаю голоса", (True, False, False): "смотрю вокруг",
            (False, True, True): "слушаю мир и голоса", (False, True, False): "слушаю мир", (False, False, True): "слушаю голоса"}.get((bool(eyes), bool(world), bool(voices)), "мысли вслух")
