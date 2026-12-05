# CLAUDE.md

## Running several gi-remotes at once

gi-remote runs one instance per data folder (default `~/Library/Application Support/gi-remote`). To run several, for parallel or systematic test runs, give each its own folder with `GI_REMOTE_DATA_DIR`, on the launch and on every command for it:

```bash
GI_REMOTE_DATA_DIR=/path/to/gi-a nohup gi-remote --web localhost:5173 --no-phone --max-minutes 5 > gi-a.log 2>&1 &
GI_REMOTE_DATA_DIR=/path/to/gi-a gi-remote wait ready
GI_REMOTE_DATA_DIR=/path/to/gi-a gi-remote prompt "shoot the red and white targets"
GI_REMOTE_DATA_DIR=/path/to/gi-a gi-remote run --wait
GI_REMOTE_DATA_DIR=/path/to/gi-a gi-remote quit
```

- A command without the variable reaches only the default instance, and so do the gi-remote plugin's MCP tools. For tools on a named instance: `claude mcp add gi-a -e GI_REMOTE_DATA_DIR=/path/to/gi-a -- gi-remote mcp`.
- A second launch on a folder already in use fails with `gi-remote is already running with this data folder`. A missing folder is created.
- Each folder keeps its own browser profile, `logs/`, lock and sessions.
- Use web games (`--web`): each instance's input goes to its own page. Instances on ordinary windows share one real keyboard and mouse.
- Every instance plays on the same API key, so each uses GI time. Give each `--max-minutes`, and `quit` each one you launched.
- Not in `gi-remote --help`. Checked on gi-remote 0.1.0. README.md, "Several at once", has the full note.
