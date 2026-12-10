# Verloop, Pipet, Verfemmer

## Verloop

Sneltoets: `G` of `Ctrl+F1`.

Sleep over de geselecteerde objecten om ze een verloop te geven. De lijn ervan staat op het canvas, met een greep per stop in de kleur van de stop.

- **Sleep de grepen** om te bewerken. Shift lijnt uit op 15°, en Shift+slepen op een radiaal centrum verplaatst het brandpunt.
- **Dubbelklik op de lijn** om een stop toe te voegen.
- **Klik op een stop**, ook die aan de uiteinden, **en dan op een kleur van het palet** om hem te kleuren, of **dubbelklik erop** om een kleur te kiezen.
- `Delete` verwijdert de geselecteerde stop, zolang er twee overblijven.

[Vulling en lijn](panel-fill-stroke.md) somt de stops ook op. Verlopen buigen ook mee met [netten](tool-mesh.md).

## Pipet

Sneltoets: `D` of `F7`.

**Klikken** neemt de zichtbare kleur onder de aanwijzer als vulling van de selectie, of van nieuwe objecten als niets geselecteerd is. **Shift+klik** stelt in plaats daarvan de lijn in. **Slepen** middelt een cirkel, en **Alt** neemt de omgekeerde kleur.

## Verfemmer

Sneltoets: `U` of `Shift+F7`.

**Klik** binnen een gebied dat door vullingen of lijnen is omsloten om daar een gevuld pad te maken, met de huidige vulling en zonder lijn, boven in de huidige laag. Klikken op een object vult het zichtbare deel. **Shift+klik** voegt het gebied toe aan het geselecteerde pad, en **Ctrl+klik** stelt de vulling van het aangeklikte object in.

Hij werkt op de vectoromtrekken, dus het resultaat is exact. Een gebied dat open is naar de paginarand wordt geweigerd.

Gereedschapsopties:

- **Vergroten/verkleinen met:** vergroot het gebied, of verkleint het met een negatieve waarde.
