# IA și linia de comandă

## Utilizarea dintr-o IA

`chareditor-mcp` este un server MCP care permite unui client precum Claude să creeze desene, să le pună schelet, să le animeze, să vadă previzualizări și să le exporte. Pentru a-l adăuga în Claude Code:

```
claude mcp add chareditor -- uv run --directory "C:\path\to\this\project" chareditor-mcp
```

Implicit, serverul nu are fereastră și lucrează pe un proiect din memorie. Nimic nu se scrie până când IA nu salvează sau exportă; deschide `.chrproj` salvat în aplicație pentru a vedea munca.

## Urmărirea IA la lucru

Activează **Editare ▸ Permite conexiunea IA** în aplicație, care rămâne dezactivată până o faci, și cere IA să se conecteze. Atunci editează documentul deschis: schimbările apar pe pânză și `Ctrl+Z` le anulează, cu un istoric comun. Cât timp e conectată:

- IA nu poate renunța la modificările tale nesalvate când deschide sau începe un proiect, dar poate salva proiectul, iar anularea ei poate anula ultima ta editare.
- Apelurile ei așteaptă cât timp tragi sau ai un dialog deschis; după 30 de secunde i se spune să încerce din nou.
- Se pot conecta doar programe care rulează sub propriul tău cont de utilizator, și o singură fereastră odată poate accepta conexiunea.

## Linia de comandă

`chareditor-cli` citește proiecte pentru fluxuri de compilare; nu le editează.

```
uv run chareditor-cli info hero.chrproj
uv run chareditor-cli render hero.chrproj -o hero.png --animation walk --frame 3 --scale 2
uv run chareditor-cli svg hero.chrproj -o hero.svg
uv run chareditor-cli export hero.chrproj -o build/ --format gif --count 8 --only hero
uv run chareditor-cli inspect build/hero_walk.gif
```

Formatele `export` sunt `gif`, `apng`, `webp`, `png`, `svg`, `json`, `godot` și `unity`. Folosește `chareditor-cli <command> --help` pentru toate opțiunile.
