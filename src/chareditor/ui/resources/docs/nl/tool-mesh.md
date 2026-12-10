# Vervormen met net en Contournet

Beide buigen een object of groep met punten die je sleept. De tekening stroomt er vloeiend doorheen, en de lijn volgt de rand met zijn gewone dikte. Verlopen buigen mee met de vorm, ook over alle objecten van een groep.

De getekende vorm blijft zoals hij was tot Toepassen, dus een vervorming kan altijd gewijzigd of verwijderd worden. Een object heeft één net, van één soort: Verwijder het om het andere gereedschap te gebruiken.

Waar een netwijziging terechtkomt, hangt af van de modus:

- **In de pose-modus met een animatie** zet een verplaatsing een sleutel op het net in het huidige frame, zodat het animeert.
- **Anders** blijft de vervorming bestaan.

Een stuk met een net kan ook aan een bot gebonden worden: het net vormt het en het bot draagt het. Om het te bewegen zonder punten uit te rekenen, zie [Beweging genereren](guide-motion.md).

## Vervormen met net

Sneltoets: `Shift+M`.

Een raster over het object, voor brede vervormingen zoals een vlag of een indrukking.

Klik op een object of groep om er een raster overheen te leggen, en sleep de punten.

Gereedschapsopties:

- **Rijen** en **Kolommen:** de grootte van het raster. Bij wijzigen blijft de vervorming zo dicht bij als het nieuwe raster toestaat.
- **Opnieuw beginnen:** zet elk punt terug in rust.
- **Toepassen:** verwerkt de vervorming in de tekening, waarvan de vormen paden worden. Het net en zijn sleutels verdwijnen.
- **Verwijderen:** haalt het net weg; de tekening wordt weer zoals getekend.

## Contournet

Sneltoets: `Shift+K`.

Punten die je zelf plaatst, om de omtrek van een figuur te volgen.

Klik op een object of groep en klik dan om punten te plaatsen. Bij de omtrek lijnen ze daarop uit, en een voorbeeld toont waar; binnen het object blijven ze waar je klikt. De vorm gaat precies door elk punt, en een punt toevoegen verandert de vorm niet, in geen enkel frame.

Gereedschapsopties:

- **Punten** en **Auto:** plaatst zoveel punten langs de contour, hoeken eerst, in plaats van de aanwezige. Op een groep gaan ze rond de samengevoegde omtrek van de vormen.
- **Opnieuw beginnen, Toepassen** en **Verwijderen,** zoals hierboven.

## Toetsen, bij beide

| Toets | Wat het doet |
|---|---|
| Shift+klik, of eromheen slepen | Selecteert meerdere punten. |
| `Ctrl+A` | Selecteert alle punten. |
| Pijltjestoetsen | Schuiven de geselecteerde punten op. Zonder selectie gaan `Left` en `Right` naar de keyframes. |
| `Ctrl+Left`, `Ctrl+Right` | Gaan door de frames. |
| `Delete` | Vervormen met net zet ze terug in rust; Contournet verwijdert ze. |
| `Esc` | Heft de selectie van de punten op, daarna die van het object. |

## Goed om te weten

- **Toepassen weigert een gebogen verloop,** omdat een pad dat niet kan bevatten. Houd het net: het wordt weergegeven en geëxporteerd zoals getoond.
- **Uitsneden en maskers buigen niet.**
- **Omkeren, Vereenvoudigen en Splitsen laten het net vallen,** dus pas het eerst toe.
- In SVG wordt een gebogen verloop geschreven als dunne effen banden. Zie [SVG-bestanden](guide-svg.md).
