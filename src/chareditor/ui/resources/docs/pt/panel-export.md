# Exportar

Abra com `Ctrl+Shift+E` para a aba Imagem, ou `Ctrl+Shift+X` para a aba Animação. Exportar… no menu do botão direito também abre. Exporta o que o documento mostra: a pose, o quadro e as malhas.

## A área

Como no Inkscape, os botões escolhem o que exportar:

- **Página**.
- **Desenho:** tudo o que aparece.
- **Seleção:** os objetos selecionados. Não pode ser escolhida sem nada selecionado, e abrir o painel com objetos selecionados começa nela.
- **Personalizada:** os números **X, Y, W, H**. Digitar um número muda para ela.

**Só os objetos selecionados** oculta todo o resto, também dentro de uma área maior.

## Aba Imagem

- **Escala:** pixels por unidade do documento. **Tamanho** mostra o resultado em pixels.
- **Formato:** PNG, WebP (sem perdas) ou SVG (vetorial).
- **Fundo:** Transparente, Branco, Preto ou Personalizado…. Um SVG não tem.
- **Arquivo**, **Procurar…** e **Exportar**.

## Aba Animação

Marque uma ou várias animações; a ativa começa marcada.

- **Primeiro quadro, Último quadro:** o intervalo.
- **Imagens:** quantas tirar do intervalo, distribuídas por igual; Todas tira cada quadro. A linha abaixo lista os quadros e a velocidade. Arquivos animados e folhas tocam na velocidade que mantém a duração. Uma animação em laço deixa de fora o fim do intervalo, para o laço não engasgar; uma que toca uma vez mantém o primeiro e o último quadro.
- A **área**. Em uma animação, Desenho e Seleção abrangem o desenho em todos os quadros, para ele não pular; só Personalizada mostra números.
- **Formato:** veja abaixo.
- **Escala**.
- **Margem interna:** pixels transparentes ao redor do desenho, quando a área é ajustada.
- **Espaçamento, Colunas:** o intervalo entre as células de uma folha, e quantas na largura. Auto a deixa mais ou menos quadrada.
- **Fundo**.
- **Pasta, Nome do arquivo** e **Exportar**.

## Formatos

| Formato | O que escreve |
|---|---|
| GIF (256 cores) | Um arquivo animado por animação. Não tem transparência suave, então escolha um fundo para bordas limpas. |
| APNG (alfa completo) | Um arquivo animado, com cor e transparência completas. É salvo como `.png`, que qualquer visualizador abre: um APNG é um PNG que se anima. Uma folha exportada na mesma pasta recebe o mesmo nome, então use uma pasta para cada um. |
| WebP (arquivo pequeno) | Um arquivo animado, sem perdas, com cor e transparência completas. |
| Quadros PNG | Um PNG por imagem. |
| Quadros SVG | Um arquivo vetorial por imagem. |
| Folha + Godot | Uma folha de sprites por animação e um `.tres`, um recurso SpriteFrames do Godot 4 com cada animação, seus fps e laço. Mantenha os PNG ao lado dele, e use-o em um AnimatedSprite2D. |
| Folha + Unity | Uma folha de sprites por animação com seu `.png.meta`, importada como Sprite (Multiple) e já fatiada, com o pivô no centro. Selecione os sprites e arraste-os para a cena para criar um clipe. |
| Folha + JSON | Uma folha de sprites com dados "JSON Hash" do TexturePacker, que o Phaser e a maioria dos importadores de motores leem. |

Nomes de arquivo e pastas seguem o projeto até você mudá-los. O resultado, ou o motivo da falha, aparece no fim da aba.
