# Generare il movimento

Animazione ▸ Genera movimento… mette chiavi di un movimento sugli oggetti selezionati o sull'osso selezionato, così nessun punto va calcolato a mano. Prima scegli un'animazione nella [Timeline](panel-timeline.md). È un solo passo di annullamento.

Un oggetto senza mesh ne riceve una di 16 punti sul contorno. Per controllare i punti, crea prima la [mesh](tool-mesh.md).

## I movimenti

| Movimento | Cosa fa | Su un osso |
|---|---|---|
| Onda | Le creste percorrono l'oggetto, come una bandiera. | Non disponibile |
| Fluttua | Tutto si muove insieme. | Sposta l'osso |
| Pulsazione | Cresce e si riduce dal centro, come respirando. | Scala l'osso |
| Oscillazione | Un lato resta fermo e l'altro oscilla, curvandosi come l'erba. | Ruota l'osso |

## Le opzioni

- **Quantità:** quanto, in unità della pagina. Su un osso un'Oscillazione è in gradi e una Pulsazione in percentuale.
- **Cicli:** quante volte si ripete nei fotogrammi scelti.
- **Onde:** quante onde stanno nella larghezza dell'oggetto.
- **Direzione:** dove si muove sulla pagina; 0 è destra e 90 è giù. Il lato fermo è a un quarto di giro in senso orario da essa: muovendosi in giù è la sinistra, a destra il fondo, a sinistra la cima, e in su la destra.
- **Un lato resta fermo:** l'onda cresce da quel lato, come una bandiera sull'asta.
- **Primo fotogramma, Ultimo fotogramma:** il tratto da riempire. Le chiavi già presenti vengono sostituite.
- **Chiave ogni:** ogni quanto mettere una chiave. Meno chiavi sono più facili da modificare, e i fotogrammi intermedi vengono interpolati.
- **Aggiungi alle chiavi già presenti:** sovrappone il movimento, così qualcosa può fluttuare e ondeggiare insieme.

## Cicli

Ogni movimento torna al punto di partenza. Su un'intera animazione in ciclo attiva **Chiudi** nella Timeline, quindi si ripete senza salti, per quanto lontane siano le chiavi.
