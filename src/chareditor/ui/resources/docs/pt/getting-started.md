# Primeiros passos

O Character Editor cria recursos SVG para jogos, como personagens, objetos e elementos de interface, e os anima com ossos 2D. Sua disposição é como a do Inkscape e mantém seus atalhos, então quem usa o Inkscape vai se sentir em casa.

## Seu primeiro personagem animado

1. **Desenhe as partes.** Pressione `R` para a ferramenta [Retângulo](tool-shapes.md) e arraste na página; depois `E` para a Elipse. Clique em uma cor da paleta inferior para preencher o que está selecionado, e Shift+clique para definir o traço.
2. **Agrupe o que se move junto.** Pressione `S` para o [Seletor](tool-select.md), selecione alguns objetos, clique com o botão direito neles e escolha Agrupar.
3. **Construa um esqueleto.** Pressione `J` para a ferramenta [Osso](tool-bone.md) e arraste de uma articulação até a seguinte. Arrastar a partir da ponta de um osso cria um filho conectado.
4. **Vincule o desenho.** Com o Seletor, selecione uma parte, dê Shift+clique no osso dela e pressione `Ctrl+P`. Veja [Esqueletos e vínculos](guide-skeleton.md).
5. **Anime.** Na [Linha do tempo](panel-timeline.md) pressione Nova. Vá a um quadro e, com a ferramenta [Pose](tool-pose.md) (`O`), arraste um osso: com Chave automática ligada, fica uma chave ali. Pressione Reproduzir para assistir.
6. **Ou gere o movimento.** Selecione um objeto e use Animação ▸ Gerar movimento… para uma [onda, uma flutuação, um pulso ou um balanço](guide-motion.md), sem calcular chaves.
7. **Exporte.** Pressione `Ctrl+Shift+X` para o painel [Exportar](panel-export.md): um GIF, quadros ou uma folha de sprites para Godot ou Unity.

Salve seu trabalho com `Ctrl+S`. Os projetos são arquivos `.chrproj`.

## Dois modos

- O **modo de edição** é onde você desenha e constrói esqueletos.
- O **modo de pose** (`Ctrl+Tab`) é onde você posa e anima. Posar nunca muda o desenho: só muda como ele é mostrado, e Restaurar pose de vínculo traz tudo de volta.

Escolher uma animação na Linha do tempo entra no modo de pose. As ferramentas Pose, Zoom, Medir, Deformar com malha e Malha de contorno funcionam nele; as outras voltam ao modo de edição.

## Para onde ir agora

- [A interface](interface.md): as partes da janela.
- [Menus](menus.md): o que cada entrada de menu faz.
- [Atalhos de teclado](shortcuts.md): todos em uma página.
- Pesquise com a caixa no canto superior esquerdo desta janela (`Ctrl+F`).
