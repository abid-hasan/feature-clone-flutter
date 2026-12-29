# Feature Clone for Flutter

A skill for Claude Code and Codex. Give it a Play Store link and the names of the features you want. The agent studies those features on an Android emulator, reads how your Flutter app looks and is built today, and then builds the features inside your project. It works to the end without stopping for approval.

The behaviour comes from the other app. The look, architecture and conventions come from yours. The skill never takes images, audio, text files or code from the other app.

## Use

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

Your look is read again on every run, so a redesign needs no change to the skill. Notes and screenshots go to `.feature-clone/` in the project, which ignores itself in git. The skill does not commit.

## Learning loop

For several features, or to make the skill better while it works, use two models:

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
