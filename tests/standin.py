"""The first import of every test: the tests play with a character of their own, tests/characters/soul_ru («Душа»), whoever lives in characters/."""
import os, pathlib
REAL = pathlib.Path(__file__).resolve().parents[1] / "characters"
os.environ.setdefault("SOULKIT_CHARACTERS", str(REAL.parent / "tests/characters"))
