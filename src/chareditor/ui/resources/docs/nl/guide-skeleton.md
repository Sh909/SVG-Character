# Skeletten en binding

Een document kan meerdere onafhankelijke skeletten hebben. In de **bewerkingsmodus** teken je en bouw je ze met het [gereedschap Bot](tool-bone.md); in de **pose-modus** (`Ctrl+Tab`) zet je ze in pose met het [gereedschap Pose](tool-pose.md). Een pose verandert de tekening nooit, en Skelet ▸ Bindpose herstellen zet alles terug.

## Starre binding

Voor delen die niet buigen, zoals een onderarm.

Selecteer met de Selector de objecten of groepen, Shift+klik op het bot en druk op `Ctrl+P` (Skelet ▸ Aan bot binden), of gebruik het paneel [Botten](panel-bones.md). Van bot losmaken geeft ze vrij.

Verplaats eerst het draaicentrum naar het gewricht: zie de [Selector](tool-select.md).

## Vloeiende binding

Voor één doorlopende vorm, zoals een hele arm of een staart.

Selecteer de vorm en druk op `Ctrl+Alt+P` (Skelet ▸ Vloeiend aan skelet binden). Alle botten van het skelet van het geselecteerde bot, of van het enige skelet, buigen hem. De gewichten zijn automatisch, op afstand tot de botten in rust, dus de tekening bewerken bederft ze nooit, en er zijn geen extra knooppunten nodig.

## Goed om te weten

- Poses en sleutels worden opgeslagen ten opzichte van de rustpose, dus een bot verplaatsen of richten in de bewerkingsmodus na het animeren werkt door in elke sleutel.
- Een aan een bot gebonden groep opheffen bindt in plaats daarvan elk van haar kinderen.
- De SVG-export schrijft wat je ziet, in pose in de pose-modus. Het skelet zelf wordt opgeslagen in het `.chrproj`-project.
- Projecten die met oudere versies zijn opgeslagen, worden bij het openen omgezet en zien er hetzelfde uit. Na opnieuw opslaan openen ze niet meer in die oudere versies.
