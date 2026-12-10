# Animazione

Le animazioni appartengono al documento, quindi un'animazione può muovere più scheletri, come un personaggio e la sua arma. Creale nella [Timeline](panel-timeline.md).

## Chiavi

Con **Chiave automatica** attiva, l'impostazione predefinita, mettere in posa un osso gli mette una chiave nel fotogramma corrente. Disattivata, le modifiche restano in sospeso fino a Inserisci chiave (`K`), che mette una chiave sull'osso selezionato e su quelli modificati; andare a un altro fotogramma scarta ciò che non aveva chiave.

Tra le chiavi, la posa viene interpolata. Prima della prima chiave e dopo l'ultima, resta la più vicina. Per un ciclo che non ha bisogno di una chiave per tornare, attiva **Chiudi** nella Timeline.

## Interpolazione

Fai clic destro su una chiave per scegliere come prosegue verso la successiva:

- **Morbido (limitato):** il predefinito. Una curva morbida attraverso le chiavi che non le supera mai, quindi non rimbalza.
- **Morbido (TCB):** una curva morbida modellata da tensione, continuità e inclinazione della chiave, da -1 a 1, in Impostazioni TCB…. Con tutto a 0 può superare un po' un picco.
- **Lineare, Ease in-out** o **Passo (mantieni)**.

## Cosa si può animare

- **Ossa,** con lo strumento Posa.
- **Mesh,** con gli [strumenti mesh](tool-mesh.md): uno spostamento mette una chiave nel fotogramma corrente.
- **Opacità e colori piatti,** per lampi di danno, dissolvenze e cambi di colore: in modalità posa con un'animazione, cambiare l'opacità, un riempimento piatto o un contorno piatto degli oggetti selezionati mette una chiave nel fotogramma corrente, invece di cambiare il disegno. Vale per il pannello, la tavolozza e il contagocce. L'opacità di un gruppo moltiplica quella di tutto ciò che contiene. I gradienti e l'assenza di colore non si animano: queste modifiche continuano a modificare il disegno, come la larghezza del contorno.
- **Visibilità e scambio di sprite:** vedi [Scambio di sprite e lip-sync](guide-swaps.md).

Per far calcolare il movimento al programma, vedi [Generare il movimento](guide-motion.md).

## Fotogrammi chiave

Segni con un nome per le pose principali di un'animazione, come contatto e passaggio, come in Synfig. Appaiono come triangoli sul righello. Aggiungine uno con **+ Fotogramma chiave**, o con il clic destro sul righello. Un fotogramma chiave non aggiunge chiavi da solo. `Left` e `Right` saltano da uno all'altro.

- **Trascina un fotogramma chiave per ricalibrare i tempi:** le chiavi nel suo fotogramma si spostano con esso, le chiavi tra esso e i fotogrammi chiave vicini si allungano o si comprimono nel tempo, dal fotogramma 0 se non ce n'è uno prima, e dopo l'ultimo fotogramma chiave si spostano con esso. Le chiavi compresse su un solo fotogramma ne tengono una. I fotogrammi chiave inattivi, in grigio, si spostano da soli.
- **Duplica nel fotogramma…** mette una chiave su ogni traccia in un altro fotogramma con ciò che il fotogramma chiave mostra.
- **Blocco ◀ e Blocco ▶,** attivi per impostazione predefinita e ricordati: mettere una chiave tra due fotogrammi chiave prima mette una chiave alla traccia nel fotogramma chiave precedente o successivo con ciò che mostrava lì, così le pose dei fotogrammi chiave non cambiano.

## Riprodurre

Usa il pulsante Riproduci o `Space`. `Ctrl+Left` e `Ctrl+Right` scorrono i fotogrammi.
