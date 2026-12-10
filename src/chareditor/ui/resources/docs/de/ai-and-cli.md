# KI und Befehlszeile

## Von einer KI aus nutzen

`chareditor-mcp` ist ein MCP-Server, mit dem ein Client wie Claude Grafiken erstellen, sie mit einem Skelett versehen, animieren, Vorschauen ansehen und exportieren kann. So fügst du ihn zu Claude Code hinzu:

```
claude mcp add chareditor -- uv run --directory "C:\path\to\this\project" chareditor-mcp
```

Standardmäßig hat der Server kein Fenster und arbeitet an einem Projekt im Speicher. Nichts wird geschrieben, bis die KI speichert oder exportiert; öffne das gespeicherte `.chrproj` in der App, um die Arbeit zu sehen.

## Der KI bei der Arbeit zusehen

Schalte **Bearbeiten ▸ KI-Verbindung erlauben** in der App ein, das aus bleibt, bis du es tust, und bitte die KI, sich zu verbinden. Sie bearbeitet dann das offene Dokument: Änderungen erscheinen auf der Leinwand, und `Ctrl+Z` macht sie rückgängig, mit einem gemeinsamen Verlauf. Während der Verbindung:

- Die KI kann deine ungespeicherten Änderungen beim Öffnen oder Beginnen eines Projekts nicht verwerfen, aber sie kann das Projekt speichern, und ihr Rückgängig kann deine letzte Bearbeitung rückgängig machen.
- Ihre Aufrufe warten, während du ziehst oder ein Dialog offen ist; nach 30 Sekunden wird ihr gesagt, es erneut zu versuchen.
- Nur Programme unter deinem eigenen Benutzerkonto können sich verbinden, und nur ein Fenster zugleich kann die Verbindung annehmen.

## Befehlszeile

`chareditor-cli` liest Projekte für Build-Pipelines; es bearbeitet sie nicht.

```
uv run chareditor-cli info hero.chrproj
uv run chareditor-cli render hero.chrproj -o hero.png --animation walk --frame 3 --scale 2
uv run chareditor-cli svg hero.chrproj -o hero.svg
uv run chareditor-cli export hero.chrproj -o build/ --format gif --count 8 --only hero
uv run chareditor-cli inspect build/hero_walk.gif
```

Die Formate von `export` sind `gif`, `apng`, `webp`, `png`, `svg`, `json`, `godot` und `unity`. Nutze `chareditor-cli <command> --help` für alle Optionen.
