# The learning loop

Two models work on each feature. The **worker** builds it with this skill. The **brain** checks whether the clone is right, and improves the skill when it is not. The worker then tries again with the improved skill. This repeats until the feature passes or the round limit is reached, and the next feature starts with everything learned so far.

```sh
python3 scripts/learn.py --project PATH --link 'PLAY LINK' --features features.json \
  --device emulator-5554 --brain codex:MODEL:high --worker codex:MODEL:high --push
```

`features.json` is a list such as `[{"id": "colouring", "name": "Colour a picture", "notes": "all ages"}]`. Models can be mixed: `codex:MODEL:EFFORT` or `claude:MODEL:EFFORT`. Every round is one commit in the skill's repository, pushed with `--push`. Without write access leave `--push` out, or use a fork. Progress is in `<project>/.feature-clone/loop/`. Running the same command again continues where it stopped. The app itself is never committed.

It runs from a git clone installed with `--link`, since a copied skill has no repository to commit to. To run several loops at once, give each its own clone of the skill and its own git worktree of the project, and the same `--pool FOLDER` instead of `--device`. `scripts/devices.py` then lends each attached device to one agent at a time and lets one build run at a time. Phones are used only when `FOLDER/pool.json` contains `{"phones": true}`, which needs the owner's permission.

## The review

You are the brain. The worker's report is a claim, not proof.

1. **Compare the project** with the copy from before the feature (`diff -r`, ignoring build folders). Read the change against the project's rules and patterns.
2. **Use both apps.** Open the original and do the feature yourself. Then do the same in ours: every step, state, item, limit and way back. Look at your own screenshots, not only the worker's. Look closely at pictures, letters, spelling and facts.
3. **Check the notes**: category, age groups, languages, and anything the user asked for. They win over the original.
4. **Check the look** beside our own existing screens.
5. Run `flutter analyze` and a build.

Test a sample, as in step 7 of the skill. Do not repeat what the worker's evidence already shows well; look for what it does not show.

It **passes** when a user would find nothing missing or wrong, the app's look and architecture are kept, and older screens still work. Do not fail it for taste, or for deliberate differences recorded in the spec with a good reason. Things nobody could observe, or that need a human ear or a scholar, are reported and do not fail it.

Do not change the project. Restore any device setting you changed.

Write two files at the paths you were given:

- the **review**, for the worker: each fault with where it is, what is wrong, what is right, and how to see it. In later rounds, first check the old faults.
- the **verdict**: `{"passed": false, "summary": "one line", "message": "commit message"}`. The message says in one plain line what the skill learned or that the feature passed. Name no tool, model, person or private project.

## Teaching the skill

Ask of each fault: which instruction was missing, unclear, or easy to skip? Change that instruction, so the next feature and the next project avoid the same fault.

- Fix the rule where it belongs. Rewrite or shorten what is there before adding a line. Never append a list of past mistakes to the skill.
- Write the general rule, not this feature's answer. "Compare the last item of every list" teaches. "Add December" does not: that belongs in the review.
- A one-off slip that a clear rule already covers needs no edit. If the same slip returns, make the rule harder to miss, or turn it into a check in step 7.
- Remove a rule that caused the fault or that nothing has needed.
- A fault in the device tool is fixed in `scripts/`.
- Never change the Limits section, and never weaken a rule to make a feature pass.
- Keep `SKILL.md` under 130 lines.
- The repository may be public. No project names, paths, account names, serials, or text and pictures of the studied app.

Then add one row on top of the table in `LEARNINGS.md` at the root of the repository, for every round: date, kind of feature, round, result, and what changed in the skill, or `no change`. Edit only the skill folder and that file. Leave committing to the loop.
