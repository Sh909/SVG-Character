# IA e riga di comando

## Usarlo da un'IA

`chareditor-mcp` è un server MCP che permette a un client come Claude di creare disegni, dotarli di scheletro, animarli, guardare anteprime ed esportarli. Per aggiungerlo a Claude Code:

```
claude mcp add chareditor -- uv run --directory "C:\path\to\this\project" chareditor-mcp
```

Per impostazione predefinita il server non ha finestra e lavora su un progetto in memoria. Non viene scritto nulla finché l'IA non salva o esporta; apri il `.chrproj` salvato nell'app per vedere il lavoro.

## Guardare l'IA al lavoro

Attiva **Modifica ▸ Consenti connessione IA** nell'app, che resta disattivato finché non lo fai, e chiedi all'IA di connettersi. Allora modifica il documento aperto: le modifiche appaiono sulla tela e `Ctrl+Z` le annulla, con una cronologia condivisa da entrambi. Mentre è connessa:

- L'IA non può scartare le tue modifiche non salvate quando apre o inizia un progetto, ma può salvare il progetto, e il suo annullamento può annullare la tua ultima modifica.
- Le sue chiamate attendono mentre trascini o hai una finestra di dialogo aperta; dopo 30 secondi le viene detto di riprovare.
- Possono connettersi solo programmi eseguiti con il tuo account utente, e solo una finestra alla volta può accettare la connessione.

## Riga di comando

`chareditor-cli` legge i progetti per le pipeline di build; non li modifica.

```
uv run chareditor-cli info hero.chrproj
uv run chareditor-cli render hero.chrproj -o hero.png --animation walk --frame 3 --scale 2
uv run chareditor-cli svg hero.chrproj -o hero.svg
uv run chareditor-cli export hero.chrproj -o build/ --format gif --count 8 --only hero
uv run chareditor-cli inspect build/hero_walk.gif
```

I formati di `export` sono `gif`, `apng`, `webp`, `png`, `svg`, `json`, `godot` e `unity`. Usa `chareditor-cli <command> --help` per tutte le opzioni.
