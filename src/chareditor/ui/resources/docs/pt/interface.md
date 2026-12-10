# A interface

## As partes da janela

- **Menus**, bem no topo: veja [Menus](menus.md).
- **Barra de comandos**, abaixo deles: os comandos mais comuns como botões.
- **Barra de controles da ferramenta**, abaixo dela: as opções da ferramenta atual. Muda com a ferramenta.
- **Caixa de ferramentas**, à esquerda: todas as [ferramentas](tool-select.md).
- **Tela**, no meio: a página, sobre um xadrez que representa a transparência.
- **Painéis encaixados**, à direita, em abas.
- **Paleta**, abaixo da tela: clique em uma cor para definir o preenchimento da seleção, e Shift+clique para o traço. A amostra riscada significa nenhum. Com uma parada de gradiente selecionada, ela colore a parada.
- **Linha do tempo**, embaixo: veja [Linha do tempo](panel-timeline.md).
- **Barra de status**, bem embaixo: o preenchimento e o traço da seleção, a camada atual, mensagens, a posição do cursor e um campo de zoom editável.

Mostre ou oculte as barras em Ver ▸ Mostrar/Ocultar.

## Navegar pela tela

| Ação | Como |
|---|---|
| Deslocar a vista | Arrastar com o botão do meio, ou Espaço + arrastar |
| Aproximar ou afastar | Roda do mouse, ou `+` e `-` |
| Zoom na seleção, no desenho, na página | `3`, `4`, `5` |
| Zoom 1:1, centralizar a página | `1`, `Ctrl+4` |

## A barra de espaço e as setas

**Espaço** reproduz ou pausa a animação. Segure e arraste na tela para deslocar a vista: soltar depois de arrastar não reproduz.

**Esquerda** e **Direita** vão ao quadro-chave anterior e ao próximo, e **Ctrl+Esquerda** e **Ctrl+Direita** ao quadro anterior e ao próximo. Mas aquilo em que você está trabalhando vem primeiro:

- Com o [Seletor](tool-select.md) e objetos selecionados, as setas sozinhas os movem. Desmarque com `Esc` para usar as setas na linha do tempo.
- Com uma [ferramenta de malha](tool-mesh.md) e pontos selecionados, as setas sozinhas os deslocam.
- Ao digitar um [texto](tool-text.md), elas movem o cursor, e Espaço digita um espaço.
- Em um campo de número ou texto, elas editam esse campo; pressione Enter ou clique na tela para terminar.
- Durante um arraste, ou enquanto `G`, `R`, `S` ou `E` atuam em um osso, elas não fazem nada, para que o quadro não mude no meio.

## Modificadores ao arrastar

- **Shift** mantém as proporções (formas, alças de escala) ou encaixa ângulos em 15° (rotação, polígonos, a caneta).
- **Ctrl** desenha formas a partir do centro e limita os movimentos a um eixo.

## O menu do botão direito

Clique com o botão direito em um objeto: ele é selecionado, a menos que já faça parte da seleção, e um menu oferece Recortar, Copiar, Colar, Colar no lugar, Duplicar, Excluir, Agrupar, Desagrupar, a ordem na pilha, Espelhar, Girar, Exportar…, Caminho e Recorte e máscara, além do vínculo quando o documento tem um esqueleto. Clique com o botão direito na tela vazia para ver o menu do que está selecionado, ou Colar e Selecionar tudo quando não há nada.

Funciona com a maioria das ferramentas, mas não ao digitar um texto ou desenhar com a caneta. A ferramenta Zoom afasta em vez disso, e as ferramentas Osso e Pose mostram o menu do osso clicado.

## Painéis

Feche um painel pelo × da aba, ou pela barra de título quando estiver sozinho ou flutuando, e abra-o de novo pelo menu. Arraste o separador entre painéis para redimensioná-los, também para deixar a linha do tempo mais alta ou mais baixa. Arraste uma aba para levar um painel a outro lugar. O aplicativo lembra quais painéis estão abertos e seus tamanhos.

## Encaixe

Ligue e desligue com o botão do ímã à direita da barra de controles da ferramenta, ou com `%`. A seta ao lado do botão, e Ver ▸ Encaixe, escolhem em que encaixar: Grade, Nós, Bordas de objetos, Caixas delimitadoras e Página.

Mover, escalar, desenhar formas, cliques da caneta e arrastar nós ou alças encaixam. Pontos vencem bordas, um marcador laranja mostra o alvo e a grade só conta enquanto está visível. A distância é definida em [Preferências](panel-preferences.md).

## Desfazer

Quase tudo pode ser desfeito com `Ctrl+Z` e refeito com `Ctrl+Shift+Z` ou `Ctrl+Y`. Um arraste inteiro é um passo, assim como vários toques seguidos nas setas.
