# Bekende beperkingen

## Netten

- Uitsneden en maskers buigen niet.
- De lijndikte blijft constant.
- Toepassen weigert een gebogen verloop.
- Omkeren, Vereenvoudigen en Splitsen laten het net vallen: pas het eerst toe.
- Het gereedschap Knooppunt bewerkt knooppunten in rust.
- Netpunten kunnen botten nog niet volgen.

## Botten

- Met Vloeiend binden knijpen buigingen voorbij ongeveer 120° de vorm samen.
- Verlopen, uitsneden en maskers buigen niet mee met vloeiende botten, en de lijndikte blijft constant.
- Er zijn geen handmatige gewichten, en nog geen inverse kinematica.
- De uitsnede van een groep volgt geen gebonden kind dat zich van de groep verwijdert.
- Botten draaien met niet-uniform geschaalde ouders kan ze scheeftrekken.

## Animatie

- Er is geen onion skin, en er zijn geen Bézier-grepen voor overgangen.
- Sleutels worden één voor één bewerkt.
- Verlopen worden niet geanimeerd.
- De dekking van een groep vermenigvuldigt elk element, dus overlappende stukken schijnen tijdens het vervagen door elkaar heen.
- Het paneel Lagen maakt wisselkinderen grijs op basis van het opgeslagen kind, niet het geanimeerde.
- Het lip-sync-geluid wordt niet afgespeeld.

## Bestanden

- De SVG-import slaat doorlopende tekst, afbeeldingen, filters, patronen, markeringen en streepjes over, en meldt dat.
- Een GIF heeft geen zachte transparantie.
- De Unity-export maakt versneden sprites, maar nog geen AnimationClip.

## Bewerken

- Er zijn geen scheeftrekgrepen; gebruik [Transformeren](panel-transform.md).
- Samenvoegen werkt alleen op twee eindknooppunten van hetzelfde pad.
- De lijnverf wordt in het paneel bewerkt als effen kleur.
- Plakken verschuift de kopie in plaats van bij de cursor te plakken.
