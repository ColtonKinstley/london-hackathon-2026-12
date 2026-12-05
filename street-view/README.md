# Street View Drive

GI drives through Google Street View in first person, anywhere Street View has been.

## Why a page of our own

We tried Google Maps itself first, opened straight at a Street View. GI did not drive it: in four minutes it sent 10 small mouse moves, and with its default keymap it pressed W once and held it. GI plays like a game, holding a key and expecting to keep moving. Street View moves one photo for each key press, only when its canvas has the keyboard, and gives nothing back while a key is held.

So [`index.html`](index.html) wraps Street View as a game, with the Maps JavaScript API:

| Input | What it does |
| --- | --- |
| Hold `W` or `Up` | Keep moving along the road, one photo every 0.45 s, with a slow zoom between photos |
| Hold `S` or `Down` | Move back |
| Hold `A` / `D`, or `Left` / `Right` | Turn smoothly |
| Move the mouse | Look around |

The page takes keys anywhere in the window, so nothing needs a click first. `W` follows the road nearest to where the view faces; facing a wall, the page says "No road this way".

## What you need

A Google Maps key with the **Maps JavaScript API** enabled, from the [Google Cloud console](https://console.cloud.google.com/google/maps-apis). Put it in the `.env` at the top of the repository, beside your GI key:

```text
GOOGLE_MAPS_API_KEY=your-maps-key
```

[`serve.py`](serve.py) puts the key into the page as it serves it. It serves that one page and nothing else, to this computer only.

## Run it

```bash
street-view/drive.sh                          # Whitehall, London, facing Parliament
street-view/drive.sh 40.7580 -73.9855 200     # Times Square, facing south
street-view/drive.sh 35.6595 139.7005 90 10   # Shibuya, facing east, 10 minutes
```

The arguments are latitude, longitude, heading in degrees (0 is north), and the minutes GI may play before it pauses itself (15 if you leave it out). The script starts the page's server on port 5180, then GI on it as a gi-remote instance named `maps`, through [`gi-instance`](../gi-instance): it runs beside any other gi-remote you have going.

## Steering

```bash
./gi-instance maps prompt "Walk forward along the road"
./gi-instance maps prompt "Turn right"          # send it when the turning is in view
./gi-instance maps screenshot now.jpg
./gi-instance maps quit
```

As in [PROMPTS.md](../PROMPTS.md): one move at a time, verb first, and send a turn when the turn is in view, not before. GI plays with its default keymap here, which already has `W`, `A`, `S`, `D` and the mouse.

For a director script, the page has `driveState()`: position, heading, steps taken, the street's name and the roads that lead on from here.

## If it gets stuck

- **The view never changes.** A browser stops drawing a window that can't be seen, and GI then plays a frozen picture. Keep gi-remote's Chrome window on the screen: not minimized, and not behind a full-screen app on another Space. It need not be in front.
- **"Google refused the Maps key".** The key's project needs the Maps JavaScript API enabled and billing set up.
- **"No road this way".** `./gi-instance maps prompt "Turn left"` until the view faces along a road.
