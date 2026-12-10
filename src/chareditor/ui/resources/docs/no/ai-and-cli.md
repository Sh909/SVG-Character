# KI og kommandolinje

## Bruk fra en KI

`chareditor-mcp` er en MCP-server som lar en klient som Claude lage tegninger, gi dem skjelett, animere dem, se forhåndsvisninger og eksportere dem. Slik legger du den til i Claude Code:

```
claude mcp add chareditor -- uv run --directory "C:\path\to\this\project" chareditor-mcp
```

Som standard har serveren ikke vindu og jobber med ett prosjekt i minnet. Ingenting skrives før KI-en lagrer eller eksporterer; åpne den lagrede `.chrproj` i appen for å se arbeidet.

## Se KI-en jobbe

Slå på **Rediger ▸ Tillat KI-tilkobling** i appen, som forblir av til du gjør det, og be KI-en koble til. Den redigerer da det åpne dokumentet: endringer vises på lerretet og `Ctrl+Z` angrer dem, med én felles historikk. Mens den er tilkoblet:

- KI-en kan ikke forkaste ulagrede endringer når den åpner eller starter et prosjekt, men den kan lagre prosjektet, og angringen dens kan angre din siste redigering.
- Kallene dens venter mens du drar eller har en dialog åpen; etter 30 sekunder får den beskjed om å prøve igjen.
- Bare programmer under din egen brukerkonto kan koble til, og bare ett vindu om gangen kan godta tilkoblingen.

## Kommandolinje

`chareditor-cli` leser prosjekter for byggekjeder; det redigerer dem ikke.

```
uv run chareditor-cli info hero.chrproj
uv run chareditor-cli render hero.chrproj -o hero.png --animation walk --frame 3 --scale 2
uv run chareditor-cli svg hero.chrproj -o hero.svg
uv run chareditor-cli export hero.chrproj -o build/ --format gif --count 8 --only hero
uv run chareditor-cli inspect build/hero_walk.gif
```

Formatene for `export` er `gif`, `apng`, `webp`, `png`, `svg`, `json`, `godot` og `unity`. Bruk `chareditor-cli <command> --help` for alle alternativene.
