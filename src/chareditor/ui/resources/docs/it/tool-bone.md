# Osso

Scorciatoia: `J`.

Costruisce scheletri. Vedi [Scheletri e legami](guide-skeleton.md) per come funzionano con il disegno.

## Con il mouse

- **Trascina** per creare un osso. Dalla punta di un osso crea un figlio collegato; altrove, un figlio dell'osso selezionato o, senza osso selezionato, il primo osso di un nuovo scheletro.
- **Trascina un osso** per spostarlo, e **Alt+trascina la sua punta** per cambiarne direzione e lunghezza. Shift aggancia a 15°, e le ossa si agganciano ai perni.
- Un osso che non inizia dalla punta del genitore mostra una linea tratteggiata fino a quella punta, come in Blender, così vedi da cosa dipende.

## Tasti

Con un osso selezionato:

| Tasto | Cosa fa |
|---|---|
| `G` | Sposta l'osso con il puntatore. Con l'aggancio attivo, la sua testa si attacca alla coda di un altro osso, e facendo clic lì diventa figlio collegato di quell'osso. |
| `R` | Chiede se ruotare attorno alla testa o alla coda, poi lo gira con il puntatore. Shift aggancia a 15°. |
| `S` | Ne cambia la lunghezza. |
| `E` | Estrude un nuovo osso dalla sua punta. |
| `Shift+D` | Lo duplica con i suoi figli. |
| `Alt+F` | Lo fa puntare nel verso opposto. |
| `Delete` | Lo rimuove con i suoi figli. |

Mentre agiscono `G`, `R`, `S` o `E`, digita un valore (distanza, gradi, fattore o lunghezza) e premi `X` o `Y` per bloccare un asse; `Backspace` corregge. Clic o `Enter` conferma; `Esc` o clic destro annulla. Ognuno è un passo di annullamento.

## Il menu del clic destro

Fai clic destro su un osso:

- **Togli genitore:** diventa un osso radice e resta dov'è.
- **Collega al genitore:** sposta la sua testa sulla coda del genitore.
- **Imposta genitore:** qualunque osso dello scheletro che non sia suo figlio; resta dov'è.
- **Sposta (G), Ruota (R), Lunghezza (S), Estrudi (E), Duplica (Shift+D)**.
- **Suddividi:** una catena sulla stessa linea. Il disegno legato e le chiavi restano con il primo pezzo.
- **Cambia direzione (Alt+F)**.
- **Simmetrizza (.L / .R):** specchia un osso chiamato `.L` o `.R`, e i suoi figli, rispetto al primo osso radice. Eseguilo di nuovo dopo aver modificato un lato.
- **Rinomina…** ed **Elimina osso**.
