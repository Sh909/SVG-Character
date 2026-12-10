# IA y línea de comandos

## Usarlo desde una IA

`chareditor-mcp` es un servidor MCP que permite a un cliente como Claude crear dibujos, ponerles esqueleto, animarlos, ver vistas previas y exportarlos. Para añadirlo a Claude Code:

```
claude mcp add chareditor -- uv run --directory "C:\path\to\this\project" chareditor-mcp
```

Por defecto, el servidor no tiene ventana y trabaja con un proyecto en memoria. No se escribe nada hasta que la IA guarda o exporta; abre el `.chrproj` guardado en la aplicación para ver el trabajo.

## Ver trabajar a la IA

Activa **Editar ▸ Permitir conexión de IA** en la aplicación, que sigue desactivado hasta que lo hagas, y pide a la IA que se conecte. Entonces edita el documento que tienes abierto: los cambios aparecen en el lienzo y `Ctrl+Z` los deshace, con un historial compartido por ambos. Mientras está conectada:

- La IA no puede descartar tus cambios sin guardar al abrir o empezar un proyecto, pero sí puede guardar el proyecto, y su deshacer puede deshacer tu última edición.
- Sus llamadas esperan mientras arrastras o tienes un diálogo abierto; a los 30 segundos se le dice que lo intente de nuevo.
- Solo pueden conectarse programas que se ejecuten con tu propia cuenta de usuario, y solo una ventana cada vez puede aceptar la conexión.

## Línea de comandos

`chareditor-cli` lee proyectos para cadenas de compilación; no los edita.

```
uv run chareditor-cli info hero.chrproj
uv run chareditor-cli render hero.chrproj -o hero.png --animation walk --frame 3 --scale 2
uv run chareditor-cli svg hero.chrproj -o hero.svg
uv run chareditor-cli export hero.chrproj -o build/ --format gif --count 8 --only hero
uv run chareditor-cli inspect build/hero_walk.gif
```

Los formatos de `export` son `gif`, `apng`, `webp`, `png`, `svg`, `json`, `godot` y `unity`. Usa `chareditor-cli <command> --help` para ver todas las opciones.
