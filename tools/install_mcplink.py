#!/usr/bin/env python3
"""Puts the ready-made McpLink (mcplink/McpLink.dll) into Resonite. Nothing has to be compiled. ResoniteModLoader has to be there already.

  tools/install_mcplink.py [FOLDER OF RESONITE]      without it Steam's usual places are searched

Resonite has to be closed. An older McpLink.dll is kept beside the mods folder."""
import hashlib, pathlib, shutil, subprocess, sys, time
HOME, HERE = pathlib.Path.home(), pathlib.Path(__file__).resolve().parents[1] / "mcplink"
STEAM = [HOME / p for p in (".local/share/Steam", ".steam/steam", ".var/app/com.valvesoftware.Steam/.local/share/Steam", "snap/steam/common/.local/share/Steam")]
OPTIONS = "-LoadAssembly Libraries/ResoniteModLoader.dll"


def found():
    """The folder of Resonite, also on another disk that Steam knows of."""
    libraries = list(STEAM)
    for s in STEAM:
        f = s / "steamapps/libraryfolders.vdf"
        if f.exists():
            libraries += [pathlib.Path(line.split('"')[3]) for line in f.read_text(errors="replace").splitlines() if line.strip().startswith('"path"')]
    return next((r for x in libraries if (r := x / "steamapps/common/Resonite").is_dir()), None)


def install(resonite, new=HERE / "McpLink.dll", runs=None):
    """Returns what was done. SystemExit says what is missing."""
    if not new.exists():
        raise SystemExit(f"{new} is not here.")
    want = (new.parent / "McpLink.dll.sha256").read_text().split()[0]
    if hashlib.sha256(new.read_bytes()).hexdigest() != want:
        raise SystemExit(f"{new} is damaged: its sum is not the one in McpLink.dll.sha256. Download it again.")
    if not resonite or not (resonite / "FrooxEngine.dll").exists():
        raise SystemExit("I cannot find Resonite. Give me its folder: tools/install_mcplink.py /path/to/Resonite")
    if not (resonite / "Libraries/ResoniteModLoader.dll").exists():
        raise SystemExit(f"ResoniteModLoader is not in {resonite} yet. Install it first: https://github.com/resonite-modding-group/ResoniteModLoader#installation")
    if subprocess.run(["pgrep", "-f", "Renderite"], stdout=subprocess.DEVNULL).returncode == 0 if runs is None else runs:
        raise SystemExit("Resonite is running. Close it first.")
    to = resonite / "rml_mods/McpLink.dll"
    to.parent.mkdir(exist_ok=True)
    kept = ""
    if to.exists():
        if to.read_bytes() == new.read_bytes():
            return f"{to} is this one already."
        old = resonite / f"McpLink.before-{time.strftime('%Y%m%d-%H%M%S')}.dll"
        shutil.copy2(to, old)
        kept = f" The old one is kept as {old.name}."
    shutil.copy2(new, to)
    return f"McpLink is in {to}.{kept}\nIn Steam, the launch options of Resonite need: {OPTIONS}"


if __name__ == "__main__":
    print(install(pathlib.Path(sys.argv[1]).expanduser() if len(sys.argv) > 1 else found()))
