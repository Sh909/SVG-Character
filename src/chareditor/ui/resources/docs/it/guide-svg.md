# File SVG

## Aprire e importare

- **File ▸ Apri…** apre un `.svg` come nuovo documento non salvato.
- **File ▸ Importa…** aggiunge un gruppo per ogni livello dell'SVG al livello corrente.

Testo fluente, testo su tracciato, immagini, filtri, motivi, marcatori e tratteggi non sono supportati: vengono ignorati ed elencati in un avviso. Un testo con più stili prende il primo.

## Esportare

Il pannello [Esporta](panel-export.md) scrive SVG standard, con livelli e tipi di nodo di Inkscape, quindi può andare e venire da Inkscape. Scrive ciò che vedi, in posa in modalità posa. I testi sono elementi `<text>`, o contorni se «Esporta il testo come tracciati» è attivo in [Preferenze](panel-preferences.md).

## Gradienti piegati

Nessun gradiente SVG può seguire una curva. Perciò un gradiente piegato da una [mesh](tool-mesh.md) viene scritto come sottili bande piatte dentro un ritaglio, circa 80 KB per forma, che possono notarsi un po' con molto zoom. Un gradiente che la mesh lascia a riposo resta un vero gradiente.
