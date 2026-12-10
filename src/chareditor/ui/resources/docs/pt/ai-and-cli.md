# IA e linha de comando

## Usar a partir de uma IA

`chareditor-mcp` é um servidor MCP que permite a um cliente como o Claude criar desenhos, colocar esqueleto, animar, ver prévias e exportar. Para adicioná-lo ao Claude Code:

```
claude mcp add chareditor -- uv run --directory "C:\path\to\this\project" chareditor-mcp
```

Por padrão, o servidor não tem janela e trabalha com um projeto na memória. Nada é escrito até a IA salvar ou exportar; abra o `.chrproj` salvo no aplicativo para ver o trabalho.

## Ver a IA trabalhar

Ligue **Editar ▸ Permitir conexão de IA** no aplicativo, que fica desligado até você fazê-lo, e peça à IA que se conecte. Ela então edita o documento aberto: as mudanças aparecem na tela e `Ctrl+Z` as desfaz, com um histórico compartilhado pelos dois. Enquanto conectada:

- A IA não pode descartar suas alterações não salvas ao abrir ou iniciar um projeto, mas pode salvar o projeto, e seu desfazer pode desfazer sua última edição.
- As chamadas dela esperam enquanto você arrasta ou tem um diálogo aberto; após 30 segundos, ela é avisada para tentar de novo.
- Só programas executados na sua própria conta de usuário podem se conectar, e só uma janela por vez pode aceitar a conexão.

## Linha de comando

`chareditor-cli` lê projetos para pipelines de compilação; não os edita.

```
uv run chareditor-cli info hero.chrproj
uv run chareditor-cli render hero.chrproj -o hero.png --animation walk --frame 3 --scale 2
uv run chareditor-cli svg hero.chrproj -o hero.svg
uv run chareditor-cli export hero.chrproj -o build/ --format gif --count 8 --only hero
uv run chareditor-cli inspect build/hero_walk.gif
```

Os formatos de `export` são `gif`, `apng`, `webp`, `png`, `svg`, `json`, `godot` e `unity`. Use `chareditor-cli <command> --help` para todas as opções.
