# Limitações conhecidas

## Malhas

- Recortes e máscaras não dobram.
- A largura do traço permanece constante.
- Aplicar recusa um gradiente dobrado.
- Inverter, Simplificar e Separar descartam a malha: aplique-a antes.
- A ferramenta Nó edita os nós em repouso.
- Os pontos de malha ainda não podem seguir ossos.

## Ossos

- Com Vincular suave, dobras além de cerca de 120° beliscam a forma.
- Gradientes, recortes e máscaras não dobram com ossos suaves, e a largura do traço permanece constante.
- Não há pesos manuais, nem cinemática inversa ainda.
- O recorte de um grupo não segue um filho vinculado que se afasta do grupo.
- Girar ossos de pais com escala não uniforme pode inclinar eles.

## Animação

- Não há papel cebola nem alças de suavização Bézier.
- As chaves são editadas uma de cada vez.
- Gradientes não são animados.
- A opacidade de um grupo multiplica cada elemento, então peças sobrepostas transparecem umas através das outras ao esmaecer.
- O painel Camadas deixa em cinza os filhos de alternância pelo filho guardado, não o animado.
- O som do lip-sync não é reproduzido.

## Arquivos

- A importação SVG ignora texto fluido, imagens, filtros, padrões, marcadores e tracejados, e avisa.
- Um GIF não tem transparência suave.
- A exportação para Unity cria sprites fatiados, mas ainda nenhum AnimationClip.

## Edição

- Não há alças de inclinação; use [Transformar](panel-transform.md).
- Unir só funciona em dois nós finais do mesmo caminho.
- A tinta do traço é editada como cor plana no painel.
- Colar desloca a cópia em vez de colar no cursor.
