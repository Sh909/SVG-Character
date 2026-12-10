# Limiti noti

## Mesh

- Ritagli e maschere non si piegano.
- La larghezza del contorno resta costante.
- Applica rifiuta un gradiente piegato.
- Inverti, Semplifica e Separa eliminano la mesh: applicala prima.
- Lo strumento Nodo modifica i nodi a riposo.
- I punti della mesh non possono ancora seguire le ossa.

## Ossa

- Con Lega in modo morbido, le pieghe oltre circa 120° pizzicano la forma.
- Gradienti, ritagli e maschere non si piegano con le ossa morbide, e la larghezza del contorno resta costante.
- Non ci sono pesi manuali, né ancora cinematica inversa.
- Il ritaglio di un gruppo non segue un figlio legato che si allontana dal gruppo.
- Ruotare ossa con genitori scalati in modo non uniforme può inclinarle.

## Animazione

- Non c'è onion skin, né maniglie di ease Bézier.
- Le chiavi si modificano una alla volta.
- I gradienti non si animano.
- L'opacità di un gruppo moltiplica ogni elemento, quindi i pezzi sovrapposti traspaiono l'uno attraverso l'altro durante una dissolvenza.
- Il pannello Livelli mette in grigio i figli di scambio in base al figlio memorizzato, non a quello animato.
- Il suono del lip-sync non viene riprodotto.

## File

- L'importazione SVG ignora testo fluente, immagini, filtri, motivi, marcatori e tratteggi, e lo segnala.
- Una GIF non ha trasparenza morbida.
- L'esportazione per Unity crea sprite tagliati, ma ancora nessun AnimationClip.

## Modifica

- Non ci sono maniglie di inclinazione; usa [Trasforma](panel-transform.md).
- Unione funziona solo su due nodi finali dello stesso tracciato.
- Il colore del contorno si modifica come colore piatto nel pannello.
- Incolla sposta la copia invece di incollare al cursore.
