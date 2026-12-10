# Gerar movimento

Animação ▸ Gerar movimento… coloca chaves de um movimento nos objetos selecionados ou no osso selecionado, então nenhum ponto precisa ser calculado à mão. Escolha antes uma animação na [Linha do tempo](panel-timeline.md). É um só passo de desfazer.

Um objeto sem malha recebe uma de 16 pontos no contorno. Para controlar os pontos, crie antes a [malha](tool-mesh.md).

## Os movimentos

| Movimento | O que faz | Em um osso |
|---|---|---|
| Onda | As cristas percorrem o objeto, como uma bandeira. | Não disponível |
| Flutuar | Tudo se move junto. | Move o osso |
| Pulso | Cresce e encolhe a partir do centro, como ao respirar. | Escala o osso |
| Balanço | Um lado fica parado e o outro oscila, curvando-se como a grama. | Gira o osso |

## As opções

- **Quantidade:** quanto, em unidades da página. Em um osso, um Balanço é em graus e um Pulso em porcentagem.
- **Ciclos:** quantas vezes se repete nos quadros escolhidos.
- **Ondas:** quantas ondas cabem na largura do objeto.
- **Direção:** para onde se move na página; 0 é a direita e 90 é para baixo. O lado parado fica um quarto de volta no sentido horário a partir dela: indo para baixo é a esquerda, para a direita a base, para a esquerda o topo, e para cima a direita.
- **Um lado fica parado:** a onda cresce a partir desse lado, como uma bandeira no mastro.
- **Primeiro quadro, Último quadro:** o trecho a preencher. As chaves já existentes são substituídas.
- **Chave a cada:** com que frequência colocar uma chave. Menos chaves são mais fáceis de editar, e os quadros intermediários são interpolados.
- **Adicionar às chaves já existentes:** sobrepõe, para que algo possa flutuar e ondular ao mesmo tempo.

## Laços

Todo movimento volta aonde começou. Sobre uma animação em laço inteira, ele liga **Fechar** na Linha do tempo, então ela repete sem saltos, por mais distantes que estejam as chaves.
