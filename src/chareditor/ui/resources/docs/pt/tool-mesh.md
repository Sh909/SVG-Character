# Deformar com malha e Malha de contorno

Ambas dobram um objeto ou grupo com pontos que você arrasta. O desenho flui suavemente por eles, e o traço segue a borda com sua largura normal. Os gradientes dobram com a forma, também através de todos os objetos de um grupo.

O desenho original fica como estava até Aplicar, então uma deformação sempre pode ser alterada ou removida. Um objeto tem uma malha, de um tipo: Remova-a para usar a outra ferramenta.

Para onde vai uma mudança na malha depende do modo:

- **No modo de pose com uma animação,** um movimento coloca chave na malha no quadro atual, então ela anima.
- **Caso contrário,** a deformação permanece.

Uma peça com malha também pode ser vinculada a um osso: a malha lhe dá forma e o osso a carrega. Para movê-la sem calcular pontos, veja [Gerar movimento](guide-motion.md).

## Deformar com malha

Atalho: `Shift+M`.

Uma grade sobre o objeto, para deformações amplas como uma bandeira ou um achatamento.

Clique em um objeto ou grupo para colocar uma grade nele, e arraste seus pontos.

Controles da ferramenta:

- **Linhas** e **Colunas:** o tamanho da grade. Ao mudá-las, a deformação se mantém o mais próximo que a nova grade permite.
- **Reiniciar:** devolve todos os pontos ao repouso.
- **Aplicar:** incorpora a deformação ao desenho, cujas formas viram caminhos. A malha e suas chaves se vão.
- **Remover:** tira a malha; o desenho volta a como foi desenhado.

## Malha de contorno

Atalho: `Shift+K`.

Pontos que você coloca, para seguir o contorno de uma figura.

Clique em um objeto ou grupo, depois clique para colocar pontos. Perto do contorno eles encaixam nele, e uma prévia mostra onde; dentro do objeto ficam onde você clica. A forma passa exatamente por cada ponto, e adicionar um ponto não muda a forma, em nenhum quadro.

Controles da ferramenta:

- **Pontos** e **Auto:** coloca essa quantidade de pontos ao longo do contorno, cantos primeiro, no lugar dos existentes. Em um grupo, vão ao redor do contorno unido das formas.
- **Reiniciar, Aplicar** e **Remover,** como acima.

## Teclas, em ambas

| Tecla | O que faz |
|---|---|
| Shift+clique, ou arrastar ao redor | Seleciona vários pontos. |
| `Ctrl+A` | Seleciona todos os pontos. |
| Setas | Deslocam os pontos selecionados. Sem nenhum selecionado, `Left` e `Right` vão aos quadros-chave. |
| `Ctrl+Left`, `Ctrl+Right` | Percorrem os quadros. |
| `Delete` | Deformar com malha os devolve ao repouso; Malha de contorno os remove. |
| `Esc` | Desmarca os pontos, depois o objeto. |

## O que saber

- **Aplicar recusa um gradiente dobrado,** porque um caminho não pode contê-lo. Mantenha a malha: ela renderiza e exporta como se vê.
- **Recortes e máscaras não dobram.**
- **Inverter, Simplificar e Separar descartam a malha,** então aplique-a antes.
- Em SVG, um gradiente dobrado é escrito como faixas planas finas. Veja [Arquivos SVG](guide-svg.md).
