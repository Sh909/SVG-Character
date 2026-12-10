# Esporta

Aprilo con `Ctrl+Shift+E` per la scheda Immagine, o `Ctrl+Shift+X` per la scheda Animazione. Anche Esporta… nel menu del clic destro lo apre. Esporta ciò che il documento mostra: la posa, il fotogramma e le mesh.

## L'area

Come in Inkscape, i pulsanti scelgono cosa esportare:

- **Pagina**.
- **Disegno:** tutto ciò che si vede.
- **Selezione:** gli oggetti selezionati. Non si può scegliere senza nulla selezionato, e aprire il pannello con oggetti selezionati parte da essa.
- **Personalizzata:** i numeri **X, Y, W, H**. Digitare un numero passa a essa.

**Solo oggetti selezionati** nasconde tutto il resto, anche dentro un'area più grande.

## Scheda Immagine

- **Scala:** pixel per unità del documento. **Dimensione** mostra il risultato in pixel.
- **Formato:** PNG, WebP (senza perdita) o SVG (vettoriale).
- **Sfondo:** Trasparente, Bianco, Nero o Personalizzato…. Un SVG non ne ha.
- **File**, **Sfoglia…** ed **Esporta**.

## Scheda Animazione

Spunta una o più animazioni; quella attiva parte spuntata.

- **Primo fotogramma, Ultimo fotogramma:** l'intervallo.
- **Immagini:** quante prenderne dall'intervallo, distribuite in modo uniforme; Tutte prende ogni fotogramma. La riga sotto elenca i fotogrammi e la velocità. I file animati e i fogli si riproducono alla velocità che conserva la durata. Un'animazione in ciclo lascia fuori la fine dell'intervallo, così il ciclo non scatta; una riprodotta una volta conserva il primo e l'ultimo fotogramma.
- L'**area**. In un'animazione, Disegno e Selezione comprendono il disegno in ogni fotogramma, così non salta; solo Personalizzata mostra numeri.
- **Formato:** vedi sotto.
- **Scala**.
- **Margine interno:** pixel trasparenti attorno al disegno, quando l'area si adatta.
- **Spaziatura, Colonne:** lo spazio tra le celle di un foglio, e quante in larghezza. Auto lo rende circa quadrato.
- **Sfondo**.
- **Cartella, Nome del file** ed **Esporta**.

## Formati

| Formato | Cosa scrive |
|---|---|
| GIF (256 colori) | Un file animato per animazione. Non ha trasparenza morbida, quindi scegli uno sfondo per bordi puliti. |
| APNG (alfa completo) | Un file animato, con colore e trasparenza completi. Si salva come `.png`, che ogni visualizzatore apre: un APNG è un PNG che si anima. Un foglio esportato nella stessa cartella ha lo stesso nome, quindi usa una cartella per ciascuno. |
| WebP (file piccolo) | Un file animato, senza perdita, con colore e trasparenza completi. |
| Fotogrammi PNG | Un PNG per immagine. |
| Fotogrammi SVG | Un file vettoriale per immagine. |
| Foglio + Godot | Un foglio di sprite per animazione e un `.tres`, una risorsa SpriteFrames di Godot 4 con ogni animazione, i suoi fps e il ciclo. Tieni i PNG accanto a esso, e usalo in un AnimatedSprite2D. |
| Foglio + Unity | Un foglio di sprite per animazione con il suo `.png.meta`, importato come Sprite (Multiple) e già tagliato, con il perno al centro. Seleziona gli sprite e trascinali nella scena per creare una clip. |
| Foglio + JSON | Un foglio di sprite con dati «JSON Hash» di TexturePacker, che Phaser e la maggior parte degli importatori dei motori sanno leggere. |

I nomi dei file e le cartelle seguono il progetto finché non li cambi. Il risultato, o il motivo dell'errore, appare in fondo alla scheda.
