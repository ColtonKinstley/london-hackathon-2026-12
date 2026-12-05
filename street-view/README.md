# Street View drive

GI drives through Google Street View, first person, in gi-remote's own browser window. There is no API key to get and no server to run: the page is Google Maps itself, opened at a spot through the [Maps URLs](https://developers.google.com/maps/documentation/urls/get-started) `map_action=pano` address.

Street View doesn't lock the pointer, so it works as a gi-remote web game. Its keys:

| Key | What it does |
| --- | --- |
| `W` / `Up` | Move forward to the next photo along the road |
| `S` / `Down` | Move back |
| `A` / `Left`, `D` / `Right` | Turn |
| Left click | Jump to the spot clicked on the road |

## Run it

From the top of the repository, with `.env` set up as in the main README:

```bash
street-view/drive.sh                          # Whitehall, London, facing Parliament
street-view/drive.sh 40.7580 -73.9855 200     # Times Square, facing south
street-view/drive.sh 35.6595 139.7005 90 10   # Shibuya, facing east, 10 minutes
```

The arguments are latitude, longitude, heading in degrees (0 is north), and the minutes GI may play before it pauses itself (15 if you leave it out). The script won't start while another gi-remote is running: `gi-remote quit` that one first, or switch it with `gi-remote open <address>`.

Or ask your agent: *"Have GI drive Street View with street-view/drive.sh, and steer it toward the river."*

## Steering

```bash
gi-remote prompt "Move forward along the road"
gi-remote prompt "Turn right at the crossing"   # send it when the crossing is in view
gi-remote prompt "Turn around and go back"
gi-remote screenshot now.jpg
gi-remote quit
```

As in [PROMPTS.md](../PROMPTS.md): one move at a time, verb first, using the action's words (`Move Forward`, `Turn Left`), and send a turn when the turn is in view, not before.

## If it gets stuck

- **A cookie or sign-in box** covers the view on a fresh browser profile: `gi-remote prompt "Click the Accept all button"`, then back to driving.
- **GI wanders off the road** onto a building or the sky: `gi-remote reset`, then `gi-remote prompt "Turn to face along the road"`.
- **It ends up in the map, not Street View:** `gi-remote quit`, then run the script again.
