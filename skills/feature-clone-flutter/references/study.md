# Studying the features

Read [device.md](device.md), [explore.md](explore.md) and [report.md](report.md) for the tool. Its safety limits apply. This page changes the scope: explore.md is written for surveying a whole app, while here only the requested features matter, in full detail.

Use `--out <work folder>/research` and one `--slug` for the feature. Take the package ID from the `id=` part of the Play link.

## Find them

`start --package ID --agent claude|codex` with the tool you are running in. The tool first tries to read the app's public claims with a separate CLI call. If a sandbox blocks that, carry on: the installed app is the source that counts. Go through onboarding, then look for the entry of each requested feature. Users name features loosely, so match by meaning and write down the app's own name for it. If a name fits two features, study both and take the closer one. If nothing matches, look through every top-level section before you call it missing.

Do not survey unrelated sections or try to raise the coverage total. Finish such a pass with `finish --partial --reason 'Only the requested features were studied'`. An optional checklist item outside the scope can be excused.

## Study them completely

Extend with `start --deep '<feature>' --minutes N --steps N`, with a budget that fits its size, and again if something is still missing. For each feature record:

- **All items.** Scroll to the end and note name, order and group. Sampling a predictable list checks its order only. When each item teaches a different sequence, record each one. Match the visible selection and content to each record and check for duplicate or shifted screenshots.
- **All states.** First entry, default, selected, correct, wrong, finished, empty, locked, popups, and where back goes from each. Follow ordered actions until the whole item finishes. A reward can mark just one step. Tie each step to an observed transition, leave unseen steps unknown and derive totals and differences from the verified record.
- **Rules.** What counts as correct, how it advances, what repeats, what is saved after `restart`, any limits, timers and scoring.
- **Input.** Tap, hold, drag, trace, type, shake. Note sizes and tolerance roughly.
- **Motion.** `clip` for animations that carry meaning.
- **Sound.** Note what starts playback. For a sequence, select a middle item, play, pause and play again. Record where it starts, resumes and ends using visible cues. Audio is unchecked unless someone heard it.
- **Options.** Settings that change this feature.

When a teaching source takes priority, record its steps independently of the app and implementation. For each step note the start, first movement, turns, end and any required pause or lift. A numbered arrow may mark a turn within one movement. Verify that each cited example shows the action, direction and order. Record which source settled a conflict and why. Derive differences from these observations, including steps with matching counts but different movements.

`type` in the tool accepts only profile and maths-gate values. If the feature itself needs text, such as a search box, send harmless sample text with `adb -s SERIAL shell input text` and run `screen` again.

## When it will not run

If the app will not install, start or show the feature on the emulator, note the exact reason. Then use the Play listing, the developer's site and public videos or reviews, mark everything from there as unobserved, and build from that if it is enough to define the behaviour. If it is not, report that feature as blocked. Never download an APK from a third-party site.

Keep the app installed until the comparison in step 7 is over.
