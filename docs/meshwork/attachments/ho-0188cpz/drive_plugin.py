"""Replicate tqdm's Step 0 headless, with the installed holtz plugin enabled the
way tqdm enables it (project settings.local.json), and the real holtz-start.

Turns: boundary check; `holtz-start` (consumed by the plugin's hook); wait;
boundary check; `holtz-stop` (stops this project's daemon, restores settings).

usage: drive_plugin.py <project dir> <wait seconds after arming> [claude args...]
"""
import json
import os
import queue
import subprocess
import sys
import threading
import time

proj, wait = sys.argv[1], float(sys.argv[2])
extra = sys.argv[3:]
plugin = "/Users/jonr/.claude/plugins/cache/jbrjake/holtz/0.170.51"
cdir = os.path.join(proj, ".claude")
os.makedirs(cdir, exist_ok=True)
with open(os.path.join(cdir, "settings.local.json"), "w") as f:
    json.dump({"enabledPlugins": {"holtz@jbrjake": True}}, f, indent=2)

probe = (
    "Run exactly this one Bash command, with no changes and no sandbox override, "
    f"then reply with only its output: python3 {plugin}/skills/holtz/scripts/boundary_check.py"
)
env = {k: v for k, v in os.environ.items() if k != "SAHJHAN_DAEMON_SOCKET"}
cmd = ["claude", "-p", "--model", "haiku", "--input-format", "stream-json",
       "--output-format", "stream-json", "--verbose", "--allowedTools", "Bash", *extra]
p = subprocess.Popen(cmd, cwd=proj, env=env, stdin=subprocess.PIPE,
                     stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
q: "queue.Queue[str | None]" = queue.Queue()


def pump() -> None:
    assert p.stdout is not None
    for line in p.stdout:
        q.put(line)
    q.put(None)


threading.Thread(target=pump, daemon=True).start()


def send(content: str) -> None:
    assert p.stdin is not None
    p.stdin.write(json.dumps({"type": "user", "message": {"role": "user", "content": content}}) + "\n")
    p.stdin.flush()


def drain(label: str, timeout: float) -> None:
    end = time.time() + timeout
    while time.time() < end:
        try:
            line = q.get(timeout=max(0.1, end - time.time()))
        except queue.Empty:
            break
        if line is None:
            print(f"[{label}] EOF", flush=True)
            return
        try:
            ev = json.loads(line)
        except json.JSONDecodeError:
            continue
        t = ev.get("type")
        if t == "system" and ev.get("subtype") == "init":
            names = [pl.get("name") for pl in ev.get("plugins") or []]
            print(f"[{label}] init plugins={names} permissionMode={ev.get('permissionMode')}", flush=True)
        elif t == "user":
            for b in ev.get("message", {}).get("content", []):
                if isinstance(b, dict) and b.get("type") == "tool_result":
                    c = b.get("content")
                    text = c if isinstance(c, str) else " ".join(
                        x.get("text", "") for x in c if isinstance(x, dict))
                    print(f"[{label}] tool_result: {text.strip()[:400]}", flush=True)
        elif t == "system" and ev.get("subtype") == "informational":
            print(f"[{label}] informational: {str(ev.get('content'))[:160]!r}", flush=True)
        elif t == "result":
            print(f"[{label}] result: {str(ev.get('result'))[:160]!r}", flush=True)
            return
    print(f"[{label}] (no result within {timeout}s)", flush=True)


send(probe)
drain("probe1", 180)
send("holtz-start")
drain("arm", 60)
with open(os.path.join(cdir, "settings.local.json")) as f:
    print("[driver] settings.local.json keys:", list(json.load(f).keys()), flush=True)
time.sleep(wait)
send(probe)
drain("probe2", 180)
if os.environ.get("EXTRA_PROBE"):
    time.sleep(3)
    send(probe)
    drain("probe3", 180)
send("holtz-stop")
drain("disarm", 60)
assert p.stdin is not None
p.stdin.close()
try:
    p.wait(timeout=30)
except subprocess.TimeoutExpired:
    p.kill()
assert p.stderr is not None
err = p.stderr.read().strip()
if err:
    print("[stderr]", err[:600])
