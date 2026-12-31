"""Try her hearing without her:  python3 hearing/try.py [user] [seconds]
Records one person in the focused world (default: me, 60 s at most), shows the time left, prints what was heard.
Ends after 6 s without sound, or with Ctrl+C. The recording is kept with the character's others, see recordings.py. Ask the person first."""
import json, os, pathlib, subprocess, sys, tempfile, time, urllib.request
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import character, recordings


def call(tool, **args):
    q = {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": tool, "arguments": args}}
    r = urllib.request.Request("http://localhost:7357/mcp", json.dumps(q).encode(), {"Content-Type": "application/json"})
    a = json.load(urllib.request.urlopen(r, timeout=30))
    if "error" in a or a["result"].get("isError"):
        sys.exit(f"{tool}: {a.get('error') or a['result']['content'][0]['text']}")
    return json.loads(a["result"]["content"][0]["text"])


def main():
    who, most = (sys.argv[1:] + ["local"])[0], int((sys.argv[2:] + ["60"])[0])
    p = subprocess.Popen([HERE / ".venv/bin/python", HERE / "server.py"], stdin=-1, stdout=-1, stderr=subprocess.DEVNULL, text=True)
    if not p.stdout.readline():
        sys.exit("the recognizer did not start")
    wav = os.path.join(tempfile.mkdtemp(), "voice.wav")
    try:
        s = call("voice_start", user=who, maxSeconds=most)
        try:
            while s["listening"] and s["quietFor"] < 6:
                print(f"\r🎤 {s['user']} ({s['voiceMode']})  осталось {s['left']:4.0f} с  {'█' * int(s['level'] * 30):30}", end="", flush=True)
                time.sleep(.2)
                s = call("voice_status")
        except KeyboardInterrupt:
            pass
        s = call("voice_stop", path=wav)
        print(f"\nrecorded {s['seconds']} s, peak {s['peak']}, lost {s['lostSamples']} samples, ended: {s['ended']}")
        t = time.time()
        print(json.dumps({"wav": wav}), file=p.stdin, flush=True)
        heard = json.loads(p.stdout.readline())
        print(heard, f"({time.time() - t:.2f} s)")
        me = character.choose(None)
        if character.settings(me.home).get("keep_recordings", True):
            host = next(u["isLocal"] for u in call("users")["users"] if u["name"] == s["user"] and u["id"] == s["userId"])
            print("kept:", me.home / "recordings" / recordings.Recordings(me.home).add(wav, s["user"], s["userId"], host, {"level": s["peak"], "lost": s["lostSamples"], **heard}))
    finally:
        if os.path.exists(wav):
            os.remove(wav)
        os.rmdir(os.path.dirname(wav))
        p.stdin.close()


if __name__ == "__main__":
    main()
