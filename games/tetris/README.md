# Tetris

A falling-blocks game for testing GI on a keyboard-only game, at `localhost:5174`. It is Jake Gordon's [javascript-tetris](https://github.com/jakesgordon/javascript-tetris) (MIT, see [`LICENSE`](LICENSE)): one HTML file, `stats.js` (the FPS meter), and a background texture. Nothing is loaded from outside, and nothing is stored. The one change to it is a `<script src="keylog.js">` line, for the key viewer below.

## Run it

From the top of the repository:

```bash
python3 games/tetris/serve.py --log-file tetris.log
gi-remote --web localhost:5174 --actions games/tetris/actions.json --max-minutes 5 --no-phone
```

Port 5174 keeps it clear of the starter's 5173, so both can be served at once. `serve.py` listens on 127.0.0.1 only and serves only this folder. `--log-level DEBUG` logs every request and key.

## Watching GI's keys

Open `http://localhost:5174/keys.html` in your own browser: arrow keys and Space light up while held, with a count of each and a log of presses and how long each was held. Keys outside the action map show in orange.

GI never sees it. [`keylog.js`](keylog.js) draws nothing on the game page: it posts each key event to `serve.py`, and the viewer follows them on `/stream`. Plain `python3 -m http.server` serves the game too, without the viewer or the log.

## The log

`serve.py` logs what happens on the game page, which `keylog.js` reports: page load (with size, visibility and browser), game start, game over with score and rows, visibility changes, script errors with their stack, and the page closing. A once-a-second heartbeat carries the game's state and frame rate. Page events also show in the viewer, in blue, or red when something went wrong.

```bash
python3 games/tetris/serve.py --log-file tetris.log                  # INFO: loads, games, warnings
python3 games/tetris/serve.py --log-file tetris.log --log-level DEBUG  # and every key, heartbeat and request
```

Keep the log file out of `games/tetris`, which is served; `serve.py` refuses a path there. When the game's window goes away, the log says which way:

| Log line | Meaning |
| --- | --- |
| `page … closing (pagehide …)` | The page was closed or navigated away normally: a window or tab closed, or a reload. |
| `page … went silent …s ago without closing` | No heartbeat for 5 seconds and no close: the tab crashed or hung, or Chrome was killed. If it was last `hidden`, Chrome may only be slowing its timers. |
| `page … error: …` | A script error on the page, with where and the stack. |
| `page … is playing but drew 0 frames` | The game is frozen: Chrome stops drawing a page it thinks is hidden. |

gi-remote's own log, `~/Library/Application Support/gi-remote/logs/`, has its side: `Javascript Tetris closed: the game quit` when the window went, and `focus_lost` pauses.

Open the viewer by typing the address in your browser, not with `open` from a terminal while gi-remote is running: `open` can land the tab in gi-remote's own Chrome window and take the game away from GI.

## Keys

[`actions.json`](actions.json) tells GI what each key does:

| Key | Does |
| --- | --- |
| Left / Right | move the piece |
| Up | rotate it |
| Down | drop it faster |
| Space | start a new game (only when none is running) |

Escape ends a game, but gi-remote never presses it, so GI can't quit by accident. After a game over, Space starts the next one.

## What to read off a screenshot

`score` goes up 10 for each piece that lands and 100, 200, 400 or 800 for clearing 1 to 4 rows at once. `rows` counts rows cleared. The panel shows the next piece. "Press Space to Play." means no game is running: the game hasn't started yet, or GI lost.

## What we saw (2026-12-05, model `london`)

- With the long prompt `Press space to start, then stack the falling blocks into full rows`, GI did not start the game in 20 seconds. `Press space` on its own started it within 10 seconds. Give the start as its own step, then the play prompt.
- On `Move the falling block left or right and rotate it to fill gaps in the bottom row`, GI moved pieces to both walls and the middle: 4 pieces landed in about 30 seconds, no rows cleared, gaps left. The input arrives. How well it plays is what to measure.
- Pieces fall every 0.6 seconds to start, a little faster with each row cleared.
