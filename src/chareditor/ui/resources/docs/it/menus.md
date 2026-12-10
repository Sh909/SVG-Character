# Menu

Ogni voce di ogni menu. I pannelli che un menu apre hanno una pagina propria.

## File

| Voce | Scorciatoia | Cosa fa |
|---|---|---|
| Nuovo | `Ctrl+N` | Inizia un progetto vuoto. |
| Apri… | `Ctrl+O` | Apre un progetto `.chrproj`, o un `.svg` come nuovo documento non salvato. |
| Salva | `Ctrl+S` | Salva il progetto. |
| Salva come… | `Ctrl+Shift+S` | Salva il progetto con un altro nome. |
| Importa… | `Ctrl+I` | Aggiunge un SVG a questo documento, con un gruppo per ogni livello dell'SVG. Vedi [File SVG](guide-svg.md). |
| Esporta… | `Ctrl+Shift+E` | Apre il pannello [Esporta](panel-export.md) sulla scheda Immagine. |
| Esporta animazione… | `Ctrl+Shift+X` | Apre il pannello Esporta sulla scheda Animazione. |
| Proprietà del documento… | `Ctrl+Shift+D` | Apre [Proprietà del documento](panel-document.md). |
| Esci | `Ctrl+Q` | Chiude l'app, chiedendo prima delle modifiche non salvate. |

## Modifica

| Voce | Scorciatoia | Cosa fa |
|---|---|---|
| Annulla | `Ctrl+Z` | Annulla l'ultimo passo. |
| Ripeti | `Ctrl+Shift+Z` | Lo ripete (funziona anche `Ctrl+Y`). |
| Taglia | `Ctrl+X` | Copia la selezione e la elimina. |
| Copia | `Ctrl+C` | Copia la selezione. |
| Incolla | `Ctrl+V` | Incolla, un po' discosto dall'originale. |
| Incolla sul posto | `Ctrl+Alt+V` | Incolla dove stava l'originale. |
| Duplica | `Ctrl+D` | Copia la selezione subito sopra se stessa. |
| Elimina | `Del` | Elimina la selezione (funziona anche `Backspace`). |
| Seleziona tutto | `Ctrl+A` | Seleziona tutti gli oggetti non nascosti né bloccati, in tutti i livelli. |
| Deseleziona | | Non seleziona nulla (`Esc` con il Selettore). |
| Adatta pagina alla selezione | `Ctrl+Shift+R` | Adatta la pagina alla selezione, o al disegno se nulla è selezionato. |
| Preferenze… | `Ctrl+Shift+P` | Apre [Preferenze](panel-preferences.md). |
| Consenti connessione IA | | Lascia che un'IA modifichi il documento aperto. Vedi [IA e riga di comando](ai-and-cli.md). |

## Visualizza

| Voce | Scorciatoia | Cosa fa |
|---|---|---|
| Zoom ▸ Ingrandisci | `+` | Ingrandisce la vista. |
| Zoom ▸ Riduci | `-` | Riduce la vista. |
| Zoom ▸ Zoom 1:1 | `1` | Un'unità del documento è un pixel dello schermo. |
| Zoom ▸ Zoom sulla selezione | `3` | Adatta la selezione alla vista. |
| Zoom ▸ Zoom sul disegno | `4` | Adatta tutto il disegno alla vista. |
| Zoom ▸ Zoom sulla pagina | `5` | Adatta la pagina alla vista. |
| Zoom ▸ Centra pagina | `Ctrl+4` | Centra la pagina senza cambiare lo zoom. |
| Mostra/Nascondi ▸ Barra dei comandi | | Mostra o nasconde la barra dei comandi. |
| Mostra/Nascondi ▸ Barra dei controlli dello strumento | | Mostra o nasconde le opzioni dello strumento. |
| Mostra/Nascondi ▸ Casella degli strumenti | | Mostra o nasconde gli strumenti. |
| Mostra/Nascondi ▸ Righelli | `Ctrl+R` | Mostra o nasconde i righelli. |
| Mostra/Nascondi ▸ Tavolozza | | Mostra o nasconde i colori. |
| Mostra/Nascondi ▸ Barra di stato | | Mostra o nasconde la barra di stato. |
| Griglia di pagina | `#` | Mostra o nasconde la griglia. |
| Aggancio ▸ Attiva aggancio | `%` | Attiva e disattiva l'[aggancio](interface.md). |
| Aggancio ▸ Griglia | | Aggancia alla griglia, mentre è visibile. |
| Aggancio ▸ Nodi | | Aggancia ai nodi dei tracciati. |
| Aggancio ▸ Bordi degli oggetti | | Aggancia ai contorni. |
| Aggancio ▸ Riquadri di delimitazione | | Aggancia ad angoli, punti medi e centri dei riquadri. |
| Aggancio ▸ Pagina | | Aggancia alla pagina. |

## Livello

| Voce | Scorciatoia | Cosa fa |
|---|---|---|
| Livelli e oggetti… | `Ctrl+Shift+L` | Apre [Livelli e oggetti](panel-layers.md). |
| Aggiungi livello | `Ctrl+Shift+N` | Aggiunge un livello. |
| Rinomina livello… | | Rinomina il livello corrente. |
| Duplica livello corrente | | Copia il livello corrente con il suo contenuto. |

## Oggetto

| Voce | Scorciatoia | Cosa fa |
|---|---|---|
| Livelli e oggetti… | `Ctrl+Shift+L` | Apre quel pannello. |
| Riempimento e contorno… | `Ctrl+Shift+F` | Apre [Riempimento e contorno](panel-fill-stroke.md). |
| Testo e carattere… | `Ctrl+Shift+T` | Apre [Testo e carattere](panel-text.md). |
| Trasforma… | `Ctrl+Shift+M` | Apre [Trasforma](panel-transform.md). |
| Allinea e distribuisci… | `Ctrl+Shift+A` | Apre [Allinea e distribuisci](panel-align.md). |
| Raggruppa | `Ctrl+G` | Mette gli oggetti selezionati in un gruppo. |
| Separa gruppo | `Ctrl+Shift+G` | Scioglie i gruppi selezionati (funziona anche `Ctrl+U`). |
| Gruppo di scambio | | Fa mostrare a un gruppo un figlio alla volta. Vedi [Scambio di sprite](guide-swaps.md). |
| Figlio successivo dello scambio | `Alt+.` | Mostra il figlio successivo. |
| Figlio precedente dello scambio | `Alt+,` | Mostra il figlio precedente. |
| Ritaglio ▸ Imposta ritaglio | | Mostra solo ciò che è dentro l'oggetto superiore. Vedi [Ritaglio e maschera](guide-clip-mask.md). |
| Ritaglio ▸ Rilascia ritaglio | | Rimette il ritaglio nel disegno. |
| Maschera ▸ Imposta maschera | | Usa la luminosità dell'oggetto superiore come opacità. |
| Maschera ▸ Rilascia maschera | | Rimette la maschera nel disegno. |
| Alza in cima | `Home` | Porta la selezione sopra tutto nel suo livello. |
| Alza | `PgUp` | La alza di un passo. |
| Abbassa | `PgDown` | La abbassa di un passo. |
| Abbassa in fondo | `End` | La porta sotto tutto nel suo livello. |
| Ruota di 90° orario | `Ctrl+]` | La ruota in senso orario. |
| Ruota di 90° antiorario | `Ctrl+[` | La ruota in senso antiorario. |
| Rifletti in orizzontale | `H` | La specchia da sinistra a destra. |
| Rifletti in verticale | `V` | La specchia dall'alto in basso. |

## Tracciato

Tutto questo è spiegato in [Tracciati e booleane](guide-paths.md).

| Voce | Scorciatoia | Cosa fa |
|---|---|---|
| Oggetto in tracciato | `Ctrl+Shift+C` | Trasforma forme e testi in tracciati modificabili. |
| Contorno in tracciato | `Ctrl+Alt+C` | Trasforma un contorno in una forma piena. |
| Unione | `Ctrl++` | Unisce gli oggetti in uno. |
| Differenza | `Ctrl+-` | Sottrae l'oggetto superiore da quello sottostante. |
| Intersezione | `Ctrl+*` | Tiene ciò che hanno in comune. |
| Esclusione | `Ctrl+^` | Tiene ciò che non hanno in comune. |
| Divisione | `Ctrl+/` | Taglia gli oggetti sottostanti in pezzi pieni lungo quello superiore. |
| Taglia tracciato | `Ctrl+Alt+/` | Divide i loro contorni lungo quello superiore. |
| Combina | `Ctrl+K` | Riunisce oggetti in un solo tracciato. |
| Separa | `Ctrl+Shift+K` | Mette ogni sottotracciato in un tracciato proprio. |
| Semplifica | `Ctrl+L` | Rimuove nodi, conservando gli angoli vivi. |
| Inverti | | Inverte la direzione del tracciato. |

## Testo

| Voce | Scorciatoia | Cosa fa |
|---|---|---|
| Testo e carattere… | `Ctrl+Shift+T` | Apre [Testo e carattere](panel-text.md). |

## Scheletro

| Voce | Scorciatoia | Cosa fa |
|---|---|---|
| Modalità posa | `Ctrl+Tab` | Passa dalla modifica alla posa e viceversa. |
| Mostra ossa | `Ctrl+Shift+H` | Mostra o nasconde le ossa. |
| Lega all'osso | `Ctrl+P` | Fa seguire agli oggetti selezionati l'osso selezionato. Vedi [Scheletri e legami](guide-skeleton.md). |
| Lega in modo morbido allo scheletro | `Ctrl+Alt+P` | Fa piegare una forma dalle ossa dello scheletro. |
| Scollega dall'osso | | Libera gli oggetti selezionati. |
| Ripristina posa di legame | | Riporta le ossa a riposo. |
| Ossa… | `Ctrl+Shift+J` | Apre il pannello [Ossa](panel-bones.md). |

## Animazione

| Voce | Scorciatoia | Cosa fa |
|---|---|---|
| Riproduci / Pausa | `Space` | Riproduce o mette in pausa l'animazione. Tenendolo premuto e trascinando sulla tela sposta la vista. |
| Fotogramma precedente | `Ctrl+Left` | Torna indietro di un fotogramma. |
| Fotogramma successivo | `Ctrl+Right` | Avanza di un fotogramma. |
| Inserisci chiave | `K` | Mette una chiave sull'osso selezionato e su quelli modificati. |
| Chiave automatica | | Mette una chiave su ogni posa mentre la crei. |
| Aggiungi fotogramma chiave | | Segna questo fotogramma come fotogramma chiave. Vedi [Animazione](guide-animation.md). |
| Fotogramma chiave precedente | `Left` | Va al fotogramma chiave precedente. Vedi [L'interfaccia](interface.md) per quando uno strumento usa le frecce. |
| Fotogramma chiave successivo | `Right` | Va al fotogramma chiave successivo. |
| Blocca fotogramma chiave passato | | Conserva ciò che mostra il fotogramma chiave precedente quando metti chiavi dopo di esso. |
| Blocca fotogramma chiave futuro | | Conserva ciò che mostra il fotogramma chiave successivo quando metti chiavi prima di esso. |
| Genera movimento… | | Mette chiavi di onda, fluttuazione, pulsazione o oscillazione. Vedi [Generare il movimento](guide-motion.md). |
| Importa lip-sync… | | Mette chiavi a una bocca da un file Papagayo o Rhubarb. Vedi [Scambio di sprite](guide-swaps.md). |
| Timeline… | `Ctrl+Alt+T` | Apre la [Timeline](panel-timeline.md). |

## Aiuto

| Voce | Scorciatoia | Cosa fa |
|---|---|---|
| Documentazione | | Apre questa finestra. |
| Informazioni | | Dice cos'è il programma. |
