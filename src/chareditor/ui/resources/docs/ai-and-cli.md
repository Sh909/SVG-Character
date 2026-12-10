# AI and Command Line

## Using it from an AI

`chareditor-mcp` is an MCP server that lets a client such as Claude create art, rig it, animate it, look at previews and export it. To add it to Claude Code:

```
claude mcp add chareditor -- uv run --directory "C:\path\to\this\project" chareditor-mcp
```

By default the server has no window and works on one project in memory. Nothing is written until the AI saves or exports; open the saved `.chrproj` in the app to see the work.

## Watching the AI work

Turn on **Edit ▸ Allow AI Connection** in the app, which stays off until you do, and ask the AI to connect. It then edits the document you have open: changes appear on the canvas, and `Ctrl+Z` undoes them, with one history shared by both of you. While connected:

- The AI cannot discard your unsaved changes when opening or starting a project, but it can save the project, and its undo may undo your last edit.
- Its calls wait while you drag or have a dialog open; after 30 seconds it is told to try again.
- Only programs running under your own user account can connect, and one window at a time can accept the connection.

## Command line

`chareditor-cli` reads projects for build pipelines; it does not edit them.

```
uv run chareditor-cli info hero.chrproj
uv run chareditor-cli render hero.chrproj -o hero.png --animation walk --frame 3 --scale 2
uv run chareditor-cli svg hero.chrproj -o hero.svg
uv run chareditor-cli export hero.chrproj -o build/ --format gif --count 8 --only hero
uv run chareditor-cli inspect build/hero_walk.gif
```

The `export` formats are `gif`, `apng`, `webp`, `png`, `svg`, `json`, `godot` and `unity`. Use `chareditor-cli <command> --help` for all the options.
