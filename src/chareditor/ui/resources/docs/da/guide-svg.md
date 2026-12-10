# SVG-filer

## Åbning og import

- **Filer ▸ Åbn…** åbner en `.svg` som et nyt, ikke-gemt dokument.
- **Filer ▸ Importér…** føjer én gruppe pr. SVG-lag til det aktuelle lag.

Flydende tekst, tekst på sti, billeder, filtre, mønstre, markører og stiplinger understøttes ikke: de springes over og oplistes i en advarsel. En tekst med flere typografier får den første.

## Eksport

Panelet [Eksportér](panel-export.md) skriver standard-SVG, med Inkscape-lag og knudetyper, så det kan gå frem og tilbage med Inkscape. Det skriver, hvad du ser, i positur i positur-tilstand. Tekster er `<text>`-elementer, eller omrids hvis "Eksportér tekst som stier" er slået til i [Indstillinger](panel-preferences.md).

## Bøjede gradienter

Ingen SVG-gradient kan følge en kurve. Så en gradient, som et [net](tool-mesh.md) bøjer, skrives som tynde ensfarvede bånd inden i en beskæring, omkring 80 KB pr. form, hvilket kan ses lidt ved stor zoom. En gradient, som nettet lader være i hvile, forbliver en rigtig gradient.
