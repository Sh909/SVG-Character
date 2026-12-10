# Osso

Atalho: `J`.

Constrói esqueletos. Veja [Esqueletos e vínculos](guide-skeleton.md) para saber como funcionam com o desenho.

## Com o mouse

- **Arraste** para criar um osso. A partir da ponta de um osso cria um filho conectado; em outro lugar, um filho do osso selecionado ou, sem osso selecionado, o primeiro osso de um novo esqueleto.
- **Arraste um osso** para movê-lo, e **Alt+arraste sua ponta** para mudar direção e comprimento. Shift encaixa em 15°, e os ossos encaixam nos pivôs.
- Um osso que não começa na ponta do pai mostra uma linha tracejada até essa ponta, como no Blender, para você ver de onde ele pende.

## Teclas

Com um osso selecionado:

| Tecla | O que faz |
|---|---|
| `G` | Move o osso com o ponteiro. Com o encaixe ligado, a cabeça gruda na cauda de outro osso, e clicar ali o torna filho conectado desse osso. |
| `R` | Pergunta se gira em torno da cabeça ou da cauda, e depois gira com o ponteiro. Shift encaixa em 15°. |
| `S` | Muda o comprimento. |
| `E` | Extruda um novo osso a partir da ponta. |
| `Shift+D` | Duplica com os filhos. |
| `Alt+F` | Faz apontar para o lado oposto. |
| `Delete` | Remove com os filhos. |

Enquanto `G`, `R`, `S` ou `E` atuam, digite um valor (distância, graus, fator ou comprimento) e pressione `X` ou `Y` para bloquear um eixo; `Backspace` corrige. Clique ou `Enter` confirma; `Esc` ou botão direito cancela. Cada um é um passo de desfazer.

## O menu do botão direito

Clique com o botão direito em um osso:

- **Remover pai:** vira um osso raiz e fica onde está.
- **Conectar ao pai:** move a cabeça para a cauda do pai.
- **Definir pai:** qualquer osso do esqueleto que não seja seu filho; fica onde está.
- **Mover (G), Girar (R), Comprimento (S), Extrudar (E), Duplicar (Shift+D)**.
- **Subdividir:** uma cadeia sobre a mesma linha. O desenho vinculado e as chaves ficam com a primeira peça.
- **Trocar direção (Alt+F)**.
- **Simetrizar (.L / .R):** espelha um osso chamado `.L` ou `.R`, e seus filhos, em relação ao primeiro osso raiz. Execute de novo depois de editar um lado.
- **Renomear…** e **Excluir osso**.
