# AI og kommandolinje

## Brug fra en AI

`chareditor-mcp` er en MCP-server, der lader en klient som Claude lave tegninger, give dem skelet, animere dem, se forhåndsvisninger og eksportere dem. Sådan føjer du den til Claude Code:

```
claude mcp add chareditor -- uv run --directory "C:\path\to\this\project" chareditor-mcp
```

Som standard har serveren intet vindue og arbejder på ét projekt i hukommelsen. Intet skrives, før AI'en gemmer eller eksporterer; åbn den gemte `.chrproj` i appen for at se arbejdet.

## Se AI'en arbejde

Slå **Rediger ▸ Tillad AI-forbindelse** til i appen, som forbliver slået fra, indtil du gør det, og bed AI'en om at oprette forbindelse. Den redigerer så det åbne dokument: ændringer vises på lærredet, og `Ctrl+Z` fortryder dem, med én fælles historik. Mens den er forbundet:

- AI'en kan ikke kassere dine ikke-gemte ændringer, når den åbner eller starter et projekt, men den kan gemme projektet, og dens fortryd kan fortryde din seneste redigering.
- Dens kald venter, mens du trækker eller har en dialog åben; efter 30 sekunder får den besked på at prøve igen.
- Kun programmer under din egen brugerkonto kan oprette forbindelse, og kun ét vindue ad gangen kan acceptere forbindelsen.

## Kommandolinje

`chareditor-cli` læser projekter til build-pipelines; den redigerer dem ikke.

```
uv run chareditor-cli info hero.chrproj
uv run chareditor-cli render hero.chrproj -o hero.png --animation walk --frame 3 --scale 2
uv run chareditor-cli svg hero.chrproj -o hero.svg
uv run chareditor-cli export hero.chrproj -o build/ --format gif --count 8 --only hero
uv run chareditor-cli inspect build/hero_walk.gif
```

Formaterne for `export` er `gif`, `apng`, `webp`, `png`, `svg`, `json`, `godot` og `unity`. Brug `chareditor-cli <command> --help` for alle indstillinger.
