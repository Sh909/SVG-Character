# Troca de sprites e lip-sync

## Chaves de visibilidade

Selecione objetos em [Camadas e objetos](panel-layers.md), e pressione **Mostrar** ou **Ocultar** na Linha do tempo para alterná-los a partir do quadro atual. Antes da primeira chave de visibilidade de um objeto, ele aparece como o desenho guarda.

## Grupos de alternância

A forma mais fácil de trocar sprites, como formas de boca, mãos abertas e fechadas ou olhos.

1. Coloque as variantes da parte em um grupo.
2. Use Objeto ▸ Grupo de alternância, ou clique com o botão direito nele no painel Camadas. Ele passa a mostrar só um filho; os outros ficam em cinza no painel.
3. Escolha o filho mostrado com botão direito ▸ Mostrar na alternância no painel Camadas, ou com Objeto ▸ Próximo filho da alternância (`Alt+.`) e Filho anterior da alternância (`Alt+,`), no grupo ou em um dos filhos.

No modo de pose com uma animação, cada mudança coloca chave no quadro atual, em uma fileira "⇄" da Linha do tempo; passe o ponteiro sobre uma chave para ver o filho que ela mostra. Caso contrário, muda o filho que o grupo mostra por padrão. Ossos, recortes e exportação funcionam como em qualquer grupo.

## Lip-sync

Animação ▸ Importar lip-sync…:

1. Selecione o grupo de alternância da boca.
2. Abra um arquivo `.pgo` do Papagayo ou um arquivo do Rhubarb Lip Sync (`.tsv`, `.xml`, `.json`). O Rhubarb cria um automaticamente a partir de um `.wav`.
3. Uma tabela mostra cada fonema com a boca correspondente, preenchida pelo nome, sem diferenciar maiúsculas; `rest`, `X` e `closed` contam como a mesma forma. Mude qualquer uma, ou escolha "manter a boca anterior".

As chaves começam no quadro escolhido, o atual por padrão, e substituem as chaves do grupo nesse trecho. A animação cresce se necessário. O som não é reproduzido.
