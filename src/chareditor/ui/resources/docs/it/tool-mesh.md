# Deformazione con mesh e Mesh di contorno

Entrambe piegano un oggetto o un gruppo con punti che trascini. Il disegno scorre morbido attraverso di essi, e il contorno segue il bordo con la sua larghezza abituale. I gradienti si piegano con la forma, anche attraverso tutti gli oggetti di un gruppo.

Il disegno originale resta com'era fino ad Applica, quindi una deformazione si può sempre cambiare o rimuovere. Un oggetto ha una mesh, di un tipo: Rimuovila per usare l'altro strumento.

Dove finisce una modifica della mesh dipende dalla modalità:

- **In modalità posa con un'animazione,** uno spostamento mette una chiave alla mesh nel fotogramma corrente, quindi si anima.
- **Altrimenti,** la deformazione resta.

Un pezzo con una mesh si può anche legare a un osso: la mesh gli dà forma e l'osso lo trasporta. Per muoverlo senza calcolare punti, vedi [Generare il movimento](guide-motion.md).

## Deformazione con mesh

Scorciatoia: `Shift+M`.

Una griglia sull'oggetto, per deformazioni ampie come una bandiera o uno schiacciamento.

Fai clic su un oggetto o gruppo per mettergli sopra una griglia, e trascina i suoi punti.

Controlli dello strumento:

- **Righe** e **Colonne:** la dimensione della griglia. Cambiandole, la deformazione resta il più vicina possibile a quanto permette la nuova griglia.
- **Ricomincia:** riporta ogni punto a riposo.
- **Applica:** incorpora la deformazione nel disegno, le cui forme diventano tracciati. La mesh e le sue chiavi spariscono.
- **Rimuovi:** toglie la mesh; il disegno torna com'era stato disegnato.

## Mesh di contorno

Scorciatoia: `Shift+K`.

Punti che posizioni tu, per seguire il contorno di una figura.

Fai clic su un oggetto o gruppo, poi fai clic per posizionare punti. Vicino al contorno si agganciano a esso, e un'anteprima mostra dove; dentro l'oggetto restano dove fai clic. La forma passa esattamente per ogni punto, e aggiungere un punto non cambia la forma, in nessun fotogramma.

Controlli dello strumento:

- **Punti** e **Auto:** mette quel numero di punti lungo il contorno, prima gli angoli, al posto di quelli presenti. Su un gruppo vanno attorno al contorno unito delle sue forme.
- **Ricomincia, Applica** e **Rimuovi,** come sopra.

## Tasti, in entrambe

| Tasto | Cosa fa |
|---|---|
| Shift+clic, o trascina attorno | Seleziona più punti. |
| `Ctrl+A` | Seleziona tutti i punti. |
| Tasti freccia | Spostano i punti selezionati. Senza nessuno selezionato, `Left` e `Right` vanno ai fotogrammi chiave. |
| `Ctrl+Left`, `Ctrl+Right` | Scorrono i fotogrammi. |
| `Delete` | Deformazione con mesh li riporta a riposo; Mesh di contorno li rimuove. |
| `Esc` | Deseleziona i punti, poi l'oggetto. |

## Da sapere

- **Applica rifiuta un gradiente piegato,** perché un tracciato non può contenerlo. Tieni la mesh: si visualizza e si esporta come si vede.
- **Ritagli e maschere non si piegano.**
- **Inverti, Semplifica e Separa eliminano la mesh,** quindi applicala prima.
- In SVG, un gradiente piegato viene scritto come sottili bande piatte. Vedi [File SVG](guide-svg.md).
