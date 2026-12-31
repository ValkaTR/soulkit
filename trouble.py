"""One line for the terminal when something did not work and she goes on without it."""


def trouble(what, e, most=200):
    """what: which part of her it was. When her world has closed, all of them notice at once: World.shut() in live.py says it a single time, and here it stays quiet."""
    if not getattr(e, "closed", False):
        print(what, repr(e)[:most], flush=True)
