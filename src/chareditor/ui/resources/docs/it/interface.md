# L'interfaccia

## Le parti della finestra

- **Menu**, in cima: vedi [Menu](menus.md).
- **Barra dei comandi**, sotto di essi: i comandi più comuni sotto forma di pulsanti.
- **Barra dei controlli dello strumento**, ancora sotto: le opzioni dello strumento corrente. Cambia con lo strumento.
- **Casella degli strumenti**, a sinistra: tutti gli [strumenti](tool-select.md).
- **Tela**, al centro: la pagina, su una scacchiera che rappresenta la trasparenza.
- **Pannelli agganciati**, a destra, in schede.
- **Tavolozza**, sotto la tela: fai clic su un colore per impostare il riempimento della selezione, Shift+clic per il contorno. Il campione barrato significa nessuno. Con uno stop del gradiente selezionato, colora lo stop.
- **Timeline**, in basso: vedi [Timeline](panel-timeline.md).
- **Barra di stato**, in fondo: il riempimento e il contorno della selezione, il livello corrente, i messaggi, la posizione del cursore e un campo zoom modificabile.

Mostra o nascondi le barre da Visualizza ▸ Mostra/Nascondi.

## Muoversi sulla tela

| Azione | Come |
|---|---|
| Spostare la vista | Trascina con il tasto centrale, o Spazio + trascina |
| Ingrandire o ridurre | Rotellina del mouse, o `+` e `-` |
| Zoom sulla selezione, sul disegno, sulla pagina | `3`, `4`, `5` |
| Zoom 1:1, centrare la pagina | `1`, `Ctrl+4` |

## La barra spaziatrice e le frecce

**Spazio** riproduce o mette in pausa l'animazione. Tienilo premuto e trascina sulla tela per spostare la vista: rilasciarlo dopo un trascinamento non riproduce.

**Sinistra** e **Destra** vanno al fotogramma chiave precedente e successivo, e **Ctrl+Sinistra** e **Ctrl+Destra** al fotogramma precedente e successivo. Ma ciò su cui stai lavorando ha la precedenza:

- Con il [Selettore](tool-select.md) e oggetti selezionati, le frecce da sole li spostano. Deseleziona con `Esc` per usare le frecce sulla timeline.
- Con uno [strumento mesh](tool-mesh.md) e punti selezionati, le frecce da sole li spostano.
- Mentre scrivi un [testo](tool-text.md), muovono il cursore, e Spazio scrive uno spazio.
- In un campo numerico o di testo modificano quel campo; premi Invio o fai clic sulla tela per finire.
- Durante un trascinamento, o mentre `G`, `R`, `S` o `E` agiscono su un osso, non fanno nulla, così il fotogramma non può cambiare a metà.

## Modificatori durante il trascinamento

- **Shift** mantiene le proporzioni (forme, maniglie di scala) o aggancia gli angoli a 15° (rotazione, poligoni, la penna).
- **Ctrl** disegna le forme dal centro e limita gli spostamenti a un asse.

## Il menu del clic destro

Fai clic destro su un oggetto: viene selezionato, a meno che non faccia già parte della selezione, e un menu offre Taglia, Copia, Incolla, Incolla sul posto, Duplica, Elimina, Raggruppa, Separa gruppo, l'ordine nella pila, Rifletti, Ruota, Esporta…, Tracciato e Ritaglio e maschera, più il legame quando il documento ha uno scheletro. Fai clic destro sulla tela vuota per il menu di ciò che è selezionato, oppure Incolla e Seleziona tutto quando non c'è nulla.

Funziona con la maggior parte degli strumenti, ma non mentre scrivi un testo o disegni con la penna. Lo strumento Zoom invece riduce, e gli strumenti Osso e Posa mostrano il menu dell'osso cliccato.

## Pannelli

Chiudi un pannello con la × sulla sua scheda, o dalla barra del titolo quando è da solo o fluttuante, e riaprilo dal suo menu. Trascina il separatore tra i pannelli per ridimensionarli, anche per rendere la timeline più alta o più bassa. Trascina una scheda per spostare un pannello altrove. L'app ricorda quali pannelli sono aperti e le loro dimensioni.

## Aggancio

Attivalo e disattivalo con il pulsante della calamita a destra della barra dei controlli dello strumento, o con `%`. La freccia accanto al pulsante, e Visualizza ▸ Aggancio, scelgono a cosa agganciare: Griglia, Nodi, Bordi degli oggetti, Riquadri di delimitazione e Pagina.

Spostare, scalare, disegnare forme, i clic della penna e il trascinamento di nodi o maniglie si agganciano. I punti vincono sui bordi, un indicatore arancione mostra il bersaglio e la griglia conta solo mentre è visibile. La distanza si imposta in [Preferenze](panel-preferences.md).

## Annulla

Quasi tutto si può annullare con `Ctrl+Z` e ripetere con `Ctrl+Shift+Z` o `Ctrl+Y`. Un intero trascinamento è un passo, e lo sono anche più pressioni consecutive delle frecce.
