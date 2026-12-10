# IA et ligne de commande

## L'utiliser depuis une IA

`chareditor-mcp` est un serveur MCP qui permet à un client comme Claude de créer des dessins, de les doter d'un squelette, de les animer, de regarder des aperçus et de les exporter. Pour l'ajouter à Claude Code :

```
claude mcp add chareditor -- uv run --directory "C:\path\to\this\project" chareditor-mcp
```

Par défaut, le serveur n'a pas de fenêtre et travaille sur un projet en mémoire. Rien n'est écrit tant que l'IA n'enregistre ou n'exporte pas ; ouvrez le `.chrproj` enregistré dans l'application pour voir le travail.

## Regarder l'IA travailler

Activez **Édition ▸ Autoriser la connexion IA** dans l'application, désactivé tant que vous ne le faites pas, et demandez à l'IA de se connecter. Elle modifie alors le document ouvert : les changements apparaissent sur le canevas et `Ctrl+Z` les annule, avec un historique partagé. Pendant la connexion :

- L'IA ne peut pas abandonner vos modifications non enregistrées en ouvrant ou en commençant un projet, mais elle peut enregistrer le projet, et son annulation peut annuler votre dernière modification.
- Ses appels attendent pendant que vous faites glisser ou qu'une boîte de dialogue est ouverte ; après 30 secondes, on lui dit de réessayer.
- Seuls les programmes exécutés sous votre propre compte utilisateur peuvent se connecter, et une seule fenêtre à la fois peut accepter la connexion.

## Ligne de commande

`chareditor-cli` lit les projets pour les chaînes de production ; il ne les modifie pas.

```
uv run chareditor-cli info hero.chrproj
uv run chareditor-cli render hero.chrproj -o hero.png --animation walk --frame 3 --scale 2
uv run chareditor-cli svg hero.chrproj -o hero.svg
uv run chareditor-cli export hero.chrproj -o build/ --format gif --count 8 --only hero
uv run chareditor-cli inspect build/hero_walk.gif
```

Les formats d'`export` sont `gif`, `apng`, `webp`, `png`, `svg`, `json`, `godot` et `unity`. Utilisez `chareditor-cli <command> --help` pour toutes les options.
