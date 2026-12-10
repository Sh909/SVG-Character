# AI en opdrachtregel

## Gebruiken vanuit een AI

`chareditor-mcp` is een MCP-server waarmee een client als Claude tekeningen kan maken, er een skelet in kan zetten, ze kan animeren, voorbeelden kan bekijken en kan exporteren. Zo voeg je hem toe aan Claude Code:

```
claude mcp add chareditor -- uv run --directory "C:\path\to\this\project" chareditor-mcp
```

Standaard heeft de server geen venster en werkt hij aan één project in het geheugen. Er wordt niets geschreven tot de AI opslaat of exporteert; open het opgeslagen `.chrproj` in de app om het werk te zien.

## De AI aan het werk zien

Zet **Bewerken ▸ AI-verbinding toestaan** aan in de app, dat uit blijft tot je dat doet, en vraag de AI om verbinding te maken. Hij bewerkt dan het open document: wijzigingen verschijnen op het canvas en `Ctrl+Z` maakt ze ongedaan, met één gedeelde geschiedenis. Tijdens de verbinding:

- De AI kan je niet-opgeslagen wijzigingen niet weggooien bij het openen of beginnen van een project, maar kan het project wel opslaan, en zijn ongedaan maken kan je laatste bewerking ongedaan maken.
- Zijn aanroepen wachten terwijl je sleept of een dialoogvenster open hebt; na 30 seconden krijgt hij te horen dat hij het opnieuw moet proberen.
- Alleen programma's onder je eigen gebruikersaccount kunnen verbinden, en slechts één venster tegelijk kan de verbinding accepteren.

## Opdrachtregel

`chareditor-cli` leest projecten voor build-pipelines; het bewerkt ze niet.

```
uv run chareditor-cli info hero.chrproj
uv run chareditor-cli render hero.chrproj -o hero.png --animation walk --frame 3 --scale 2
uv run chareditor-cli svg hero.chrproj -o hero.svg
uv run chareditor-cli export hero.chrproj -o build/ --format gif --count 8 --only hero
uv run chareditor-cli inspect build/hero_walk.gif
```

De formaten van `export` zijn `gif`, `apng`, `webp`, `png`, `svg`, `json`, `godot` en `unity`. Gebruik `chareditor-cli <command> --help` voor alle opties.
