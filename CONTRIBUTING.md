# Contributing to SVG Character

Thanks for your interest! Bug reports, ideas and pull requests are welcome.

## Reporting a bug or asking for a feature

Open an [issue](https://github.com/Sh909/SVG-Character/issues/new/choose) and pick a template.
For bugs, say which version and system you use and how to reproduce the problem; a small
`.chrproj` file or a screenshot helps a lot.

## Working on the code

```powershell
uv sync                 # create .venv and install dependencies
uv run chareditor       # start the app
uv run pytest           # tests (Qt runs headless)
uv run ruff check .     # lint
uv run ruff format .    # format
```

Before opening a pull request:

- Keep the change focused on one thing and add or update tests for it.
- Make sure `uv run pytest` and `uv run ruff check .` pass.
- New interface text goes through `tr()` (or `N_()` for module-level constants) and needs an entry in
  every `src/chareditor/core/i18n_data/<code>.json`; the tests check that no language is missing.
- If you change a tool, panel or menu, update its page in `src/chareditor/ui/resources/docs`.

The design notes in [`docs/`](docs) explain the architecture and the main decisions.

By contributing, you agree that your contribution is licensed under the [MIT License](LICENSE).
