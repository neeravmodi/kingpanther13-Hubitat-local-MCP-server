# Split server trial

A trial to look at, not a pull request and not meant to be installed. It splits the normal one-file server into three apps, so the hub compiles and saves each one separately. Built from the 6.2.4 release (d344b0a28). Nothing outside this folder is changed.

| File in `built/` | Size | What it does |
|---|---|---|
| `mcp-rule-server.groovy` | 1.3 MB | MCP connection, settings, permissions, device control, update tools |
| `mcp-rules-helper.groovy` | 0.6 MB | Rule work |
| `mcp-admin-helper.groovy` | 0.8 MB | Admin tools, dashboards, variables, rooms, most of the tool guide |

The one-file server is about 2.6 MB.

## How it works

- The helpers are child apps of the main app. The main app creates its copy of each one the first time a tool needs it. They have no settings and users never open them.
- In the main app, a moved method becomes a one-line call to the helper. Start with `_helperLink`, `_rules()` and `_admin()` in `built/mcp-rule-server.groovy`.
- A helper calls back to the main app through `MAIN_LINK`, so settings, state and devices stay in the main app.
- Each call checks that the helper's version matches the main app's. If it doesn't, the tool stops with a message to update both. `hub_update_app` is in the main app, so it can still finish the update from a web address (`importUrl`). Uploading a file and listing apps go through the admin helper, so they stop until the versions match.
- For HPM, both helpers would be added to the manifest as required apps. This branch does not change the manifest.

## How it is built

The library sources stay as they are. `./split-trial/split.sh` builds the normal one-file server, then splits it:

1. `split_guide.py` moves most of the tool guide to the admin helper.
2. `split_code.py` decides which app each method belongs in and writes the three files.
3. `fix_log_reader.py` keeps one scheduled method in the main app.
4. `check_names.py` and `check_bare_calls.py` look for calls to something that is not in that app.

## Known gaps

- The unit tests and e2e suite have not been run against the split.
- The scripts are trial quality.
