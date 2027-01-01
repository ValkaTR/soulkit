"""The things of physics.py tidy themselves up, as in Max Payne: what is done with grows transparent, evenly and without a sound, and is gone. No ash, no sparks.

When: casings soon after they have come to rest; what has been knocked over after a while of lying about; a whole set once nothing of it stands any more; the remains of an old set as soon as somebody wants a new one of the same kind.
Never: what somebody holds, what still stands, what moves, what hangs on a balloon, a ball while there is still something to throw it at, and nothing at all while the brake is on. What lies at somebody's feet has longer, for they may be about to pick it up."""
import math, threading, time

from trouble import trouble

LASTS, STEP = 1.6, .05                       # seconds from there to gone; seconds between two shades
SOON = {"brass": 12, "stub": 9, "iron case": 15}        # seconds at rest until they go, by what they are made of
FALLEN, SPENT, BALLS = 45, 25, 180           # the same for a thing that was knocked over; for a whole set when nothing of it stands; for balls that came alone
FEET, LONGER = 1.5, 2                        # metres: whoever is so near may want it; then it has so many times as long
USED, CALM = .05, .03                        # metres from its place: it has been knocked over; metres it may tremble and still be at rest
HEAVY = 50                                   # kilogrammes: the crate under the tins falls for nobody, so it does not count as standing


def used(t):
    return math.dist(t.p.values(), t.home.values()) > USED


def busy(t):
    return bool(t.held or t.carried or t.balloons)


def standing(group):
    """What of a set is still to be knocked over."""
    return [t for t in group if t.shape != "ball" and t.mass < HEAVY and not used(t)]


def due(groups, loose, heads, now):
    """What is to go now. groups: the sets, as Things; loose: what belongs to none; heads: where people are."""
    def ripe(t, after):
        near = any(math.hypot(t.p["x"] - h["x"], t.p["z"] - h["z"]) < FEET for h in heads)
        return not t.fading and not busy(t) and now - t.calm > after * (LONGER if near else 1)
    out = [t for t in loose if ripe(t, SOON.get(t.stuff, FALLEN))]
    for g in groups:
        if all(t.shape == "ball" for t in g):
            out += [t for t in g if ripe(t, BALLS)]
        elif standing(g):
            out += [t for t in g if t.shape != "ball" and t.mass < HEAVY and used(t) and ripe(t, FALLEN)]
        elif all(t.fading or ripe(t, SPENT) for t in g):  # all at once, and not before the last of it has come to rest
            out += [t for t in g if not t.fading]
    return out


class Fading:
    def __init__(self, physics):
        self.p, self.w, self.last = physics, physics.w, 0

    def look(self, now):
        """Under physics.gate, as often as one likes."""
        if now - self.last < .5:
            return
        self.last, things = now, self.p.things
        for t in things.values():
            if busy(t) or math.dist(t.p.values(), t.lay.values()) > CALM:
                t.calm, t.lay = now, dict(t.p)
        groups = [[things[i] for i in g if i in things] for g in self.p.sets]
        inside = {t.twin for g in groups for t in g}
        self.go(due([g for g in groups if g], [t for t in things.values() if t.twin not in inside], self.p.heads, now))

    def old(self, kind):
        """Somebody wants a new set: what is left of old ones of this kind goes, if they have been played with."""
        for g in self.p.sets:
            if g.kind == kind:
                mine = [self.p.things[i] for i in g if i in self.p.things]
                if sum(used(t) for t in mine if t.shape != "ball") * 2 >= sum(t.shape != "ball" and t.mass < HEAVY for t in mine):
                    self.go([t for t in mine if not busy(t)])

    def go(self, things):
        """These grow transparent and are gone."""
        things = [t for t in things if not t.fading]
        for t in things:
            t.fading = True
        if things:
            threading.Thread(target=self.fade, args=(things, self.p.newton), daemon=True).start()

    def fade(self, things, newton):
        slot = None
        try:
            skins = [(r, k) for t in things for r, k in t.skins]
            kinds = sorted({k for _, k in skins})
            look = {k: self.p.skin(k) for k in kinds}
            made = self.w.call("bulk_build", undoable=False, spec={"slots": [{"id": "s", "name": "Fading", "parent": self.p.root, "components": [
                {"id": f"k{n}", "type": "PBS_Metallic", "members": {**look[k], "BlendMode": "Alpha"}} for n, k in enumerate(kinds)]}]})["ids"]
            slot, mine = made["s"], {k: made[f"k{n}"] for n, k in enumerate(kinds)}
            self.p.batch([{"tool": "edit_list", "args": {"id": r, "member": "Materials", "values": [{"$ref": mine[k]}], "undoable": False}} for r, k in skins])
            self.p.batch([{"tool": "update_component", "args": {"id": t.grip, "members": {"Enabled": False}}} for t in things if not t.held])
            began = time.monotonic()
            while (k := (time.monotonic() - began) / LASTS) < 1 and self.p.newton is newton:
                self.p.batch([{"tool": "update_component", "args": {"id": mine[s], "members": {"AlbedoColor": [*look[s]["AlbedoColor"][:3], round(1 - k, 3)]}}} for s in kinds])
                for t in things:
                    if t.wane:
                        t.wane(1 - k)
                time.sleep(STEP)
        except Exception as e:  # then they go as they are
            if getattr(self.w, "lost", None):
                return
            trouble("физика, исчезание:", e, 300)
        with self.p.gate:
            if self.p.newton is newton and newton:
                self.p.drop([t.twin for t in things])
                if slot:
                    self.p.batch([{"tool": "destroy", "args": {"id": slot, "undoable": False}}])
