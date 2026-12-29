#!/usr/bin/env python3
"""Clone features one by one. A worker builds, a brain reviews and improves this skill, the worker tries again."""
import argparse
import getpass
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

import devices

SKILL = Path(__file__).resolve().parents[1]
REPO = SKILL.parents[1]
IGNORE = shutil.ignore_patterns(".git", ".feature-clone", "build", ".dart_tool", ".gradle", "Pods", "ephemeral",
                                "local.properties")


def git(*args, check=True):
    r = subprocess.run(["git", "-C", str(REPO), *args], capture_output=True, text=True)
    if check and r.returncode:
        raise SystemExit(f"git {args[0]} failed: {r.stderr.strip()}")
    return r.stdout.rstrip()


def limits():
    text = (SKILL / "SKILL.md").read_text(encoding="utf8")
    found = re.search(r"^## Limits\n.*?(?=^## )", text, re.S | re.M)
    return found.group(0) if found else ""


def command(spec, cwd, roots, answer):
    tool, model, effort = spec.split(":")
    if tool == "codex":
        extra = json.dumps([str(p) for p in roots])
        return ["codex", "exec", "--skip-git-repo-check", "-m", model, "-c", f'model_reasoning_effort="{effort}"',
                "-c", 'sandbox_mode="workspace-write"', "-c", 'approval_policy="never"',
                "-c", "sandbox_workspace_write.network_access=true",
                "-c", f"sandbox_workspace_write.writable_roots={extra}", "-C", str(cwd), "-o", str(answer), "-"]
    if tool == "claude":
        dirs = [x for p in roots for x in ("--add-dir", str(p))]
        return ["claude", "-p", "--model", model, "--effort", effort, "--permission-mode", "acceptEdits",
                "--strict-mcp-config",  # several agents share one computer
                "--allowedTools", "Bash,Read,Edit,Write,WebFetch,WebSearch", *dirs]
    raise SystemExit(f"Unknown tool in {spec}. Use codex:MODEL:EFFORT or claude:MODEL:EFFORT.")


def tool_roots():
    home = Path.home()
    names = [".gradle", ".pub-cache", ".android", ".dartServer", ".dart-tool", ".flutter", ".config/flutter",
             "Library/Android/sdk", "Android/Sdk", "Library/Application Support/kotlin"]
    roots = [home / n for n in names]
    flutter = shutil.which("flutter")
    if flutter:
        roots.append(Path(flutter).resolve().parents[1])
    return [p for p in roots if p.exists()]


def run(spec, prompt, cwd, roots, log, hours):
    """Run one agent to the end. Retry after a crash, lost network or usage limit."""
    answer = log.with_suffix(".md")
    for attempt in range(40):
        answer.unlink(missing_ok=True)
        with log.open("ab") as out:
            try:
                code = subprocess.run(command(spec, cwd, roots, answer), input=prompt.encode(), stdout=out,
                                      stderr=subprocess.STDOUT, cwd=cwd, timeout=hours * 3600).returncode
            except subprocess.TimeoutExpired:
                code = -1
        if code == 0:
            return
        print(f"  {spec} stopped with {code}, attempt {attempt + 1}", flush=True)
        prompt = "An earlier run of this task was interrupted. Check what is already done and continue.\n\n" + \
            prompt.removeprefix("An earlier run of this task was interrupted. Check what is already done and continue.\n\n")
        time.sleep(60 if attempt < 3 else 900)
    raise SystemExit(f"{spec} kept failing. See {log}. Run the same command again to continue.")


def problems(before, project, serials):
    """Reasons why the edited skill must not be published."""
    found = []
    if limits() != before:
        found.append("The Limits section of SKILL.md changed. Restore it exactly.")
    head = (SKILL / "SKILL.md").read_text(encoding="utf8")
    if not re.match(r"---\nname: feature-clone-flutter\ndescription: .{50,1024}\n---\n", head):
        found.append("The front matter of SKILL.md is damaged.")
    for script in (SKILL / "scripts").glob("*.py"):
        try:
            compile(script.read_text(encoding="utf8"), str(script), "exec")
        except SyntaxError as e:
            found.append(f"{script.name} does not compile: {e}")
    outside = [line for line in git("status", "--porcelain", "-uall").splitlines()
               if not line[3:].strip('"').startswith((str(SKILL.relative_to(REPO)) + "/", "LEARNINGS.md"))]
    if outside:
        found.append("Files outside the skill folder changed: " + ", ".join(outside))
    private = {str(Path.home()), getpass.getuser(), project.name, *serials, git("config", "user.email", check=False)}
    pubspec = (project / "pubspec.yaml").read_text(encoding="utf8")
    private.add(re.search(r"^name:\s*(\S+)", pubspec, re.M).group(1))
    git("add", "-A", "-N")
    added = "\n".join(line[1:] for line in git("diff").splitlines() if line.startswith("+"))
    git("reset", "-q")
    for word in filter(None, private):
        if len(word) > 3 and re.search(r"(?<!\w)" + re.escape(word) + r"(?!\w)", added):
            found.append(f"Private detail in the text: {word}")
    return found


WORKER = """Use the skill in {skill}/SKILL.md. Read it and the references it names fresh, because it may have changed.
You are the worker. Do the whole job yourself, without sub-agents, and do not stop to ask.

App: {link}
Feature: {feature}
Project: {project}
Device: {device}
Notes: {notes}

Work folder for this feature: {work}
More features of the same app follow, so leave the studied app installed.
Do not change any file of the skill.
{again}"""

AGAIN = """
This is round {n}. The feature is already partly built in the project. A reviewer found faults, listed in {review}.
The skill was updated because of them. Follow the updated rules, fix every fault in place, and check the whole feature again.
"""

BRAIN = """You are the brain in the learning loop. Read {skill}/SKILL.md and {skill}/references/learning.md and follow "The review".
Work alone, without sub-agents, and do not stop to ask.

App: {link}
Feature: {feature}
Project: {project} (do not change it)
Project before this feature: {before}
Worker's notes, spec and screenshots: {work}
Device: {device}
Notes given to the worker: {notes}
Round: {n} of {rounds}. {earlier}
Write the review to {review} and the verdict to {verdict}.
"""


POOL = """shared with other agents. Take one only while you use it:
  python3 {tool} --pool {pool} take --owner {owner} --needs PACKAGE
prints the serial that is yours now. If the studied app is missing there, install it yourself with scout.py and go on. Leave --needs out when you only test our app. Add --emulator only for checks that change screen size or font scale. Pass that serial to every command. Give it back as soon as you write code, draw or build:
  python3 {tool} --pool {pool} give --owner {owner}
If none is free, do other work and ask again. Repeat take every 30 minutes while you use it. Never use a device you did not take. On a phone, send every tap, swipe, key and text for our app one by one through: python3 {tool} --pool {pool} input SERIAL PACKAGE tap X Y. It refuses when another app is in front. Others install their own build of our app, so install yours after every take, and restore changed settings before you give it back.
Run every Android or iOS build through: python3 {tool} --pool {pool} build -- flutter build apk --debug"""


def sync(push):
    """Start from what other loops have taught the skill."""
    if push:
        git("pull", "-q", "--rebase")


def publish(message, push, merge):
    git("add", "-A")
    if git("diff", "--cached", "--name-only"):
        git("commit", "-q", "-m", message)
    for _ in range(5 if push else 0):
        git("fetch", "-q")
        if subprocess.run(["git", "-C", str(REPO), "rebase", "-q", "@{u}"], capture_output=True).returncode:
            # Another loop changed the same rule. The brain joins both lessons.
            git("rebase", "--abort")
            patch = git("diff", "@{u}...HEAD")
            git("reset", "-q", "--hard", "@{u}")
            merge(patch)
            git("add", "-A")
            git("commit", "-q", "--allow-empty", "-m", message)
        if subprocess.run(["git", "-C", str(REPO), "push", "-q"], capture_output=True).returncode == 0:
            break
    else:
        if push:
            raise SystemExit("The skill could not be pushed. Run the same command again.")
    print("  skill " + ("pushed: " if push else "committed: ") + message, flush=True)


def clone(a, feature, home):
    slug = feature["id"]
    here = home / slug
    here.mkdir(parents=True, exist_ok=True)
    before = here / "before"
    if not before.exists():
        shutil.copytree(a.project, here / "copying", ignore=IGNORE, dirs_exist_ok=True)
        (here / "copying").rename(before)
    work = a.project / ".feature-clone" / re.search(r"(?:id=)?([\w.]+)$", a.link.split("&")[0]).group(1) / slug
    notes = " ".join(filter(None, [a.notes, feature.get("notes", "")])) or "none"
    device = POOL.format(tool=SKILL / "scripts/devices.py", pool=a.pool, owner=slug) if a.pool else f"{a.device} only"
    fields = dict(skill=SKILL, link=a.link, feature=feature["name"], project=a.project, device=device, notes=notes,
                  work=work, before=before, rounds=a.rounds)
    serials = [s for s in devices.attached(a.pool) if not s.startswith("emulator-")] if a.pool else [a.device]
    for n in range(1, a.rounds + 1):
        verdict, review = here / f"verdict-{n}.json", here / f"review-{n}.md"
        done = here / f"round-{n}.done"
        if not done.exists():
            print(f"{slug}: round {n}", flush=True)
            built = here / f"built-{n}"
            if not built.exists():
                sync(a.push)
                again = AGAIN.format(n=n, review=here / f"review-{n - 1}.md") if n > 1 else ""
                run(a.worker, WORKER.format(again=again, **fields), a.project, a.roots, here / f"worker-{n}.log", a.hours)
                if a.pool:
                    devices.give(a.pool, slug)
                if git("status", "--porcelain"):
                    raise SystemExit(f"The worker changed the skill in {REPO}. Look at it, then run again.")
                built.touch()
            if not verdict.exists() and not git("status", "--porcelain"):
                sync(a.push)
            old = limits()
            earlier = f"Earlier review: {here / f'review-{n - 1}.md'}." if n > 1 else ""
            prompt = BRAIN.format(n=n, earlier=earlier, review=review, verdict=verdict, **fields)
            for _ in range(3):
                if not verdict.exists():
                    run(a.brain, prompt, a.project, [*a.roots, REPO], here / f"brain-{n}.log", a.hours)
                try:
                    result = json.loads(verdict.read_text(encoding="utf8"))
                    faults = [] if isinstance(result["passed"], bool) and result["message"].strip() else ["bad verdict"]
                except (OSError, ValueError, KeyError, AttributeError) as e:
                    faults = [f"The verdict file is missing or invalid: {e!r}"]
                faults += problems(old, a.project, serials)
                if not faults:
                    break
                verdict.unlink(missing_ok=True)
                prompt += "\nYour last answer was refused. Correct this and write the verdict again:\n" + "\n".join(faults)
            else:
                raise SystemExit(f"{slug}: the skill update was refused three times. Nothing was published.\n" + "\n".join(faults))
            if a.pool:
                devices.give(a.pool, slug)

            def merge(patch):
                saved = here / f"lesson-{n}.patch"
                saved.write_text(patch, encoding="utf8")
                ask = (f"Read {SKILL}/references/learning.md, 'Teaching the skill'. Another loop changed the skill at the "
                       f"same time, so your lesson in {saved} no longer fits. Put its meaning into the skill as it is now, "
                       "without losing or repeating what is there, and its row into LEARNINGS.md. Edit nothing else.")
                for _ in range(3):
                    run(a.brain, ask, a.project, [*a.roots, REPO], here / f"merge-{n}.log", a.hours)
                    wrong = problems(old, a.project, serials)
                    if not wrong:
                        return
                    ask += "\nCorrect this: " + "; ".join(wrong)
                raise SystemExit(f"{slug}: the lesson in {saved} could not be merged.")

            publish(result["message"].strip().splitlines()[0], a.push, merge)
            done.touch()
        result = json.loads(verdict.read_text(encoding="utf8"))
        print(f"  {'passed' if result['passed'] else 'not yet'}: {result.get('summary', '')}", flush=True)
        if result["passed"]:
            shutil.rmtree(before, ignore_errors=True)
            return True
    return False


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--project", type=Path, required=True)
    p.add_argument("--link", required=True, help="Play Store link")
    p.add_argument("--features", type=Path, required=True, help='JSON list of {"id", "name", "notes"}')
    p.add_argument("--notes", default="", help="notes for every feature")
    p.add_argument("--device", default="", help="serial of a device only this loop uses")
    p.add_argument("--pool", type=Path, help="folder through which several loops share devices, see devices.py")
    p.add_argument("--brain", required=True, metavar="TOOL:MODEL:EFFORT")
    p.add_argument("--worker", required=True, metavar="TOOL:MODEL:EFFORT")
    p.add_argument("--rounds", type=int, default=4, help="most rounds for one feature")
    p.add_argument("--hours", type=float, default=4, help="time limit of one agent run")
    p.add_argument("--writable", type=Path, action="append", default=[], help="another folder the agents may write to")
    p.add_argument("--push", action="store_true", help="push the skill after every round")
    a = p.parse_args()
    a.project = a.project.resolve()
    if bool(a.device) == bool(a.pool):
        p.error("Give either --device or --pool.")
    if git("status", "--porcelain"):
        raise SystemExit(f"Commit or discard the open changes in {REPO} first.")
    a.roots = [*tool_roots(), *(p.resolve() for p in a.writable)]
    if a.pool:
        a.pool = a.pool.resolve()
        a.pool.mkdir(parents=True, exist_ok=True)
        a.roots.append(a.pool)
    else:
        os.environ["ANDROID_SERIAL"] = a.device
    base = a.project / ".feature-clone"
    base.mkdir(exist_ok=True)
    (base / ".gitignore").write_text("*\n")
    home = base / "loop"
    results = {}
    for feature in json.loads(a.features.read_text(encoding="utf8")):
        results[feature["name"]] = clone(a, feature, home)
    print("\n".join(f"{'PASSED' if ok else 'OPEN'}  {name}" for name, ok in results.items()))


if __name__ == "__main__":
    sys.exit(main())
