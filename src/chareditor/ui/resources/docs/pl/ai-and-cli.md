# SI i wiersz poleceń

## Użycie z poziomu SI

`chareditor-mcp` to serwer MCP, który pozwala klientowi takiemu jak Claude tworzyć rysunki, dodawać im szkielet, animować je, oglądać podglądy i eksportować. Aby dodać go do Claude Code:

```
claude mcp add chareditor -- uv run --directory "C:\path\to\this\project" chareditor-mcp
```

Domyślnie serwer nie ma okna i pracuje na jednym projekcie w pamięci. Nic nie jest zapisywane, dopóki SI nie zapisze lub nie wyeksportuje; otwórz zapisany `.chrproj` w aplikacji, aby zobaczyć pracę.

## Obserwowanie pracy SI

Włącz **Edycja ▸ Zezwól na połączenie SI** w aplikacji, wyłączone, dopóki tego nie zrobisz, i poproś SI o połączenie. Wtedy edytuje otwarty dokument: zmiany pojawiają się na płótnie, a `Ctrl+Z` je cofa, ze wspólną historią. Podczas połączenia:

- SI nie może odrzucić niezapisanych zmian przy otwieraniu lub rozpoczynaniu projektu, ale może zapisać projekt, a jej cofnięcie może cofnąć Twoją ostatnią edycję.
- Jej wywołania czekają, gdy przeciągasz lub masz otwarte okno dialogowe; po 30 sekundach dostaje informację, aby spróbowała ponownie.
- Połączyć się mogą tylko programy działające na Twoim koncie użytkownika, a połączenie może przyjąć tylko jedno okno naraz.

## Wiersz poleceń

`chareditor-cli` czyta projekty dla procesów budowania; nie edytuje ich.

```
uv run chareditor-cli info hero.chrproj
uv run chareditor-cli render hero.chrproj -o hero.png --animation walk --frame 3 --scale 2
uv run chareditor-cli svg hero.chrproj -o hero.svg
uv run chareditor-cli export hero.chrproj -o build/ --format gif --count 8 --only hero
uv run chareditor-cli inspect build/hero_walk.gif
```

Formaty `export` to `gif`, `apng`, `webp`, `png`, `svg`, `json`, `godot` i `unity`. Użyj `chareditor-cli <command> --help`, aby zobaczyć wszystkie opcje.
