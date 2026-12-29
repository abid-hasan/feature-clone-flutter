# Reading our app

The goal is that the new feature fits without the user having to correct its structure or look. Read the code and look at the running app. Neither is enough alone.

## Rules

Read `AGENTS.md`, `CLAUDE.md`, `CONTRIBUTING.md`, `README.md`, `.cursor/rules`, `analysis_options.yaml` and any docs they point to, in the project and in its parent folders. Copy every rule that affects a new feature into `host.md`, such as notifications, analytics, localisation, commits and tests.

## Structure

Pick a **reference feature**: the existing one closest to the feature being added, and recently worked on if the project mixes old and new patterns. Follow it from the button that opens it down to its data. Write down each file and its job:

- folders, layers, file and class naming
- base classes, state management and where the package behind it may be imported
- dependency injection and registration
- routes, arguments, back handling
- data: local JSON, database, API, cache, models, mapping
- error, loading and empty states
- localisation files, languages, how text is generated and looked up
- audio, analytics, storage, permissions and remote config, if used
- code generation commands

The project's written rules and its reference feature may disagree. Follow the written rule and log it.

## Look

From the code: theme, colours, text styles, spacing, corner shapes, shadows, durations, icon set, fonts, shared widgets (name, path, when it is used), and how layouts adapt to tablets and rotation.

From the running app: build and run it on the emulator, then save screenshots of the home screen, the screen where the new feature will be opened from, and the reference feature with its main states. Add dark theme and a second language if they exist. Look at them and write a few lines on what the code does not say: how full the screens are, how pictures are drawn, how headers and buttons look, how much motion there is, and the tone of the text.

If the app needs a login or a key you do not have, use what opens without it and say so.

If the design in the running app and an old design document differ, the running app is right.

## host.md

Keep it to what the build needs: rules, reference feature with its file list, theme values with their code names, shared widgets, commands, and the screenshot paths.
