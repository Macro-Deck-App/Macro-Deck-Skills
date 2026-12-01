# Store screenshots

Store screenshots are part of the listing and are reviewed like the code (Creator Guidelines,
"Screenshots and Visual Presentation"). Re-read that section before you start: the rules there win
over anything here. This file describes how to produce screenshots that pass it and look like the
established Store style.

## What a good set looks like

- **Format:** PNG, exactly **1920x1080**, 3 to 5 images, file names prefixed with the order
  (`01-...png`). Check the size of every file before handing it over.
- **Style:** one slide per message. A dark slate background (vertical gradient `#343740` to
  `#1e2026` with a soft lighter glow low in the middle), a centered headline (system font, about
  68 px, semibold, white), a one-line subline (about 29 px, `#9a9ea8`) that says what the user gets,
  and below it one to three **real** UI crops with rounded corners and a soft drop shadow. Example of
  the style: the Todo List plugin listing at
  <https://macro-deck.app/de/store/com.suchbyte.todo-list-plugin>.
- **Content:** real captures of the published version only. No mockups, no generated or retouched
  UI, no invented values, no features the version does not have. The headline and subline may be
  written for the listing, but must describe the plugin truthfully.
- **Language:** English headlines, unless the user asks otherwise.
- **Different aspects, not variations:** every slide shows something new. Typical order:
  1. **Hero:** the plugin in use on the deck, in a scene (see below).
  2. **States:** the same widget or button in its meaningful states side by side (for example
     charging and unplugged, playing and paused, online and offline), each with a short caption.
  3. **Variables:** the integration's variables in Macro Deck's variables view, filtered to the
     plugin, with live values.
  4. **Actions or configuration:** the action editor with the plugin's actions, or the config flow,
     or, for a plugin with nothing to configure, the integration overview showing "Running cleanly"
     and "No configuration options".
- **Readable:** UI crops are shown at 1x to at most 1.5x of their captured size. Crop tightly to the
  meaningful part instead of scaling a whole window down until the text is unreadable. No desktop,
  no other apps, no debug output, no large empty areas, no personal data (names, mail addresses,
  tokens, unrelated devices or folders).

## What to show, by capability

| The plugin has | Show |
| --- | --- |
| Widgets | Each widget kind in at least two sizes, and its meaningful states |
| Built-in Macro Deck widgets it feeds (Battery, Gauges, Music Player, Weather, ...) | Those widgets bound to the plugin's data, in several sizes and styles |
| Variables | The variables view filtered to the plugin, plus at least one button or gauge that uses a variable in its label or value |
| Actions | A button on the deck that uses an action, and the action editor listing the actions |
| Config flow | The setup step(s), with placeholder or test data only |
| Events | An automation that reacts to the plugin's event |
| Nothing visible on its own | The integration overview, the capability it provides, and how it appears elsewhere in Macro Deck |

## Build a scene in Macro Deck

Screenshots of an empty deck with one lone tile look unfinished. Build a small scene first:

1. Ask the user before changing their Macro Deck. Work in a dedicated folder (for example a folder
   named after the plugin); never rearrange or delete the user's existing buttons.
2. Run the plugin against the real Macro Deck (`macrodeck-plugin run --project <source>`, pairing
   approved by the user) so every value is live.
3. Fill a compact block of the grid, for example two rows by four columns, with:
   - the plugin's widget(s) in different sizes (a 2x2 hero next to 1x1 tiles),
   - different styles of the same widget where it offers them (ring and bar, compact and detailed),
   - an Action Button whose label is a template using the plugin's variables
     (`{{ vars.<variable_name> }}`, inserted through the label's template builder), and a Gauges
     widget bound to a numeric variable, when the plugin has variables,
   - only devices, data and names that belong to this plugin. Restrict "all devices" style widgets
     to the plugin's own devices.
4. Avoid empty cells inside the block you crop. Leave the rest of the grid empty; it is cropped
   away.
5. For state slides, produce the real state (plug the device in, start playback, toggle the
   setting) and capture each state. Ask the user when a state needs a physical action.

## Capture

- Use the desktop app, maximized on a display, so widgets are as large as possible. A Retina display
  gives the sharpest result; on a 1x display keep the upscale at or below 1.5x.
- Capture the window losslessly, not with a scaled tool screenshot. On macOS
  `screencapture -x -o -l <windowId> raw/<name>.png` (the window id from the computer-use window list
  or `app_list_windows`); on Windows use the Snipping Tool in window mode and save as PNG. The window
  must be visible; a web view does not repaint while hidden.
- Capture every view you need in one session with the same window size, so crops line up across
  slides: the deck scene per state, the variables view filtered to the plugin, the integration
  overview, the action editor or config flow.
- Overlay a coordinate grid on each raw capture (a few lines of Pillow) to read off exact crop
  rectangles instead of guessing.

## Compose

`$SKILL_DIR/scripts/compose-store-screenshots.py <spec.json> <output-dir>` renders the slides in the
style above with headless Chrome, Chromium or Edge, and refuses any result that is not 1920x1080.
Paths in the spec are relative to the spec file. Example:

```json
[
  {"name": "01-on-the-deck",
   "title": "Your G HUB batteries on the deck",
   "subtitle": "Headsets, mice and keyboards in Macro Deck's Battery widget. Ring, bar or gauge, any size.",
   "panels": [{"image": "raw/deck.png", "crop": [250, 215, 1205, 685], "width": 1340}]},
  {"name": "02-states",
   "title": "Charging or not, at a glance",
   "subtitle": "Level and charge state update within seconds.",
   "panels": [
     {"image": "raw/deck-unplugged.png", "crop": [740, 220, 1200, 680], "width": 560, "caption": "Unplugged"},
     {"image": "raw/deck-charging.png", "crop": [740, 220, 1200, 680], "width": 560, "caption": "Charging"}]},
  {"name": "03-variables", "title": "Every value as a variable", "subtitle": "...",
   "layout": "column", "gap": 40,
   "panels": [{"image": "raw/variables.png", "crop": [515, 70, 1880, 610], "width": 1365}]}
]
```

`layout` is `row` (default) or `column`; `width` is the displayed width in pixels and is capped at
1.5x the crop. The script uses the `system-ui` font, which is SF Pro on macOS and Segoe UI on
Windows.

## Check before handing over

Open every PNG and check it as a reviewer would:

- 1920x1080, nothing cut off, headline and subline on one line each.
- Text in the UI crops readable at 100 %, no blur from heavy upscaling.
- Every value is real and consistent across slides (same device, plausible levels).
- No private data, other plugins' devices, desktop or debug content.
- Each slide shows a different aspect.
- The set matches the current version; regenerate after UI changes.

## AI declaration

Store screenshots are listing metadata, not package assets, and real captures framed with a fixed
template are not AI-generated imagery. They do not by themselves change the manifest's `ai` flags
(see [manifests.md](manifests.md#ai-statement)). Never use image generation to create or alter the
UI shown in a screenshot. If the user decides otherwise for the declaration, follow the user.

## Hand-over

Save the final PNGs where the user asks (for example the Desktop), not in the repository unless the
user wants them versioned. Tell the user which scene you created in Macro Deck so they can keep or
remove it. Uploading the screenshots to the listing is the user's step.
