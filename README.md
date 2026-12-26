# Task map

A task planner you can play with. Goals are big soft shapes, tasks are balls inside them, and everything has real physics: throw it, stack it, shake it. Hold a ball until it pops and the task is done.

![Task map](docs/screenshot.png)

![The first step of the tour](docs/tour.png)

## Get it

| Where | How |
| --- | --- |
| Any browser | Open **https://musrepovdastan-lab.github.io/task-map/** |
| Android | Download [task-map.apk](../../releases/latest/download/task-map.apk) and open it. Android will ask to allow installing from this source |
| iPhone | Open the site in Safari, then Share → Add to Home Screen |
| Computer, one file | Download [task-map.html](../../releases/latest/download/task-map.html) and double-click it |

All of them work offline. The interface is in English, Russian and Kazakh.

## How it works

The first launch is a short tour: a finger shows a gesture, you repeat it, and then you write your own first goal. To see it again: Settings → **Replay the tour**. The rest in short:

- Write tasks in the tree in your own order. Enter adds the next task, Tab moves it inside the previous one, which becomes a shape.
- Tap a shape to open it. Hold a ball until it pops to finish the task.
- Drag a ball to the edge of its shape and hold: the wall opens and the ball can leave. A ball held on top of another ball makes a group.
- Yellow means today.
- The wall between the tree and the map can be dragged all the way to either side.

## Sync between devices

1. On the first device open Settings and press **Turn on sync**. A QR code appears.
2. Scan it with the phone camera and press **Connect**.

The Android app and the iPhone home screen app keep their tasks apart from the browser, so link them from inside: Settings → **Scan code**.

There is no account and no server of our own. Tasks are encrypted on the device (AES-256-GCM, the key is only in the QR code) and pass through several public [Nostr](https://nostr.com) relays. A relay sees that some encrypted data was stored, when, how much and from which IP address, but not the tasks. Things to know:

- Anyone who has the code can read and change the tasks. There is no way to revoke it; to start over, turn sync off on every device and turn it on again for a new code.
- Public relays do not promise to keep data forever. Every device keeps its own full copy, and **Settings → Download file** makes a backup.
- If two devices change the same task while offline, the later change wins. Different tasks are merged.

## Updates

The site and the Android app update themselves: a new version is picked up when you come back to it after a break, or by the button that appears at the bottom. The single file tells when there is a newer one to download. Tasks stay in place. Settings show the version and a button to check by hand.

## Build

```
python3 build.py                                  # dist/: the site and task-map.html
cd android && gradle assembleRelease              # the APK, needs JDK 17 and the Android SDK
```

Everything is in one page, `src/index.html`, without frameworks. `src/vendor.js` is a bundle of the libraries used by sync, `src/vendor-entry.mjs` says how to rebuild it. Every push to `main` builds the site, the APK and a release through GitHub Actions.

The APK is signed with `android/app/sideload.keystore`, which is public: it lets updates install over each other, but does not prove who built the app. Download it only from this repository. To use a private key, add the secrets `KEYSTORE_B64`, `KEYSTORE_PASSWORD` and `KEYSTORE_ALIAS`.

## License

[Apache 2.0](LICENSE). Third-party parts are listed in [THIRD_PARTY.md](THIRD_PARTY.md); all license texts are also inside the page itself.
