# Gradiente, Contagocce, Secchiello

## Gradiente

Scorciatoia: `G` o `Ctrl+F1`.

Trascina sugli oggetti selezionati per dare loro un gradiente. La sua linea si vede sulla tela, con una maniglia per ogni stop nel colore dello stop.

- **Trascina le maniglie** per modificare. Shift aggancia a 15°, e Shift+trascina su un centro radiale ne sposta il fuoco.
- **Doppio clic sulla linea** per aggiungere uno stop.
- **Fai clic su uno stop**, anche su quelli alle estremità, **e poi su un colore della tavolozza** per colorarlo, o **doppio clic** per scegliere un colore.
- `Delete` rimuove lo stop selezionato, finché ne restano due.

[Riempimento e contorno](panel-fill-stroke.md) elenca anch'esso gli stop. I gradienti si piegano anche con le [mesh](tool-mesh.md).

## Contagocce

Scorciatoia: `D` o `F7`.

**Clic** preleva il colore visibile sotto il puntatore come riempimento della selezione, o dei nuovi oggetti se nulla è selezionato. **Shift+clic** imposta invece il contorno. **Trascinare** fa la media di un cerchio, e **Alt** preleva il colore inverso.

## Secchiello

Scorciatoia: `U` o `Shift+F7`.

**Fai clic** dentro un'area chiusa da riempimenti o contorni per creare lì un tracciato pieno, con il riempimento corrente e senza contorno, in cima al livello corrente. Fare clic su un oggetto ne riempie la parte visibile. **Shift+clic** aggiunge l'area al tracciato selezionato, e **Ctrl+clic** imposta il riempimento dell'oggetto cliccato.

Lavora sui contorni vettoriali, quindi il risultato è esatto. Un'area aperta verso il bordo della pagina viene rifiutata.

Controlli dello strumento:

- **Aumenta/riduci:** allarga l'area, o la riduce con un valore negativo.
