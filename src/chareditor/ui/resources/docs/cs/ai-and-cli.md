# AI a příkazový řádek

## Použití z AI

`chareditor-mcp` je server MCP, který klientovi jako Claude umožňuje vytvářet kresby, dávat jim kostru, animovat je, prohlížet náhledy a exportovat je. Přidání do Claude Code:

```
claude mcp add chareditor -- uv run --directory "C:\path\to\this\project" chareditor-mcp
```

Ve výchozím stavu nemá server okno a pracuje s jedním projektem v paměti. Nic se nezapíše, dokud AI neuloží nebo neexportuje; uložený `.chrproj` otevřete v aplikaci a uvidíte práci.

## Sledování práce AI

Zapněte **Úpravy ▸ Povolit připojení AI** v aplikaci, které zůstává vypnuté, dokud to neuděláte, a požádejte AI o připojení. Pak upravuje otevřený dokument: změny se objevují na plátně a `Ctrl+Z` je vrací, se společnou historií. Během připojení:

- AI nemůže zahodit vaše neuložené změny při otevírání nebo zahájení projektu, ale může projekt uložit a její zpět může vrátit vaši poslední úpravu.
- Její volání čekají, zatímco táhnete nebo máte otevřený dialog; po 30 sekundách dostane pokyn zkusit to znovu.
- Připojit se mohou jen programy běžící pod vaším uživatelským účtem a připojení může přijmout jen jedno okno najednou.

## Příkazový řádek

`chareditor-cli` čte projekty pro sestavovací procesy; neupravuje je.

```
uv run chareditor-cli info hero.chrproj
uv run chareditor-cli render hero.chrproj -o hero.png --animation walk --frame 3 --scale 2
uv run chareditor-cli svg hero.chrproj -o hero.svg
uv run chareditor-cli export hero.chrproj -o build/ --format gif --count 8 --only hero
uv run chareditor-cli inspect build/hero_walk.gif
```

Formáty `export` jsou `gif`, `apng`, `webp`, `png`, `svg`, `json`, `godot` a `unity`. Všechny volby ukáže `chareditor-cli <command> --help`.
