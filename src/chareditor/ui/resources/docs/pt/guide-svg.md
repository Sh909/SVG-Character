# Arquivos SVG

## Abrir e importar

- **Arquivo ▸ Abrir…** abre um `.svg` como documento novo não salvo.
- **Arquivo ▸ Importar…** adiciona um grupo por camada do SVG à camada atual.

Texto fluido, texto em caminho, imagens, filtros, padrões, marcadores e tracejados não são suportados: são ignorados e listados em um aviso. Um texto com vários estilos fica com o primeiro.

## Exportar

O painel [Exportar](panel-export.md) escreve SVG padrão, com camadas e tipos de nó do Inkscape, então pode ir e voltar com o Inkscape. Escreve o que você vê, posado no modo de pose. Os textos são elementos `<text>`, ou contornos se "Exportar texto como caminhos" estiver ligado em [Preferências](panel-preferences.md).

## Gradientes dobrados

Nenhum gradiente SVG pode seguir uma curva. Por isso, um gradiente que uma [malha](tool-mesh.md) dobra é escrito como faixas planas finas dentro de um recorte, cerca de 80 KB por forma, que podem aparecer um pouco com muito zoom. Um gradiente que a malha deixa em repouso continua sendo um gradiente real.
