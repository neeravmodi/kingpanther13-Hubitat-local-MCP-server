# Split server trial

A trial to look at, not a pull request and not meant to be installed. It splits the normal one-file server into three apps, so the hub compiles and saves each one separately. Built from the 6.2.11 release (059bf6d00). Nothing outside this folder is changed.

| File in `built/` | Size | What it does |
|---|---|---|
| `mcp-rule-server.groovy` | 1.4 MB | MCP connection, settings, permissions, device control, update tools |
| `mcp-rules-helper.groovy` | 0.7 MB | Rule work |
| `mcp-admin-helper.groovy` | 0.9 MB | Admin tools, dashboards, variables, rooms, most of the tool guide |

The one-file server is about 2.8 MB.

## How it works

- The helpers are child apps of the main app. The main app creates its copy of each one the first time a tool needs it. They have no settings and users never open them.
- In the main app, a moved method becomes a one-line call to the helper. Start with `_helperLink`, `_rules()` and `_admin()` in `built/mcp-rule-server.groovy`.
- A helper calls back to the main app through `MAIN_LINK`, so settings, state and devices stay in the main app.
- Each call checks that the helper's version matches the main app's. If it doesn't, the tool stops with a message to update both. `hub_update_app` is in the main app, so it can still finish the update from a web address (`importUrl`). Uploading a file and listing apps go through the admin helper, so they stop until the versions match.
- Each app has its own `importUrl`, pointing at its file in `built/` on this branch, so Import in Apps Code is filled in. Save the rules helper first, then the admin helper, then the main app.
- For HPM, both helpers would be added to the manifest as required apps. This branch does not change the manifest.

## How it is built

The library sources stay as they are. `./split-trial/split.sh` builds the normal one-file server, then splits it:

1. `split_guide.py` moves most of the tool guide to the admin helper.
2. `split_code.py` decides which app each method belongs in and writes the three files.
3. `fix_log_reader.py` keeps one scheduled method in the main app and adds the import addresses.
4. `check_names.py` and `check_bare_calls.py` look for calls to something that is not in that app.

## Watch for: deep calls between helpers

A call that goes main, admin helper, main, rules helper uses more of the hub's small thread stack than the one-file server does. In the first 6.2.6 build, `hub_get_app_config` overflowed it on a freshly started hub, and app pages then failed until a restart. The splitter now keeps that tool in the rules helper and makes the hub's button calls before the page is read. After a split, try the tools that use both helpers first on a freshly started hub.

## Known gaps

- The unit tests and e2e suite have not been run against the split.
- The scripts are trial quality.
