# Task map

A playful task planner: goals are soft shapes, tasks are balls with physics. One page without frameworks, `src/index.html`. `python3 build.py` makes `dist/`: the site and the single file. `android/` is a thin WebView around the same page. A push to `main` builds the site, the APK and a release.

## Decisions to keep

These came from using the app. Do not undo them while changing something else.

- **Physics is bouncy, a little calmer than the first version, never jerky.** Shapes rotate, and their contents move when the shape moves.
- **Walls hold.** A ball inside a shape moves up to the edge, then the shape follows. Leaving, entering and combining happen only after a deliberate hold with a filling ring.
- **Shapes have weight without losing bounce.** They touch the floor with their real corners and fall over until they stand on two. A shape being pulled follows with a limited force. If something looks weightless, look at contacts and forces first, not at gravity or bounce.
- **The size slider changes the shapes, not the camera.** The floor and the walls are always the edges of the screen, and the slider's track ends exactly at the largest size that fits this map (`zMax`, `limit`), so the knob always reaches the end. When the walls close in, whoever is squeezed pops up over the neighbours, the lightest first (`unjam`); nobody may stay inside anybody else. Inside an open shape it is a magnifying glass.
- **Lifting is even.** A shape pulled by a ball inside starts at once and its speed grows with the distance to the finger. No dead zone, no sudden take-off.
- **Balls feel each other.** Slow push: resistance, then the ball goes in. Fast one: the other ball is knocked away. Balls themselves are not jelly, only shapes are, slightly.
- **Collisions sound like a small wooden toy.** Every ball has a note of its own, shapes give a soft low thump, louder with speed (`knock`, `strike`). At most a few at once, silence at rest. On by default, with a switch in Settings and a volume from 0 to 200 for every kind of sound (`LOUD` holds the defaults, chosen by ear: change them only when asked).
- **A held ball really grows** (`b.hold` changes the radius that the physics uses) and pushes its neighbours aside. It ends with one short low pop (`cheer`), a recording chosen by ear after synthesised ones sounded artificial. Offer recordings to choose from rather than inventing another one.
- **Group names are always visible,** along the rim. Task names are visible wherever they fit.
- **No ceiling** at the top of the field.
- **Top-level shapes have different colors.** A shape taken out of another one gets its own color.
- **Yellow means only "today".** Do not use it for tasks in any other sense.
- **The person writes tasks in their own order.** Never sort or rename for them.
- **Never lose data.** Practice in the tour is not saved; an existing map is put aside and comes back.
- **The look is flat, bold and toy-like.** No generic cards, gradients or shadows.
- Everything in the repository is in English. The interface is in English, Russian and Kazakh: every new string needs all three in `DICT`.

## Updates

`BUILD_NUMBER` (the run number of the workflow) goes into the page and into `version.json`. The site opens the newest page anyway; an open page, the Android app and the single file compare their number with `version.json`. The Android shell downloads the page, checks its hash and keeps it while it is newer than the APK; a page that fails to start twice is dropped. If the page needs something new from the shell, raise `NATIVE` in `MainActivity.java` and `MIN_NATIVE` in `build.py`: older apps will then ask to download the APK.

Never change storage keys (`task-map-*`), the address `https://taskmap.local/`, the application id or the signing key: the tasks live under them.

## Safety

- No keys, passwords or personal data in the repository. `sideload.keystore` is public on purpose.
- `build.py` adds a content policy with the hashes of our two scripts: no inline handlers (`onclick="…"`), no scripts or addresses from elsewhere. A new address must be added in `guard()`.
- Text that people write, load or receive goes into the page through `esc()` or `textContent`; everything from a file or from sync passes `clean()` and `okId()`.
- The license texts of fonts and libraries are put into the page by `build.py`. A new library means a new entry in `THIRD_PARTY.md`.
- Actions are pinned to commits, not to tags.

## Things that have broken before

- Two functions with the same name in one script: the later one silently wins. `build.py` now refuses such a build.
- After a touch the browser sends a click to whatever is under the finger by then, so a card that has just appeared was pressed by the same tap. The canvas cancels `touchend` for this reason.
- Shapes wedged between others rocked for a long time. The first cure also made landings stiff, and the soft bounce matters more than perfect rest. So nothing changes for the first 0.7 s: only rocking that goes on on one spot fades (`calmDown`), then the shape sleeps (`nap`) until it is pushed, pulled or loses support. `tests/calm.py` counts the swings, `tests/gestures.py` guards the bounce.
- Sync merges by the time stamp `u` on every task and by deletion marks in `gone`. Change tasks only through `commit()`, otherwise other devices will not see it.
- Chromium sometimes gives a reloaded `file://` page an empty localStorage. A second copy of the map lives in IndexedDB (`spare`), and both are merged at start. Keep them in step through `keepLocal()`.

## Tests

`tests/` drives the built page in Chromium with real mouse and touch input. Needs `pip install playwright` and, for sync, `npm i ws jsqr`.

```
python3 tests/gestures.py   # tapping, combining, pulling out
python3 tests/calm.py       # a crowded map comes to rest
python3 tests/size.py       # the size slider: shapes grow, walls stay, nothing gets stuck
python3 tests/sound.py      # collisions sound, not all at once (add a folder to get wav files)
python3 tests/tour.py       # the whole tour, then replay over an existing map
python3 tests/update.py     # from one version to the next, tasks in place
python3 tests/safe.py       # hostile text, content policy, license texts
python3 tests/sync.py       # two devices, offline edits, QR code, large maps
```

Not covered: a real phone, the Android app itself.
