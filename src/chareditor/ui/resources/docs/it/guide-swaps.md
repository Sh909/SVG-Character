# Scambio di sprite e lip-sync

## Chiavi di visibilità

Seleziona oggetti in [Livelli e oggetti](panel-layers.md), e premi **Mostra** o **Nascondi** nella Timeline per cambiarli dal fotogramma corrente. Prima della prima chiave di visibilità di un oggetto, appare come lo conserva il disegno.

## Gruppi di scambio

Il modo più facile per scambiare sprite, come forme di bocca, mani aperte e chiuse, od occhi.

1. Metti le varianti della parte in un gruppo.
2. Usa Oggetto ▸ Gruppo di scambio, o fai clic destro su di esso nel pannello Livelli. Da allora mostra un solo figlio; gli altri sono in grigio nel pannello.
3. Scegli il figlio mostrato con clic destro ▸ Mostra nello scambio nel pannello Livelli, o con Oggetto ▸ Figlio successivo dello scambio (`Alt+.`) e Figlio precedente dello scambio (`Alt+,`), sul gruppo o su uno dei suoi figli.

In modalità posa con un'animazione, ogni cambio mette una chiave nel fotogramma corrente, in una riga «⇄» della Timeline; passa il puntatore su una chiave per vedere il figlio che mostra. Altrimenti, cambia il figlio che il gruppo mostra per impostazione predefinita. Ossa, ritagli ed esportazione funzionano come con qualsiasi gruppo.

## Lip-sync

Animazione ▸ Importa lip-sync…:

1. Seleziona il gruppo di scambio della bocca.
2. Apri un file `.pgo` di Papagayo o un file di Rhubarb Lip Sync (`.tsv`, `.xml`, `.json`). Rhubarb ne crea uno automaticamente da un `.wav`.
3. Una tabella mostra ogni fonema con la bocca corrispondente, compilata per nome, senza distinguere maiuscole; `rest`, `X` e `closed` contano come la stessa forma. Cambia quelle che vuoi, o scegli «mantieni la bocca precedente».

Le chiavi iniziano dal fotogramma scelto, quello corrente per impostazione predefinita, e sostituiscono le chiavi del gruppo in quel tratto. L'animazione si allunga se serve. Il suono non viene riprodotto.
