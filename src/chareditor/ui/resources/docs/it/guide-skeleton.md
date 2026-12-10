# Scheletri e legami

Un documento può avere più scheletri indipendenti. In **modalità modifica** disegni e li costruisci con lo [strumento Osso](tool-bone.md); in **modalità posa** (`Ctrl+Tab`) li metti in posa con lo [strumento Posa](tool-pose.md). La posa non cambia mai il disegno, e Scheletro ▸ Ripristina posa di legame riporta tutto com'era.

## Legame rigido

Per le parti che non si piegano, come un avambraccio.

Con il Selettore, seleziona gli oggetti o i gruppi, fai Shift+clic sull'osso e premi `Ctrl+P` (Scheletro ▸ Lega all'osso), o usa il pannello [Ossa](panel-bones.md). Scollega dall'osso li libera.

Prima sposta il centro di rotazione sull'articolazione: vedi il [Selettore](tool-select.md).

## Legame morbido

Per una forma continua, come un braccio intero o una coda.

Seleziona la forma e premi `Ctrl+Alt+P` (Scheletro ▸ Lega in modo morbido allo scheletro). Tutte le ossa dello scheletro dell'osso selezionato, o dell'unico presente, la piegano. I pesi sono automatici, in base alla distanza dalle ossa a riposo, quindi modificare il disegno non li rovina mai, e non servono nodi aggiuntivi.

## Da sapere

- Pose e chiavi sono memorizzate rispetto alla posa di riposo, quindi spostare o orientare un osso in modalità modifica dopo aver animato si riporta su ogni chiave.
- Separare un gruppo legato a un osso lega invece ciascuno dei suoi figli.
- L'esportazione SVG scrive ciò che vedi, in posa in modalità posa. Lo scheletro stesso è salvato nel progetto `.chrproj`.
- I progetti salvati con versioni precedenti vengono convertiti all'apertura e appaiono uguali. Una volta salvati di nuovo, non si aprono più in quelle versioni precedenti.
