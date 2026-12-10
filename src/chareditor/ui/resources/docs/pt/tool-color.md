# Gradiente, Conta-gotas, Balde de tinta

## Gradiente

Atalho: `G` ou `Ctrl+F1`.

Arraste sobre os objetos selecionados para lhes dar um gradiente. Sua linha aparece na tela, com uma alça por parada na cor da parada.

- **Arraste as alças** para editar. Shift encaixa em 15°, e Shift+arrastar em um centro radial move o foco.
- **Clique duas vezes na linha** para adicionar uma parada.
- **Clique em uma parada**, também nas das pontas, **e depois em uma cor da paleta** para colori-la, ou **clique duas vezes** para escolher uma cor.
- `Delete` remove a parada selecionada, enquanto restarem duas.

[Preenchimento e traço](panel-fill-stroke.md) também lista as paradas. Os gradientes também dobram com as [malhas](tool-mesh.md).

## Conta-gotas

Atalho: `D` ou `F7`.

**Clique** pega a cor visível sob o ponteiro como preenchimento da seleção, ou dos novos objetos quando nada está selecionado. **Shift+clique** define o traço em vez disso. **Arrastar** tira a média de um círculo, e **Alt** pega a cor inversa.

## Balde de tinta

Atalho: `U` ou `Shift+F7`.

**Clique** dentro de uma área fechada por preenchimentos ou traços para criar ali um caminho preenchido, com o preenchimento atual e sem traço, no topo da camada atual. Clicar em um objeto preenche sua parte visível. **Shift+clique** adiciona a área ao caminho selecionado, e **Ctrl+clique** define o preenchimento do objeto clicado.

Trabalha com os contornos vetoriais, então o resultado é exato. Uma área aberta para a borda da página é recusada.

Controles da ferramenta:

- **Aumentar/reduzir:** amplia a área, ou a reduz com um valor negativo.
