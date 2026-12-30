# Feature Clone for Flutter

A Claude Code and Codex skill for adding features to an existing Flutter project. Start with a Feature Scout report, a Notion tracker or a Play Store link.

The behaviour comes from the other app. The look, architecture and conventions come from yours. The skill never takes images, audio, text files or code from the other app.

## Implement features from Notion

Open your Flutter project in the lead session. In Codex, choose **Astra High** if available and paste this prompt with your tracker link.

```text
$feature-clone-flutter <Notion tracker URL>
প্রথম ৪টি Todo ফিচার বানাও। একসাথে ২টি আলাদা Sol High সেশন চালাও।
প্রতি ফিচারে আলাদা ওয়ার্কট্রি নাও। তুমি রিভিউ করে চেকলিস্ট দেখাও।
```

In Claude Code use `/feature-clone-flutter` and specify the worker model available there. For a rehearsal add “শুধু প্ল্যান দেখাও, কাজ শুরু করো না।” You can also give exact row links or a local Feature Scout brief. A connected Notion account is needed only for live tracker access.

The lead checks existing code, assigns one feature per worker and queues overlapping edits. Each available device serves one session at a time. The lead reviews code and screenshots before reporting results. The host must support the requested sessions and models. The skill cannot switch the current chat's model.

### How features are delivered

After review, the lead opens **one pull request per feature** from its own branch when authorized. The lead follows your instructions and applicable AGENTS.md or CLAUDE.md. If permission is missing, the changes stay in their worktrees. Your local main stays untouched. Merging requires explicit authorization.

The tracker stays read-only unless you request updates. Add “Notion আপডেট করো।” to sync progress, target screenshots and the verified PR link to each matching row. An open PR stays in review until merged unless your project defines another completion rule.

To resume, give the same run folder and ask the lead to continue. See the [queue and review guide](skills/feature-clone-flutter/references/tracker.md).

## Implement directly from a Play Store link

Open your Flutter project and write, in Claude Code:

```text
/feature-clone-flutter https://play.google.com/store/apps/details?id=com.example.app
Features: letter tracing, colouring
Notes: only for ages 5–6, no scores
```

In Codex start with `$feature-clone-flutter` instead. Notes are optional. Ordinary language works too.

### বাংলায়

নিজের Flutter প্রজেক্ট খুলে প্লে স্টোর লিংক আর ফিচারের নাম দিন। চাইলে বাড়তি কথাও লিখতে পারেন।

```text
/feature-clone-flutter <প্লে স্টোর লিংক>
ফিচার: বর্ণ লেখা, ছবি রং করা
নোট: শুধু ৫–৬ বছরের জন্য
```

এজেন্ট মাঝখানে থামবে না। শেষে জানাবে কী হয়েছে, কী বাকি, আর কোন ছবি বা লেখা রিলিজের আগে দেখতে হবে।

## What happens

1. Records the state of your project and picks an emulator
2. Reads your rules, theme, shared widgets and closest existing feature, and takes screenshots of the running app
3. Studies the requested features: every item, state and rule
4. Writes a short spec and collects or generates assets in your app's style
5. Builds the features following your existing feature's pattern
6. Compares the result with the original and with your own screens, then fixes what is off
7. Reports what is done, what differs and what nobody checked

Your look is read again on every run, so a redesign needs no change to the skill. Notes and screenshots go to `.feature-clone/` in the project, which ignores itself in git. Git actions follow your permissions.

## Learning loop

For an explicit skill-improvement run with permission to commit to the skill repository, use two models:

1. A worker builds one feature with the skill.
2. A stronger model, the brain, compares the result with the original app and with yours.
3. If the clone is not right, the brain improves the skill's own instructions, and the worker tries again with them.
4. Every round is committed to the skill's repository and can be pushed. Then the next feature starts with the improved skill.

[LEARNINGS.md](LEARNINGS.md) shows what each round changed. [How to run it](skills/feature-clone-flutter/references/learning.md). The safety limits of the skill cannot be changed by the loop, and it refuses to publish text containing your user name, paths, device or project name.

## Install

You need macOS or Linux, Python 3.9+, Flutter, the Android SDK, and an emulator image with Google Play. Sign in to the Play Store on the emulator once, with English as its language. ImageMagick and ffmpeg are useful but optional.

```sh
git clone https://github.com/abid-hasan/feature-clone-flutter.git
cd feature-clone-flutter
python3 install.py --claude --codex --link
```

This installs it for all your projects, in `~/.claude/skills` and `~/.agents/skills`. With `--link`, a `git pull` updates it. Leave `--link` out to copy the files. `python3 install.py --uninstall` removes it. Restart the tool after installing.

To let it run unattended, start the tool with permissions that allow `adb`, `flutter`, network access and writing to the project. Codex's default sandbox blocks some of these.

## Good to know

- It uses an emulator even when a phone is connected. Name a phone in the request to use that phone.
- If the other app needs an account, it signs in with the first Google account on the device. It never types passwords, buys anything or gets around a paywall. Paid parts are reported as not observed.
- Assets marked `replace-before-release` have no confirmed licence. Religious text always needs a human check.
- You are responsible for the rights to what you publish. An original look and original assets do not settle trademark or patent questions.

The device tool in `scripts/` comes from [feature-scout](https://github.com/abid-hasan/feature-scout). MIT licence.
