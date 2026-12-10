# SVG-filer

## Åpning og import

- **Fil ▸ Åpne…** åpner en `.svg` som et nytt, ulagret dokument.
- **Fil ▸ Importer…** legger én gruppe per SVG-lag til gjeldende lag.

Flytende tekst, tekst på sti, bilder, filtre, mønstre, markører og stiplinger støttes ikke: de hoppes over og listes i en advarsel. En tekst med flere stiler får den første.

## Eksport

Panelet [Eksporter](panel-export.md) skriver standard-SVG, med Inkscape-lag og nodetyper, så det kan gå frem og tilbake med Inkscape. Det skriver det du ser, i positur i positur-modus. Tekster er `<text>`-elementer, eller omriss hvis "Eksporter tekst som stier" er på i [Innstillinger](panel-preferences.md).

## Bøyde gradienter

Ingen SVG-gradient kan følge en kurve. Så en gradient som et [nett](tool-mesh.md) bøyer, skrives som tynne ensfargede bånd inni en beskjæring, rundt 80 KB per form, noe som kan synes litt ved stor zoom. En gradient nettet lar være i hvile, forblir en ekte gradient.
