# Task map

A playful task planner: goals are soft shapes, tasks are balls with physics. One page without frameworks, `src/index.html`. `python3 build.py` makes `dist/`: the site and the single file. `android/` is a thin WebView around the same page. A push to `main` builds the site, the APK and a release.

## Decisions to keep

These came from using the app. Do not undo them while changing something else.

- **Physics is bouncy, a little calmer than the first version, never jerky.** Shapes rotate, and their contents move when the shape moves.
- **Walls hold.** A ball inside a shape moves up to the edge, then the shape follows. Leaving, entering and combining happen only after a deliberate hold with a filling ring.
- **Group names are always visible,** along the rim. Task names are visible wherever they fit.
- **No ceiling** at the top of the field.
- **Top-level shapes have different colors.** A shape taken out of another one gets its own color.
- **Yellow means only "today".** Do not use it for tasks in any other sense.
- **The person writes tasks in their own order.** Never sort or rename for them.
- **Never lose data.** Practice in the tour is not saved; an existing map is put aside and comes back.
- **The look is flat, bold and toy-like.** No generic cards, gradients or shadows.
- Everything in the repository is in English. The interface is in English, Russian and Kazakh: every new string needs all three in `DICT`.

## Things that have broken before

- Two functions with the same name in one script: the later one silently wins. `build.py` now refuses such a build.
- After a touch the browser sends a click to whatever is under the finger by then, so a card that has just appeared was pressed by the same tap. The canvas cancels `touchend` for this reason.
- Sync merges by the time stamp `u` on every task and by deletion marks in `gone`. Change tasks only through `commit()`, otherwise other devices will not see it.
- Chromium sometimes gives a reloaded `file://` page an empty localStorage. A second copy of the map lives in IndexedDB (`spare`), and both are merged at start. Keep them in step through `keepLocal()`.

## Tests

`tests/` drives the built page in Chromium with real mouse and touch input. Needs `pip install playwright` and, for sync, `npm i ws jsqr`.

```
python3 tests/gestures.py   # tapping, combining, pulling out
python3 tests/tour.py       # the whole tour, then replay over an existing map
python3 tests/sync.py       # two devices, offline edits, QR code, large maps
```

Not covered: a real phone, the Android app itself.
