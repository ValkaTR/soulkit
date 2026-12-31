"""Checks tools/get_models.sh without the network: a curl that brings small files stands in for the real one, and an ollama that only writes down what it is asked."""
import hashlib, os, pathlib, re, shutil, subprocess, sys, tempfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import models

text = (ROOT / "tools/get_models.sh").read_text(); named = re.findall(r"\b([0-9a-f]{64}):(\d+)", text)
assert len(named) == 37 and (ROOT / "tools/get_models.sh").stat().st_mode & 0o111, len(named)
assert not re.search(r"resolve/main", text) and len(re.findall(r"\b[0-9a-f]{40}\b", text)) == 7  # one revision for each, never "the newest"

box = pathlib.Path(tempfile.mkdtemp()); (box / "tools").mkdir(); (box / "bin").mkdir()
shutil.copy(ROOT / "tools/download.sh", box / "tools"); (box / "tools/make_mind.sh").write_text("#!/bin/sh\necho made >> \"$(dirname \"$0\")/../asked\"\n"); (box / "tools/make_mind.sh").chmod(0o755)
small = b"small"; mine = re.sub(r"\b[0-9a-f]{64}:\d+", f"{hashlib.sha256(small).hexdigest()}:{len(small)}", text)
(box / "tools/get_models.sh").write_text(mine)
(box / "bin/curl").write_text('#!/bin/bash\nwhile (( $# )); do [[ $1 == -o ]] && f=$2; u=$1; shift; done\necho "$u" >> "$BOX/loaded"; [[ $BREAK ]] && exit 18; printf "${GIVE:-small}" > "$f"\n')
(box / "bin/ollama").write_text('#!/bin/bash\necho "$*" >> "$BOX/asked"\n')
for p in (box / "bin").iterdir(): p.chmod(0o755)


def run(*a, **e):
    p = subprocess.run(["bash", str(box / "tools/get_models.sh"), *a], env={**os.environ, "PATH": f"{box}/bin:{os.environ['PATH']}", "BOX": str(box), **e}, capture_output=True, text=True)
    return p.returncode, p.stdout + p.stderr


loaded = lambda: len((box / "loaded").read_text().split()) if (box / "loaded").exists() else 0
assert run("ear")[0] == 1 and run("--help")[0] == 0 and not loaded()
code, said = run("ears", GIVE="other"); assert code and "checksum" in said and not list(box.glob("hearing/models/*/*")), said  # a wrong file never stays
code, said = run("ears", BREAK="1"); assert code and "goes on from there" in said, said
(box / "loaded").unlink(); code, said = run(); assert code == 0 and "Done" in said, said
n = loaded(); assert n == 11 + 8 + 2 and "made" in (box / "asked").read_text(), n  # voice, ears, mind
assert run()[0] == 0 and loaded() == n  # what is there is not loaded again
(box / "voice/models/0.6B-Base/config.json").write_text("mine"); assert run("voice")[0] == 0 and loaded() == n + 1 and (box / "voice/models/0.6B-Base/config.json.old").read_text() == "mine"
code, said = run("big-voice", "whisper", "sounds", "small-mind"); assert code == 0 and "create soulkit-small" in (box / "asked").read_text(), said
# everything lies where the programs look
assert {p.name for p in (box / "voice/models").iterdir()} == {models.VOICE, "1.7B-Base"} and {p.name for p in (box / "hearing/models").iterdir()} == {models.EARS, "whisper-turbo"}
assert (box / "sounds/models/ast-audioset/model.safetensors").exists() and "models/ast-audioset" in "".join(p.read_text() for p in ROOT.glob("sounds/*.py")) + "".join(p.read_text() for p in ROOT.glob("*.py"))
for d in ("mind_model", "eyes_model"): assert all(f"{d}/{p.name}" in (ROOT / "mind_model/SHA256SUMS").read_text() for p in (box / d).iterdir())
shutil.rmtree(box)
print("GET MODELS OK")
