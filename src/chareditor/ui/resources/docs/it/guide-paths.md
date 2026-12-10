# Tracciati e booleane

Tutto nel menu Tracciato agisce sugli oggetti selezionati.

## Convertire

- **Oggetto in tracciato:** trasforma le forme in tracciati, e i testi nei contorni delle loro lettere.
- **Contorno in tracciato:** trasforma un contorno in una forma piena. Un oggetto con riempimento e contorno diventa un gruppo di due tracciati.

## Booleane

**Unione, Differenza, Intersezione** ed **Esclusione** conservano lo stile dell'oggetto inferiore.

- **Divisione** taglia gli oggetti sottostanti in pezzi pieni lungo quello superiore.
- **Taglia tracciato** divide i loro contorni in pezzi aperti senza riempimento.

Entrambe eliminano l'oggetto superiore.

## Altre

- **Combina** riunisce oggetti in un solo tracciato, con lo stile dell'oggetto superiore.
- **Separa** mette ogni sottotracciato in un tracciato proprio.
- **Semplifica** rimuove nodi e conserva gli angoli vivi. La sua tolleranza è in [Preferenze](panel-preferences.md).
- **Inverti** inverte la direzione del tracciato.

Per modellare i nodi a mano, vedi lo [strumento Nodo](tool-node.md), e per costruire forme dai loro pezzi, il [Costruttore di forme](tool-shape-builder.md).
