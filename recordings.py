"""What people said to her aloud, kept as sound while her hearing is being developed: recordings/<time>.flac in the character's folder, and a line about each
in recordings/recordings.jsonl: when, who, what was understood. Private, never leaves this PC. "Забудь меня" deletes a person's recordings too.
config.json, "keep_recordings": false keeps only the text, as with typed messages."""
import datetime, json, os, pathlib, shutil, subprocess
import forget


class Recordings:
    def __init__(self, home, what="recordings"):
        """what: "recordings", or "sounds" for what people put on her plate, see plate.py."""
        self.folder = pathlib.Path(home) / what
        self.index = self.folder / f"{what}.jsonl"

    def add(self, wav, name, uid, host, heard):
        """Keep one recording. heard: what the recognizer answered, or an error. Returns its file name."""
        self.folder.mkdir(mode=0o700, exist_ok=True)
        now = datetime.datetime.now().astimezone()
        file = self.folder / f"{now:%Y-%m-%d_%H-%M-%S-%f}.flac"
        old = os.umask(0o077)
        try:
            try:  # about half the size, and nothing is lost
                subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-i", str(wav), str(file)], check=True, timeout=60, capture_output=True)
            except (OSError, subprocess.SubprocessError):
                file.unlink(missing_ok=True)
                file = file.with_suffix(".wav")
                shutil.copyfile(wav, file)
            with self.index.open("a") as f:
                f.write(json.dumps({"time": now.isoformat(timespec="milliseconds"), "file": file.name, "who": name, "id": uid, "host": host, **heard}, ensure_ascii=False) + "\n")
        finally:
            os.umask(old)
        return file.name

    def forget(self, uid, host=False):
        """Delete everything one person said."""
        def keep(d):
            if uid and d.get("id") == uid or host and d.get("host"):
                (self.folder / pathlib.Path(d["file"]).name).unlink(missing_ok=True)
                return False
            return True
        if self.index.exists():
            forget.rewrite(self.index, keep)
