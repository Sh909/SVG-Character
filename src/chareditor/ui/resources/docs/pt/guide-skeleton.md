# Esqueletos e vínculos

Um documento pode ter vários esqueletos independentes. No **modo de edição** você desenha e os constrói com a [ferramenta Osso](tool-bone.md); no **modo de pose** (`Ctrl+Tab`) você os posa com a [ferramenta Pose](tool-pose.md). Posar nunca muda o desenho, e Esqueleto ▸ Restaurar pose de vínculo traz tudo de volta.

## Vínculo rígido

Para partes que não dobram, como um antebraço.

Com o Seletor, selecione os objetos ou grupos, dê Shift+clique no osso e pressione `Ctrl+P` (Esqueleto ▸ Vincular ao osso), ou use o painel [Ossos](panel-bones.md). Desvincular do osso os libera.

Antes, mova o centro de rotação para a articulação: veja o [Seletor](tool-select.md).

## Vínculo suave

Para uma forma contínua, como um braço inteiro ou uma cauda.

Selecione a forma e pressione `Ctrl+Alt+P` (Esqueleto ▸ Vincular suave ao esqueleto). Todos os ossos do esqueleto do osso selecionado, ou do único existente, a dobram. Os pesos são automáticos, pela distância aos ossos em repouso, então editar o desenho nunca os estraga, e não são necessários nós extras.

## Bom saber

- Poses e chaves são guardadas em relação à pose de repouso, então mover ou orientar um osso no modo de edição depois de animar se aplica a todas as chaves.
- Desagrupar um grupo vinculado a um osso vincula cada um de seus filhos em seu lugar.
- A exportação SVG escreve o que você vê, posado no modo de pose. O esqueleto em si é salvo no projeto `.chrproj`.
- Projetos salvos por versões antigas são convertidos ao abrir e ficam iguais. Depois de salvos de novo, não abrem mais nessas versões antigas.
