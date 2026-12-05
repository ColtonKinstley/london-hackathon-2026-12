# Tetris

A falling-blocks game for testing GI on a keyboard-only game, at `localhost:5174`. It is Jake Gordon's [javascript-tetris](https://github.com/jakesgordon/javascript-tetris) (MIT, see [`LICENSE`](LICENSE)), copied unchanged: one HTML file, `stats.js` (the FPS meter), and a background texture. Nothing is loaded from outside, and nothing is stored.

## Run it

From the top of the repository:

```bash
python3 -m http.server 5174 --bind 127.0.0.1 --directory games/tetris
gi-remote --web localhost:5174 --actions games/tetris/actions.json --max-minutes 5 --no-phone
```

Port 5174 keeps it clear of the starter's 5173, so both can be served at once.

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
