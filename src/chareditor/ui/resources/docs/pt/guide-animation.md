# Animação

As animações pertencem ao documento, então uma animação pode mover vários esqueletos, como um personagem e sua arma. Crie-as na [Linha do tempo](panel-timeline.md).

## Chaves

Com **Chave automática** ligada, o padrão, posar um osso coloca chave no quadro atual. Desligada, as mudanças ficam pendentes até Inserir chave (`K`), que coloca chave no osso selecionado e nos alterados; ir a outro quadro descarta o que não recebeu chave.

Entre as chaves, a pose é interpolada. Antes da primeira chave e depois da última, vale a mais próxima. Para um laço que não precisa de chave para voltar, ligue **Fechar** na Linha do tempo.

## Interpolação

Clique com o botão direito em uma chave para escolher como ela segue até a próxima:

- **Suave (limitado):** o padrão. Uma curva suave pelas chaves que nunca as ultrapassa, então não quica.
- **Suave (TCB):** uma curva suave moldada pela tensão, continuidade e viés da chave, de -1 a 1, em Ajustes TCB…. Com tudo em 0, pode passar um pouco de um pico.
- **Linear, Suavizar entrada e saída** ou **Passo (manter)**.

## O que pode ser animado

- **Ossos,** com a ferramenta Pose.
- **Malhas,** com as [ferramentas de malha](tool-mesh.md): um movimento coloca chave no quadro atual.
- **Opacidade e cores planas,** para flashes de dano, esmaecimentos e mudanças de cor: no modo de pose com uma animação, mudar a opacidade, um preenchimento plano ou um traço plano dos objetos selecionados coloca chave no quadro atual, em vez de mudar o desenho. Vale para o painel, a paleta e o conta-gotas. A opacidade de um grupo multiplica a de tudo que há nele. Gradientes e "sem tinta" não são animados: essas mudanças continuam editando o desenho, como a largura do traço.
- **Visibilidade e troca de sprites:** veja [Troca de sprites e lip-sync](guide-swaps.md).

Para que o movimento seja calculado para você, veja [Gerar movimento](guide-motion.md).

## Quadros-chave

Marcas com nome para as poses principais de uma animação, como contato e passagem, como no Synfig. Aparecem como triângulos na régua. Adicione um com **+ Quadro-chave**, ou clicando com o botão direito na régua. Um quadro-chave não adiciona chaves por si só. `Left` e `Right` saltam entre eles.

- **Arraste um quadro-chave para reajustar o tempo:** as chaves no seu quadro se movem com ele, as chaves entre ele e os quadros-chave vizinhos são esticadas ou comprimidas no tempo, a partir do quadro 0 quando não há nenhum antes, e depois do último quadro-chave se deslocam com ele. Chaves comprimidas em um mesmo quadro ficam em uma. Quadros-chave inativos, em cinza, movem-se sozinhos.
- **Duplicar no quadro…** coloca chave em todas as trilhas em outro quadro com o que o quadro-chave mostra.
- **Bloqueio ◀ e Bloqueio ▶,** ligados por padrão e lembrados: colocar chave entre dois quadros-chave primeiro coloca chave na trilha no quadro-chave anterior ou seguinte com o que ela mostrava ali, para que as poses dos quadros-chave não mudem.

## Reproduzir

Use o botão Reproduzir ou `Space`. `Ctrl+Left` e `Ctrl+Right` percorrem os quadros.
