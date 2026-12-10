# Linha do tempo

Abra com `Ctrl+Alt+T`. Fica na parte inferior da janela; arraste a borda superior para mudar a altura. Veja [Animação](guide-animation.md) para saber como as chaves funcionam.

## Primeira fileira: a animação

- A lista escolhe a animação, o que entra no modo de pose. **(nenhuma: pose livre)** volta à pose livre de cada esqueleto.
- **Nova, Duplicar, Renomear, Excluir**.
- **fps:** quadros por segundo.
- **quadros:** quanto dura.
- **Laço:** recomeça no fim.
- **Fechar:** as últimas chaves de cada trilha seguem para as primeiras, então um laço não precisa de chave para voltar, e a curva passa suave pela junção.

## Segunda fileira: reproduzir e colocar chaves

- Os botões de quadro primeiro, anterior, próximo e último, **Reproduzir** (`Space`) e **Quadro**. `Ctrl+Left` e `Ctrl+Right` percorrem os quadros, e `Left` e `Right` os quadros-chave.
- **Mostrar ossos:** oculta os ossos na tela para ver a personagem, ou o que estiver animado, sem eles (`Ctrl+Shift+H`).
- **Chave automática:** posar um osso coloca chave no quadro atual. Desligada, as mudanças ficam pendentes até **Chave (K)**, e ir a outro quadro as descarta.
- **Mostrar, Ocultar:** colocam chave de visível ou oculto nos objetos selecionados a partir deste quadro.
- **+ Quadro-chave:** marca este quadro como quadro-chave.
- **Bloqueio ◀, Bloqueio ▶:** colocar chave entre dois quadros-chave primeiro coloca chave na trilha no quadro-chave anterior ou seguinte com o que ela mostrava ali, para que as poses dos quadros-chave não mudem.

## As fileiras

Cada osso ou propriedade animados tem uma fileira. Uma fileira "⇄" é um grupo de alternância, uma "◐" uma propriedade animada e uma "▦" uma malha.

- **Clique em um quadro** para ir até ele, e arraste para percorrer.
- **Arraste uma chave** para movê-la. `Delete` remove a chave selecionada.
- **As chaves mostram como continuam:** losangos são lineares, quadrados arredondados suaves (com um ponto: TCB), círculos suavizados e quadrados em passo.
- **Clique com o botão direito em uma chave** para escolher a interpolação, com Ajustes TCB… para tensão, continuidade e viés, ou Excluir chave.

## A régua

Os quadros-chave são triângulos na régua, com uma linha tracejada através das fileiras.

- **Clique duas vezes em um** para renomeá-lo.
- **Arraste um** para reajustar o tempo: veja [Animação](guide-animation.md).
- **Clique com o botão direito na régua** para adicionar um, e com o botão direito em um para Renomear…, Ativo, Duplicar no quadro…, Excluir quadro-chave e Excluir quadro-chave e suas chaves.
