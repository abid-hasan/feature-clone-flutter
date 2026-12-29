#!/usr/bin/env python3
"""Share test devices and the build between agents that work at the same time."""
import argparse
import contextlib
import fcntl
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

LEASE = 45 * 60


def adb(serial, *args):
    try:
        return subprocess.run(["adb", "-s", serial, "shell", *args], capture_output=True, text=True, timeout=20).stdout
    except subprocess.TimeoutExpired:
        return ""


def attached(pool):
    """Serials that can be used now. Phones only when the owner allowed them in pool.json."""
    config = json.loads((pool / "pool.json").read_text()) if (pool / "pool.json").exists() else {}
    out = subprocess.run(["adb", "devices"], capture_output=True, text=True).stdout
    serials = [line.split("\t")[0] for line in out.splitlines() if line.endswith("\tdevice")]
    return [s for s in serials if s.startswith("emulator-") or config.get("phones")]


def installed(serial, package):
    return f"package:{package}" in adb(serial, "pm", "list", "packages", package).split()


def usable(serial):
    if not serial.startswith("emulator-"):
        adb(serial, "input", "keyevent", "224")
        if "isKeyguardShowing=true" in adb(serial, "dumpsys", "window").replace(" ", ""):
            return False
    return True


@contextlib.contextmanager
def leases(pool):
    pool.mkdir(parents=True, exist_ok=True)
    with (pool / "lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        path = pool / "leases.json"
        data = json.loads(path.read_text()) if path.exists() else {}
        yield data
        path.write_text(json.dumps(data, indent=1))


def front(serial):
    out = adb(serial, "dumpsys", "activity", "activities")
    found = re.search(r"topResumedActivity.*?\bu\d+\s+([\w.]+)/", out)
    return found.group(1) if found else "unknown"


def take(pool, owner, needs=None, wait=100, emulator=False):
    """Return a serial that only this owner uses, or None. Asking again renews it."""
    end = time.time() + wait
    while True:
        with leases(pool) as held:
            now, here = time.time(), attached(pool)
            fits = [s for s in here if s.startswith("emulator-") or not emulator]
            for serial in [s for s, v in held.items() if v["until"] < now or s not in here]:
                del held[serial]
            mine = next((s for s, v in held.items() if v["owner"] == owner), None)
            if mine in fits and usable(mine):
                held[mine]["until"] = max(held[mine]["until"], now + LEASE)
                return mine
            if mine:
                del held[mine]
            free = [s for s in fits if s not in held and usable(s)]
            if needs:
                free.sort(key=lambda s: not installed(s, needs))
            if free:
                held[free[0]] = {"owner": owner, "until": now + LEASE}
                return free[0]
        if time.time() > end:
            return None
        time.sleep(10)


def give(pool, owner):
    with leases(pool) as held:
        for serial in [s for s, v in held.items() if v["owner"] == owner]:
            del held[serial]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--pool", type=Path, required=True)
    subs = p.add_subparsers(dest="cmd", required=True)
    b = subs.add_parser("take", help="get a device, or renew the one you have")
    b.add_argument("--owner", required=True)
    b.add_argument("--needs", help="studied package; a device that has it is preferred")
    b.add_argument("--emulator", action="store_true", help="only an emulator, e.g. to change screen size or font scale")
    b.add_argument("--wait", type=int, default=100, help="seconds to wait for a free device")
    b = subs.add_parser("give", help="hand the device back")
    b.add_argument("--owner", required=True)
    b = subs.add_parser("build", help="run one build command when no other build runs")
    b.add_argument("command", nargs=argparse.REMAINDER)
    b = subs.add_parser("input", help="send one 'adb shell input' action, only while the given app is in front")
    b.add_argument("serial")
    b.add_argument("package")
    b.add_argument("action", nargs=argparse.REMAINDER, help="for example: tap 540 1200")
    subs.add_parser("status")
    a = p.parse_args()
    if a.cmd == "take":
        serial = take(a.pool, a.owner, a.needs, a.wait, a.emulator)
        if not serial:
            sys.exit("No device is free. Do other work and ask again later.")
        print(serial)
        if a.needs and not installed(serial, a.needs):
            print(f"{a.needs} is not on it yet. Install it from the Play Store: scout.py install --package {a.needs}",
                  file=sys.stderr)
    elif a.cmd == "give":
        give(a.pool, a.owner)
    elif a.cmd == "input":
        seen = front(a.serial)
        if seen != a.package:
            sys.exit(f"Nothing sent: {seen} is in front, not {a.package}. Open the app again by its package name.")
        adb(a.serial, "input", *a.action)
    elif a.cmd == "build":
        a.pool.mkdir(parents=True, exist_ok=True)
        with (a.pool / "build.lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            # A Gradle daemon left by a sandboxed agent cannot write to another agent's folder.
            env = {**os.environ, "GRADLE_OPTS": os.environ.get("GRADLE_OPTS", "") + " -Dorg.gradle.daemon=false"}
            sys.exit(subprocess.run(a.command[a.command[:1] == ["--"]:], env=env).returncode)
    else:
        with leases(a.pool) as held:
            print(json.dumps({s: held.get(s, {}).get("owner", "free") for s in attached(a.pool)}, indent=1))


if __name__ == "__main__":
    main()
