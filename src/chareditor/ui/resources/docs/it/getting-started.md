# Per iniziare

Character Editor crea risorse SVG per videogiochi, come personaggi, oggetti ed elementi di interfaccia, e le anima con ossa 2D. La sua disposizione è come quella di Inkscape e ne conserva le scorciatoie, quindi chi usa Inkscape si troverà a casa.

## Il tuo primo personaggio animato

1. **Disegna le parti.** Premi `R` per lo strumento [Rettangolo](tool-shapes.md) e trascina sulla pagina, poi `E` per l'Ellisse. Fai clic su un colore della tavolozza in basso per riempire ciò che è selezionato, e Shift+clic per impostarne il contorno.
2. **Raggruppa ciò che si muove insieme.** Premi `S` per il [Selettore](tool-select.md), seleziona alcuni oggetti, fai clic destro su di essi e scegli Raggruppa.
3. **Costruisci uno scheletro.** Premi `J` per lo strumento [Osso](tool-bone.md) e trascina da un'articolazione alla successiva. Trascinare dalla punta di un osso crea un figlio collegato.
4. **Lega il disegno.** Con il Selettore, seleziona una parte, fai Shift+clic sul suo osso e premi `Ctrl+P`. Vedi [Scheletri e legami](guide-skeleton.md).
5. **Anima.** Nella [Timeline](panel-timeline.md) premi Nuova. Vai a un fotogramma e, con lo strumento [Posa](tool-pose.md) (`O`), trascina un osso: con Chiave automatica attiva, lì resta una chiave. Premi Riproduci per guardare.
6. **Oppure genera il movimento.** Seleziona un oggetto e usa Animazione ▸ Genera movimento… per un'[onda, una fluttuazione, una pulsazione o un'oscillazione](guide-motion.md), senza dover calcolare chiavi.
7. **Esporta.** Premi `Ctrl+Shift+X` per il pannello [Esporta](panel-export.md): una GIF, fotogrammi o un foglio di sprite per Godot o Unity.

Salva il lavoro con `Ctrl+S`. I progetti sono file `.chrproj`.

## Due modalità

- La **modalità modifica** è dove disegni e costruisci gli scheletri.
- La **modalità posa** (`Ctrl+Tab`) è dove metti in posa e animi. La posa non cambia mai il disegno: cambia solo come viene mostrato, e Ripristina posa di legame riporta tutto com'era.

Scegliere un'animazione nella Timeline entra in modalità posa. Gli strumenti Posa, Zoom, Misura, Deformazione con mesh e Mesh di contorno funzionano lì; gli altri tornano alla modalità modifica.

## Dove andare ora

- [L'interfaccia](interface.md): le parti della finestra.
- [Menu](menus.md): cosa fa ogni voce di menu.
- [Scorciatoie da tastiera](shortcuts.md): tutte in una pagina.
- Cerca con la casella in alto a sinistra in questa finestra (`Ctrl+F`).
