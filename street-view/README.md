# Street View Drive

GI drives through Google Street View in first person, anywhere Street View has been. It plays Google Maps itself, in gi-remote's own browser window: no Maps key, no page of our own.

## Run it

```bash
street-view/drive.sh                          # Whitehall, London, facing Parliament
street-view/drive.sh 40.7580 -73.9855 200     # Times Square, facing south
street-view/drive.sh 35.6595 139.7005 90 10   # Shibuya, facing east, 10 minutes
```

The arguments are latitude, longitude, heading in degrees (0 is north), and the minutes GI may play before it pauses itself (15 if you leave it out). GI runs as a gi-remote instance named `maps`, through [`gi-instance`](../gi-instance), so it plays beside any other gi-remote you have going. Needs Node 22 or newer.

## Steering

```bash
./gi-instance maps prompt "Walk forward"
./gi-instance maps prompt "Turn left"           # send it when the turning is in view
./gi-instance maps screenshot now.jpg
./gi-instance maps quit
```

As in [PROMPTS.md](../PROMPTS.md): one move at a time, verb first, and send a turn when the turn is in view, not before. GI plays with its default keymap, which already has `W`, `A`, `S` and `D`.

## Watching the keys

Open `http://127.0.0.1:5175` in your own browser while GI drives. It shows each key GI presses and releases, each repeat made of a held key, and where the drive is. GI never sees it. `hold-keys.js` reports the keys to `inject.mjs`, which serves the viewer ([`keys.html`](keys.html)).

The same key events also go to the Tetris key logger, when its `serve.py` is running on port 5174, so its log and viewer show them too. `KEYLOG_URL` names another address, or none when empty.

## What GI can press

GI plays with its default keymap here, 29 actions: `W` Forward, `A` Left, `S` Back, `D` Right, the four arrows, `Q`, `E`, `Space` Jump, left Shift Walk, left Control Crouch, `Tab`, `F1` to `F12`, and the three mouse buttons. It also moves the mouse. Each key is pressed and released separately, so GI holds keys and presses several at once. Street View uses `W`, `A`, `S`, `D`, the arrows, and a left click on the road, which moves to that spot. The rest do nothing there.

## Why it needs help, and what the help is

Street View has the right keys already: `W` and `Up` step forward one photo, `S` and `Down` step back, and `A`, `D`, `Left` and `Right` turn for as long as they are held. On its own GI still did not drive it. In four minutes it sent 10 small mouse moves, pressed `W` once and held it, and the view never moved. Two things were in the way:

1. **The keys reach Street View only after a click on it.** Until then the keyboard is on the page's body, and a key does nothing.
2. **A step takes a key press each.** A real keyboard repeats a held key, so holding `W` walks. GI's held key is one key-down with no repeats: one step at most.

[`hold-keys.js`](hold-keys.js) fixes both from inside the page. It keeps the keyboard on the Street View canvas, and while `W`, `S`, `Up` or `Down` is held it presses the key again every 0.4 seconds until the key is released. Turning needed nothing: Street View turns while the key is down. It also refuses Google's cookies on the "Before you continue" page, which comes first in a fresh browser profile.

Getting it into the page takes two more small pieces, because gi-remote talks to its browser over a private pipe:

- [`chrome-with-port.sh`](chrome-with-port.sh), given to gi-remote as `--browser`, starts the same Chrome with a debugging port added (9339, this computer only; `STREET_VIEW_CDP_PORT` changes it).
- [`inject.mjs`](inject.mjs) connects to that port and puts `hold-keys.js` into every page the browser loads, until the browser closes.

That port lets any program on this computer control that one browser. It is gi-remote's own, with a profile apart from yours.

With these, on "Walk forward" GI pressed `W` once, held it, and went down Whitehall from number 66 past Downing Street in under a minute.

## If it gets stuck

- **The view never changes.** A browser stops drawing a window that can't be seen, and GI then plays a frozen picture. Keep gi-remote's Chrome window on the screen: not minimized, and not behind a full-screen app on another Space. It need not be in front.
- **`status` says "Google Maps closed" while GI plays on.** We saw gi-remote report this once after the window was out of sight, then carry on by itself. If `screenshot` still works, it is playing.
- **A key does nothing.** `cat street-view/inject.log` should say `connected to the browser`. If not, something else has port 9339: set `STREET_VIEW_CDP_PORT` to another, `./gi-instance maps quit`, and run the script again.
- **GI walks into a dead end.** `./gi-instance maps prompt "Turn left"` until the view faces along a road, then "Walk forward".
