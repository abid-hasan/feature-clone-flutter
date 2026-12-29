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
    for attempt in range(12):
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


def problems(before, project, device):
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
    private = {str(Path.home()), getpass.getuser(), project.name, device, git("config", "user.email", check=False)}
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
Device: {device} only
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
Device: {device} only
Notes given to the worker: {notes}
Round: {n} of {rounds}. {earlier}
Write the review to {review} and the verdict to {verdict}.
"""


def publish(message, push):
    git("add", "-A")
    if git("diff", "--cached", "--name-only"):
        git("commit", "-q", "-m", message)
    if push:
        # Another loop may have pushed from its own clone of the skill.
        git("pull", "-q", "--rebase")
        git("push", "-q")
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
    fields = dict(skill=SKILL, link=a.link, feature=feature["name"], project=a.project, device=a.device, notes=notes,
                  work=work, before=before, rounds=a.rounds)
    for n in range(1, a.rounds + 1):
        verdict, review = here / f"verdict-{n}.json", here / f"review-{n}.md"
        done = here / f"round-{n}.done"
        if not done.exists():
            print(f"{slug}: round {n}", flush=True)
            built = here / f"built-{n}"
            if not built.exists():
                again = AGAIN.format(n=n, review=here / f"review-{n - 1}.md") if n > 1 else ""
                run(a.worker, WORKER.format(again=again, **fields), a.project, a.roots, here / f"worker-{n}.log", a.hours)
                if git("status", "--porcelain"):
                    raise SystemExit(f"The worker changed the skill in {REPO}. Look at it, then run again.")
                built.touch()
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
                faults += problems(old, a.project, a.device)
                if not faults:
                    break
                verdict.unlink(missing_ok=True)
                prompt += "\nYour last answer was refused. Correct this and write the verdict again:\n" + "\n".join(faults)
            else:
                raise SystemExit(f"{slug}: the skill update was refused three times. Nothing was published.\n" + "\n".join(faults))
            publish(result["message"].strip().splitlines()[0], a.push)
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
    p.add_argument("--device", required=True, help="emulator serial")
    p.add_argument("--brain", required=True, metavar="TOOL:MODEL:EFFORT")
    p.add_argument("--worker", required=True, metavar="TOOL:MODEL:EFFORT")
    p.add_argument("--rounds", type=int, default=4, help="most rounds for one feature")
    p.add_argument("--hours", type=float, default=4, help="time limit of one agent run")
    p.add_argument("--writable", type=Path, action="append", default=[], help="another folder the agents may write to")
    p.add_argument("--push", action="store_true", help="push the skill after every round")
    a = p.parse_args()
    a.project = a.project.resolve()
    if git("status", "--porcelain"):
        raise SystemExit(f"Commit or discard the open changes in {REPO} first.")
    a.roots = [*tool_roots(), *(p.resolve() for p in a.writable)]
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
