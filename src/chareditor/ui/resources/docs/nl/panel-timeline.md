# Tijdlijn

Open hem met `Ctrl+Alt+T`. Hij staat onder in het venster; sleep de bovenrand om de hoogte te wijzigen. Zie [Animatie](guide-animation.md) voor hoe sleutels werken.

## Eerste rij: de animatie

- De lijst kiest de animatie, wat naar de pose-modus schakelt. **(geen: vrije pose)** gaat terug naar de vrije pose van elk skelet.
- **Nieuw, Dupliceren, Hernoemen, Verwijderen**.
- **fps:** frames per seconde.
- **frames:** hoe lang hij duurt.
- **Lus:** hij begint aan het einde opnieuw.
- **Sluiten:** de laatste sleutels van elk spoor gaan door naar de eerste, dus een lus heeft geen sleutel nodig om terug te komen, en de curve loopt vloeiend door de overgang.

## Tweede rij: afspelen en sleutels zetten

- De knoppen voor eerste, vorige, volgende en laatste frame, **Afspelen** (`Space`) en **Frame**. `Ctrl+Left` en `Ctrl+Right` gaan door de frames, en `Left` en `Right` door de keyframes.
- **Botten tonen:** verbergt de botten op het canvas, zodat het personage, of wat er geanimeerd wordt, zonder ze te zien is (`Ctrl+Shift+H`).
- **Automatische sleutel:** een bot poseren zet een sleutel in het huidige frame. Uit blijven wijzigingen hangen tot **Sleutel (K)**, en naar een ander frame gaan laat ze vallen.
- **Tonen, Verbergen:** zetten een sleutel voor zichtbare of verborgen geselecteerde objecten vanaf dit frame.
- **+ Keyframe:** markeert dit frame als keyframe.
- **Vergrendeling ◀, Vergrendeling ▶:** een sleutel tussen twee keyframes zet eerst een sleutel op het spoor in het vorige of volgende keyframe met wat het daar toonde, zodat de poses van de keyframes niet veranderen.

## De rijen

Elk geanimeerd bot of eigenschap heeft een rij. Een rij "⇄" is een wisselgroep, een rij "◐" een geanimeerde eigenschap en een rij "▦" een net.

- **Klik op een frame** om daarheen te gaan, en sleep om door de frames te schuiven.
- **Sleep een sleutel** om hem te verplaatsen. `Delete` verwijdert de geselecteerde sleutel.
- **Sleutels tonen hoe ze verdergaan:** ruiten zijn lineair, afgeronde vierkanten vloeiend (met een stip: TCB), cirkels vloeiend in en uit, en vierkanten stappen.
- **Klik met de rechtermuisknop op een sleutel** om de interpolatie te kiezen, met TCB-instellingen… voor spanning, continuïteit en neiging, of Sleutel verwijderen.

## De liniaal

Keyframes zijn driehoeken op de liniaal, met een stippellijn door de rijen.

- **Dubbelklik op een** om het te hernoemen.
- **Sleep er een** om de timing te wijzigen: zie [Animatie](guide-animation.md).
- **Klik met de rechtermuisknop op de liniaal** om er een toe te voegen, en op een keyframe voor Hernoemen…, Actief, Dupliceren naar frame…, Keyframe verwijderen, en Keyframe en zijn sleutels verwijderen.
