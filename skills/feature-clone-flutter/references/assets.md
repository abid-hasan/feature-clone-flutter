# Assets

Reuse what the project already has before making anything. New assets must look like they belong to the same set: same outline, shading, angle, background, margins, size and file format.

## Sources

1. **Generate**, when the project's style is particular. Use whatever tool is available: Codex image generation, an image connector, or drawing it as SVG or with Flutter's painter for simple shapes. Write one style prompt from the existing pictures and reuse it for the whole set.
2. **Free licensed**: Openverse and Wikimedia Commons (read the licence of each file), Pixabay, OpenMoji, Twemoji, Google Fonts, Material Symbols or Lucide. For sounds, Freesound with a CC0 filter.
3. **Any other web image**, only as a placeholder when the first two fail. Mark it `replace-before-release`.

Never from the studied app, its screenshots or its store page.

When a real recording is required, read the uploader's description and licence for each file. Trace edits to the original recording. Check what actually made the sound. A matching title, tag or classifier result can also describe an imitation. If the source is unclear or simulated, find a verified recording or follow the user's rule for missing material.

For speech, use the project's existing voice system. If it plays files and falls back to text to speech, follow its naming and list the lines that need recording. Do not put generated speech in as final audio.

Arabic, Qur'an, hadith, duas, religious rhymes and translations: take the text from a reliable source, record the source, and list it for a human check. Never write or complete such text from memory.

## Handling

- Download into an empty folder inside the work folder. Check the type (`file`, `magick identify`) before copying into the project.
- Check every picture on a contact sheet. Zoom in on doubtful joins to spot detached or fused parts. For details that teach a fact, zoom in on the full image and compare it with the in-app crops. Count the parts and check how they connect in each view. Replace art with faulty joins, factual errors, watermarks, poor cropping or a mismatched style.
- Follow the project's folders, names, sizes, density variants and format. Register them in `pubspec.yaml` the way it already does. Keep file sizes close to those of similar assets.

## Record

One row per new file in `assets.csv`: `file,item,source,license,status`. Status is `ok` (the licence allows release, with any credit noted), `generated`, or `replace-before-release`. An unknown licence means `replace-before-release`. Keep the project's asset or credit list in its own format. Before appending, check the rows against its header, open each source link and match it to the file. In an append-only list, give replacements new filenames and append only new rows. Leave existing rows untouched.
