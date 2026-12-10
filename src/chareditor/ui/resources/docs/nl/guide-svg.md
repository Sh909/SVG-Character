# SVG-bestanden

## Openen en importeren

- **Bestand ▸ Openen…** opent een `.svg` als nieuw, niet-opgeslagen document.
- **Bestand ▸ Importeren…** voegt aan de huidige laag één groep per SVG-laag toe.

Doorlopende tekst, tekst op een pad, afbeeldingen, filters, patronen, markeringen en streepjes worden niet ondersteund: ze worden overgeslagen en in een waarschuwing vermeld. Een tekst met meerdere stijlen krijgt de eerste.

## Exporteren

Het paneel [Exporteren](panel-export.md) schrijft standaard-SVG, met Inkscape-lagen en knooppunttypen, zodat het heen en weer kan met Inkscape. Het schrijft wat je ziet, in pose in de pose-modus. Teksten zijn `<text>`-elementen, of omtrekken als "Tekst als paden exporteren" aan staat in [Voorkeuren](panel-preferences.md).

## Gebogen verlopen

Geen enkel SVG-verloop kan een curve volgen. Daarom wordt een verloop dat een [net](tool-mesh.md) buigt geschreven als dunne effen banden binnen een uitsnede, ongeveer 80 KB per vorm, wat bij ver inzoomen een beetje zichtbaar kan zijn. Een verloop dat het net met rust laat, blijft een echt verloop.
