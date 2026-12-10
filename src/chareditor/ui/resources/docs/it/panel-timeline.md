# Timeline

Aprila con `Ctrl+Alt+T`. Sta in fondo alla finestra; trascina il suo bordo superiore per cambiarne l'altezza. Vedi [Animazione](guide-animation.md) per come funzionano le chiavi.

## Prima riga: l'animazione

- L'elenco sceglie l'animazione, cosa che entra in modalità posa. **(nessuna: posa libera)** torna alla posa libera di ogni scheletro.
- **Nuova, Duplica, Rinomina, Elimina**.
- **fps:** fotogrammi al secondo.
- **fotogrammi:** quanto dura.
- **Ciclo:** ricomincia alla fine.
- **Chiudi:** le ultime chiavi di ogni traccia proseguono verso le prime, quindi un ciclo non ha bisogno di una chiave per tornare, e la curva scorre morbida attraverso la giunzione.

## Seconda riga: riprodurre e mettere chiavi

- I pulsanti di fotogramma primo, precedente, successivo e ultimo, **Riproduci** (`Space`) e **Fotogramma**. `Ctrl+Left` e `Ctrl+Right` scorrono i fotogrammi, e `Left` e `Right` i fotogrammi chiave.
- **Mostra ossa:** nasconde le ossa sulla tela, per vedere il personaggio, o ciò che è animato, senza di esse (`Ctrl+Shift+H`).
- **Chiave automatica:** mettere in posa un osso gli mette una chiave nel fotogramma corrente. Disattivata, le modifiche restano in sospeso fino a **Chiave (K)**, e andare a un altro fotogramma le scarta.
- **Mostra, Nascondi:** mettono agli oggetti selezionati una chiave di visibile o nascosto da questo fotogramma.
- **+ Fotogramma chiave:** segna questo fotogramma come fotogramma chiave.
- **Blocco ◀, Blocco ▶:** mettere una chiave tra due fotogrammi chiave prima mette una chiave alla traccia nel fotogramma chiave precedente o successivo con ciò che mostrava lì, così le pose dei fotogrammi chiave non cambiano.

## Le righe

Ogni osso o proprietà animati ha una riga. Una riga «⇄» è un gruppo di scambio, una «◐» una proprietà animata e una «▦» una mesh.

- **Fai clic su un fotogramma** per andarci, e trascina per scorrere.
- **Trascina una chiave** per spostarla. `Delete` rimuove la chiave selezionata.
- **Le chiavi mostrano come proseguono:** i rombi sono lineari, i quadrati arrotondati morbidi (con un punto: TCB), i cerchi ease e i quadrati a passo.
- **Fai clic destro su una chiave** per sceglierne l'interpolazione, con Impostazioni TCB… per tensione, continuità e inclinazione, o Elimina chiave.

## Il righello

I fotogrammi chiave sono triangoli sul righello, con una linea tratteggiata attraverso le righe.

- **Doppio clic su uno** per rinominarlo.
- **Trascinane uno** per ricalibrare i tempi: vedi [Animazione](guide-animation.md).
- **Fai clic destro sul righello** per aggiungerne uno, e clic destro su uno per Rinomina…, Attivo, Duplica nel fotogramma…, Elimina fotogramma chiave ed Elimina fotogramma chiave e le sue chiavi.
