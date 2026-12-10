# Sprite-wissels en lip-sync

## Zichtbaarheidssleutels

Selecteer objecten in [Lagen en objecten](panel-layers.md), en druk op **Tonen** of **Verbergen** in de Tijdlijn om ze vanaf het huidige frame te wisselen. Voor de eerste zichtbaarheidssleutel van een object toont het zoals de tekening het opslaat.

## Wisselgroepen

De makkelijkere manier om sprites te wisselen, zoals mondvormen, open en dichte handen, of ogen.

1. Zet de varianten van het deel in een groep.
2. Gebruik Object ▸ Wisselgroep, of klik er met de rechtermuisknop op in het paneel Lagen. Dan toont hij maar één kind; de andere zijn grijs in het paneel.
3. Kies het getoonde kind met rechtermuisknop ▸ Tonen in de wissel in het paneel Lagen, of met Object ▸ Volgend kind van de wissel (`Alt+.`) en Vorig kind van de wissel (`Alt+,`), op de groep of een van de kinderen.

In de pose-modus met een animatie zet elke wijziging een sleutel in het huidige frame, in een rij "⇄" van de Tijdlijn; houd de aanwijzer boven een sleutel om het getoonde kind te zien. Anders wijzigt het het kind dat de groep standaard toont. Botten, uitsneden en export werken zoals bij elke groep.

## Lip-sync

Animatie ▸ Lip-sync importeren…:

1. Selecteer de wisselgroep van de mond.
2. Open een Papagayo-bestand `.pgo` of een Rhubarb Lip Sync-bestand (`.tsv`, `.xml`, `.json`). Rhubarb maakt er automatisch een uit een `.wav`.
3. Een tabel toont elk foneem met de bijbehorende mond, ingevuld op naam, niet hoofdlettergevoelig; `rest`, `X` en `closed` tellen als dezelfde vorm. Wijzig er wat je wilt, of kies "vorige mond behouden".

De sleutels beginnen bij het gekozen frame, standaard het huidige, en vervangen de sleutels van de groep in dat stuk. De animatie groeit als dat nodig is. Het geluid wordt niet afgespeeld.
