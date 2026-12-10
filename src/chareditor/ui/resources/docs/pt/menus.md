# Menus

Cada entrada de cada menu. Os painéis que um menu abre têm página própria.

## Arquivo

| Entrada | Atalho | O que faz |
|---|---|---|
| Novo | `Ctrl+N` | Inicia um projeto vazio. |
| Abrir… | `Ctrl+O` | Abre um projeto `.chrproj`, ou um `.svg` como documento novo não salvo. |
| Salvar | `Ctrl+S` | Salva o projeto. |
| Salvar como… | `Ctrl+Shift+S` | Salva o projeto com outro nome. |
| Importar… | `Ctrl+I` | Adiciona um SVG a este documento, com um grupo por camada do SVG. Veja [Arquivos SVG](guide-svg.md). |
| Exportar… | `Ctrl+Shift+E` | Abre o painel [Exportar](panel-export.md) na aba Imagem. |
| Exportar animação… | `Ctrl+Shift+X` | Abre o painel Exportar na aba Animação. |
| Propriedades do documento… | `Ctrl+Shift+D` | Abre [Propriedades do documento](panel-document.md). |
| Sair | `Ctrl+Q` | Fecha o aplicativo, perguntando antes sobre alterações não salvas. |

## Editar

| Entrada | Atalho | O que faz |
|---|---|---|
| Desfazer | `Ctrl+Z` | Desfaz o último passo. |
| Refazer | `Ctrl+Shift+Z` | Refaz (`Ctrl+Y` também funciona). |
| Recortar | `Ctrl+X` | Copia a seleção e a exclui. |
| Copiar | `Ctrl+C` | Copia a seleção. |
| Colar | `Ctrl+V` | Cola, um pouco afastado do original. |
| Colar no lugar | `Ctrl+Alt+V` | Cola onde o original estava. |
| Duplicar | `Ctrl+D` | Copia a seleção logo acima dela mesma. |
| Excluir | `Del` | Exclui a seleção (`Backspace` também funciona). |
| Selecionar tudo | `Ctrl+A` | Seleciona todos os objetos que não estão ocultos nem bloqueados, em todas as camadas. |
| Desmarcar | | Não seleciona nada (`Esc` com o Seletor). |
| Ajustar página à seleção | `Ctrl+Shift+R` | Ajusta a página à seleção, ou ao desenho se nada estiver selecionado. |
| Preferências… | `Ctrl+Shift+P` | Abre [Preferências](panel-preferences.md). |
| Permitir conexão de IA | | Deixa uma IA editar o documento aberto. Veja [IA e linha de comando](ai-and-cli.md). |

## Ver

| Entrada | Atalho | O que faz |
|---|---|---|
| Zoom ▸ Aproximar | `+` | Aproxima a vista. |
| Zoom ▸ Afastar | `-` | Afasta a vista. |
| Zoom ▸ Zoom 1:1 | `1` | Uma unidade do documento é um pixel da tela. |
| Zoom ▸ Zoom na seleção | `3` | Encaixa a seleção na vista. |
| Zoom ▸ Zoom no desenho | `4` | Encaixa todo o desenho na vista. |
| Zoom ▸ Zoom na página | `5` | Encaixa a página na vista. |
| Zoom ▸ Centralizar página | `Ctrl+4` | Centraliza a página sem mudar o zoom. |
| Mostrar/Ocultar ▸ Barra de comandos | | Mostra ou oculta a barra de comandos. |
| Mostrar/Ocultar ▸ Barra de controles da ferramenta | | Mostra ou oculta as opções da ferramenta. |
| Mostrar/Ocultar ▸ Caixa de ferramentas | | Mostra ou oculta as ferramentas. |
| Mostrar/Ocultar ▸ Réguas | `Ctrl+R` | Mostra ou oculta as réguas. |
| Mostrar/Ocultar ▸ Paleta | | Mostra ou oculta as cores. |
| Mostrar/Ocultar ▸ Barra de status | | Mostra ou oculta a barra de status. |
| Grade da página | `#` | Mostra ou oculta a grade. |
| Encaixe ▸ Ativar encaixe | `%` | Liga e desliga o [encaixe](interface.md). |
| Encaixe ▸ Grade | | Encaixa na grade, enquanto visível. |
| Encaixe ▸ Nós | | Encaixa nos nós dos caminhos. |
| Encaixe ▸ Bordas de objetos | | Encaixa nos contornos. |
| Encaixe ▸ Caixas delimitadoras | | Encaixa em cantos, pontos médios e centros das caixas. |
| Encaixe ▸ Página | | Encaixa na página. |

## Camada

| Entrada | Atalho | O que faz |
|---|---|---|
| Camadas e objetos… | `Ctrl+Shift+L` | Abre [Camadas e objetos](panel-layers.md). |
| Adicionar camada | `Ctrl+Shift+N` | Adiciona uma camada. |
| Renomear camada… | | Renomeia a camada atual. |
| Duplicar camada atual | | Copia a camada atual com o que ela contém. |

## Objeto

| Entrada | Atalho | O que faz |
|---|---|---|
| Camadas e objetos… | `Ctrl+Shift+L` | Abre esse painel. |
| Preenchimento e traço… | `Ctrl+Shift+F` | Abre [Preenchimento e traço](panel-fill-stroke.md). |
| Texto e fonte… | `Ctrl+Shift+T` | Abre [Texto e fonte](panel-text.md). |
| Transformar… | `Ctrl+Shift+M` | Abre [Transformar](panel-transform.md). |
| Alinhar e distribuir… | `Ctrl+Shift+A` | Abre [Alinhar e distribuir](panel-align.md). |
| Agrupar | `Ctrl+G` | Coloca os objetos selecionados em um grupo. |
| Desagrupar | `Ctrl+Shift+G` | Dissolve os grupos selecionados (`Ctrl+U` também funciona). |
| Grupo de alternância | | Faz um grupo mostrar um filho de cada vez. Veja [Troca de sprites](guide-swaps.md). |
| Próximo filho da alternância | `Alt+.` | Mostra o próximo filho. |
| Filho anterior da alternância | `Alt+,` | Mostra o filho anterior. |
| Recorte ▸ Definir recorte | | Mostra só o que está dentro do objeto superior. Veja [Recorte e máscara](guide-clip-mask.md). |
| Recorte ▸ Liberar recorte | | Devolve o recorte ao desenho. |
| Máscara ▸ Definir máscara | | Usa o brilho do objeto superior como opacidade. |
| Máscara ▸ Liberar máscara | | Devolve a máscara ao desenho. |
| Subir ao topo | `Home` | Coloca a seleção acima de tudo em sua camada. |
| Subir | `PgUp` | Sobe um passo. |
| Baixar | `PgDown` | Desce um passo. |
| Baixar para o fundo | `End` | Coloca abaixo de tudo em sua camada. |
| Girar 90° horário | `Ctrl+]` | Gira no sentido horário. |
| Girar 90° anti-horário | `Ctrl+[` | Gira no sentido anti-horário. |
| Espelhar na horizontal | `H` | Espelha da esquerda para a direita. |
| Espelhar na vertical | `V` | Espelha de cima para baixo. |

## Caminho

Tudo isto é explicado em [Caminhos e booleanas](guide-paths.md).

| Entrada | Atalho | O que faz |
|---|---|---|
| Objeto para caminho | `Ctrl+Shift+C` | Transforma formas e textos em caminhos editáveis. |
| Traço para caminho | `Ctrl+Alt+C` | Transforma um traço em uma forma preenchida. |
| União | `Ctrl++` | Une os objetos em um só. |
| Diferença | `Ctrl+-` | Corta o objeto superior do que está abaixo. |
| Interseção | `Ctrl+*` | Mantém o que eles compartilham. |
| Exclusão | `Ctrl+^` | Mantém o que eles não compartilham. |
| Divisão | `Ctrl+/` | Corta os objetos de baixo em peças preenchidas ao longo do superior. |
| Cortar caminho | `Ctrl+Alt+/` | Divide seus contornos ao longo do superior. |
| Combinar | `Ctrl+K` | Junta objetos em um só caminho. |
| Separar | `Ctrl+Shift+K` | Coloca cada subcaminho em seu próprio caminho. |
| Simplificar | `Ctrl+L` | Remove nós, mantendo os cantos vivos. |
| Inverter | | Inverte a direção do caminho. |

## Texto

| Entrada | Atalho | O que faz |
|---|---|---|
| Texto e fonte… | `Ctrl+Shift+T` | Abre [Texto e fonte](panel-text.md). |

## Esqueleto

| Entrada | Atalho | O que faz |
|---|---|---|
| Modo de pose | `Ctrl+Tab` | Alterna entre editar e posar. |
| Mostrar ossos | `Ctrl+Shift+H` | Mostra ou oculta os ossos. |
| Vincular ao osso | `Ctrl+P` | Faz os objetos selecionados seguirem o osso selecionado. Veja [Esqueletos e vínculos](guide-skeleton.md). |
| Vincular suave ao esqueleto | `Ctrl+Alt+P` | Faz os ossos do esqueleto dobrarem uma forma. |
| Desvincular do osso | | Libera os objetos selecionados. |
| Restaurar pose de vínculo | | Devolve os ossos ao repouso. |
| Ossos… | `Ctrl+Shift+J` | Abre o painel [Ossos](panel-bones.md). |

## Animação

| Entrada | Atalho | O que faz |
|---|---|---|
| Reproduzir / Pausar | `Space` | Reproduz ou pausa a animação. Segurar e arrastar na tela desloca a vista. |
| Quadro anterior | `Ctrl+Left` | Volta um quadro. |
| Próximo quadro | `Ctrl+Right` | Avança um quadro. |
| Inserir chave | `K` | Coloca chave no osso selecionado e nos alterados. |
| Chave automática | | Coloca chave em cada pose ao fazê-la. |
| Adicionar quadro-chave | | Marca este quadro como quadro-chave. Veja [Animação](guide-animation.md). |
| Quadro-chave anterior | `Left` | Vai ao quadro-chave anterior. Veja [A interface](interface.md) para saber quando uma ferramenta usa as setas. |
| Próximo quadro-chave | `Right` | Vai ao quadro-chave seguinte. |
| Bloquear quadro-chave passado | | Mantém o que o quadro-chave anterior mostra ao colocar chaves depois dele. |
| Bloquear quadro-chave futuro | | Mantém o que o quadro-chave seguinte mostra ao colocar chaves antes dele. |
| Gerar movimento… | | Coloca chaves de onda, flutuação, pulso ou balanço. Veja [Gerar movimento](guide-motion.md). |
| Importar lip-sync… | | Coloca chaves em uma boca a partir de um arquivo Papagayo ou Rhubarb. Veja [Troca de sprites](guide-swaps.md). |
| Linha do tempo… | `Ctrl+Alt+T` | Abre a [Linha do tempo](panel-timeline.md). |

## Ajuda

| Entrada | Atalho | O que faz |
|---|---|---|
| Documentação | | Abre esta janela. |
| Sobre | | Diz o que é o programa. |
