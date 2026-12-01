# Device support: bringing hardware into Macro Deck

Read this when the plugin makes a piece of hardware or a custom client usable as a Macro Deck device:
a key deck with displays, a macro pad, a microcontroller panel, a network client. It condenses what
building a real key-deck plugin taught. The contracts change, so every type, member, capability
version and limit named here is a pointer to verify in `/features/devices/`, `/features/layouts/`,
the manifest reference and the SDK source, never the answer.

## The division of work

A device plugin is a transport. Macro Deck owns everything a user sees and decides:

| Macro Deck does | The plugin does |
| --- | --- |
| Persists devices, their ids, names and startup profiles | Discovers hardware and registers it under a stable id |
| Resolves profile, folder, layout and widgets into a surface | Declares the layout (geometry and what the hardware can show) |
| Draws every key into a finished picture when the layout asks for key images | Writes those pictures to the hardware unchanged |
| Turns press and release into short press, long press and double tap, and runs the flows | Reports raw presses and releases |
| Draws the pressed look of a key and sends it like any other picture | Nothing, it applies the picture it is sent |

Hold this line in the plan and in review:

- **The plugin does not draw.** For hardware with key displays, declare key images on the layout
  and forward the bytes. Do not add an image library to composite, scale, rotate, round or tint
  pictures. The layout states encoding, key size, rotation, mirroring and corner radius so the
  host delivers exactly what the hardware takes.
- **A missing look or behavior is a host capability, not plugin code.** When the hardware needs
  something the contract does not carry (another encoding, a pressed look, a gesture, a widget
  constraint), stop and tell the user it belongs in an SDK capability request to Macro Deck. Do
  not work around it by decoding and re-encoding delivered pictures or by reimplementing a
  renderer: every hardware plugin would draw it differently, and the result can never be held to
  the host's rendering fixtures.
- **Gestures stay in the host.** Send what the hardware reports. Only send whole short or long
  presses when the hardware itself already tells them apart.
- **Only surface-rendering hardware draws.** A device without displays, or one whose layout asks
  for no key images, renders from the surface (labels, colors, icon ids). That is the fallback
  path too when the host serves no key images.

## Capabilities to plan for

- A device provider on the integration, plus a layout provider when the device has fixed geometry.
  The manifest declares the matching capabilities and host permissions, and a permission for the
  hardware access itself (USB, serial, network) where the manifest vocabulary has one. Verify the
  names in the manifest schema.
- Sessions and key images each need a minimum capability version, negotiated per host. Pin the
  SDK to a release that has what the plugin needs, set the manifest's Macro Deck compatibility to
  match, and keep CLI version, SDK version and compatibility in step.
- Decide what happens on a host that is older than the plugin expects: a session without a key
  image format means the host sends no pictures. Detect it and surface an integration issue
  instead of leaving dark keys.

## Identity and presence

- The device id comes from something the hardware carries, normally its serial number. Never an
  enumeration index, a path or a handle: those change on replug and create a second device.
- Re-registering a known id is the same device. Unplugging means offline, not deleted. The plugin
  never has to clean up on shutdown, and it must not try to delete devices.
- Mask serial numbers in every log line, issue text and diagnostics output.
- Hardware comes and goes independently of the host session. Model the two as separate lifetimes
  joined by one small object per device: a device can attach before or after its session opens,
  and either side can drop and return alone. The host can open the session of a remembered device
  as soon as the plugin connects, before the hardware is plugged in, and does not open it again
  when the device registers later. Keep that session and attach the device to it when it appears.
- Serialize registration per device. A connect event and provider start-up can race and must not
  register the same device twice at once. A quick replug can leave an older connection live under
  the same id, and an id can come back as a different model, so replace the old bridge when the
  geometry no longer fits.

## Layouts

- One fixed layout per hardware model: rows, columns, key pixel size, and the key image format
  the model expects. Register only the layouts of models that are actually attached. Every
  registration is a host call and counts against the call budget.
- Declare the visual capabilities truthfully. They control what the editor offers and what the
  host draws: animated pictures, borders, background colors, labels, transparency, widget
  spacing, corner radius, folder views, screen savers. A key deck cannot show a folder view or a
  screen saver, so those are false.
- When every key is its own display or switch, limit widgets to one cell so a user cannot stretch
  a widget across the gap between two keys.
- If the physical keys have a fixed shape, set the corner radius in the key image format so the
  pictures match the hardware whatever the profile says, and declare the profile-driven corner
  radius capability false.

## Rendering path

- Subscribe to picture changes before fetching, then paint what is missing. The host pushes every
  key after a session opens and after a device comes back online. Wait a short moment and fetch
  only the cells that still show nothing, instead of fetching the whole grid on every open.
- Each picture carries a per-cell revision. Apply a picture only when its revision is greater
  than the last one applied for that cell, and decide and enqueue under one lock so a fetched and
  a pushed picture for the same key cannot swap places. Start revisions over for every session
  and every reattached device. Never persist a revision.
- Guard every apply with "is this still the current session and the current device".
- Give each device one writer that owns all output. Chunks of one picture go out back to back, a
  newer picture for a key replaces one not sent yet, and a picture the key already shows is not
  sent again (compare a hash). Respect the hardware's transfer rate.
- When a session closes, put the hardware into a defined idle state (its logo or blank keys) and
  forget what the keys show, so the next session repaints everything.
- Never fetch what the host pushes anyway. After the first paint rely on change events.

## Input path

- Read input on a dedicated thread or loop that never waits behind writes, so a press is not
  delayed by a picture transfer.
- Map a key to the widget of the current surface at that position and send the widget id with the
  surface revision. Send only interaction kinds the widget advertises.
- Remember which widget a key pressed, and send the release for that widget even if the surface
  changed in between: a press often rebuilds the surface, and the release still belongs to it.
  Send the release without a surface revision for the same reason.
- Send interactions through one ordered sender so a press always precedes its release, off the
  input thread.
- A refused release would leave the widget held on the host, so repeat it until taken. A press
  still refused after a moment is stale: drop it together with its release.
- A rejected interaction is normal (a raced surface push, a locked host). Nothing ran, the
  session stays open.

## Host call budget

The host limits how many calls a plugin makes in a burst and per second, shared by everything the
plugin calls. Start-up with several devices and the first paint of a large deck exceed a burst.

- Keep start-up and the per-press path frugal: no per-press lookups, no repeated registrations.
- Wrap calls that must not be lost (registration, interactions, missing-picture fetches) in one
  retry helper that repeats a call the host refused for its rate limit, with a short delay and a
  bound. Do not retry other failures blindly.
- Key image fetches can have a budget of their own. Read the current rules instead of assuming.

## Hardware access and dependencies

- Put the transport behind a small seam (a connection interface and a device source) and keep the
  third-party transport types inside one implementation. Tests replace the source with a fake, so
  the whole plugin runs without hardware.
- A transport library (HID, serial, Bluetooth) is a third-party dependency, usually with native
  parts. It goes through [dependency-security.md](dependency-security.md) and needs the user's
  approval like any other package, and it makes the plugin platform-sensitive: see
  [plugin-architecture.md](plugin-architecture.md#platforms).
- A missing native library or a blocked device node must not take the plugin down. Catch it at
  discovery, raise an integration issue that says what the user has to do, and keep running.
- Document per-platform prerequisites in the README: device permissions on Linux (a udev rule),
  drivers, and that the vendor's own software must be closed when it holds the device exclusively.
- Keep protocol code (report layouts, key index mapping, image chunking) as pure functions over
  byte spans, separate from I/O, so it is unit tested against captured reports.

## Untested hardware

One plugin usually covers a family of models, and the author owns one of them.

- Mark each model as verified on hardware or not, and only set the flag after someone confirmed
  it on a real device. Say in the README which models are verified.
- A user of an unverified model must be able to report a problem without tooling: a diagnostics
  action that writes a pasteable snapshot (model, firmware, counters, last errors, masked serial),
  an optional raw trace, and integration issues for unsupported or failing devices. Every such
  message names the repository's issue page.
- Log the first failure of a kind and count the rest. A device that refuses every picture or a
  keep-alive that fails twice a second floods a rate-limited log otherwise.

## Tests and validation

- Unit tests run against the SDK's fake device provider context and fake session plus the fake
  transport: registration and replug identity, session before device and device before session,
  first paint, stale revisions ignored, press and release pairing across a surface change, a
  refused release repeated, rate-limited calls retried, an unsupported host raising an issue,
  protocol encoding and parsing for every model family.
- The conformance suite covers the device provider contract. Run it as for any plugin.
- A stub host and unit tests do not prove that pictures reach a display or that a key reports a
  press. Hardware validation is its own level: with the user's consent, run the plugin against
  their local Macro Deck with the device attached and have them confirm pictures, orientation,
  presses, replug and host restart. If no device is available, say exactly which models and
  behaviors are unverified. Never report hardware behavior you could not observe.

## Review checklist

- No image library and no drawing code in the plugin.
- Device ids are hardware identities, serials are masked everywhere.
- Layouts are fixed per model, visual capabilities are truthful, only attached models registered.
- One writer per device, input never blocked by output, press before release, release never lost.
- Revision rules applied per cell, per session and per attach.
- Host calls bounded, retried only for rate limiting.
- Transport behind a seam, native failures surface as issues, per-platform prerequisites in the
  README, platforms declared match what was tested.
- Verified and unverified models are stated, diagnostics work without tooling.
- Anything the contract could not express was raised with the user as a host capability request.
